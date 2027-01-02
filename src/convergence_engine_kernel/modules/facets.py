"""Facets and conditional parts: which facet instances are in force, and which conditional parts of a document apply.

A facet type is an axis of the work a standard is applied to (`payload-format`); a facet instance is one selected value
of it (`payload-format-json`), seen once per item it applies to. Both are defined once, in a facet registry
(`registries/facets.md`, in a standard module or the selecting repository): a level-2 heading per facet type, its
definition, then its instances, each `{facet_type_slug}-{value}`. A standard module names the facet instances it
asserts, requires and has conditional parts for; a conditional part is text of one document, kept at
`conditional-parts/{facet_instance_slug}/{document path}` and applied only while its facet instance is in force
(`artifact-types/registry.md` § Facets and Conditional Parts). Several instances of one facet type may be in force at
once: each binds only the items it applies to.

Pure. The cache keeps every standard module whole; what a session is handed is filtered here, when it is read.
"""

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from convergence_engine_kernel.document_kinds import SLUG_PATTERN
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.markdown import lines_outside_fences
from convergence_engine_kernel.modules.manifest import ModuleManifest
from convergence_engine_kernel.modules.statements import read_statements

FACET_REGISTRY = "registries/facets.md"
CONDITIONAL_PARTS_DIRECTORY = "conditional-parts"
REPOSITORY_DEFINER = "the selecting repository"
_FACET_TYPE_HEADING = re.compile(r"^## `(?P<slug>[^`]*)`\s*$")


@dataclass(frozen=True)
class FacetTypeDefinition:
    facet_type_slug: str
    definition: str
    defined_in: str = ""  # where the registry was read, for messages


@dataclass(frozen=True)
class FacetInstanceDefinition:
    facet_instance_slug: str
    facet_type_slug: str
    definition: str
    membership_test: str
    defined_in: str = ""


@dataclass(frozen=True)
class FacetRegistry:
    facet_types: tuple[FacetTypeDefinition, ...] = ()
    facet_instances: tuple[FacetInstanceDefinition, ...] = ()


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _instance_row(cells: list[str], facet_type: str | None) -> tuple[FacetInstanceDefinition | None, str | None]:
    """A facet-instance row under `facet_type`, or the problem with it; (None, None) for a header or divider row."""
    if not (len(cells[0]) > 2 and cells[0].startswith("`") and cells[0].endswith("`")):
        return None, None
    instance = cells[0][1:-1]
    if facet_type is None:
        return None, f"the facet instance {instance} is listed under no facet type: list it under its type's `## ` heading"
    if not SLUG_PATTERN.match(instance) or not instance.startswith(f"{facet_type}-"):
        return None, f"the facet instance `{instance}` is not `{facet_type}-{{value}}`, a slug naming its facet type"
    if len(cells) != 3 or not all(cells[1:]):
        return None, f"the row for {instance} holds the facet instance, a definition and a membership test"
    return FacetInstanceDefinition(instance, facet_type, cells[1], cells[2]), None


def _defined_twice_problems(slugs: Sequence[str], what: str) -> list[str]:
    return [f"the {what} {slug} is defined twice" for slug in sorted({slug for slug in slugs if slugs.count(slug) > 1})]


def facet_registry_problems(text: str) -> tuple[FacetRegistry, list[str]]:
    """The facet types and instances a facet registry defines, and every problem with them. Each facet type is a level-2
    heading `` ## `{facet_type_slug}` ``, its definition in the paragraph below, then a table of its instances:
    `| \\`{facet_type_slug}-{value}\\` | definition | membership test |`."""
    types: list[FacetTypeDefinition] = []
    instances: list[FacetInstanceDefinition] = []
    problems: list[str] = []
    current: str | None = None
    definition: list[str] = []
    instance_row_count_by_type: dict[str, int] = {}

    def close_type() -> None:
        if current is not None:
            types.append(FacetTypeDefinition(current, " ".join(definition)))
            if not definition:
                problems.append(f"the facet type {current} has no definition: a paragraph below its heading")
            if not instance_row_count_by_type.get(current):
                problems.append(f"the facet type {current} lists no facet instance")

    for line in lines_outside_fences(split_front_matter(text).body):
        heading = _FACET_TYPE_HEADING.match(line)
        if heading or line.startswith("## "):
            close_type()
            current, definition = None, []
            if heading and SLUG_PATTERN.match(heading.group("slug")):
                current = heading.group("slug")
            elif heading:
                problems.append(f"the facet type `{heading.group('slug')}` is not a slug: lowercase words joined by hyphens")
        elif line.startswith("|"):
            row, problem = _instance_row(_cells(line), current)
            if problem:
                problems.append(problem)
            if row is not None:
                instances.append(row)
            if (row is not None or problem) and current is not None:
                # a malformed row is reported once, as itself
                instance_row_count_by_type[current] = instance_row_count_by_type.get(current, 0) + 1
        elif current is not None and line.strip() and not instance_row_count_by_type.get(current):
            definition.append(line.strip())
    close_type()
    problems += _defined_twice_problems([facet_type.facet_type_slug for facet_type in types], "facet type")
    problems += _defined_twice_problems([instance.facet_instance_slug for instance in instances], "facet instance")
    if not types and not problems:
        problems.append("a facet registry defines at least one facet type, with its facet instances")
    return FacetRegistry(tuple(types), tuple(instances)), problems


