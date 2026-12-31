"""`engine-record retitle`: give a record a new title, and where safe a new slug, rewriting every copy held elsewhere.

What a retitle rewrites (`artifact-types/registry.md` § The Record Header, rule 6):

- the record's `title` and its H1, and with `--slug` its slug field, its file name and every `kind:slug` citation in the
  repository's tracked text files;
- the `record_title` of every reference object naming it, in Markdown front matter and in YAML files, `recorded_by`'s
  agent definition included;
- its row in an index registry (`index_registries` in `.engine-lint.yaml`).

A sealed record that has reached the default branch is never rewritten: as a citer it keeps the title it was written
with, which lint accepts (§ The Record Header, rule 6); as the record retitled, it is refused. Until the first release,
`--foundation-work` makes the exception the foundation-work allowance grants
(`decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence`): a sealed Decision is retitled in place, and
the copies sealed Decisions hold are rewritten with the rest; a merged record, a sealed Decision included, may be
reslugged, so long as every citation of it here can be rewritten. A repository is before its first release while it holds
no release tag (`releases.before_first_release`;
`decision:2026-12-31-until-a-repositorys-first-release-tag-the-record-tools-carry-out-the-foundation-work-allowance`). A
reslug is refused unless it is safe (`reslug_refusal`).
"""

import json
import re
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.config import CONFIG_FILE
from convergence_engine_kernel.record_kinds import LocatedRecord, RecordKind, RecordKinds, kernel_kinds
from convergence_engine_kernel.records.create import find_record
from convergence_engine_kernel.releases import before_first_release
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import default_branch_ref
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

# Kinds whose slug is a key other files select or run them by, so a reslug would break what the tool cannot see: a
# guardrail is selected by slug in `.engine-review.yaml` and run as `guard-{slug}`, a registry is named by slug as a
# field's vocabulary, and an agent definition's slug is the agent name the harness runs it as.
SLUG_KEYED_KINDS = frozenset({"guardrail", "registry", "agent_definition"})
# The sealed kinds the foundation-work allowance lets a session edit in place until the first release.
FOUNDATION_WORK_KINDS = frozenset({"decision"})
_FLOW_OBJECT = re.compile(r"\{[^{}]*\}")
_TITLE_VALUE = r"""(?:"(?:[^"\\\n]|\\.)*"|'(?:[^'\n]|'')*'|[^,}\n]*[^,}\s])"""
_FLOW_TITLE = re.compile(rf"(?P<key>\brecord_title:[ \t]*){_TITLE_VALUE}")
_BLOCK_TITLE = re.compile(rf"^(?P<key>[ \t]*(?:-[ \t]+)?record_title:[ \t]*){_TITLE_VALUE}[ \t]*$")
_REWRITTEN_SUFFIXES = (".md", ".yaml", ".yml", ".py", ".tmpl", ".toml", ".json", ".txt")


@dataclass(frozen=True)
class Record:
    path: str
    kind: RecordKind
    record_uuid: str
    slug: str
    title: str


@dataclass(frozen=True)
class RetitlePlan:
    record_path: str | None  # None with copies only: the record is not rewritten
    new_record_path: str | None  # where a reslug moves the record; None when it stays
    texts: dict[str, str] = field(default_factory=dict)  # each file to rewrite, with its new text
    kept_sealed: tuple[str, ...] = ()  # sealed records already on the default branch that keep the title they were written with
    notes: tuple[str, ...] = ()


# ---------- pure rewrites ----------


def yaml_title(title: str) -> str:
    """A title as a YAML double-quoted scalar."""
    return json.dumps(title, ensure_ascii=False)


def _names(text: str, record_uuid: str) -> bool:
    return re.search(rf"\brecord_uuid:[ \t]*['\"]?{re.escape(record_uuid)}\b", text) is not None


def _key_column(line: str) -> int:
    return len(line) - len(line.lstrip(" \t-"))


def _block_item(lines: list[str], index: int) -> list[str]:
    """The lines of the block-style list item or mapping holding line `index`: those beside it at its key's column."""
    column = _key_column(lines[index])
    item = [lines[index]]
    position = index
    while not lines[position].lstrip().startswith("-") and position > 0 and _key_column(lines[position - 1]) == column:
        position -= 1
        item.append(lines[position])
    position = index + 1
    while position < len(lines) and _key_column(lines[position]) == column and not lines[position].lstrip().startswith("-"):
        item.append(lines[position])
        position += 1
    return item


