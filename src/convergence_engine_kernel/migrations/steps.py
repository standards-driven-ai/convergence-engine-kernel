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
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath

from convergence_engine_kernel.tool_commands import runnable
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

MIGRATE_COMMAND = runnable("engine-migrate")
OLDER_SHAPE_HINT = f" a file in an older shape is brought up to date by `{MIGRATE_COMMAND}`"


@dataclass(frozen=True)
class MigrationStep:
    step_slug: str
    file_names: tuple[str, ...]  # the names of the files it reads, wherever they sit (a standard module's own files sit in its directory)
    in_old_shape: Callable[[str], bool]
    migrate: Callable[[str], str]
    file_suffixes: tuple[str, ...] = ()  # or every file with one of these endings, for a shape any record or configuration holds


def reads(step: MigrationStep, path: str) -> bool:
    """Whether a step reads the file at a repository path: by the file's name or ending, at the root or in any directory."""
    name = PurePosixPath(path).name
    return name in step.file_names or (bool(step.file_suffixes) and name.endswith(step.file_suffixes))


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
    file_names=("record-kinds.yaml",),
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
# The Decisions each kind's `governed_by` in record-kinds.yaml named when this step was written, copied because a step is a
# pure function of a file's text (guideline:shapes-and-migrations § Migrating, 1) and frozen with it, as a released step's
# output never changes; a later change to a kind's `governed_by` that records must follow is a new step's work.
_KIND_GOVERNING_DECISIONS = {
    "guideline": frozenset(
        {
            "4d7229b9-2472-443f-993e-95e54033cedc",  # decision:2026-11-25-record-header-and-identity-fields
            "f380b5b6-3310-4dea-a305-a71944883c33",  # decision:2026-11-26-the-kernel-record-kinds-and-their-fields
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

# Formats that counted their own shape: removed, since a shape is told from its keys (the rename rule).
# A selection migrated this way no longer matches its lock's digest, so `engine-module lock` runs after it.
STEPS = (
    dropping_top_level_key("record-kinds-without-declaration-version", "record-kinds.yaml", "declaration_version"),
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
)


def migrated(path: str, text: str, steps: tuple[MigrationStep, ...] = STEPS) -> str:
    """The text after every step that reads this file, in order."""
    for step in steps:
        if reads(step, path) and step.in_old_shape(text):
            text = step.migrate(text)
    return text


def pending_steps(path: str, text: str, steps: tuple[MigrationStep, ...] = STEPS) -> list[str]:
    """The steps a file still needs, by slug, found by running the chain on its text."""
    needed = []
    for step in steps:
        if reads(step, path) and step.in_old_shape(text):
            needed.append(step.step_slug)
            text = step.migrate(text)
    return needed


def migrated_paths(paths: list[str], steps: tuple[MigrationStep, ...] = STEPS) -> list[str]:
    """The paths some step reads, in order."""
    return sorted(path for path in paths if any(reads(step, path) for step in steps))