def parse_facet_registry(text: str, label: str) -> FacetRegistry:
    registry, problems = facet_registry_problems(text)
    if problems:
        raise MalformedDocument(f"{label}: " + "; ".join(problems))
    return FacetRegistry(
        tuple(FacetTypeDefinition(row.facet_type_slug, row.definition, label) for row in registry.facet_types),
        tuple(
            FacetInstanceDefinition(row.facet_instance_slug, row.facet_type_slug, row.definition, row.membership_test, label)
            for row in registry.facet_instances
        ),
    )


@dataclass(frozen=True)
class PartLocation:
    """Where a file under `conditional-parts/` belongs: its facet instance and the document it extends."""

    facet_instance_slug: str
    document_path: str


def part_location(module_relative: str) -> PartLocation | None:
    """The facet instance and document of a conditional part's path; None for a path that is not one."""
    parts = PurePosixPath(module_relative).parts
    if len(parts) < 3 or parts[0] != CONDITIONAL_PARTS_DIRECTORY:
        return None
    return PartLocation(parts[1], PurePosixPath(*parts[2:]).as_posix())


def is_core_path(module_relative: str) -> bool:
    return PurePosixPath(module_relative).parts[:1] != (CONDITIONAL_PARTS_DIRECTORY,)


@dataclass(frozen=True)
class FacetInstanceInForce:
    """A facet instance in force at the root or in a project, and what put it there."""

    facet_instance_slug: str
    facet_type_slug: str | None  # None only when no registry in force defines it (the lock then refuses)
    defined_by: str | None  # the module_uuid whose facet registry defines it; None for the selecting repository's own
    selected: bool = False  # the selection (the root's or the project's) lists it
    from_bundle: str | None = None  # the bundle_uuid that listed it, when no selection did
    asserted_by: tuple[str, ...] = ()  # module_uuids of the standard modules in force that assert it


def instance_slugs(facet_instances: Iterable[FacetInstanceInForce]) -> frozenset[str]:
    return frozenset(instance.facet_instance_slug for instance in facet_instances)


def applied_part_paths(paths: Iterable[str], in_force: Collection[str]) -> tuple[str, ...]:
    """The conditional parts among a standard module's (or a repository's) relative paths that apply while the facet
    instances `in_force` are: in facet-instance order, then path order."""
    applied = [
        (location.facet_instance_slug, path)
        for path in sorted(paths)
        if (location := part_location(path)) is not None and location.facet_instance_slug in in_force
    ]
    return tuple(path for _, path in sorted(applied))


def applied_paths(paths: Iterable[str], in_force: Collection[str]) -> tuple[str, ...]:
    """Every path a session may be handed: the core, then the conditional parts that apply."""
    paths = sorted(paths)
    return (*(path for path in paths if is_core_path(path)), *applied_part_paths(paths, in_force))


def document_with_parts(document_text: str, parts: Sequence[tuple[PartLocation, str]]) -> str:
    """A document's text with each applied conditional part appended, its own heading kept, under a line saying why."""
    pieces = [document_text.rstrip("\n")]
    for location, text in parts:
        lines = text.strip("\n").splitlines()
        note = f"*Conditional part, in force while the facet instance `{location.facet_instance_slug}` is.*"
        heading, rest = (lines[0], lines[1:]) if lines and lines[0].startswith("## ") else ("", lines)
        block = [heading, "", note] if heading else [note]
        pieces.append("\n".join([*block, *(["", *rest] if rest and rest[0].strip() else rest)]).rstrip("\n"))
    return "\n\n".join(pieces) + "\n"


