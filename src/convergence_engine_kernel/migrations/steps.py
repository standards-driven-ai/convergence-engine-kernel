"""The kernel's migration steps, oldest first. Each is a pure function from a file's text to its text in the next shape.

A shape changes only by adding or renaming keys, never by giving a key a new type or meaning under the same name
(guideline:shapes-and-migrations), so a step recognises the old shape from the text alone. A record also states the
version of its kind's schema it was written to (`record_schema_version`), which a step for that kind raises in the
records it migrates, and in no other way.
Running the chain twice changes nothing: a step leaves a file that is not in its old shape exactly as it was.
Each step has a before and an after fixture in `tests/fixtures/migrations/{step_slug}/`.
"""

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from convergence_engine_kernel import identity
from convergence_engine_kernel.empty_fields import empty_fields, header_without_empty_fields
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import yaml_quoted
from convergence_engine_kernel.relationship_fields import english_plural
from convergence_engine_kernel.tool_commands import runnable
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

if TYPE_CHECKING:  # document_kinds reads this module's migrate command, so its kinds are named here for types alone
    from convergence_engine_kernel.document_kinds import DocumentKind

MIGRATE_COMMAND = runnable("engine-migrate")
# A kinds declaration's name before and after `kind-declarations-named-document-kinds` (migrations/moves.py), which runs
# before every step; a step on the declaration reads either, so lint's chain finds an unmoved one in an older shape too.
KIND_DECLARATION_FILES = ("record-kinds.yaml", "document-kinds.yaml")
OLDER_SHAPE_HINT = f" a file in an older shape is brought up to date by `{MIGRATE_COMMAND}`"


@dataclass(frozen=True)
class MigrationStep:
    step_slug: str
    file_names: tuple[str, ...]  # the names of the files it reads, wherever they sit (a standard module's own files sit in its directory)
    in_old_shape: Callable[[str], bool]
    migrate: Callable[[str], str]
    file_suffixes: tuple[str, ...] = ()  # or every file with one of these endings, for a shape any record or configuration holds
    applies_to: Callable[[str], bool] = lambda path: True  # and, of those, only the paths this admits


def reads(step: MigrationStep, path: str) -> bool:
    """Whether a step reads the file at a repository path: by the file's name or ending, at the root or in any directory."""
    name = PurePosixPath(path).name
    by_name = name in step.file_names or (bool(step.file_suffixes) and name.endswith(step.file_suffixes))
    return by_name and step.applies_to(path)


def _top_level_key_line(key: str) -> re.Pattern[str]:
    return re.compile(rf"^{re.escape(key)}:[^\n]*\n?", re.MULTILINE)


def dropping_top_level_key(step_slug: str, file_name: str, key: str) -> MigrationStep:
    """A step that removes a top-level key written on one line, such as a format integer no reader uses any more."""
    line = _top_level_key_line(key)
    return MigrationStep(
        step_slug=step_slug,
        file_names=(file_name,),
        in_old_shape=lambda text: bool(line.search(text)),
        migrate=lambda text: line.sub("", text),
    )


def _top_level_block(key: str) -> re.Pattern[str]:
    """A top-level key and every line of its value below it (indented, or a list's `- ` items), with the comment lines
    directly above it, which describe it."""
    return re.compile(rf"^(?:#[^\n]*\n)*{re.escape(key)}:[^\n]*(?:\n(?:[ \t]+|- )[^\n]*)*(?:\n|\Z)", re.MULTILINE)


def dropping_top_level_block(step_slug: str, file_name: str, key: str) -> MigrationStep:
    """A step that removes a top-level key whose value runs over several lines, with its comment, and the blank line that
    set it apart, so no two blank lines are left together."""
    block = _top_level_block(key)

    def without_block(text: str) -> str:
        found = block.search(text)
        if found is None:
            return text
        start, end = found.span()
        if text[end : end + 1] == "\n" and (start == 0 or text[start - 2 : start] == "\n\n"):
            end += 1
        return text[:start] + text[end:]

    return MigrationStep(step_slug, (file_name,), lambda text: bool(block.search(text)), without_block)


# `module_version` in a pin or a manifest: a standard module's version lives only in its release tag. Block lines and flow pairs.
_MODULE_VERSION_LINE = re.compile(r"^[ \t]*module_version:[^\n]*\n", re.MULTILINE)
_MODULE_VERSION_PAIR = re.compile(r"\bmodule_version: *(?:\"[^\"]*\"|'[^']*'|[^,}\n]*), *")


def _without_module_version(text: str) -> str:
    return _MODULE_VERSION_PAIR.sub("", _MODULE_VERSION_LINE.sub("", text))


def _has_module_version(text: str) -> bool:
    return bool(_MODULE_VERSION_LINE.search(text) or _MODULE_VERSION_PAIR.search(text))


def dropping_module_versions(step_slug: str, *file_names: str) -> MigrationStep:
    """A step that removes `module_version` wherever it is written: a manifest's own, or each pinned standard module's."""
    return MigrationStep(step_slug, file_names, _has_module_version, _without_module_version)


_TECHNOLOGY_LINE = re.compile(r"^technology: *[\"']?(?P<stack>[a-z0-9]+(?:-[a-z0-9]+)*)[\"']? *\n", re.MULTILINE)

# A manifest's one `technology` becomes its classifications: the technology domain and that value of its ecosystem.
TECHNOLOGY_AS_CLASSIFICATION = MigrationStep(
    step_slug="module-manifest-technology-as-classification",
    file_names=("module.yaml",),
    in_old_shape=lambda text: bool(_TECHNOLOGY_LINE.search(text)),
    migrate=lambda text: _TECHNOLOGY_LINE.sub(
        lambda match: f"classifications: {{domain: [technology], ecosystem: [{match['stack']}]}}\n", text
    ),
)

# The technology domain's sub-classification is its `ecosystem` (once `stack`): the body of products and conventions a
# standard governs. A stack is a named selection of facets, published as a bundle, never a classification
# (decision:2026-12-09-facets-make-standard-modules-composable). The key is renamed in a manifest's classifications,
# written as a flow mapping on the `classifications:` line or as the block beneath it.
_CLASSIFICATIONS = re.compile(r"^classifications:[^\n]*\n?(?:[ \t]+[^\n]*\n?)*", re.MULTILINE)
_STACK_KEY = re.compile(r"(^[ \t]+|[{,][ \t]*)stack(?=[ \t]*:)", re.MULTILINE)

CLASSIFICATION_BY_ECOSYSTEM = MigrationStep(
    step_slug="module-manifest-classification-by-ecosystem",
    file_names=("module.yaml",),
    in_old_shape=lambda text: any(_STACK_KEY.search(match.group(0)) for match in _CLASSIFICATIONS.finditer(text)),
    migrate=lambda text: _CLASSIFICATIONS.sub(lambda match: _STACK_KEY.sub(r"\1ecosystem", match.group(0)), text),
)

_FROM_BUNDLE_LINE = re.compile(r"^(?P<indent>[ \t]*)from_bundle:[^\n]*\n(?![ \t]*required_by:)", re.MULTILINE)

# A lock entry names the standard module whose `requires` brought it in; an entry written before had none.
LOCK_WITH_REQUIRED_BY = MigrationStep(
    step_slug="lock-with-required-by",
    file_names=("selected-modules.lock",),
    in_old_shape=lambda text: bool(_FROM_BUNDLE_LINE.search(text)),
    migrate=lambda text: _FROM_BUNDLE_LINE.sub(lambda match: f"{match.group(0)}{match['indent']}required_by: null\n", text),
)

# A mark written as a one-line flow mapping (as `engine-record ratify` writes it, in a record's front matter or a
# configuration) whose stated approval still keeps the member's words: `quote` goes, the time and the member stay.
_MARK_LINE_WITH_QUOTE = re.compile(
    r"^[ \t]*(?:-[ \t]+)?(?:[A-Za-z_][A-Za-z0-9_]*:[ \t]*)?\{[^\n]*\bstated_at:[^\n]*\bquote:[^\n]*\}[ \t]*$", re.MULTILINE
)
_QUOTE_PAIR = re.compile(r""",[ \t]*quote:[ \t]*(?:"(?:[^"\\\n]|\\.)*"|'(?:[^'\n]|'')*'|[^,}\n]*?)[ \t]*(?=[,}])""")

MARK_WITHOUT_QUOTE = MigrationStep(
    step_slug="mark-without-quote",
    file_names=(),
    in_old_shape=lambda text: bool(_MARK_LINE_WITH_QUOTE.search(text)),
    migrate=lambda text: _MARK_LINE_WITH_QUOTE.sub(lambda match: _QUOTE_PAIR.sub("", match.group(0), count=1), text),
    file_suffixes=(".md", ".yaml", ".yml"),
)

# A mark that names no grant leaves `grant` out rather than writing it null; an official repository's marks never name
# one (guideline:members-and-grants § Where Members and Grants Are Read). One-line flow mappings, as written by the tool.
_MARK_LINE_WITH_NULL_GRANT = re.compile(r"^[^\n]*\{[^\n]*\bmember_uuid:[^\n]*\bgrant:[ \t]*null[ \t]*[,}][^\n]*$", re.MULTILINE)
_NULL_GRANT_PAIR = re.compile(r",[ \t]*grant:[ \t]*null[ \t]*(?=[,}])")

MARK_WITHOUT_NULL_GRANT = MigrationStep(
    step_slug="mark-without-null-grant",
    file_names=(),
    in_old_shape=lambda text: bool(_MARK_LINE_WITH_NULL_GRANT.search(text)),
    migrate=lambda text: _MARK_LINE_WITH_NULL_GRANT.sub(lambda match: _NULL_GRANT_PAIR.sub("", match.group(0)), text),
    file_suffixes=(".md", ".yaml", ".yml"),
)

# Clearer names: a standard module's fulfilment names its `variant_slug` (once `sub_value_slug`), a slot that takes one standard module per
# variant says `one-per-variant` (once `one-per-sub-value`), and a record names the principles it sets aside in
# `principles_set_aside` (once `outweighs`).
_SUB_VALUE_SLUG = re.compile(r"\bsub_value_slug:")
_ONE_PER_SUB_VALUE = re.compile(r"`one-per-sub-value`")
_OUTWEIGHS_LINE = re.compile(r"^outweighs:", re.MULTILINE)

FULFILMENT_WITH_VARIANT_SLUG = MigrationStep(
    step_slug="fulfilment-with-variant-slug",
    file_names=("module.yaml",),
    in_old_shape=lambda text: bool(_SUB_VALUE_SLUG.search(text)),
    migrate=lambda text: _SUB_VALUE_SLUG.sub("variant_slug:", text),
)
SLOTS_WITH_ONE_PER_VARIANT = MigrationStep(
    step_slug="slots-with-one-per-variant",
    file_names=("slots.md",),
    in_old_shape=lambda text: bool(_ONE_PER_SUB_VALUE.search(text)),
    migrate=lambda text: _ONE_PER_SUB_VALUE.sub("`one-per-variant`", text),
)
RECORDS_WITH_PRINCIPLES_SET_ASIDE = MigrationStep(
    step_slug="records-with-principles-set-aside",
    file_names=(),
    in_old_shape=lambda text: text.startswith("---\n") and bool(_OUTWEIGHS_LINE.search(text.split("\n---\n", 1)[0])),
    migrate=lambda text: (
        _OUTWEIGHS_LINE.sub("principles_set_aside:", text.split("\n---\n", 1)[0]) + "\n---\n" + text.split("\n---\n", 1)[1]
        if "\n---\n" in text
        else text
    ),
    file_suffixes=(".md",),
)

# Each record kind states the version of its schema (`record_schema_version`), and each record the version it was written
# to. A declaration and the records written before versions existed are at version 1; only these steps stamp it, and a
# record's version changes again only when a step migrates that record to its kind's next schema.
_KIND_START = re.compile(r"^(?P<indent>[ \t]*)- name:[^\n]*\n", re.MULTILINE)
_KIND_VERSION = re.compile(r"^[ \t]+record_schema_version:", re.MULTILINE)
_CITED_AS = re.compile(r"^(?P<indent>[ \t]+)cited_as:[^\n]*\n", re.MULTILINE)


def _kind_blocks(text: str) -> list[tuple[int, int, str]]:
    """Each kind of a block-style declaration: its start, its end, and the indentation of its `- name:` line."""
    starts = list(_KIND_START.finditer(text))
    if not starts:
        return []
    ends = [match.start() for match in starts[1:]] + [len(text)]
    return [(match.start(), end, match["indent"]) for match, end in zip(starts, ends, strict=True)]


def _kinds_lacking_version(text: str) -> bool:
    return any(not _KIND_VERSION.search(text, start, end) for start, end, _ in _kind_blocks(text))


