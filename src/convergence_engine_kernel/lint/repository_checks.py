"""Pure checks across records: identity uniqueness, reference objects, and index registries.

Records come in two sets: the repository's own (`local`) and those installed with it at their pinned versions
(`installed`: the kernel's records, later each pinned standard module's). A reference resolves in that order and must find its
UUID in exactly one place.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.lint.checks import STANDARD_KINDS, RecordReference, RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.markdown import lines_outside_fences, table_references
from convergence_engine_kernel.record_kinds import RELATIONSHIP_FIELDS

_DECISION_SLUG = re.compile(r"`decision:([a-z0-9][a-z0-9.-]*)`")


@dataclass(frozen=True)
class IndexRegistry:
    path: str
    listed: list[tuple[str, str]]


FormerTitles = Callable[[RecordSummary], frozenset[str]]  # the titles a record held before its current one


def records_by_uuid(local: Iterable[RecordSummary], installed: Iterable[RecordSummary]) -> dict[str, RecordSummary]:
    """Each UUID's record, the repository's own first, then installed records."""
    found: dict[str, RecordSummary] = {}
    for summary in [*local, *installed]:
        found.setdefault(summary.record_uuid, summary)
    return found


def check_unique_uuids(local: list[RecordSummary], installed: list[RecordSummary]) -> list[Finding]:
    paths_by_uuid: dict[str, list[str]] = defaultdict(list)
    for summary in local:
        paths_by_uuid[summary.record_uuid].append(summary.path)
    installed_paths = {summary.record_uuid: summary.path for summary in installed}
    findings = [
        Finding("UUID_UNIQUE", paths[0], f"the same UUID is used by {', '.join(paths)}")
        for paths in paths_by_uuid.values()
        if len(paths) > 1
    ]
    findings += [
        Finding("UUID_UNIQUE", paths[0], f"the UUID is also used by the pinned kernel's {installed_paths[record_uuid]}")
        for record_uuid, paths in paths_by_uuid.items()
        if record_uuid in installed_paths
    ]
    return findings


def check_unique_slugs(local: list[RecordSummary]) -> list[Finding]:
    """A slug names one record of its kind in the repository."""
    owners: dict[tuple[str, str], list[str]] = defaultdict(list)
    for summary in local:
        owners[(summary.cited_as, summary.slug)].append(summary.path)
    return [
        Finding("SLUG_UNIQUE", paths[0], f"{cited_as}:{slug} names more than one record: {', '.join(paths)}")
        for (cited_as, slug), paths in sorted(owners.items())
        if len(paths) > 1
    ]


def checked_references(local: Iterable[RecordSummary]) -> list[tuple[RecordSummary, RecordReference]]:
    """The reference objects `check_references` resolves: not relationships, and not in another workspace."""
    return [
        (summary, reference)
        for summary in local
        for reference in summary.references
        if reference.workspace_uuid is None and reference.field not in RELATIONSHIP_FIELDS
    ]


def check_references(
    local: list[RecordSummary],
    by_uuid: Mapping[str, RecordSummary],
    retired_by_uuid: Mapping[str, RecordSummary] | None = None,
    former_titles: FormerTitles | None = None,
) -> list[Finding]:
    """Each reference object resolves to one record, names its kind and title, and any section is a heading of it.
    A record retired by deleting its file (`retired`, its kind by UUID) still resolves for its kind.

    A record deleted once its work was done (a backlog item, once resolved) still resolves, from its last text in
    history (`retired_by_uuid`), so a reference to it is told apart from a wrong one. Relationship fields are checked by
    the relationship checks; a reference naming another workspace is checked against that workspace, which lint does
    not read yet. A sealed record's reference may keep a title the record held before (`former_titles`), since a sealed
    record is never rewritten after a retitle.
    """
    retired_by_uuid = retired_by_uuid or {}
    findings: list[Finding] = []
    for summary, reference in checked_references(local):
        target = by_uuid.get(reference.record_uuid) or retired_by_uuid.get(reference.record_uuid)
        if target is None:
            findings.append(
                Finding(
                    "REFERENCE_RESOLVES",
                    summary.path,
                    f"{reference.field}: {reference.record_kind} {reference.record_uuid} is in neither this repository, the "
                    "pinned kernel, nor the repository's history of deleted records; a record in another workspace is named "
                    "with workspace_uuid",
                )
            )
            continue
        findings.extend(
            target_findings(
                summary, reference.field, reference.record_kind, reference.record_title, reference.section, target, former_titles
            )
        )
    return findings


def target_findings(
    summary: RecordSummary,
    field: str,
    record_kind: str,
    record_title: str,
    section: str | None,
    target: RecordSummary,
    former_titles: FormerTitles | None = None,
) -> list[Finding]:
    if target.kind_name != record_kind:
        return [
            Finding(
                "REFERENCE_OBJECT", summary.path, f"{field}: record_uuid {target.record_uuid} is a {target.kind_name}, not a {record_kind}"
            )
        ]
    findings = []
    kept_by_sealed = summary.sealed and former_titles is not None and record_title in former_titles(target)
    if target.title is not None and target.title != record_title and not kept_by_sealed:
        findings.append(
            Finding(
                "REFERENCE_TITLE",
                summary.path,
                f"{field}: record_title `{record_title}` must equal the title of {record_kind} {target.record_uuid}, `{target.title}`",
            )
        )
    if section is not None and section not in target.headings:
        findings.append(
            Finding("SECTION_RESOLVES", summary.path, f"{field}: § {section} is not a heading of {target.cited_as}:{target.slug}")
        )
    return findings


def check_index_registry(index: IndexRegistry, kind_name: str, cited_as: str, present_slugs: set[str]) -> list[Finding]:
    listed = [slug for listed_kind, slug in index.listed if listed_kind == cited_as]
    findings: list[Finding] = []
    duplicates = sorted(slug for slug, count in Counter(listed).items() if count > 1)
    if duplicates:
        findings.append(Finding("REGISTRY_SYNC", index.path, f"listed more than once: {', '.join(duplicates)}"))
    unlisted = sorted(present_slugs - set(listed))
    if unlisted:
        findings.append(Finding("REGISTRY_SYNC", index.path, f"not listed: {', '.join(f'{cited_as}:{s}' for s in unlisted)}"))
    missing = sorted(set(listed) - present_slugs)
    if missing:
        findings.append(Finding("REGISTRY_SYNC", index.path, f"listed but absent: {', '.join(f'{cited_as}:{s}' for s in missing)}"))
    return findings


def parse_index_registry(path: str, text: str) -> IndexRegistry:
    return IndexRegistry(path=path, listed=table_references(split_front_matter(text).body))


# The kinds whose every record is a standard; a registry is one unless it is an index. A checklist is a standard too,
# though its header keeps the Decisions that back it in cites_decisions, so the governed_by checks pass it by.
STANDARD_RECORD_KINDS = STANDARD_KINDS | {"checklist"}


def check_standards_backed(local: list[RecordSummary], texts: dict[str, str], index_registry_paths: Iterable[str]) -> list[Finding]:
    """A standard (a guideline, a pattern, a checklist, or a registry that is not an index) names a Decision that backs it.

    It names one in any header field (`governed_by` by its kind's section, though any field counts) or cites one in its
    text as `decision:slug`; whether the Decision exists is the reference and citation checks' question.
    """
    indexes = set(index_registry_paths)
    findings: list[Finding] = []
    for summary in local:
        is_standard = summary.kind_name in STANDARD_RECORD_KINDS or (summary.kind_name == "registry" and summary.path not in indexes)
        if not is_standard:
            continue
        decisions = [reference for reference in summary.references if reference.record_kind == "decision"]
        text = texts.get(summary.path, "")
        if not decisions and not _DECISION_SLUG.search(text):
            findings.append(
                Finding("STANDARD_BACKED", summary.path, f"a {summary.kind_name} is a standard, so it names the Decision that backs it")
            )
            continue
        findings += [Finding("STANDARD_BACKED", summary.path, problem) for problem in part_backing_problems(decisions, text)]
    return findings


def part_backing_problems(decisions: list[RecordReference], text: str) -> list[str]:
    """Every part of a standard is backed: each `backs_section` names a heading of it, and where no Decision backs the
    whole standard, every top-level part (`##`) is named by one. A heading under a named part takes that part's backing."""
    lines = lines_outside_fences(split_front_matter(text).body)
    headings = {line.lstrip("#").strip() for line in lines if line.startswith("#")}
    named = {reference.backs_section for reference in decisions if reference.backs_section is not None}
    problems = [f"backs_section `{part}` is not a heading of this standard" for part in sorted(named - headings)]
    if any(reference.backs_section is None for reference in decisions) or _DECISION_SLUG.search(text):
        return problems
    top = [line[3:].strip() for line in lines if line.startswith("## ")]
    unbacked = [part for part in top if part not in named]
    if unbacked:
        problems.append(f"no Decision backs § {', § '.join(unbacked)}: name one in backs_section, or one that backs the whole standard")
    return problems


# A living record stores only where it stands once in force; whether it is in force yet is computed from the marks of the
# Decisions that back it (decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it).
DRAFT_STANDING = "draft"


def check_stored_standing(local: list[RecordSummary], held_modules: Iterable[tuple[str, str, str]] = ()) -> list[Finding]:
    """A living record or a standard module's manifest that stores `standing: draft` (STORED_STANDING): draft is computed
    from the backing Decisions' marks, never stored. `held_modules` gives each module's directory, manifest path and
    standing."""
    message = "standing is never stored as draft: whether it is in force is computed from the Decisions that back it; store active"
    stored = [summary.path for summary in local if summary.standing == DRAFT_STANDING]
    stored += [manifest_path for _, manifest_path, standing in held_modules if standing == DRAFT_STANDING]
    return [Finding("STORED_STANDING", path, message) for path in stored]


def index_registry_of(index_registry: str, module_root: str | None, exists: Callable[[str], bool]) -> str:
    """The index registry that lists a record: its standard module's own `index_registry` where the module keeps one, else the
    repository's, where a module's records sit in the module's section (artifact-types/registry.md § Registry)."""
    own = f"{module_root}/{index_registry}" if module_root is not None else index_registry
    return own if exists(own) else index_registry


def is_index_registry_path(path: str, index_registries: Iterable[str], module_roots: Iterable[str]) -> bool:
    """Whether `path` is where an indexed kind's index registry sits, at the repository's root or a standard module's."""
    roots = ("", *(f"{root}/" for root in module_roots))
    return any(path == f"{root}{index}" for index in index_registries for root in roots)


def check_records_indexed(
    local: Iterable[RecordSummary],
    index_registries: Mapping[str, str | None],
    module_root_of: Callable[[str], str | None],
    exists: Callable[[str], bool],
    listed_in: Callable[[str], frozenset[tuple[str, str]]],
    checked_by_registry_sync: frozenset[str],
) -> list[Finding]:
    """Every record of an indexed kind is listed in the index registry that lists it (`index_registry_of`); a missing index
    lists nothing. An index the lint configuration names is left to REGISTRY_SYNC, which reports its unlisted records. An
    index registry is not itself listed."""
    findings: list[Finding] = []
    for summary in local:
        index_registry = index_registries.get(summary.kind_name)
        if index_registry is None or summary.path.rsplit("/", 1)[-1] == "registry.md":
            continue
        index = index_registry_of(index_registry, module_root_of(summary.path), exists)
        if index in checked_by_registry_sync or (summary.cited_as, summary.slug) in listed_in(index):
            continue
        missing = "" if exists(index) else ", which is missing"
        message = f"no index lists {summary.cited_as}:{summary.slug}; its row belongs in `{index}`{missing}"
        findings.append(Finding("RECORD_INDEXED", summary.path, message))
    return findings