def applied_markdown(files: Mapping[str, str], in_force: Collection[str]) -> dict[str, str]:
    """A module's Markdown as a session is handed it: each core file, its applied parts appended."""
    parts_by_document: dict[str, list[tuple[PartLocation, str]]] = {}
    for path in applied_part_paths(files, in_force):
        location = part_location(path)
        if location is not None:
            parts_by_document.setdefault(location.document_path, []).append((location, files[path]))
    return {
        path: document_with_parts(text, parts_by_document[path]) if path in parts_by_document else text
        for path, text in files.items()
        if is_core_path(path)
    }


@dataclass(frozen=True)
class SelectedFacetInstance:
    """A facet instance a selection or a bundle lists."""

    facet_instance_slug: str


@dataclass(frozen=True)
class FacetCheck:
    facet_instances: tuple[FacetInstanceInForce, ...]
    problems: tuple[str, ...]
    notices: tuple[str, ...] = field(default=())


def facet_instances_in_force(
    manifests: Sequence[ModuleManifest],
    definitions: Mapping[str, FacetRegistry],
    root_selected: Sequence[SelectedFacetInstance] = (),
    root_bundled: Sequence[tuple[str, Sequence[SelectedFacetInstance]]] = (),
    project_selected: Sequence[SelectedFacetInstance] = (),
    project_bundled: Sequence[tuple[str, Sequence[SelectedFacetInstance]]] = (),
) -> FacetCheck:
    """The facet instances in force where `manifests` are, with what put each there, and every facet rule broken.

    `definitions` maps each definer (a module_uuid, or `REPOSITORY_DEFINER` for the selecting repository's own facet
    registry) to its registry. What the root selects holds in a project too. Bundles are `(bundle_uuid, instances)`;
    a facet instance a selection lists is `selected`, else it names the first bundle that listed it. Several instances of
    one facet type may be in force: there is no exclusivity.
    """
    problems: list[str] = []
    definer_of: dict[str, list[tuple[str, FacetInstanceDefinition]]] = {}
    type_definers: dict[str, list[str]] = {}
    for definer_key, registry in definitions.items():
        for defined_type in registry.facet_types:
            type_definers.setdefault(defined_type.facet_type_slug, []).append(definer_key)
        for defined_instance in registry.facet_instances:
            definer_of.setdefault(defined_instance.facet_instance_slug, []).append((definer_key, defined_instance))
    slug_of = {manifest.module_uuid: manifest.module_slug for manifest in manifests}

    def label(definer: str) -> str:
        return slug_of.get(definer, definer)

    for facet_type, type_definer_keys in sorted(type_definers.items()):
        if len(type_definer_keys) > 1:
            problems.append(
                f"the facet type {facet_type} is defined by {' and '.join(sorted(map(label, type_definer_keys)))}; "
                "a facet type is defined once"
            )
    for instance_slug, instance_definers in sorted(definer_of.items()):
        if len(instance_definers) > 1:
            problems.append(
                f"the facet instance {instance_slug} is defined by "
                f"{' and '.join(sorted(label(definer_key) for definer_key, _ in instance_definers))}; a facet instance is defined once"
            )
    selected = {instance.facet_instance_slug for instance in (*root_selected, *project_selected)}
    from_bundle: dict[str, str] = {}
    for bundle_uuid, instances in (*project_bundled, *root_bundled):
        for instance in instances:
            if instance.facet_instance_slug not in selected:
                from_bundle.setdefault(instance.facet_instance_slug, bundle_uuid)
    asserted: dict[str, list[str]] = {}
    for manifest in manifests:
        for instance_slug in manifest.asserts_facet_instances:
            asserted.setdefault(instance_slug, []).append(manifest.module_uuid)
    in_force = []
    for instance_slug in sorted(selected | set(from_bundle) | set(asserted)):
        definers = definer_of.get(instance_slug, [])
        if not definers:
            who = (
                "the selection lists"
                if instance_slug in selected
                else "a bundle lists"
                if instance_slug in from_bundle
                else f"{', '.join(sorted(map(label, asserted[instance_slug])))} asserts"
            )
            problems.append(f"{who} the facet instance {instance_slug}, which no facet registry in force ({FACET_REGISTRY}) defines")
        definer: str | None = definers[0][0] if definers else None
        row: FacetInstanceDefinition | None = definers[0][1] if definers else None
        in_force.append(
            FacetInstanceInForce(
                facet_instance_slug=instance_slug,
                facet_type_slug=row.facet_type_slug if row else None,
                defined_by=None if definer in (None, REPOSITORY_DEFINER) else definer,
                selected=instance_slug in selected,
                from_bundle=from_bundle.get(instance_slug),
                asserted_by=tuple(sorted(asserted.get(instance_slug, []))),
            )
        )
    problems += _facet_rule_problems(manifests, in_force)
    return FacetCheck(tuple(in_force), tuple(problems), tuple(_facet_notices(manifests, in_force)))