def _with_kind_versions(text: str) -> str:
    pieces: list[str] = []
    position = 0
    for start, end, indent in _kind_blocks(text):
        block = text[start:end]
        pieces.append(text[position:start])
        position = end
        if _KIND_VERSION.search(block):
            pieces.append(block)
            continue
        cited_as = _CITED_AS.search(block)
        if cited_as is not None:
            line = f"{cited_as['indent']}record_schema_version: 1\n"
            pieces.append(block[: cited_as.end()] + line + block[cited_as.end() :])
        else:
            name_end = block.index("\n") + 1
            pieces.append(block[:name_end] + f"{indent}  record_schema_version: 1\n" + block[name_end:])
    pieces.append(text[position:])
    return "".join(pieces)


KINDS_WITH_RECORD_SCHEMA_VERSION = MigrationStep(
    step_slug="record-kinds-with-record-schema-version",
    file_names=KIND_DECLARATION_FILES,
    in_old_shape=_kinds_lacking_version,
    migrate=_with_kind_versions,
)

# A record's header: its identity first (`{kind}_uuid` or `{kind}_slug`), a title, and no stated version yet.
_RECORD_HEADER = re.compile(r"\A---\n(?P<header>[a-z][a-z0-9_]*_(?:uuid|slug):[^\n]*\n(?:(?!---\n)[^\n]*\n)*?)---\n")
_TITLE_LINES = re.compile(r"^title:[^\n]*\n(?:[ \t]+[^\n]*\n)*", re.MULTILINE)
_RECORD_VERSION = re.compile(r"^record_schema_version:", re.MULTILINE)


def _record_lacking_version(text: str) -> bool:
    header = _RECORD_HEADER.match(text)
    return header is not None and bool(_TITLE_LINES.search(header["header"])) and not _RECORD_VERSION.search(header["header"])


def _with_record_version(text: str) -> str:
    header = _RECORD_HEADER.match(text)
    assert header is not None  # in_old_shape held
    title = _TITLE_LINES.search(header["header"])
    assert title is not None
    stamped = header["header"][: title.end()] + "record_schema_version: 1\n" + header["header"][title.end() :]
    return text[: header.start("header")] + stamped + text[header.end("header") :]


RECORDS_WITH_RECORD_SCHEMA_VERSION = MigrationStep(
    step_slug="records-with-record-schema-version",
    file_names=(),
    in_old_shape=_record_lacking_version,
    migrate=_with_record_version,
    file_suffixes=(".md",),
)

# A guideline or a pattern names the Decisions that govern it in `governed_by`, as a registry does (once in
# `related_records`, among what it cites): each `related_records` entry of kind decision moves there, except a Decision
# its kind's own `governed_by` names, which is dropped, since that relation is stated in the kind's `governed_by` and never
# in the record's as well (guideline:finding-context § Rules, 5; a citation of it in the text stays and resolves);
# `related_records` goes when nothing is left in it, and the record is raised to its kind's schema version 2. Entries are one-line flow
# mappings in a block list, as `engine-record` writes them; a flow list (`related_records: [{...}]`) is first written as
# a block list, and a header whose list cannot be read is left as it was, so the step stays pending and lint reports it.
_STANDARD_HEADER = re.compile(r"\A---\n(?P<header>(?P<kind>guideline|pattern)_(?:uuid|slug):[^\n]*\n(?:(?!---\n)[^\n]*\n)*?)---\n")
# The guideline and pattern schema version this step raises a standard to.
STANDARDS_GOVERNED_BY_SCHEMA_VERSION = 2
_SCHEMA_VERSION_1 = re.compile(rf"^record_schema_version: {STANDARDS_GOVERNED_BY_SCHEMA_VERSION - 1}[ \t]*$", re.MULTILINE)
_DECISION_ENTRY = re.compile(r"^[ \t]+-[ \t]+\{[ \t]*record_kind:[ \t]*decision[ \t]*,")
_ENTRY_UUID = re.compile(r"\brecord_uuid:[ \t]*(?P<uuid>[0-9a-f-]+)")
# The Decisions each kind's `governed_by` in document-kinds.yaml named when this step was written, copied because a step is a
# pure function of a file's text (guideline:shapes-and-migrations § Migrating, 1) and frozen with it, as a released step's
# output never changes; a later change to a kind's `governed_by` that records must follow is a new step's work.
_KIND_GOVERNING_DECISIONS = {
    "guideline": frozenset(
        {
            "4d7229b9-2472-443f-993e-95e54033cedc",  # decision:2026-11-25-document-header-and-identity-fields
            "f380b5b6-3310-4dea-a305-a71944883c33",  # decision:2026-11-26-the-kernel-document-kinds-and-their-fields
            "c20daaaf-f59e-4e03-af0f-afad49ad8acf",  # decision:2026-12-06-standards-live-in-guidelines-and-decisions-explain-them
            "9cd67ee4-b9e5-4616-8160-1bb713aa11de",  # decision:2026-12-09-each-relationship-is-a-typed-header-field
        }
    ),
    "pattern": frozenset(
        {
            "e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f",  # decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice
            "9cd67ee4-b9e5-4616-8160-1bb713aa11de",  # decision:2026-12-09-each-relationship-is-a-typed-header-field
        }
    ),
}


def _standard_at_version_1(text: str) -> bool:
    header = _STANDARD_HEADER.match(text)
    return header is not None and bool(_SCHEMA_VERSION_1.search(header["header"]))


def _top_level_block_span(lines: list[str], key: str) -> tuple[int, int] | None:
    """Where a top-level block key and its indented lines sit in a header: (the key's line, the line after its last)."""
    for start, line in enumerate(lines):
        if line == f"{key}:":
            end = start + 1
            while end < len(lines) and lines[end][:1] in (" ", "\t"):
                end += 1
            return start, end
    return None


_FLOW_LIST_LINE = re.compile(r"^(?P<key>related_records|governed_by):[ \t]*(?P<value>\[.*\])[ \t]*$")
_PLAIN_SCALAR = re.compile(r"[0-9A-Za-z][0-9A-Za-z_.-]*")


def _as_scalar(value: str | int | float) -> str:
    """The value as YAML reads it back: a number bare, a string bare only when YAML would read it as that same string."""
    if not isinstance(value, str):
        return str(value)
    return value if _PLAIN_SCALAR.fullmatch(value) and load_yaml(value) == value else json.dumps(value, ensure_ascii=False)


def _as_block_entry(entry: object) -> str | None:
    """One reference entry as a block-list line, its keys kept in their order: which keys it may hold is lint's question."""
    if not isinstance(entry, dict) or "record_kind" not in entry:
        return None
    if not all(isinstance(value, str | int | float) and not isinstance(value, bool) for value in entry.values()):
        return None
    return "  - {" + ", ".join(f"{key}: {_as_scalar(value)}" for key, value in entry.items()) + "}"


def _with_block_lists(lines: list[str]) -> list[str] | None:
    """The header lines with each one-line reference list written as a block list; None when a list cannot be read."""
    written: list[str] = []
    for line in lines:
        flow = _FLOW_LIST_LINE.match(line)
        if flow is None:
            written.append(line)
            continue
        try:
            entries = load_yaml(flow["value"])
        except YAMLError:
            return None
        block = [_as_block_entry(entry) for entry in entries] if isinstance(entries, list) else [None]
        if any(entry is None for entry in block):
            return None
        written.extend([f"{flow['key']}:", *(entry for entry in block if entry is not None)] if block else [])
    return written


def _names_a_decision_of(kinds_own: frozenset[str], entry: str) -> bool:
    uuid = _ENTRY_UUID.search(entry)
    return uuid is not None and uuid["uuid"] in kinds_own


def _with_governing_moved(header: str, kind: str) -> str | None:
    lines = _with_block_lists(header.split("\n"))
    if lines is None:
        return None
    related = _top_level_block_span(lines, "related_records")
    if related is not None:
        start, end = related
        entries = lines[start + 1 : end]
        kinds_own = _KIND_GOVERNING_DECISIONS[kind]
        decisions = [entry for entry in entries if _DECISION_ENTRY.match(entry)]
        governing = [entry for entry in decisions if not _names_a_decision_of(kinds_own, entry)]
        kept = [entry for entry in entries if not _DECISION_ENTRY.match(entry)]
        existing = _top_level_block_span(lines, "governed_by") if governing else None
        if existing is not None:
            lines[existing[1] : existing[1]] = governing
            related = _top_level_block_span(lines, "related_records")
            assert related is not None
            start, end = related
        if decisions:
            remaining = ["related_records:", *kept] if kept else []
            lines[start:end] = ["governed_by:", *governing, *remaining] if governing and existing is None else remaining
    return _SCHEMA_VERSION_1.sub(f"record_schema_version: {STANDARDS_GOVERNED_BY_SCHEMA_VERSION}", "\n".join(lines), count=1)


def _standard_with_governed_by(text: str) -> str:
    header = _STANDARD_HEADER.match(text)
    assert header is not None  # in_old_shape held
    moved = _with_governing_moved(header["header"], header["kind"])
    return text if moved is None else text[: header.start("header")] + moved + text[header.end("header") :]


STANDARDS_WITH_GOVERNED_BY = MigrationStep(
    step_slug="standards-with-governed-by",
    file_names=(),
    in_old_shape=_standard_at_version_1,
    migrate=_standard_with_governed_by,
    file_suffixes=(".md",),
)

# A run log's cost phases named the review phase `checks`; it is `guardrails`, the one name for a review unit. Only a
# `checks` key nested under `phases:` is renamed, so a `checks` key anywhere else is left as it was.
_PHASES_LINE = re.compile(r"^(?P<indent>[ \t]*)phases:[ \t]*$")
_KEY_LINE = re.compile(r"^(?P<indent>[ \t]*)(?P<key>[A-Za-z_][A-Za-z0-9_]*):")


def _phase_checks_lines(text: str) -> list[int]:
    """The indices of the lines that key `checks` directly under a block `phases:` mapping."""
    lines = text.split("\n")
    found: list[int] = []
    phases_indent: int | None = None
    child_indent: int | None = None
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" \t"))
        if phases_indent is not None and indent <= phases_indent:
            phases_indent = child_indent = None
        phases = _PHASES_LINE.match(line)
        if phases:
            phases_indent, child_indent = indent, None
            continue
        key = _KEY_LINE.match(line)
        if phases_indent is not None and key:
            child_indent = indent if child_indent is None else child_indent
            if indent == child_indent and key["key"] == "checks":
                found.append(index)
    return found


def _with_guardrails_phase(text: str) -> str:
    lines = text.split("\n")
    for index in _phase_checks_lines(text):
        lines[index] = lines[index].replace("checks:", "guardrails:", 1)
    return "\n".join(lines)


RUN_LOG_GUARDRAILS_PHASE = MigrationStep(
    step_slug="run-log-guardrails-phase",
    file_names=(),
    in_old_shape=lambda text: bool(_phase_checks_lines(text)),
    migrate=_with_guardrails_phase,
    file_suffixes=(".yaml", ".yml"),
)

# A lock lists the facet instances in force (decision:2026-12-09-facets-make-standard-modules-composable); one written
# before lists none.
_LOCK_FACET_INSTANCES_LINE = re.compile(r"^facet_instances:", re.MULTILINE)
_LOCK_MODULES_LINE = re.compile(r"^modules:", re.MULTILINE)

LOCK_WITH_FACET_INSTANCES = MigrationStep(
    step_slug="lock-with-facet-instances",
    file_names=("selected-modules.lock",),
    in_old_shape=lambda text: bool(_LOCK_MODULES_LINE.search(text)) and not _LOCK_FACET_INSTANCES_LINE.search(text),
    migrate=lambda text: _LOCK_MODULES_LINE.sub("facet_instances: []\nmodules:", text, count=1),
)

# No generic field holds a relationship (decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind): a record
# cites another without changing it in `cites_{plural of the cited kind}`, never in `related_records`. Which kinds declared
# the field, and at which schema version, is copied here and frozen with the steps (guideline:shapes-and-migrations
# § Migrating, 1): the kernel's own, and those declared outside it in the repositories that pinned the kernel when the steps
# were written. The same steps drop `related_paths` from every kind and record: a record names a file that is not a record
# in its prose (decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind); the paths a record held stay
# in git's history. Each of them is raised one schema version, its declaration and every record of it. A kind the steps do not
# know keeps its version, since they cannot tell which of its records to raise; its declaration drops the field and its
# records' entries move all the same.
_KINDS_BEFORE_TYPED_RELATIONSHIPS = {
    "assumption": 1,
    "backlog_item": 1,
    "change": 1,
    "checklist": 1,
    "consideration": 1,
    "decision": 1,
    "fact": 1,
    "grant": 1,
    "guardrail": 1,
    "guideline": 2,
    "member": 1,
    "objection": 1,
    "pattern": 2,
    "principle": 1,
    "tension": 1,
    "waiver": 1,
    # declared outside the kernel: a writing engine's, and two standard modules' of the standards repository
    "brief": 1,
    "technical_design": 1,
    "use_case": 1,
}