def retitled_references(text: str, record_uuid: str, title: str) -> tuple[str, int]:
    """`text` with the `record_title` of every reference object naming `record_uuid` set to `title`, and how many
    changed. Reads flow mappings, nested ones included, and block-style items. Pure."""
    changed = 0

    def flow(match: re.Match[str]) -> str:
        nonlocal changed
        entry = match.group(0)
        if not _names(entry, record_uuid):
            return entry
        rewritten = _FLOW_TITLE.sub(lambda found: found.group("key") + yaml_title(title), entry, count=1)
        changed += rewritten != entry
        return rewritten

    lines = _FLOW_OBJECT.sub(flow, text).splitlines(keepends=True)
    for index, line in enumerate(lines):
        found = _BLOCK_TITLE.match(line.rstrip("\n"))
        if found is None or not any(_names(other, record_uuid) for other in _block_item(lines, index)):
            continue
        rewritten = found.group("key") + yaml_title(title) + ("\n" if line.endswith("\n") else "")
        changed += rewritten != line
        lines[index] = rewritten
    return "".join(lines), changed


def reslugged_citations(text: str, cited_as: str, old_slug: str, new_slug: str) -> tuple[str, int]:
    """`text` with every `cited_as:old_slug` citation, standing as a whole word, written `cited_as:new_slug`. Pure."""
    pattern = re.compile(rf"(?<![\w-]){re.escape(cited_as)}:{re.escape(old_slug)}(?![\w-])")
    return pattern.subn(f"{cited_as}:{new_slug}", text)


def retitled_record_text(text: str, kind: RecordKind, old_title: str, title: str, slug: str | None) -> str:
    """The record's own text with its new title in its header and H1, and its new slug in its header. Pure."""
    split = split_front_matter(text)
    front_matter = split.front_matter_text or ""
    front_matter = re.sub(r"(?m)^title:[ \t]*.*$", lambda _: f"title: {yaml_title(title)}", front_matter, count=1)
    if slug is not None:
        front_matter = re.sub(rf"(?m)^{kind.slug_field}:[ \t]*.*$", lambda _: f"{kind.slug_field}: {slug}", front_matter, count=1)
    body = re.sub(rf"(?m)^# {re.escape(old_title)}[ \t]*$", lambda _: f"# {title}", split.body, count=1)
    return "---\n" + front_matter + "---\n" + body


def retitled_index_row(text: str, citation: str, title: str) -> str:
    """An index registry with the cell after `citation`, the title, rewritten in the row citing it. Pure."""
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        cells = line.rstrip("\n").split(" | ")
        position = next((number for number, cell in enumerate(cells) if cell.strip("| ") == f"`{citation}`"), None)
        if line.startswith("|") and position is not None and position + 1 < len(cells):
            closing = " |" if cells[position + 1].endswith(" |") else ""
            cells[position + 1] = title + closing
            lines[index] = " | ".join(cells) + ("\n" if line.endswith("\n") else "")
    return "".join(lines)


def reslug_refusal(record: Record, slug: str, on_default_branch: bool, slug_taken: bool, foundation_work: bool = False) -> str | None:
    """Why reslugging `record` to `slug` is not safe, or None when it is. Pure.

    Safe means nothing the tool cannot rewrite names the old slug: the record has not reached the default branch (once
    it has, merged sealed records may cite it by slug, other repositories may cite it through their kernel pin or a
    selected standard module, and history keeps its old path); its kind's slug is no key other files select it by; its
    home holds the slug in its file name alone; the new slug fits its kind and is free. The version index keys on UUID,
    so it needs nothing. Under the foundation-work allowance (`foundation_work`), reaching the default branch is no bar:
    the citations this repository holds are rewritten, and `plan_retitle` refuses where one is held in a sealed record
    it may not edit."""
    if record.kind.name in SLUG_KEYED_KINDS:
        return f"a {record.kind.name}'s slug is a key other files select or run it by ({', '.join(sorted(SLUG_KEYED_KINDS))})"
    if on_default_branch and not foundation_work:
        return (
            "it has reached the default branch, so sealed records, other repositories and history may cite its slug; "
            "retitle it and keep the slug"
        )
    if PurePosixPath(record.path).name != f"{record.slug}.md":
        return f"its home names a folder after its slug ({record.path}), which this tool does not move"
    if not record.kind.slug_pattern.fullmatch(slug):
        return f"`{slug}` is not a {record.kind.slug_form} slug"
    if record.kind.slug_form == "dated-words" and slug[:10] != record.slug[:10]:
        return f"a dated slug keeps its date, {record.slug[:10]}"
    if slug_taken:
        return f"{record.kind.cited_as}:{slug} already names a record"
    return None


# ---------- reading the repository ----------


def _tracked(root: Path) -> list[str]:
    return [path for path in git.run(root, "ls-files", "-z").split("\0") if path]