def _facet_rule_problems(manifests: Sequence[ModuleManifest], in_force: Sequence[FacetInstanceInForce]) -> list[str]:
    """A required facet instance not in force; a module a conditional part in force cites that is not in force."""
    problems = []
    slugs = instance_slugs(in_force)
    uuids = {manifest.module_uuid for manifest in manifests}
    for manifest in sorted(manifests, key=lambda manifest: manifest.module_slug):
        problems += [
            f"{manifest.module_slug} requires the facet instance {instance}, which is not in force; select it, or a standard "
            "module that asserts it"
            for instance in manifest.requires_facet_instances
            if instance not in slugs
        ]
        for entry in manifest.conditional_parts:
            if entry.facet_instance_slug not in slugs:
                continue
            problems += [
                f"{manifest.module_slug}'s conditional parts for the facet instance {entry.facet_instance_slug} cite "
                f"{cited.label()}, which is not in force; select it"
                for cited in entry.cites_modules
                if cited.module_uuid not in uuids
            ]
    return problems


def _facet_notices(manifests: Sequence[ModuleManifest], in_force: Sequence[FacetInstanceInForce]) -> list[str]:
    handled = {entry.facet_instance_slug for manifest in manifests for entry in manifest.conditional_parts}
    return [
        f"the facet instance {instance.facet_instance_slug} is in force, and no standard module in force has a conditional part for it"
        for instance in in_force
        if instance.facet_instance_slug not in handled
    ]


def unapplied_statements(manifest: ModuleManifest, files: Mapping[str, str], in_force: Collection[str]) -> dict[str, str]:
    """The statement words a module defines only in conditional parts that do not apply, each with its part's facet instance."""
    applied = set(applied_paths(files, in_force))
    defined_applied = read_statements(manifest.module_slug, {path: files[path] for path in applied}).defined
    unapplied: dict[str, str] = {}
    for path in sorted(set(files) - applied):
        location = part_location(path)
        if location is None:
            continue
        for words in read_statements(manifest.module_slug, {path: files[path]}).defined:
            if words not in defined_applied:
                unapplied.setdefault(words, location.facet_instance_slug)
    return unapplied


def _part_only_statements(manifest: ModuleManifest, files: Mapping[str, str]) -> dict[str, str]:
    """The statement words a module defines in conditional parts and not in its core, each with its part's facet instance."""
    core = read_statements(manifest.module_slug, {path: text for path, text in files.items() if is_core_path(path)}).defined
    found: dict[str, str] = {}
    for path in sorted(files):
        location = part_location(path)
        if location is not None:
            for words in read_statements(manifest.module_slug, {path: files[path]}).defined:
                if words not in core:
                    found.setdefault(words, location.facet_instance_slug)
    return found


def core_citation_problems(modules: Sequence[tuple[ModuleManifest, Mapping[str, str]]]) -> list[str]:
    """Every citation in a standard module's core of a statement that the cited module (in `modules`) defines only in a
    conditional part: a core stands alone, so it cites only core statements, whatever facet instances are in force."""
    part_only = {manifest.module_slug: _part_only_statements(manifest, files) for manifest, files in modules}
    problems = []
    for manifest, files in sorted(modules, key=lambda module: module[0].module_slug):
        core = read_statements(manifest.module_slug, {path: text for path, text in files.items() if is_core_path(path)})
        for citation in sorted(set(core.citations), key=lambda citation: (citation.identifier, citation.path)):
            instance = part_only.get(citation.module_slug, {}).get(citation.words)
            if instance is not None:
                problems.append(
                    f"{manifest.module_slug}'s core cites {citation.identifier} ({citation.path}), which {citation.module_slug} "
                    f"defines only in a conditional part for the facet instance {instance}; a core cites only core statements"
                )
    return problems