def _raised_past_typed_relationships(kind_name: str, version: int) -> bool:
    """Whether a kind at this version, or a record of it, is raised one version by these steps."""
    return _KINDS_BEFORE_TYPED_RELATIONSHIPS.get(kind_name) == version


# In a declaration, each kind that declares `related_records` or `related_paths` drops it; the kinds it cites in are declared by its
# declarer, since which kinds its records cite is not in the declaration's text (a record moved into a field its kind does
# not declare is refused by FIELDS_ALLOWED, so nothing is lost silently).
# The field's line, and the lines beneath it of a field written as a block mapping.
_RELATED_RECORDS_FIELD_LINE = re.compile(
    r"^(?P<indent>[ \t]+)related_(?:records|paths):[^\n]*\n(?:(?P=indent)[ \t]+[^\n]*\n)*", re.MULTILINE
)
_KIND_SCHEMA_VERSION_LINE = re.compile(r"^(?P<lead>[ \t]+record_schema_version:[ \t]*)(?P<version>\d+)", re.MULTILINE)
_KIND_NAME_LINE = re.compile(r"^[ \t]*- name:[ \t]*(?P<name>[a-z][a-z0-9_]*)")


def _declares_related_records(text: str) -> bool:
    return any(_RELATED_RECORDS_FIELD_LINE.search(text, start, end) for start, end, _ in _kind_blocks(text))


def _kind_block_without_related_records(block: str) -> str:
    if not _RELATED_RECORDS_FIELD_LINE.search(block):
        return block
    name = _KIND_NAME_LINE.match(block)
    version = _KIND_SCHEMA_VERSION_LINE.search(block)
    if name is not None and version is not None and _raised_past_typed_relationships(name["name"], int(version["version"])):
        block = _KIND_SCHEMA_VERSION_LINE.sub(lambda match: f"{match['lead']}{int(match['version']) + 1}", block, count=1)
    return _RELATED_RECORDS_FIELD_LINE.sub("", block)


def _kinds_without_related_records(text: str) -> str:
    pieces: list[str] = []
    position = 0
    for start, end, _ in _kind_blocks(text):
        pieces.extend([text[position:start], _kind_block_without_related_records(text[start:end])])
        position = end
    pieces.append(text[position:])
    return "".join(pieces)


KINDS_WITH_TYPED_RELATIONSHIPS = MigrationStep(
    step_slug="record-kinds-with-typed-relationships",
    file_names=KIND_DECLARATION_FILES,
    in_old_shape=_declares_related_records,
    migrate=_kinds_without_related_records,
)

# In a record, each `related_records` entry moves, in order, into `cites_{plural of its record_kind}`, after the entries
# already there and dropping one already there; the new fields take `related_records`' place, in the order their kinds
# first appear. `related_paths` goes, and a template's `# related_records:` and `# related_paths:` guidance. A record of
# a kind these steps raise is raised one schema version whether it holds the field or not. A header whose entries cannot
# be read is left as it was, so the step stays pending and lint reports it.
_TYPED_RELATIONSHIPS_HEADER = re.compile(
    r"\A---\n(?P<header>(?P<kind>[a-z][a-z0-9_]*?)_(?:uuid|slug):[^\n]*\n(?:(?!---\n)[^\n]*\n)*?)---\n"
)
_RECORD_SCHEMA_VERSION_LINE = re.compile(r"^record_schema_version:[ \t]*(?P<version>\d+)[ \t]*$", re.MULTILINE)
_RELATED_RECORDS_KEY = re.compile(r"^related_(?:records|paths):", re.MULTILINE)
_RELATED_RECORDS_GUIDANCE = re.compile(r"^#[ \t]*related_(?:records|paths):[^\n]*\n(?:#[ \t]{2,}[^\n]*\n)*", re.MULTILINE)
_RELATED_PATHS_FIELD = re.compile(r"^related_paths:[^\n]*\n(?:[ \t][^\n]*\n)*", re.MULTILINE)
_REFERENCE_LIST_FLOW_LINE = re.compile(r"^(?P<key>related_records|cites_[a-z0-9_]+):[ \t]*(?P<value>\[.*\])[ \t]*$")
_KIND_NAME = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*")


def _cited_kinds_plural(kind_name: str) -> str:
    """The plural of a kind name's last word in English. A declaration's own `plural` is not in a record's text, so a kind
    declaring one has its entries moved by the English rule and refused by FIELDS_ALLOWED where the two differ; every kind
    a record could cite when the step was written takes the regular plural, so a later irregular form changes nothing
    it did."""
    head, _, last = kind_name.rpartition("_")
    return f"{head}_{english_plural(last)}" if head else english_plural(last)


def _reference_lists_as_blocks(lines: list[str]) -> list[str] | None:
    """The header lines with each one-line `related_records` or `cites_` list written as a block list; None when one cannot
    be read."""
    written: list[str] = []
    for line in lines:
        flow = _REFERENCE_LIST_FLOW_LINE.match(line)
        if flow is None:
            written.append(line)
            continue
        try:
            entries = load_yaml(flow["value"])
        except YAMLError:
            return None
        block = [_as_block_entry(entry) for entry in entries] if isinstance(entries, list) else [None]
        if any(entry is None for entry in block):
            return None
        written.extend([f"{flow['key']}:", *(entry for entry in block if entry is not None)] if block else [])
    return written


def _entry_mapping(line: str) -> dict[str, object] | None:
    try:
        entry = load_yaml(line.strip()[1:].strip())
    except YAMLError:
        return None
    kind = entry.get("record_kind") if isinstance(entry, dict) else None
    return entry if isinstance(kind, str) and _KIND_NAME.fullmatch(kind) else None


def _with_related_records_cited(lines: list[str]) -> list[str] | None:
    """The header lines with `related_records` moved into `cites_` fields; None when an entry cannot be read."""
    related = _top_level_block_span(lines, "related_records")
    if related is None:
        return lines
    start, end = related
    moved: dict[str, list[tuple[str, dict[str, object]]]] = {}
    for line in lines[start + 1 : end]:
        entry = _entry_mapping(line)
        if entry is None:
            return None
        moved.setdefault("cites_" + _cited_kinds_plural(str(entry["record_kind"])), []).append((line, entry))
    lines = lines[:start] + lines[end:]
    new_fields: list[str] = []
    for field_name, entries in moved.items():
        existing = _top_level_block_span(lines, field_name)
        held = [] if existing is None else [_entry_mapping(line) for line in lines[existing[0] + 1 : existing[1]]]
        added = []
        for line, entry in entries:
            if entry not in held:
                held.append(entry)
                added.append(line)
        if existing is None:
            new_fields.extend([f"{field_name}:", *added])
        else:
            lines[existing[1] : existing[1]] = added
            start += len(added) if existing[1] <= start else 0
    return lines[:start] + new_fields + lines[start:]


def _typed_relationships_pending(text: str) -> bool:
    header = _TYPED_RELATIONSHIPS_HEADER.match(text)
    if header is None:
        return False
    version = _RECORD_SCHEMA_VERSION_LINE.search(header["header"])
    if version is None:
        return False
    if _RELATED_RECORDS_KEY.search(header["header"]) or _RELATED_RECORDS_GUIDANCE.search(header["header"]):
        return True
    return _raised_past_typed_relationships(header["kind"], int(version["version"]))


def _with_typed_relationships(text: str) -> str:
    header = _TYPED_RELATIONSHIPS_HEADER.match(text)
    assert header is not None  # in_old_shape held
    kept = _RELATED_PATHS_FIELD.sub("", _RELATED_RECORDS_GUIDANCE.sub("", header["header"]))
    blocks = _reference_lists_as_blocks(kept.split("\n"))
    lines = _with_related_records_cited(blocks) if blocks is not None else None
    if lines is None:
        return text
    version = _RECORD_SCHEMA_VERSION_LINE.search(header["header"])
    assert version is not None  # in_old_shape held
    migrated_header = "\n".join(lines)
    if _raised_past_typed_relationships(header["kind"], int(version["version"])):
        raised = f"record_schema_version: {int(version['version']) + 1}"
        migrated_header = _RECORD_SCHEMA_VERSION_LINE.sub(raised, migrated_header, count=1)
    return text[: header.start("header")] + migrated_header + text[header.end("header") :]


RECORDS_WITH_TYPED_RELATIONSHIPS = MigrationStep(
    step_slug="records-with-typed-relationships",
    file_names=(),
    in_old_shape=_typed_relationships_pending,
    migrate=_with_typed_relationships,
    file_suffixes=(".md",),
)

# A living record and a standard module's or bundle's manifest store no draft standing: whether a standard is in force is
# computed from the marks of the Decisions that back it, so a stored draft becomes active, the standing it was to reach
# (decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it). Record headers only, never a body.
_DRAFT_STANDING_LINE = re.compile(r"^standing:[ \t]*[\"']?draft[\"']?[ \t]*$", re.MULTILINE)


def _header_stores_draft_standing(text: str) -> bool:
    header = _RECORD_HEADER.match(text)
    return header is not None and bool(_DRAFT_STANDING_LINE.search(header.group("header")))


def _header_with_active_standing(text: str) -> str:
    header = _RECORD_HEADER.match(text)
    if header is None:
        return text
    start, end = header.span("header")
    return text[:start] + _DRAFT_STANDING_LINE.sub("standing: active", header.group("header")) + text[end:]


MANIFESTS_STORE_NO_DRAFT_STANDING = MigrationStep(
    step_slug="manifests-store-no-draft-standing",
    file_names=("module.yaml", "bundle.yaml"),
    in_old_shape=lambda text: bool(_DRAFT_STANDING_LINE.search(text)),
    migrate=lambda text: _DRAFT_STANDING_LINE.sub("standing: active", text),
)

LIVING_RECORDS_STORE_NO_DRAFT_STANDING = MigrationStep(
    step_slug="living-records-store-no-draft-standing",
    file_names=(),
    in_old_shape=_header_stores_draft_standing,
    migrate=_header_with_active_standing,
    file_suffixes=(".md",),
)