def _record_at(root: Path, path: str, located: LocatedRecord) -> Record | None:
    text = (root / path).read_text(encoding="utf-8")
    front_matter = split_front_matter(text).front_matter_text
    fields = (parse_front_matter(front_matter).fields if front_matter is not None else None) or {}
    record_uuid, title = fields.get(located.kind.uuid_field), fields.get("title")
    if isinstance(record_uuid, str) and isinstance(title, str):
        return Record(path, located.kind, record_uuid, located.expected_slug, title)
    return None


def _records(root: Path, kinds: RecordKinds, tracked: Iterable[str]) -> list[Record]:
    found = []
    for path in tracked:
        located = kinds.locate(PurePosixPath(path)) if path.endswith(".md") else None
        record = _record_at(root, path, located) if located is not None and (root / path).is_file() else None
        if record is not None:
            found.append(record)
    return found


def _named(records: list[Record], name: str) -> Record | None:
    """The record a UUID or a `kind:slug` names."""
    if uuid_version(name) is not None:
        return next((record for record in records if record.record_uuid == name), None)
    cited_as, _, slug = name.partition(":")
    return next((record for record in records if record.kind.cited_as == cited_as and record.slug == slug), None)


def _on_default_branch(root: Path, paths: Iterable[str]) -> frozenset[str]:
    """The paths the default branch's tip holds; none where the repository has no default branch yet."""
    try:
        branch = default_branch_ref(root, None)
        if git.resolve(root, branch) is None:
            return frozenset()
        wanted = list(paths)
        held = git.read_objects(root, [f"{branch}:{path}" for path in wanted])
    except HistoryUnavailable:
        return frozenset()
    return frozenset(path for path in wanted if f"{branch}:{path}" in held)


def _index_registries(root: Path) -> list[str]:
    path = root / CONFIG_FILE
    try:
        raw = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except YAMLError:
        return []
    registries = raw.get("index_registries") if isinstance(raw, dict) else None
    return sorted(registries) if isinstance(registries, dict) else []


# ---------- planning and applying ----------


def _with_references(text: str, path: str, record_uuid: str, title: str) -> str:
    """A file's text with its copies of the title rewritten: a Markdown file's front matter, or a YAML file whole."""
    if path.endswith((".yaml", ".yml")):
        return retitled_references(text, record_uuid, title)[0]
    split = split_front_matter(text)
    if split.front_matter_text is None:
        return text
    return "---\n" + retitled_references(split.front_matter_text, record_uuid, title)[0] + "---\n" + split.body


def _sealed_here(record: Record, foundation_work: bool) -> bool:
    """Whether `record`, once on the default branch, is left as it is: sealed, and not a kind foundation work edits."""
    return record.kind.is_sealed and not (foundation_work and record.kind.name in FOUNDATION_WORK_KINDS)


def _rewrite_copies(
    root: Path, tracked: list[str], records: list[Record], target: Record, title: str, slug: str | None, foundation_work: bool
) -> tuple[dict[str, str], tuple[str, ...]]:
    """Every file holding a copy of the title or, with `slug`, the old slug, with its new text; and the sealed records
    already on the default branch, which keep theirs."""
    sealed_paths = {record.path for record in records if _sealed_here(record, foundation_work) and record.path != target.path}
    kept = _on_default_branch(root, sealed_paths)
    registries = set(_index_registries(root))
    citation = f"{target.kind.cited_as}:{target.slug}"
    texts: dict[str, str] = {}
    kept_naming = []
    for path in tracked:
        if not path.endswith(_REWRITTEN_SUFFIXES) or not (root / path).is_file():
            continue
        text = (root / path).read_text(encoding="utf-8")
        if target.record_uuid not in text and citation not in text:
            continue
        if path in kept:
            kept_naming.append(path)
            continue
        new = text
        if path.endswith((".md", ".yaml", ".yml")) and path != target.path:
            new = _with_references(new, path, target.record_uuid, title)
        if path in registries:
            new = retitled_index_row(new, citation, title)
        if slug is not None:
            new = reslugged_citations(new, target.kind.cited_as, target.slug, slug)[0]
        if new != text:
            texts[path] = new
    return texts, tuple(kept_naming)


def plan_retitle(
    root: Path, name: str, title: str | None, slug: str | None, copies_only: bool, foundation_work: bool = False
) -> RetitlePlan:
    """What a retitle would write; nothing is written. Refused (InvalidArgument) where it is not safe. `foundation_work`
    applies the foundation-work allowance (module docstring), refused once the repository holds a release tag."""
    kinds = kernel_kinds()
    tracked = _tracked(root)
    records = _records(root, kinds, tracked)
    target = _named(records, name)
    if foundation_work and not before_first_release(root):
        raise InvalidArgument("the foundation-work allowance ended at this repository's first release tag: --foundation-work is refused")
    if copies_only:
        return _plan_copies(root, name, tracked, records, target, foundation_work)
    if target is None:
        raise InvalidArgument(f"{name} names no record this repository holds; to refresh copies of one held elsewhere, use --copies-only")
    if title is None and slug is None:
        raise InvalidArgument("give --title, --slug or both")
    new_title = title if title is not None else target.title
    if "\n" in new_title or not new_title.strip():
        raise InvalidArgument("--title is one line of text")
    on_default_branch = bool(_on_default_branch(root, [target.path]))
    if _sealed_here(target, foundation_work) and on_default_branch:
        allowance = (
            " (a Decision is retitled under the foundation-work allowance with --foundation-work)"
            if target.kind.name in FOUNDATION_WORK_KINDS
            else ""
        )
        raise InvalidArgument(
            f"{target.path} is a sealed record that has reached the default branch: it keeps its title and slug{allowance}"
        )
    new_path = None
    if slug is not None and slug != target.slug:
        taken = any(record.kind.cited_as == target.kind.cited_as and record.slug == slug for record in records)
        refusal = reslug_refusal(target, slug, on_default_branch, taken, foundation_work)
        if refusal is not None:
            raise InvalidArgument(f"cannot reslug {target.kind.cited_as}:{target.slug}: {refusal}")
        new_path = str(PurePosixPath(target.path).with_name(f"{slug}.md"))
    else:
        slug = None
    texts, kept = _rewrite_copies(root, tracked, records, target, new_title, slug, foundation_work)
    if slug is not None:
        old_citation = f"{target.kind.cited_as}:{target.slug}"
        unrewritten = [
            path
            for path in kept
            if reslugged_citations((root / path).read_text(encoding="utf-8"), target.kind.cited_as, target.slug, slug)[1]
        ]
        if unrewritten:
            raise InvalidArgument(
                f"cannot reslug {old_citation}: sealed records it may not edit cite it by slug ({', '.join(unrewritten)})"
            )
    own = texts.get(target.path, (root / target.path).read_text(encoding="utf-8"))
    texts[target.path] = retitled_record_text(own, target.kind, target.title, new_title, slug)
    notes: tuple[str, ...] = (
        ("an agent definition's title reaches the harness once `engine-harness install` renders it again",)
        if (target.kind.name == "agent_definition")
        else ()
    )
    if slug is not None and on_default_branch:
        notes += ("other repositories citing its old slug, through their kernel pin or a selected standard module, change it there",)
    return RetitlePlan(target.path, new_path, texts, kept, notes)


def _plan_copies(
    root: Path, name: str, tracked: list[str], records: list[Record], target: Record | None, foundation_work: bool
) -> RetitlePlan:
    """Copies of the title of a record held here or elsewhere (the pinned kernel, a standard module in force) set to its
    current title, as after a kernel pin move that retitled it."""
    if target is None:
        found = find_record(root, name, in_modules=True) if uuid_version(name) is not None else None
        if found is None:
            raise InvalidArgument(f"{name} names no record here, in the pinned kernel or in a standard module in force (give its UUID)")
        kind = kernel_kinds()[found[0]]
        target = Record(path="", kind=kind, record_uuid=name, slug="", title=found[1])
    texts, kept = _rewrite_copies(root, tracked, records, target, target.title, None, foundation_work)
    texts.pop(target.path, None)
    return RetitlePlan(None, None, texts, kept)


def apply_retitle(root: Path, plan: RetitlePlan) -> None:
    """Write the plan: each text, then move the record where a reslug puts it (`git mv`, so the move is staged)."""
    for path, text in plan.texts.items():
        replace_atomically(root / path, text)
    if plan.record_path is not None and plan.new_record_path is not None:
        subprocess.run(["git", "-C", str(root), "mv", plan.record_path, plan.new_record_path], check=True, capture_output=True)


def describe(plan: RetitlePlan) -> list[str]:
    """The lines a dry run or a run prints: every file it changes, the record's move, and the sealed records left as they are."""
    lines = [f"rewrite {path}" for path in sorted(plan.texts)]
    if plan.record_path is not None and plan.new_record_path is not None:
        lines.append(f"move {plan.record_path} -> {plan.new_record_path}")
    lines += [f"keep {path} (sealed, on the default branch: keeps the title it was written with)" for path in plan.kept_sealed]
    return lines + [f"note: {note}" for note in plan.notes]


def run_retitle(
    root: Path,
    name: str,
    title: str | None,
    slug: str | None,
    copies_only: bool,
    dry_run: bool,
    say: Callable[[str], None],
    foundation_work: bool = False,
) -> RetitlePlan:
    plan = plan_retitle(root, name, title, slug, copies_only, foundation_work)
    for line in describe(plan):
        say(line)
    if not dry_run:
        apply_retitle(root, plan)
    return plan