# A record leaves out every top-level header field that holds nothing, which states "none"; a template keeps its optional
# fields. Leaving one out changes no meaning, so no record_schema_version rises
# (decision:2026-12-19-a-document-leaves-out-fields-that-hold-nothing).
def _is_not_a_template(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return "templates" not in parts and not path.endswith(".template.md")


def _record_holds_empty_fields(text: str) -> bool:
    return _RECORD_HEADER.match(text) is not None and bool(empty_fields(text))


LEAVE_OUT_EMPTY_FIELDS = MigrationStep(
    step_slug="leave-out-empty-fields",
    file_names=(),
    in_old_shape=_record_holds_empty_fields,
    migrate=lambda text: header_without_empty_fields(text) if _RECORD_HEADER.match(text) else text,
    file_suffixes=(".md",),
    applies_to=_is_not_a_template,
)

# A waiver names what it waives in a field of its own type (waiver schema 2 to 3): `waives_check: CHECK_ID` becomes
# `waives_lint_check: CHECK_ID`, and `waives_check: guardrail:{slug}` becomes `waives_guardrail`, a reference object to the
# one guardrail in force under that slug (the pinned kernel's, a selected standard module's or the repository's own). Only
# the repository knows which are in force, so the step is given a resolver from slug to reference object
# (`steps_resolving_repository`), which refuses a slug no guardrail or more than one holds. In lint's chain it is given
# none, so a guardrail waiver stays pending and SHAPE_CURRENT names the migrate command; engine-migrate gives it one and
# refuses, naming the waiver and the slug, one it cannot resolve.
WAIVER_SCHEMA_VERSION_BEFORE_TYPED_TARGETS = 2
_WAIVER_HEADER = re.compile(r"\A---\n(?P<header>waiver_uuid:[^\n]*\n(?:(?!---\n)[^\n]*\n)*?)---\n")
_WAIVES_CHECK_LINE = re.compile(r"^waives_check:[ \t]*(?P<value>[^\n]*)$", re.MULTILINE)
_PLAIN_CHECK_ID = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*")
_GUARDRAIL_CHECK_PREFIX = "guardrail:"
# A guardrail's slug to its reference object; raises MalformedDocument when no one guardrail in force holds it.
GuardrailResolver = Callable[[str], str]


def _waiver_names_waives_check(text: str) -> bool:
    header = _WAIVER_HEADER.match(text)
    return header is not None and bool(_WAIVES_CHECK_LINE.search(header["header"]))


def _waived_check(value: str) -> str | None:
    try:
        check = load_yaml(value) if value.strip() else None
    except YAMLError:
        return None
    return check if isinstance(check, str) and check.strip() else None


def _waives_field_line(check: str, resolve_guardrail: GuardrailResolver | None) -> str | None:
    """The line that replaces `waives_check`; None when it names a guardrail and no resolver is given."""
    if not check.startswith(_GUARDRAIL_CHECK_PREFIX):
        return f"waives_lint_check: {check if _PLAIN_CHECK_ID.fullmatch(check) else json.dumps(check)}"
    if resolve_guardrail is None:
        return None
    return f"waives_guardrail: {resolve_guardrail(check.removeprefix(_GUARDRAIL_CHECK_PREFIX))}"


def _waiver_with_typed_target(text: str, resolve_guardrail: GuardrailResolver | None) -> str:
    header = _WAIVER_HEADER.match(text)
    line = _WAIVES_CHECK_LINE.search(header["header"]) if header is not None else None
    if header is None or line is None:
        return text
    check = _waived_check(line["value"])
    replacement = None if check is None else _waives_field_line(check, resolve_guardrail)
    if replacement is None:
        if resolve_guardrail is None:
            return text  # left for engine-migrate, which knows the guardrails in force
        raise MalformedDocument(
            f"waives_check `{line['value'].strip()}` names neither a lint check nor guardrail:{{slug}}; "
            "correct the waiver, then migrate again"
        )
    migrated_header = header["header"][: line.start()] + replacement + header["header"][line.end() :]
    version = _RECORD_SCHEMA_VERSION_LINE.search(migrated_header)
    if version is not None and int(version["version"]) == WAIVER_SCHEMA_VERSION_BEFORE_TYPED_TARGETS:
        raised = f"record_schema_version: {WAIVER_SCHEMA_VERSION_BEFORE_TYPED_TARGETS + 1}"
        migrated_header = _RECORD_SCHEMA_VERSION_LINE.sub(raised, migrated_header, count=1)
    return text[: header.start("header")] + migrated_header + text[header.end("header") :]


def waivers_name_what_they_waive(resolve_guardrail: GuardrailResolver | None) -> MigrationStep:
    """The waiver step, given what resolves a guardrail's slug to its reference object; None in lint's chain."""
    return MigrationStep(
        step_slug="waivers-name-what-they-waive",
        file_names=(),
        in_old_shape=_waiver_names_waives_check,
        migrate=lambda text: _waiver_with_typed_target(text, resolve_guardrail),
        file_suffixes=(".md",),
        applies_to=_is_not_a_template,
    )


# A hand-written agent definition becomes an agent definition record (decision:2026-12-22-agent-definitions-are-living-documents):
# its `name` becomes `agent_definition_slug`, beneath a minted `agent_definition_uuid`, and it takes a title from its
# name's words, stated in the header and as the body's H1, and version 1 of the kind's schema. The one step that is not
# pure: it mints the UUID, through `identity.mint_standing_uuid` looked up when it runs, which a test replaces. A file
# `engine-review write-reviewers` wrote is left to that command, which rewrites it in the same pin move (the marker is
# a frozen copy of `review/reviewers.py`'s).
_AGENT_DEFINITION_DIRECTORIES = frozenset({".agent-definitions", ".kernel-agent-definitions"})
_GENERATED_REVIEWER_MARKER = "<!-- Written by `engine-review write-reviewers`"
_DEFINITION_HEADER = re.compile(r"\A---\n(?P<header>(?:(?!---\n)[^\n]*\n)*?)---\n")
_DEFINITION_NAME_LINE = re.compile(r"^name:[ \t]*[\"']?(?P<name>[a-z0-9]+(?:-[a-z0-9]+)*)[\"']?[ \t]*\n", re.MULTILINE)


def _is_agent_definition_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return len(parts) >= 3 and parts[-2] == "agents" and parts[-3] in _AGENT_DEFINITION_DIRECTORIES


def _hand_written_definition_by_name(text: str) -> bool:
    header = _DEFINITION_HEADER.match(text)
    return header is not None and _GENERATED_REVIEWER_MARKER not in text and bool(_DEFINITION_NAME_LINE.search(header["header"]))


def _definition_as_record(text: str) -> str:
    header = _DEFINITION_HEADER.match(text)
    name = _DEFINITION_NAME_LINE.search(header["header"]) if header is not None else None
    if header is None or name is None:
        return text
    title = " ".join(word.capitalize() for word in name["name"].split("-"))
    identity_lines = (
        f"agent_definition_uuid: {identity.mint_standing_uuid()}\n"
        f"agent_definition_slug: {name['name']}\n"
        f"title: {yaml_quoted(title)}\n"
        "record_schema_version: 1\n"
    )
    rest = _DEFINITION_NAME_LINE.sub("", header["header"], count=1)
    body = text[header.end() :].lstrip("\n")
    return f"---\n{identity_lines}{rest}---\n\n# {title}\n\n{body}"


AGENT_DEFINITIONS_AS_RECORDS = MigrationStep(
    step_slug="agent-definitions-as-records",
    file_names=(),
    in_old_shape=_hand_written_definition_by_name,
    migrate=_definition_as_record,
    file_suffixes=(".md",),
    applies_to=_is_agent_definition_path,
)


# A record of a kind that names what made it holds one `recorded_by` (decision:2026-12-22-a-document-names-what-made-it):
# a Change's `recorded_by_engine_uuid` becomes its `engine_uuid`, and an Assumption's `assumed_by_member_uuid` its
# `member_uuid`; neither rises a version, since both kinds are raised to 2 in the same unreleased kernel. What a record
# never stated is not invented: an Assumption's `assumed_by_agent_name` names no definition or model and its
# `assumed_on` no time, so both stay for lint to report (FIELDS_ALLOWED, RECORDED_BY) and a person to fill. An objection
# rises from 2 to 3 with nothing else changed, since none stated what made it; a backlog item rises from 2 to 3 and its
# `discovered_by` text moves into its body, opening § Context to Resume as "Found during: …", since it says where the
# item came from but names no agent, model or member.
_CHANGE_RECORDING_ENGINE = re.compile(r"^recorded_by_engine_uuid:[ \t]*(?P<engine_uuid>\S+)[ \t]*$", re.MULTILINE)
_ASSUMING_MEMBER = re.compile(r"^assumed_by_member_uuid:[ \t]*(?P<member_uuid>\S+)[ \t]*$", re.MULTILINE)
_DISCOVERED_BY_LINE = re.compile(r"^discovered_by:[ \t]*(?P<value>[^\n]*)\n", re.MULTILINE)
_RECORDED_BY_RAISES = {"objection_uuid": 2, "backlog_item_uuid": 2}
_CONTEXT_TO_RESUME = re.compile(r"^## Context to Resume[ \t]*\n\n?", re.MULTILINE)


def _identity_key(header: str) -> str:
    return header.split(":", 1)[0]


def _records_made_by_pending(text: str) -> bool:
    header = _RECORD_HEADER.match(text)
    if header is None:
        return False
    fields, key = header["header"], _identity_key(header["header"])
    if key == "change_uuid":
        return bool(_CHANGE_RECORDING_ENGINE.search(fields))
    if key == "assumption_uuid":
        return bool(_ASSUMING_MEMBER.search(fields))
    version = _RECORD_SCHEMA_VERSION_LINE.search(fields)
    return key in _RECORDED_BY_RAISES and version is not None and int(version["version"]) == _RECORDED_BY_RAISES[key]


def _discovered_by_text(raw: str) -> str | None:
    try:
        value = load_yaml(raw) if raw.strip() else None
    except YAMLError:
        return None
    return value.strip() if isinstance(value, str) and value.strip() else None


def _body_with_where_found(body: str, found: str) -> str:
    sentence = f"Found during: {found.rstrip('.')}.\n\n"
    heading = _CONTEXT_TO_RESUME.search(body)
    if heading is None:
        return body.rstrip("\n") + f"\n\n## Context to Resume\n\n{sentence.rstrip()}\n"
    return body[: heading.end()].rstrip("\n") + "\n\n" + sentence + body[heading.end() :]


def _with_records_made_by(text: str) -> str:
    header = _RECORD_HEADER.match(text)
    assert header is not None  # in_old_shape held
    fields, key = header["header"], _identity_key(header["header"])
    body = text[header.end() :]
    if key == "change_uuid":
        fields = _CHANGE_RECORDING_ENGINE.sub(lambda match: f"recorded_by: {{engine_uuid: {match['engine_uuid']}}}", fields, count=1)
    elif key == "assumption_uuid":
        fields = _ASSUMING_MEMBER.sub(lambda match: f"recorded_by: {{member_uuid: {match['member_uuid']}}}", fields, count=1)
    else:
        fields = _RECORD_SCHEMA_VERSION_LINE.sub(f"record_schema_version: {_RECORDED_BY_RAISES[key] + 1}", fields, count=1)
        discovered_by = _DISCOVERED_BY_LINE.search(fields)
        if discovered_by is not None:
            found = _discovered_by_text(discovered_by["value"])
            fields = fields[: discovered_by.start()] + fields[discovered_by.end() :]
            body = _body_with_where_found(body, found) if found is not None else body
    return text[: header.start("header")] + fields + text[header.end("header") : header.end()] + body


RECORDS_NAME_WHAT_MADE_THEM = MigrationStep(
    step_slug="records-name-what-made-them",
    file_names=(),
    in_old_shape=_records_made_by_pending,
    migrate=_with_records_made_by,
    file_suffixes=(".md",),
    applies_to=_is_not_a_template,
)


# A record's `scope` says what part of the repository it governs or is about, as a mapping
# (decision:2026-12-23-a-documents-scope-names-the-part-of-the-repository-it-governs-or-is-about):
# `scope: repository` becomes `scope: {scope_kind: repository-wide}`, and `scope: {slug}`, which named the standard module
# the record sits in, becomes `{scope_kind: standard-module, standard_module_uuid, standard_module_slug}`. Only the
# repository knows its standard modules' UUIDs, so the step is given them by slug (`steps_resolving_repository`); in lint's
# chain it is given none, so a module's record stays pending and SHAPE_CURRENT names the migrate command, and engine-migrate
# refuses, naming the record and the value, a scope it cannot resolve (a value that is no standard module this repository
# holds, or not one slug). Each kernel kind with `scope` rises one schema version, at the version copied here and frozen
# with the step; a Change and an Assumption do not, since the same unreleased kernel raises both to 2. A record of a kind
# declared outside the kernel keeps its version here; engine-migrate's last step raises it once its kind rises
# (`records_of_own_kinds_at_their_kinds_version`).
_KINDS_BEFORE_STRUCTURED_SCOPES = {
    "backlog_item": 3,
    "checklist": 2,
    "decision": 2,
    "fact": 2,
    "objection": 3,
    "pattern": 3,
    "principle": 2,
    "tension": 2,
    "waiver": 3,
}
_SCOPE_LINE = re.compile(r"^scope:[ \t]*(?P<value>[^\n]*)$", re.MULTILINE)
_REPOSITORY_SCOPE_VALUE = "repository"


def _ready_for_structured_scope(fields: str) -> bool:
    """A kernel kind's record waits until earlier steps bring it to the version this step raises, so it rises exactly once."""
    before = _KINDS_BEFORE_STRUCTURED_SCOPES.get(_identity_key(fields).removesuffix("_uuid").removesuffix("_slug"))
    if before is None:
        return True
    version = _RECORD_SCHEMA_VERSION_LINE.search(fields)
    return version is not None and int(version["version"]) == before


def _scalar_scope(text: str) -> tuple[re.Match[str], re.Match[str]] | None:
    """The header and its `scope` line, when that line holds a value in the old shape (anything but a mapping) and the
    record is at the version this step raises."""
    header = _RECORD_HEADER.match(text)
    line = _SCOPE_LINE.search(header["header"]) if header is not None else None
    if header is None or line is None or not _ready_for_structured_scope(header["header"]):
        return None
    value = line["value"].split(" #", 1)[0].strip()
    return None if not value or value.startswith("{") else (header, line)


def _structured_scope(value: str, standard_modules: Mapping[str, str] | None) -> str | None:
    """The mapping that replaces an old `scope` value; None when it names a standard module the step was not given."""
    try:
        loaded = load_yaml(value) if value.strip() else None
    except YAMLError:
        loaded = None
    if loaded == _REPOSITORY_SCOPE_VALUE:
        return "{scope_kind: repository-wide}"
    module_uuid = (standard_modules or {}).get(loaded) if isinstance(loaded, str) else None
    if module_uuid is None:
        return None
    return f"{{scope_kind: standard-module, standard_module_uuid: {module_uuid}, standard_module_slug: {loaded}}}"


def _with_structured_scope(text: str, standard_modules: Mapping[str, str] | None) -> str:
    found = _scalar_scope(text)
    if found is None:
        return text
    header, line = found
    raw = line["value"].split(" #", 1)[0].strip()
    replacement = _structured_scope(raw, standard_modules)
    if replacement is None:
        if standard_modules is None:
            return text  # left for engine-migrate, which knows the repository's standard modules
        raise MalformedDocument(
            f"scope `{raw}` is neither `repository` nor the slug of one standard module this repository holds; correct it to "
            "one of them (or, for a record about another repository's own idea of scope, move that meaning to a field of its "
            "own), then migrate again"
        )
    fields = header["header"][: line.start()] + f"scope: {replacement}" + header["header"][line.end() :]
    before = _KINDS_BEFORE_STRUCTURED_SCOPES.get(_identity_key(fields).removesuffix("_uuid").removesuffix("_slug"))
    if before is not None:
        fields = _RECORD_SCHEMA_VERSION_LINE.sub(f"record_schema_version: {before + 1}", fields, count=1)
    return text[: header.start("header")] + fields + text[header.end("header") :]


def records_state_structured_scopes(standard_modules: Mapping[str, str] | None) -> MigrationStep:
    """The scope step, given the UUID of each standard module the repository holds, by slug; None in lint's chain."""
    return MigrationStep(
        step_slug="records-state-structured-scopes",
        file_names=(),
        in_old_shape=lambda text: _scalar_scope(text) is not None,
        migrate=lambda text: _with_structured_scope(text, standard_modules),
        file_suffixes=(".md",),
        applies_to=_is_not_a_template,
    )


# A grant names standard modules, not packages, and limits itself by the scope kinds of registry:scope-kinds (grant schema
# 2 to 3): within `package_uuids` becomes `standard_module_uuids`, and `scopes` becomes `scope_kinds`, its `repository`
# becoming `repository-wide` and its `package` becoming `standard-module`; every grant at version 2 rises, whether it holds
# the keys or not, since its shape is then the same as version 3's. A mark's `covered_as.package_uuid` becomes
# `standard_module_uuid` on any record; no mark could hold one, since a record in a package could not be covered, so no other
# kind rises for it.
GRANT_SCHEMA_VERSION_BEFORE_STANDARD_MODULES = 2
_GRANT_HEADER = re.compile(r"\A---\n(?P<header>grant_uuid:[^\n]*\n(?:(?!---\n)[^\n]*\n)*?)---\n")
_PACKAGE_UUIDS_KEY = re.compile(r"\bpackage_uuids(?=[ \t]*:)")
_WITHIN_SCOPES = re.compile(r"\bscopes(?P<colon>[ \t]*:[ \t]*)\[(?P<values>[^\]\n]*)\]")
_SCOPE_KIND_OF_GRANT_SCOPE = {"repository": "repository-wide", "package": "standard-module"}
_COVERED_AS_LINE = re.compile(r"^[^\n]*\bcovered_as:[^\n]*$", re.MULTILINE)
_PACKAGE_UUID_KEY = re.compile(r"\bpackage_uuid(?=[ \t]*:)")


def _grant_names_packages(header: str) -> bool:
    return bool(_PACKAGE_UUIDS_KEY.search(header) or _WITHIN_SCOPES.search(header))


def _covered_as_names_a_package(header: str) -> bool:
    return any(_PACKAGE_UUID_KEY.search(line[0]) for line in _COVERED_AS_LINE.finditer(header))


def _names_packages(text: str) -> bool:
    header = _RECORD_HEADER.match(text)
    if header is None:
        return False
    grant = _GRANT_HEADER.match(text)
    return (grant is not None and _grant_to_raise(grant["header"])) or _covered_as_names_a_package(header["header"])


def _grant_to_raise(header: str) -> bool:
    version = _RECORD_SCHEMA_VERSION_LINE.search(header)
    return _grant_names_packages(header) or (
        version is not None and int(version["version"]) == GRANT_SCHEMA_VERSION_BEFORE_STANDARD_MODULES
    )


def _scope_kinds(match: re.Match[str]) -> str:
    values = [value.strip() for value in match["values"].split(",") if value.strip()]
    renamed = ", ".join(_SCOPE_KIND_OF_GRANT_SCOPE.get(value, value) for value in values)
    return f"scope_kinds{match['colon']}[{renamed}]"


def _with_standard_modules(text: str) -> str:
    header = _RECORD_HEADER.match(text)
    assert header is not None  # in_old_shape held
    fields = _COVERED_AS_LINE.sub(lambda line: _PACKAGE_UUID_KEY.sub("standard_module_uuid", line[0]), header["header"])
    if _GRANT_HEADER.match(text) is not None and _grant_to_raise(fields):
        fields = _WITHIN_SCOPES.sub(_scope_kinds, _PACKAGE_UUIDS_KEY.sub("standard_module_uuids", fields))
        version = _RECORD_SCHEMA_VERSION_LINE.search(fields)
        if version is not None and int(version["version"]) == GRANT_SCHEMA_VERSION_BEFORE_STANDARD_MODULES:
            fields = _RECORD_SCHEMA_VERSION_LINE.sub(
                f"record_schema_version: {GRANT_SCHEMA_VERSION_BEFORE_STANDARD_MODULES + 1}", fields, count=1
            )
    return text[: header.start("header")] + fields + text[header.end("header") :]


GRANTS_NAME_STANDARD_MODULES = MigrationStep(
    step_slug="grants-name-standard-modules",
    file_names=(),
    in_old_shape=_names_packages,
    migrate=_with_standard_modules,
    file_suffixes=(".md",),
    applies_to=_is_not_a_template,
)


# In a declaration, each kind's `supersedes` names only a record of its own kind
# (decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind): a flow-mapping `supersedes` without
# `reference_kinds` gains `reference_kinds: [{kind}]`. No kind rises a schema version for it: the kernel's three kinds with
# `supersedes` already rise in this unreleased kernel, and a kind declared elsewhere keeps its version. A record that
# supersedes another kind is then refused by REFERENCE_OBJECT, and a `supersedes` written in another form by the
# declaration check, so nothing passes silently.
_SUPERSEDES_FLOW_FIELD = re.compile(r"^(?P<lead>[ \t]+supersedes:[ \t]*\{)(?P<body>[^}\n]*)\}", re.MULTILINE)


def _supersedes_unlimited(block: str) -> bool:
    found = _SUPERSEDES_FLOW_FIELD.search(block)
    return found is not None and "reference_kinds" not in found["body"]


def _declares_unlimited_supersedes(text: str) -> bool:
    return any(_supersedes_unlimited(text[start:end]) for start, end, _ in _kind_blocks(text))


def _kind_block_superseding_its_own_kind(block: str) -> str:
    name = _KIND_NAME_LINE.match(block)
    if name is None or not _supersedes_unlimited(block):
        return block
    return _SUPERSEDES_FLOW_FIELD.sub(
        lambda match: f"{match['lead']}{', '.join(filter(None, (match['body'].strip(), f'reference_kinds: [{name["name"]}]')))}}}",
        block,
        count=1,
    )


def _kinds_superseding_their_own_kind(text: str) -> str:
    pieces: list[str] = []
    position = 0
    for start, end, _ in _kind_blocks(text):
        pieces.extend([text[position:start], _kind_block_superseding_its_own_kind(text[start:end])])
        position = end
    pieces.append(text[position:])
    return "".join(pieces)


KINDS_SUPERSEDE_THEIR_OWN_KIND = MigrationStep(
    step_slug="record-kinds-supersede-their-own-kind",
    file_names=KIND_DECLARATION_FILES,
    in_old_shape=_declares_unlimited_supersedes,
    migrate=_kinds_superseding_their_own_kind,
)


# A grant statement's `within` keys narrow only when present: only an omitted key holds everywhere, and an empty one is refused
# (GRANT_STATEMENTS). This step leaves out each empty key of a flow-mapping `within`, and the `within` that is then empty.
# Leaving out a field that holds nothing changes no meaning, so the grant keeps its schema version (guideline:shapes-and-migrations
# § Changing a Shape, 5). An empty key written as a block mapping is left for the author, whom GRANT_STATEMENTS names.
_FLOW_WITHIN = re.compile(r"(?P<lead>,[ \t]*)?\bwithin:[ \t]*\{(?P<body>[^{}\n]*)\}(?P<trail>[ \t]*,)?")
_EMPTY_WITHIN_KEY = re.compile(r"^[ \t]*[a-z][a-z0-9_]*[ \t]*:[ \t]*\[[ \t]*\][ \t]*$")


def _within_entries(body: str) -> list[str]:
    """The `key: [values]` entries of a flow mapping's body, split at the commas outside its lists."""
    entries, depth, start = [], 0, 0
    for position, character in enumerate(body):
        depth += {"[": 1, "]": -1}.get(character, 0)
        if character == "," and depth == 0:
            entries.append(body[start:position])
            start = position + 1
    entries.append(body[start:])
    return [entry for entry in entries if entry.strip()]


def _within_holds_nothing(body: str) -> bool:
    entries = _within_entries(body)
    return not entries or any(_EMPTY_WITHIN_KEY.match(entry) for entry in entries)


def _grant_with_empty_narrowing(text: str) -> bool:
    grant = _GRANT_HEADER.match(text)
    return grant is not None and any(_within_holds_nothing(match["body"]) for match in _FLOW_WITHIN.finditer(grant["header"]))


def _within_without_empty_keys(match: re.Match[str]) -> str:
    if not _within_holds_nothing(match["body"]):
        return match[0]
    kept = [entry.strip() for entry in _within_entries(match["body"]) if not _EMPTY_WITHIN_KEY.match(entry)]
    lead, trail = match["lead"] or "", match["trail"] or ""
    if kept:
        return f"{lead}within: {{{', '.join(kept)}}}{trail}"
    return "," if lead and trail else ""


def _grant_without_empty_narrowing(text: str) -> str:
    grant = _GRANT_HEADER.match(text)
    assert grant is not None  # in_old_shape held
    fields = _FLOW_WITHIN.sub(_within_without_empty_keys, grant["header"])
    return text[: grant.start("header")] + fields + text[grant.end("header") :]


GRANTS_LEAVE_OUT_EMPTY_NARROWING = MigrationStep(
    step_slug="grants-leave-out-empty-narrowing",
    file_names=(),
    in_old_shape=_grant_with_empty_narrowing,
    migrate=_grant_without_empty_narrowing,
    file_suffixes=(".md",),
    applies_to=_is_not_a_template,
)


# Every record of the four kinds names what made it, or why that is not known
# (decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model): an objection and a backlog item rise
# from 4 to 5, where `recorded_by` becomes required; a record with no `recorded_by`, one holding only the recording engine,
# or one in the agent form written before `harness` and `effort` existed, is given a value. Where the repository holds a
# member's attestation stating what made its records (`Backfill`, given by engine-migrate), each such record takes the
# agent form of the attestation's group that lists it, else of its `remaining` group, marked `attested_in` it; a value
# an earlier run wrote from the same attestation is rewritten when the attestation now states otherwise. Elsewhere,
# nothing is invented and the record says why the maker is not known: `predates-named-agents` for the old agent form,
# written while an empty agent name stood for the main session, `predates-field` for the rest. A member's form is left as
# it is. Change and Assumption stay at 2, unreleased.
_RECORDED_BY_REQUIRED_RAISES = {"objection_uuid": 4, "backlog_item_uuid": 4}
_RECORDED_BY_KINDS = ("change_uuid", "assumption_uuid", "objection_uuid", "backlog_item_uuid")
_RECORDED_BY_LINE = re.compile(r"^recorded_by:[ \t]*(?P<value>[^\n]*)\n", re.MULTILINE)
# The fields `recorded_by` follows in each kind's template, last first, where a record has none to replace.
_RECORDED_BY_FOLLOWS = {
    "change_uuid": ("request_uuid", "requested_in", "covers_records", "concerns"),
    "assumption_uuid": ("assumed_at", "scope"),
    "objection_uuid": ("objects_to", "raised_on", "scope"),
    "backlog_item_uuid": ("discovered_on", "categories", "backlog_item_status", "scope"),
}


@dataclass(frozen=True)
class AttestedForm:
    """One group of an attestation: the agent form's pairs after the engine (`agent_definition: {…}, model: …, harness:
    …, effort: …`) and the engine where a record names none."""

    agent_pairs: str
    engine_uuid: str | None


@dataclass(frozen=True)
class Backfill:
    """What a member's attestation states made a repository's records: the form each listed record takes, by UUID, the
    form every other record takes (None where the attestation states none), and the attestation itself, by UUID and as a
    reference object."""

    attestation_uuid: str
    attested_in: str
    by_record: Mapping[str, AttestedForm]
    remaining: AttestedForm | None

    def form_for(self, record_uuid: str | None) -> AttestedForm | None:
        listed = self.by_record.get(record_uuid) if record_uuid is not None else None
        return listed if listed is not None else self.remaining


def _recorded_by_mapping(raw: str) -> Mapping[str, object] | None:
    try:
        value = load_yaml(raw) if raw.strip() else None
    except YAMLError:
        return None
    return value if isinstance(value, Mapping) else None


def _recorded_by_needs_value(value: Mapping[str, object] | None) -> bool:
    if value is None:
        return True
    keys = set(value) - {"engine_uuid"}
    return not keys or ("agent_definition" in keys and "harness" not in keys)


def _cites_attestation(value: Mapping[str, object], backfill: Backfill | None) -> bool:
    """A value an earlier run wrote from this attestation, which follows it while the attestation is a draft."""
    attested = value.get("attested_in")
    return backfill is not None and isinstance(attested, Mapping) and attested.get("record_uuid") == backfill.attestation_uuid


def _record_uuid(fields: str, key: str) -> str | None:
    found = _top_level_key_line(key).search(fields)
    return found.group(0).split(":", 1)[1].strip() if found is not None else None


def _recorded_by_value_given(value: Mapping[str, object] | None, backfill: Backfill | None, record_uuid: str | None) -> str:
    engine = value.get("engine_uuid") if value is not None else None
    form = backfill.form_for(record_uuid) if backfill is not None else None
    if backfill is not None and form is not None:
        engine = engine if engine is not None else form.engine_uuid
        head = f"engine_uuid: {engine}, " if engine is not None else ""
        return f"{{{head}{form.agent_pairs}, attested_in: {backfill.attested_in}}}"
    reason = "predates-named-agents" if value is not None and "agent_definition" in value else "predates-field"
    head = f"engine_uuid: {engine}, " if engine is not None else ""
    return f"{{{head}not_known_because: {reason}}}"


def _replacement(fields: str, key: str, backfill: Backfill | None) -> str | None:
    """The `recorded_by` value this record should take, or None where it keeps its own."""
    line = _RECORDED_BY_LINE.search(fields)
    record_uuid = _record_uuid(fields, key)
    if line is None:
        return _recorded_by_value_given(None, backfill, record_uuid)
    value = _recorded_by_mapping(line["value"])
    if value is None:
        return None
    if _recorded_by_needs_value(value):
        return _recorded_by_value_given(value, backfill, record_uuid)
    if _cites_attestation(value, backfill):
        given = _recorded_by_value_given({"engine_uuid": value["engine_uuid"]} if "engine_uuid" in value else None, backfill, record_uuid)
        return given if _recorded_by_mapping(given) != value else None
    return None


def _rises(fields: str, key: str) -> bool:
    version = _RECORD_SCHEMA_VERSION_LINE.search(fields)
    return key in _RECORDED_BY_REQUIRED_RAISES and version is not None and int(version["version"]) == _RECORDED_BY_REQUIRED_RAISES[key]


def _recorded_by_pending(text: str, backfill: Backfill | None) -> bool:
    header = _RECORD_HEADER.match(text)
    if header is None or _identity_key(header["header"]) not in _RECORDED_BY_KINDS:
        return False
    fields, key = header["header"], _identity_key(header["header"])
    return _rises(fields, key) or _replacement(fields, key, backfill) is not None


def _with_recorded_by(text: str, backfill: Backfill | None) -> str:
    header = _RECORD_HEADER.match(text)
    assert header is not None  # in_old_shape held
    fields, key = header["header"], _identity_key(header["header"])
    if _rises(fields, key):
        fields = _RECORD_SCHEMA_VERSION_LINE.sub(f"record_schema_version: {_RECORDED_BY_REQUIRED_RAISES[key] + 1}", fields, count=1)
    given = _replacement(fields, key, backfill)
    line = _RECORDED_BY_LINE.search(fields)
    if given is not None and line is not None:
        fields = fields[: line.start()] + f"recorded_by: {given}\n" + fields[line.end() :]
    elif given is not None:
        at = len(fields)
        for follows in _RECORDED_BY_FOLLOWS[key]:
            found = _top_level_key_line(follows).search(fields)
            if found is not None:
                at = found.end()
                break
        fields = fields[:at] + f"recorded_by: {given}\n" + fields[at:]
    return text[: header.start("header")] + fields + text[header.end("header") :]


def recorded_by_is_required(backfill: Backfill | None) -> MigrationStep:
    """The step, given the repository's attestation where it holds one; None in lint's chain and where it holds none."""
    return MigrationStep(
        step_slug="recorded-by-is-required",
        file_names=(),
        in_old_shape=lambda text: _recorded_by_pending(text, backfill),
        migrate=lambda text: _with_recorded_by(text, backfill),
        file_suffixes=(".md",),
        applies_to=_is_not_a_template,
    )


# A kind a repository declares itself has no kernel step, so its records would keep the version they were written to
# however far the repository raised the kind (decision:2026-12-28-engine-migrate-raises-a-repositorys-own-documents-with-their-kind).
# engine-migrate gives this step the repository's own kinds, by name, and it runs last: a record of one of them behind its
# kind's declared version rises to it once its header holds exactly the fields that version allows, since a shape is told
# from its keys alone; a record not yet in that shape is refused, naming what it lacks or holds beyond it. In lint's chain
# it is not run, and DOCUMENT_SCHEMA_BEHIND names the migrate command.
OWN_KINDS_STEP_SLUG = "records-of-own-kinds-at-their-kinds-version"


def _behind_own_kind(text: str, own_kinds: Mapping[str, DocumentKind]) -> tuple[re.Match[str], DocumentKind, re.Match[str]] | None:
    """The header, its own kind and its version line, when the document is of a kind given and behind that kind's version."""
    header = _RECORD_HEADER.match(text)
    if header is None:
        return None
    kind = own_kinds.get(_identity_key(header["header"]).removesuffix("_uuid").removesuffix("_slug"))
    version = _DOCUMENT_SCHEMA_VERSION_LINE.search(header["header"])
    if kind is None or version is None or int(version["version"]) >= kind.document_schema_version:
        return None
    return header, kind, version


def _raised_to_own_kind(text: str, own_kinds: Mapping[str, DocumentKind]) -> str:
    found = _behind_own_kind(text, own_kinds)
    if found is None:
        return text
    header, kind, version = found
    try:
        fields = load_yaml(header["header"])
    except YAMLError as error:
        raise MalformedDocument(f"its header does not parse ({str(error).splitlines()[0]}); correct it, then migrate again") from error
    problems = kind.shape_problems(fields if isinstance(fields, dict) else {})
    if problems:
        raise MalformedDocument(
            f"a {kind.name} at version {kind.document_schema_version} of its schema holds other fields: {'; '.join(problems)}; "
            "bring the document to that shape, then migrate again"
        )
    raised = f"document_schema_version: {kind.document_schema_version}"
    fields_text = header["header"][: version.start()] + raised + header["header"][version.end() :]
    return text[: header.start("header")] + fields_text + text[header.end("header") :]


def records_of_own_kinds_at_their_kinds_version(own_kinds: Mapping[str, DocumentKind]) -> MigrationStep:
    """The step raising the records of the repository's own kinds, given those kinds by name."""
    return MigrationStep(
        step_slug=OWN_KINDS_STEP_SLUG,
        file_names=(),
        in_old_shape=lambda text: _behind_own_kind(text, own_kinds) is not None,
        migrate=lambda text: _raised_to_own_kind(text, own_kinds),
        file_suffixes=(".md",),
        applies_to=_is_not_a_template,
    )


# Formats that counted their own shape: removed, since a shape is told from its keys (the rename rule).
# A selection migrated this way no longer matches its lock's digest, so `engine-module lock` runs after it.
# The concern `standards-packages` becomes `standard-modules`, once the term "standards package" was retired for "standard
# module" (decision:2026-12-28-one-term-standard-module-and-the-standards-package-is-retired). A value changes, not a key or
# a type, so no record_schema_version rises; the step rewrites a record's `concerns`, written as a flow list or a block list,
# and nothing else, in any repository's records.
_RETIRED_CONCERN = "standards-packages"
_CONCERN_NOW = "standard-modules"
_CONCERNS_FIELD = re.compile(r"^concerns:(?P<flow>[^\n]*)\n(?P<block>(?:[ \t]+-[^\n]*\n)*)", re.MULTILINE)
_RETIRED_CONCERN_VALUE = re.compile(rf"(?<![a-z0-9-]){re.escape(_RETIRED_CONCERN)}(?![a-z0-9-])")


def _concerns_field(text: str) -> tuple[re.Match[str], re.Match[str]] | None:
    header = _RECORD_HEADER.match(text)
    if header is None:
        return None
    field = _CONCERNS_FIELD.search(header.group("header"))
    return (header, field) if field is not None else None


def _names_the_retired_concern(text: str) -> bool:
    found = _concerns_field(text)
    return found is not None and bool(_RETIRED_CONCERN_VALUE.search(found[1].group(0)))


def _concerns_naming_standard_modules(text: str) -> str:
    found = _concerns_field(text)
    if found is None:
        return text
    header, field = found
    start = header.start("header") + field.start()
    end = header.start("header") + field.end()
    return text[:start] + _RETIRED_CONCERN_VALUE.sub(_CONCERN_NOW, field.group(0)) + text[end:]


CONCERNS_NAME_STANDARD_MODULES = MigrationStep(
    step_slug="concerns-name-standard-modules",
    file_names=(),
    in_old_shape=_names_the_retired_concern,
    migrate=_concerns_naming_standard_modules,
    file_suffixes=(".md",),
    applies_to=_is_not_a_template,
)


# Every governed file is a document, and "record" keeps only its narrow meaning, an account written at the time
# (decision:2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time). So the keys
# that said "record" for any governed file say "document", and `recorded_by` becomes `written_by`:
# `record_schema_version`, a reference object's `record_kind`, `record_uuid` and `record_title`, `covers_records`,
# `recorded_by` (and `states_recorded_by`, and a grant's `recorded_by_engine_uuids` and a mark's
# `recorded_by_engine_uuid`), `discovered_by_record` and a kind's `folder_record`. In a document's header the keys are
# renamed and nothing in its body; in a kinds declaration, its keys and the fields it declares; in `.engine-lint.yaml`
# and a waiver's header, the lint checks renamed with them; in `context-recipes.yaml`, the subject form `records`. Each
# kernel kind rises one schema version, at the version copied here and frozen with the step, except a Change and an
# Assumption, which the same unreleased kernel raises to 2 already. A document of a kind declared outside the kernel keeps
# its version here; engine-migrate's last step raises it once its kind rises (`records_of_own_kinds_at_their_kinds_version`).
_KINDS_BEFORE_DOCUMENT_KEYS = {
    "agent_definition": 1,
    "ask": 1,
    "attestation": 1,
    "backlog_item": 5,
    "checklist": 3,
    "consideration": 2,
    "decision": 3,
    "fact": 3,
    "grant": 3,
    "guardrail": 2,
    "guideline": 3,
    "member": 2,
    "objection": 5,
    "pattern": 4,
    "principle": 3,
    "registry": 1,
    "tension": 3,
    "waiver": 4,
}
_KEYS_NAMING_DOCUMENTS = {
    "record_schema_version": "document_schema_version",
    "record_kind": "document_kind",
    "record_uuid": "document_uuid",
    "record_title": "document_title",
    "covers_records": "covers_documents",
    "states_recorded_by": "states_written_by",
    "recorded_by_engine_uuids": "written_by_engine_uuids",
    "recorded_by_engine_uuid": "written_by_engine_uuid",
    "recorded_by": "written_by",
    "discovered_by_record": "discovered_by_document",
    "folder_record": "folder_document",
}
_CHECKS_NAMING_DOCUMENTS = {
    "RECORD_SCHEMA_VERSION": "DOCUMENT_SCHEMA_VERSION",
    "RECORD_SCHEMA_BEHIND": "DOCUMENT_SCHEMA_BEHIND",
    "RECORD_INDEXED": "DOCUMENT_INDEXED",
    "UNRECOGNIZED_RECORD": "UNRECOGNIZED_DOCUMENT",
    "CHANGE_RECORDS_IN_COMMITS": "CHANGE_DOCUMENTS_IN_COMMITS",
    "RECORDED_BY": "WRITTEN_BY",
}
# The kernel standards another repository cites whose title or headings the rename changed, by UUID: a reference object
# naming one carries its new title and headings, so it still resolves at the new kernel pin.
_KERNEL_STANDARDS_RENAMED = {
    "c9b2d606-3378-4e04-9f80-bdc87e7beeef": (
        {"Record Kinds and the Record Header": "Document Kinds and the Document Header"},
        {
            "The Record Header": "The Document Header",
            "What Made a Record": "What Made a Document",
            "Content Uses the Record Kinds": "Content Uses the Document Kinds",
        },
    ),
    "3e81f040-7705-4ef7-bfac-20cf26673242": ({"The Standard for a Record Kind": "The Standard for a Document Kind"}, {}),
    "3ff180f4-2686-4cca-b749-b1cd4025a2e5": (
        {"Writing Records": "Writing Documents"},
        {"Every Record": "Every Document", "Choosing a Record's Kind": "Choosing a Document's Kind"},
    ),
    "7670a294-7ca8-4258-8759-7f0dbcb3c809": ({}, {"What Made a Record": "What Made a Document"}),
    "1eb4b3e0-d182-4daf-90a5-63a09e7d92de": (
        {},
        {
            "Reading a Record at Several Versions": "Reading a Document at Several Versions",
            "Following a Citation to a Living Record": "Following a Citation to a Living Document",
        },
    ),
    "cce0ca55-d384-480d-8ab7-71cc98bd7616": ({}, {"A Record's Number": "A Document's Number"}),
}
# The kernel files a kinds declaration names in `defined_in` or `governed_by`, and their renamed headings.
_KERNEL_FILES_RENAMED = {
    "artifact-types/registry.md": _KERNEL_STANDARDS_RENAMED["c9b2d606-3378-4e04-9f80-bdc87e7beeef"][1],
    "guidelines/harness-support.md": _KERNEL_STANDARDS_RENAMED["7670a294-7ca8-4258-8759-7f0dbcb3c809"][1],
}
_FLOW_REFERENCE = re.compile(r"\{[^{}\n]*\bdocument_uuid:[ \t]*(?P<uuid>[0-9a-f-]{36})[^{}\n]*\}")
_REFERENCE_VALUE = re.compile(
    r"(?P<lead>\b(?:document_title|section|backs_section):[ \t]*)(?P<quote>[\"']?)(?P<value>[^,}\"'\n]+)(?P=quote)"
)
_FILE_SECTION = re.compile(r"(?P<file>" + "|".join(re.escape(path) for path in _KERNEL_FILES_RENAMED) + r") § (?P<heading>[^\"',}\n]+)")
_OLD_DOCUMENT_KEY = re.compile(
    r"(?P<lead>^[ \t]*(?:-[ \t]+)?|[{,][ \t]*)(?P<key>" + "|".join(_KEYS_NAMING_DOCUMENTS) + r")(?=[ \t]*:)", re.MULTILINE
)
_OLD_CHECK_ID = re.compile(r"(?<![A-Z0-9_])(?P<check>" + "|".join(_CHECKS_NAMING_DOCUMENTS) + r")(?![A-Z0-9_])")
_OLD_SUBJECT_FORM = re.compile(r"^(?P<lead>[ \t]*(?:-[ \t]+)?subject_form:[ \t]*)[\"']?records[\"']?[ \t]*$", re.MULTILINE)
_DOCUMENT_SCHEMA_VERSION_LINE = re.compile(r"^document_schema_version:[ \t]*(?P<version>\d+)[ \t]*$", re.MULTILINE)
_YAML_DOCUMENT_HEADER = re.compile(r"\A(?:#[^\n]*\n)*(?P<header>[a-z][a-z0-9_]*_uuid:[^\n]*\n(?:[^\n]*\n?)*)")


def _with_document_keys(text: str) -> str:
    return _OLD_DOCUMENT_KEY.sub(lambda match: match["lead"] + _KEYS_NAMING_DOCUMENTS[match["key"]], text)


def _with_document_checks(text: str) -> str:
    return _OLD_CHECK_ID.sub(lambda match: _CHECKS_NAMING_DOCUMENTS[match["check"]], text)


def _with_kernel_references_renamed(text: str) -> str:
    """Each reference object naming a renamed kernel standard, with its new title and headings."""

    def renamed(reference: re.Match[str]) -> str:
        titles, headings = _KERNEL_STANDARDS_RENAMED.get(reference["uuid"], ({}, {}))

        def value(match: re.Match[str]) -> str:
            names = titles if match["lead"].startswith("document_title") else headings
            return match["lead"] + match["quote"] + names.get(match["value"], match["value"]) + match["quote"]

        return _REFERENCE_VALUE.sub(value, reference.group(0)) if titles or headings else reference.group(0)

    return _FLOW_REFERENCE.sub(renamed, text)


def _with_kernel_sections_renamed(text: str) -> str:
    """Each `{kernel file} § {heading}` a kinds declaration names, with the heading's new name."""
    return _FILE_SECTION.sub(
        lambda match: f"{match['file']} § {_KERNEL_FILES_RENAMED[match['file']].get(match['heading'], match['heading'])}", text
    )


def _kinds_declaration_naming_documents(text: str) -> str:
    return _with_kernel_sections_renamed(_with_document_checks(_with_document_keys(text)))


def _header_naming_records(text: str) -> re.Match[str] | None:
    """The header of a Markdown document, or a YAML document (a procedure), still holding a key or a check named for records,
    once earlier steps have brought a kernel kind's document to the version this step raises."""
    header = _RECORD_HEADER.match(text) or _YAML_DOCUMENT_HEADER.match(text)
    if header is None:
        return None
    fields = header["header"]
    if not (_OLD_DOCUMENT_KEY.search(fields) or _OLD_CHECK_ID.search(fields)):
        return None
    before = _KINDS_BEFORE_DOCUMENT_KEYS.get(_identity_key(fields).removesuffix("_uuid").removesuffix("_slug"))
    version = _RECORD_SCHEMA_VERSION_LINE.search(fields)
    if before is not None and version is not None and int(version["version"]) < before:
        return None
    return header


def _document_naming_records(text: str) -> bool:
    return _header_naming_records(text) is not None


def _document_with_document_keys(text: str) -> str:
    header = _header_naming_records(text)
    if header is None:
        return text
    fields = header["header"]
    before = _KINDS_BEFORE_DOCUMENT_KEYS.get(_identity_key(fields).removesuffix("_uuid").removesuffix("_slug"))
    raised = _with_kernel_references_renamed(_with_document_checks(_with_document_keys(fields)))
    version = _DOCUMENT_SCHEMA_VERSION_LINE.search(raised)
    if before is not None and version is not None and int(version["version"]) == before:
        raised = raised[: version.start()] + f"document_schema_version: {before + 1}" + raised[version.end() :]
    return text[: header.start("header")] + raised + text[header.end("header") :]


DOCUMENTS_NAME_DOCUMENTS_AND_WRITERS = MigrationStep(
    step_slug="keys-name-documents-and-written-by",
    file_names=(),
    in_old_shape=_document_naming_records,
    migrate=_document_with_document_keys,
    file_suffixes=(".md",),
    applies_to=lambda path: not PurePosixPath(path).name.endswith(".template.md"),
)
TEMPLATES_NAME_DOCUMENTS_AND_WRITERS = MigrationStep(
    step_slug="templates-name-documents-and-written-by",
    file_names=(),
    in_old_shape=lambda text: bool(_OLD_DOCUMENT_KEY.search(text)),
    migrate=_with_document_keys,
    file_suffixes=(".template.md",),
)
PROCEDURES_NAME_DOCUMENTS = MigrationStep(
    step_slug="procedures-name-documents",
    file_names=(),
    in_old_shape=lambda text: _YAML_DOCUMENT_HEADER.match(text) is not None and bool(_OLD_DOCUMENT_KEY.search(text)),
    migrate=lambda text: _with_kernel_references_renamed(_with_document_keys(text)) if _YAML_DOCUMENT_HEADER.match(text) else text,
    file_suffixes=(".yaml",),
    applies_to=lambda path: "procedures" in PurePosixPath(path).parts,
)
KIND_DECLARATIONS_NAME_DOCUMENTS = MigrationStep(
    step_slug="kind-declarations-name-documents",
    file_names=KIND_DECLARATION_FILES,
    in_old_shape=lambda text: bool(_OLD_DOCUMENT_KEY.search(text)),
    migrate=_kinds_declaration_naming_documents,
)
LINT_CONFIGURATION_NAMES_DOCUMENT_CHECKS = MigrationStep(
    step_slug="lint-configuration-names-document-checks",
    file_names=(".engine-lint.yaml",),
    in_old_shape=lambda text: bool(_OLD_CHECK_ID.search(text)),
    migrate=_with_document_checks,
)
RECIPES_NAME_DOCUMENTS = MigrationStep(
    step_slug="recipes-name-documents",
    file_names=("context-recipes.yaml",),
    in_old_shape=lambda text: bool(_OLD_SUBJECT_FORM.search(text)),
    migrate=lambda text: _OLD_SUBJECT_FORM.sub(lambda match: match["lead"] + "documents", text),
)


def _kinds_without_a_side(text: str) -> list[str]:
    """The kinds a declaration names that do not yet state `is_record` and `record_reason`."""
    try:
        raw = load_yaml(text)
    except YAMLError:
        return []
    kinds = raw.get("kinds") if isinstance(raw, dict) else None
    return [
        str(kind.get("name", "?"))
        for kind in (kinds if isinstance(kinds, list) else [])
        if isinstance(kind, dict) and not ("is_record" in kind and "record_reason" in kind)
    ]


def _refuse_kinds_without_a_side(text: str) -> str:
    missing = _kinds_without_a_side(text)
    if missing:
        raise MalformedDocument(
            f"the kinds {', '.join(missing)} state no `is_record` and `record_reason`: state for each whether its documents are "
            "records, accounts of one thing done or decided written at the time (`true`, required for a sealed or event kind), "
            "or not (`false`), with one sentence saying why (artifact-types/registry.md § Kinds), then migrate again"
        )
    return text


# A kinds declaration states each kind's side of `registry:terms` `record` (decision:2026-12-31-every-governed-file-is-a-
# document-and-a-record-is-an-account-written-at-the-time). Only its author can answer, so the step writes nothing: it
# refuses, naming each kind the repository must answer for.
KIND_DECLARATIONS_STATE_THEIR_SIDE = MigrationStep(
    step_slug="kind-declarations-state-their-side",
    file_names=KIND_DECLARATION_FILES,
    in_old_shape=lambda text: bool(_kinds_without_a_side(text)),
    migrate=_refuse_kinds_without_a_side,
)

# A fact cites only sources (decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources): the
# kind's `cited_sources` admits only `source` references, and fact rises from 4 to 5. A fact citing only sources rises as
# it is; one citing a document of any other kind is refused, since only its author can save what it rests on as a source.
_FACT_BEFORE_SOURCES_ONLY = 4
_SOURCE_REFERENCE_KIND = "source"  # frozen with the step, as every step freezes what it reads; document_kinds imports this module


def _fact_header_before_sources_only(text: str) -> dict[str, object] | None:
    """A fact's header fields while it states the version before `cited_sources` admitted only sources."""
    header = _RECORD_HEADER.match(text)
    if header is None or _identity_key(header["header"]) != "fact_uuid":
        return None
    version = _DOCUMENT_SCHEMA_VERSION_LINE.search(header["header"])
    if version is None or int(version["version"]) != _FACT_BEFORE_SOURCES_ONLY:
        return None
    try:
        fields = load_yaml(header["header"])
    except YAMLError:
        return None
    return fields if isinstance(fields, dict) else None


def _cited_documents_not_sources(fields: Mapping[str, object]) -> list[str]:
    cited = fields.get("cited_sources")
    return [
        str(reference.get("document_uuid", "?"))
        for reference in (cited if isinstance(cited, list) else [])
        if isinstance(reference, dict) and reference.get("document_kind") != _SOURCE_REFERENCE_KIND
    ]


def _fact_citing_only_sources(text: str) -> str:
    fields = _fact_header_before_sources_only(text)
    if fields is None:
        return text
    not_sources = _cited_documents_not_sources(fields)
    if not_sources:
        raise MalformedDocument(
            f"its cited_sources names {', '.join(not_sources)}, which are not sources: a fact cites only sources; save what "
            "it rests on as a source (`engine-document new source`) and cite that, then migrate again"
        )
    version = _DOCUMENT_SCHEMA_VERSION_LINE.search(text)
    assert version is not None  # found in the header above
    return text[: version.start()] + f"document_schema_version: {_FACT_BEFORE_SOURCES_ONLY + 1}" + text[version.end() :]


FACTS_CITE_ONLY_SOURCES = MigrationStep(
    step_slug="facts-cite-only-sources",
    file_names=(),
    in_old_shape=lambda text: _fact_header_before_sources_only(text) is not None,
    migrate=_fact_citing_only_sources,
    file_suffixes=(".md",),
    applies_to=lambda path: not PurePosixPath(path).name.endswith(".template.md"),
)

# A source names no document it bears on (decision:2027-01-02-a-source-names-no-document-it-bears-on): links run one way,
# from the document that draws on a source, so the kind drops its three subject fields and source rises from 1 to 2. Each
# field is removed from the header; the text after the header, what was received, is left as it is.
_SOURCE_BEFORE_NAMING_NO_SUBJECT = 1
_SOURCE_SUBJECT_FIELDS = ("bears_on_decisions", "bears_on_changes", "bears_on_backlog_items")  # frozen with the step


def _source_header_before_naming_no_subject(text: str) -> re.Match[str] | None:
    """A source's header while it states the version before the kind dropped its subject fields."""
    header = _RECORD_HEADER.match(text)
    if header is None or _identity_key(header["header"]) != "source_uuid":
        return None
    version = _DOCUMENT_SCHEMA_VERSION_LINE.search(header["header"])
    return header if version is not None and int(version["version"]) == _SOURCE_BEFORE_NAMING_NO_SUBJECT else None


def _source_naming_no_subject(text: str) -> str:
    header = _source_header_before_naming_no_subject(text)
    if header is None:
        return text
    fields = header["header"]
    for key in _SOURCE_SUBJECT_FIELDS:
        fields = _top_level_block(key).sub("", fields, count=1)
    fields = _DOCUMENT_SCHEMA_VERSION_LINE.sub(f"document_schema_version: {_SOURCE_BEFORE_NAMING_NO_SUBJECT + 1}", fields, count=1)
    return text[: header.start("header")] + fields + text[header.end("header") :]


SOURCES_NAME_NO_SUBJECT = MigrationStep(
    step_slug="sources-name-no-subject",
    file_names=(),
    in_old_shape=lambda text: _source_header_before_naming_no_subject(text) is not None,
    migrate=_source_naming_no_subject,
    file_suffixes=(".md",),
    applies_to=lambda path: not PurePosixPath(path).name.endswith(".template.md"),
)

# A source is marked for where it may be held (decision:2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-a-model-run-
# check-reads-a-workspace-source-only-where-its-model-is-cleared): source rises from 2 to 3 with a required `repository`,
# written after its `scope`. A source in a workspace is marked `workspace`, the narrowest, and one anywhere else `engine`,
# the only marking lint allows there. Whether the repository is a workspace is engine-migrate's to say; lint's chain,
# which cannot, only reports the step.
SOURCES_MARKED_STEP_SLUG = "sources-carry-a-repository-marking"
_SOURCE_BEFORE_REPOSITORY_MARKING = 2  # after the kind dropped its subject fields
_SOURCE_SCOPE_LINE = re.compile(r"^scope:[^\n]*\n", re.MULTILINE)


def _source_header_before_marking(text: str) -> str | None:
    """A source's header while it states the version before it carried a `repository` marking."""
    header = _RECORD_HEADER.match(text)
    if header is None or _identity_key(header["header"]) != "source_uuid":
        return None
    version = _DOCUMENT_SCHEMA_VERSION_LINE.search(header["header"])
    if version is None or int(version["version"]) != _SOURCE_BEFORE_REPOSITORY_MARKING:
        return None
    return str(header["header"])


def _source_with_marking(text: str, is_workspace: bool | None) -> str:
    header = _source_header_before_marking(text)
    if header is None:
        return text
    if is_workspace is None:
        raise MalformedDocument("a source is marked for where it may be held: run engine-migrate, which reads whether this is a workspace")
    if re.search(r"^repository:", header, re.MULTILINE):
        raise MalformedDocument(
            f"it already holds a repository field at version {_SOURCE_BEFORE_REPOSITORY_MARKING}; "
            f"set document_schema_version to {_SOURCE_BEFORE_REPOSITORY_MARKING + 1} by hand"
        )
    scope = _SOURCE_SCOPE_LINE.search(header)
    if scope is None:
        raise MalformedDocument("it holds no scope line to write its repository marking after; restore its scope, then migrate again")
    start = _RECORD_HEADER.match(text)
    assert start is not None  # found above
    offset = start.start("header")
    marking = "workspace" if is_workspace else "engine"
    text = text[: offset + scope.end()] + f"repository: {marking}\n" + text[offset + scope.end() :]
    version = _DOCUMENT_SCHEMA_VERSION_LINE.search(text)
    assert version is not None  # found in the header above
    return text[: version.start()] + f"document_schema_version: {_SOURCE_BEFORE_REPOSITORY_MARKING + 1}" + text[version.end() :]


def sources_carry_a_repository_marking(is_workspace: bool | None) -> MigrationStep:
    """The marking step, given whether the repository is a workspace; None in lint's chain, where it is only reported."""
    return MigrationStep(
        step_slug=SOURCES_MARKED_STEP_SLUG,
        file_names=(),
        in_old_shape=lambda text: _source_header_before_marking(text) is not None,
        migrate=lambda text: _source_with_marking(text, is_workspace),
        file_suffixes=(".md",),
        applies_to=lambda path: not PurePosixPath(path).name.endswith(".template.md"),
    )


# A source's field for where its information came from is named `obtained_from` (decision:2027-01-02-each-of-the-document-
# tools-flags-is-named-for-the-field-it-fills): a field named for its kind read as the kind itself, and source rises from 3
# to 4. The key is renamed where it stands, its value kept; the text after the header, what was received, is left as is.
_SOURCE_BEFORE_OBTAINED_FROM = 3  # after each source carried a repository marking
_SOURCE_WHERE_KEY = re.compile(r"^source:", re.MULTILINE)  # frozen with the step
_SOURCE_OBTAINED_FROM_KEY = re.compile(r"^obtained_from:", re.MULTILINE)


def _source_header_before_obtained_from(text: str) -> re.Match[str] | None:
    """A source's header while it states the version before its `source` field was named `obtained_from`."""
    header = _RECORD_HEADER.match(text)
    if header is None or _identity_key(header["header"]) != "source_uuid":
        return None
    version = _DOCUMENT_SCHEMA_VERSION_LINE.search(header["header"])
    return header if version is not None and int(version["version"]) == _SOURCE_BEFORE_OBTAINED_FROM else None


def _source_naming_obtained_from(text: str) -> str:
    header = _source_header_before_obtained_from(text)
    if header is None:
        return text
    fields = header["header"]
    if _SOURCE_WHERE_KEY.search(fields) and _SOURCE_OBTAINED_FROM_KEY.search(fields):
        raise MalformedDocument(
            f"it holds both source and obtained_from at version {_SOURCE_BEFORE_OBTAINED_FROM}; "
            "keep the one that says where its information came from, then migrate again"
        )
    fields = _SOURCE_WHERE_KEY.sub("obtained_from:", fields, count=1)
    fields = _DOCUMENT_SCHEMA_VERSION_LINE.sub(f"document_schema_version: {_SOURCE_BEFORE_OBTAINED_FROM + 1}", fields, count=1)
    return text[: header.start("header")] + fields + text[header.end("header") :]


SOURCES_NAME_OBTAINED_FROM = MigrationStep(
    step_slug="sources-name-where-they-were-obtained-from",
    file_names=(),
    in_old_shape=lambda text: _source_header_before_obtained_from(text) is not None,
    migrate=_source_naming_obtained_from,
    file_suffixes=(".md",),
    applies_to=lambda path: not PurePosixPath(path).name.endswith(".template.md"),
)


_STEPS_BEFORE_DOCUMENT_KEYS = (
    replace(
        dropping_top_level_key("record-kinds-without-declaration-version", "record-kinds.yaml", "declaration_version"),
        file_names=KIND_DECLARATION_FILES,
    ),
    dropping_top_level_key("module-manifest-without-manifest-version", "module.yaml", "manifest_version"),
    dropping_top_level_key("bundle-manifest-without-bundle-manifest-version", "bundle.yaml", "bundle_manifest_version"),
    dropping_top_level_key("selection-without-selection-version", "selected-modules.yaml", "selection_version"),
    dropping_top_level_key("lock-without-lock-version", "selected-modules.lock", "lock_version"),
    dropping_module_versions(
        "pins-without-module-version", "module.yaml", "selected-modules.yaml", "selected-modules.lock", "bundle.yaml", "engine.yaml"
    ),
    TECHNOLOGY_AS_CLASSIFICATION,
    LOCK_WITH_REQUIRED_BY,
    MARK_WITHOUT_QUOTE,
    MARK_WITHOUT_NULL_GRANT,
    FULFILMENT_WITH_VARIANT_SLUG,
    SLOTS_WITH_ONE_PER_VARIANT,
    RECORDS_WITH_PRINCIPLES_SET_ASIDE,
    KINDS_WITH_RECORD_SCHEMA_VERSION,
    RUN_LOG_GUARDRAILS_PHASE,
    KINDS_WITH_RECORD_SCHEMA_VERSION,
    RECORDS_WITH_RECORD_SCHEMA_VERSION,
    CLASSIFICATION_BY_ECOSYSTEM,
    LOCK_WITH_FACET_INSTANCES,
    STANDARDS_WITH_GOVERNED_BY,
    KINDS_WITH_TYPED_RELATIONSHIPS,
    RECORDS_WITH_TYPED_RELATIONSHIPS,
    MANIFESTS_STORE_NO_DRAFT_STANDING,
    LIVING_RECORDS_STORE_NO_DRAFT_STANDING,
    LEAVE_OUT_EMPTY_FIELDS,
    waivers_name_what_they_waive(None),
    AGENT_DEFINITIONS_AS_RECORDS,
    RECORDS_NAME_WHAT_MADE_THEM,
    records_state_structured_scopes(None),
    GRANTS_NAME_STANDARD_MODULES,
    KINDS_SUPERSEDE_THEIR_OWN_KIND,
    GRANTS_LEAVE_OUT_EMPTY_NARROWING,
    recorded_by_is_required(None),
    CONCERNS_NAME_STANDARD_MODULES,
    dropping_top_level_block("lint-configuration-without-index-registries", ".engine-lint.yaml", "index_registries"),
)

_DOCUMENT_KEY_STEPS = (
    KIND_DECLARATIONS_NAME_DOCUMENTS,
    DOCUMENTS_NAME_DOCUMENTS_AND_WRITERS,
    TEMPLATES_NAME_DOCUMENTS_AND_WRITERS,
    PROCEDURES_NAME_DOCUMENTS,
    LINT_CONFIGURATION_NAMES_DOCUMENT_CHECKS,
    RECIPES_NAME_DOCUMENTS,
    KIND_DECLARATIONS_STATE_THEIR_SIDE,
)


# Every step before the document-key steps read keys that said "record", so a file already holding the keys that say
# "document" has passed them all: they leave it as it is, which keeps the chain a no-op on a migrated file.
_IN_DOCUMENT_SHAPE = re.compile(r"^[ \t]*document_schema_version[ \t]*:", re.MULTILINE)


# The earlier steps that read a file as old for lacking a key that said "record" (`record_schema_version`, `recorded_by`),
# and so would add it again to a file already in the document shape.
_STEPS_KEYED_ON_RECORD_NAMES = frozenset(
    {"record-kinds-with-record-schema-version", "records-with-record-schema-version", "recorded-by-is-required"}
)


def _before_document_keys(step: MigrationStep) -> MigrationStep:
    """A step written before the document-key steps that keys on a name saying "record", passing over a file already in
    the document shape; every other step runs on any file, so a retired field is still migrated out of a new one."""
    if step.step_slug not in _STEPS_KEYED_ON_RECORD_NAMES:
        return step
    return replace(
        step,
        in_old_shape=lambda text: not _IN_DOCUMENT_SHAPE.search(text) and step.in_old_shape(text),
        migrate=lambda text: text if _IN_DOCUMENT_SHAPE.search(text) else step.migrate(text),
    )


STEPS = (
    tuple(_before_document_keys(step) for step in _STEPS_BEFORE_DOCUMENT_KEYS)
    + _DOCUMENT_KEY_STEPS
    + (FACTS_CITE_ONLY_SOURCES, SOURCES_NAME_NO_SUBJECT, sources_carry_a_repository_marking(None), SOURCES_NAME_OBTAINED_FROM)
)


def steps_resolving_repository(
    resolve_guardrail: GuardrailResolver,
    standard_modules: Mapping[str, str],
    backfill: Backfill | None = None,
    own_kinds: Mapping[str, DocumentKind] | None = None,
    is_workspace: bool = False,
) -> tuple[MigrationStep, ...]:
    """The chain as engine-migrate runs it: the waiver step given what resolves a guardrail's slug among the guardrails in
    force, and the scope step given the repository's standard modules (each one's UUID, by slug), so a guardrail waiver or
    a scope it cannot resolve is refused rather than left; the step that fills `recorded_by` given the repository's
    attestation, where it holds one; the step marking each source, given whether the repository is a workspace; and, last,
    the step raising the records of the kinds the repository declares itself,
    given those kinds by name."""
    given = (
        waivers_name_what_they_waive(resolve_guardrail),
        records_state_structured_scopes(standard_modules),
        recorded_by_is_required(backfill),
    )
    resolving = {step.step_slug: _before_document_keys(step) for step in given}
    resolving[SOURCES_MARKED_STEP_SLUG] = sources_carry_a_repository_marking(is_workspace)
    own = (records_of_own_kinds_at_their_kinds_version(own_kinds),) if own_kinds else ()
    return tuple(resolving.get(step.step_slug, step) for step in STEPS) + own


def migrated(path: str, text: str, steps: tuple[MigrationStep, ...] = STEPS) -> str:
    """The text after every step that reads this file, in order."""
    for step in steps:
        if reads(step, path) and step.in_old_shape(text):
            text = step.migrate(text)
    return text


def pending_steps(path: str, text: str, steps: tuple[MigrationStep, ...] = STEPS) -> list[str]:
    """The steps a file still needs, by slug, found by running the chain on its text; a step that refuses until the
    repository answers ends the list, since no later step can run before it."""
    needed = []
    for step in steps:
        if reads(step, path) and step.in_old_shape(text):
            needed.append(step.step_slug)
            try:
                text = step.migrate(text)
            except MalformedDocument:
                break
    return needed


def migrated_paths(paths: list[str], steps: tuple[MigrationStep, ...] = STEPS) -> list[str]:
    """The paths some step reads, in order."""
    return sorted(path for path in paths if any(reads(step, path) for step in steps))
