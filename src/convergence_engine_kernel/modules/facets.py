"""Facets and conditional parts: which facets are in force, and which conditional parts of a record apply.

A facet is one selectable face of the work a standard is applied to, defined once as a row of a facet registry
(`registries/facets.md`, in a standard module or the selecting repository). A standard module names facets it asserts,
requires and has conditional parts for; a conditional part is text of one record, kept at
`conditional-parts/{facet_slug}/{record path}` (a handling variant's under `handling-variants/{handling_variant_slug}/`
there) and applied only while its facet is in force (`artifact-types/registry.md` § Facets and Conditional Parts).

Pure. The cache keeps every standard module whole; what a session is handed is filtered here, when it is read.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.markdown import lines_outside_fences
from convergence_engine_kernel.modules.manifest import ModuleManifest
from convergence_engine_kernel.modules.statements import read_statements
from convergence_engine_kernel.record_kinds import SLUG_PATTERN

FACET_REGISTRY = "registries/facets.md"
CONDITIONAL_PARTS_DIRECTORY = "conditional-parts"
HANDLING_VARIANTS_DIRECTORY = "handling-variants"
REPOSITORY_DEFINER = "the selecting repository"


@dataclass(frozen=True)
class FacetDefinition:
    facet_slug: str
    definition: str
    membership_test: str
    defined_in: str  # where the row was read, for messages


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def facet_registry_problems(text: str) -> tuple[list[FacetDefinition], list[str]]:
    """Each row of a facet registry, `| \\`facet\\` | definition | membership test |`, and every problem with the rows."""
    definitions: list[FacetDefinition] = []
    problems: list[str] = []
    for line in lines_outside_fences(split_front_matter(text).body):
        if not line.startswith("|"):
            continue
        cells = _cells(line)
        if not (len(cells[0]) > 2 and cells[0].startswith("`") and cells[0].endswith("`")):
            continue
        facet = cells[0][1:-1]
        if not SLUG_PATTERN.match(facet):
            problems.append(f"the facet `{facet}` is not a slug: lowercase words joined by hyphens")
        elif len(cells) != 3 or not all(cells[1:]):
            problems.append(f"the row for {facet} holds the facet, a definition and a membership test")
        else:
            definitions.append(FacetDefinition(facet, cells[1], cells[2], ""))
    slugs = [definition.facet_slug for definition in definitions]
    problems += [f"the facet {slug} is defined twice" for slug in sorted({slug for slug in slugs if slugs.count(slug) > 1})]
    if not definitions and not problems:
        problems.append("a facet registry defines at least one facet")
    return definitions, problems


def parse_facet_registry(text: str, label: str) -> list[FacetDefinition]:
    definitions, problems = facet_registry_problems(text)
    if problems:
        raise MalformedRecord(f"{label}: " + "; ".join(problems))
    return [FacetDefinition(row.facet_slug, row.definition, row.membership_test, label) for row in definitions]


@dataclass(frozen=True)
class PartLocation:
    """Where a file under `conditional-parts/` belongs: its facet, its handling variant if any, and the record it extends."""

    facet_slug: str
    handling_variant_slug: str | None
    record_path: str


def part_location(module_relative: str) -> PartLocation | None:
    """The facet, handling variant and record of a conditional part's path; None for a path that is not one."""
    parts = PurePosixPath(module_relative).parts
    if len(parts) < 3 or parts[0] != CONDITIONAL_PARTS_DIRECTORY:
        return None
    if parts[2] == HANDLING_VARIANTS_DIRECTORY:
        if len(parts) < 5:
            return None
        return PartLocation(parts[1], parts[3], PurePosixPath(*parts[4:]).as_posix())
    return PartLocation(parts[1], None, PurePosixPath(*parts[2:]).as_posix())


def is_core_path(module_relative: str) -> bool:
    return PurePosixPath(module_relative).parts[:1] != (CONDITIONAL_PARTS_DIRECTORY,)


@dataclass(frozen=True)
class FacetInForce:
    """A facet in force at the root or in a project, and what put it there."""

    facet_slug: str
    defined_by: str | None  # the module_uuid whose facet registry defines it; None for the selecting repository's own
    selected: bool = False  # the selection (the root's or the project's) lists it
    from_bundle: str | None = None  # the bundle_uuid that listed it, when the selection did not
    asserted_by: tuple[str, ...] = ()  # module_uuids of the standard modules in force that assert it
    handling_variant_slug: str | None = None  # the choice in force; None for each standard module's default


def handling_choices(facets: Iterable[FacetInForce]) -> dict[str, str | None]:
    """Each facet in force and its handling-variant choice, the form `applied_part_paths` takes."""
    return {facet.facet_slug: facet.handling_variant_slug for facet in facets}


def applied_handling_variant(manifest: ModuleManifest, facet_slug: str, choice: str | None) -> str | None:
    """The handling variant of a standard module that applies for a facet in force: the choice, else its default."""
    entry = manifest.conditional_parts_for(facet_slug)
    if entry is None or not entry.handling_variants:
        return None
    return choice if choice is not None else entry.default_handling_variant


def applied_part_paths(manifest: ModuleManifest | None, paths: Iterable[str], in_force: Mapping[str, str | None]) -> tuple[str, ...]:
    """The conditional parts among a standard module's (or, with no manifest, a repository's) module-relative paths that
    apply while the facets `in_force` (facet -> handling-variant choice) are: a facet's own parts, and those of the
    handling variant that applies; in facet order, then path order."""
    applied = []
    for path in sorted(paths):
        location = part_location(path)
        if location is None or location.facet_slug not in in_force:
            continue
        if location.handling_variant_slug is None or (
            manifest is not None
            and location.handling_variant_slug == applied_handling_variant(manifest, location.facet_slug, in_force[location.facet_slug])
        ):
            applied.append((location.facet_slug, path))
    return tuple(path for _, path in sorted(applied))


def applied_paths(manifest: ModuleManifest | None, paths: Iterable[str], in_force: Mapping[str, str | None]) -> tuple[str, ...]:
    """Every path a session may be handed: the core, then the conditional parts that apply."""
    paths = sorted(paths)
    return (*(path for path in paths if is_core_path(path)), *applied_part_paths(manifest, paths, in_force))


def record_with_parts(record_text: str, parts: Sequence[tuple[PartLocation, str]]) -> str:
    """A record's text with each applied conditional part appended, its own heading kept, under a line saying why."""
    pieces = [record_text.rstrip("\n")]
    for location, text in parts:
        lines = text.strip("\n").splitlines()
        variant = f", handling variant `{location.handling_variant_slug}`" if location.handling_variant_slug else ""
        note = f"*Conditional part, in force while the facet `{location.facet_slug}` is{variant}.*"
        heading, rest = (lines[0], lines[1:]) if lines and lines[0].startswith("## ") else ("", lines)
        block = [heading, "", note] if heading else [note]
        pieces.append("\n".join([*block, *(["", *rest] if rest and rest[0].strip() else rest)]).rstrip("\n"))
    return "\n\n".join(pieces) + "\n"


def applied_markdown(manifest: ModuleManifest | None, files: Mapping[str, str], in_force: Mapping[str, str | None]) -> dict[str, str]:
    """A module's Markdown as a session is handed it: each core file, its applied parts appended."""
    parts_by_record: dict[str, list[tuple[PartLocation, str]]] = {}
    for path in applied_part_paths(manifest, files, in_force):
        location = part_location(path)
        if location is not None:
            parts_by_record.setdefault(location.record_path, []).append((location, files[path]))
    return {
        path: record_with_parts(text, parts_by_record.get(path, ())) if path in parts_by_record else text
        for path, text in files.items()
        if is_core_path(path)
    }


@dataclass(frozen=True)
class SelectedFacet:
    """A facet a selection or a bundle lists, with the handling variant it chooses, if any."""

    facet_slug: str
    handling_variant_slug: str | None = None


@dataclass(frozen=True)
class FacetCheck:
    facets: tuple[FacetInForce, ...]
    problems: tuple[str, ...]
    notices: tuple[str, ...] = field(default=())


def _choice_problems(
    selected: Sequence[SelectedFacet], bundled: Sequence[tuple[str, str, Sequence[SelectedFacet]]]
) -> tuple[dict[str, str | None], dict[str, str], list[str]]:
    """The handling-variant choice per listed facet and the bundle each came from when the selection did not list it.
    A selection's own entry wins; two bundles choosing differently stop it unless the selection lists the facet."""
    choices: dict[str, str | None] = {facet.facet_slug: facet.handling_variant_slug for facet in selected}
    from_bundle: dict[str, str] = {}
    chosen_by: dict[str, str] = {}
    problems = []
    for bundle_uuid, bundle_slug, facets in bundled:
        for facet in facets:
            if facet.facet_slug in choices and facet.facet_slug not in from_bundle:
                continue
            earlier = chosen_by.get(facet.facet_slug)
            if earlier is not None and choices[facet.facet_slug] != facet.handling_variant_slug:
                problems.append(
                    f"the bundles {earlier} and {bundle_slug} choose different handling variants for the facet {facet.facet_slug}; "
                    "list the facet in the selection to settle which holds"
                )
                continue
            if earlier is None:
                choices[facet.facet_slug] = facet.handling_variant_slug
                from_bundle[facet.facet_slug] = bundle_uuid
                chosen_by[facet.facet_slug] = bundle_slug
    return choices, from_bundle, problems


def facets_in_force(
    manifests: Sequence[ModuleManifest],
    definitions: Mapping[str, Sequence[FacetDefinition]],
    root_selected: Sequence[SelectedFacet] = (),
    root_bundled: Sequence[tuple[str, str, Sequence[SelectedFacet]]] = (),
    project_selected: Sequence[SelectedFacet] = (),
    project_bundled: Sequence[tuple[str, str, Sequence[SelectedFacet]]] = (),
) -> FacetCheck:
    """The facets in force where `manifests` are, with what put each there, and every facet rule broken.

    `definitions` maps each definer (a module_uuid, or `REPOSITORY_DEFINER` for the selecting repository's own facet
    registry) to the facets its registry defines. The root's selected and bundled facets hold in a project too; a
    project's own choice of handling variant wins. Bundles are `(bundle_uuid, bundle_slug, facets)`.
    """
    problems: list[str] = []
    definer_of: dict[str, list[str]] = {}
    for definer_key, rows in definitions.items():
        for row in rows:
            definer_of.setdefault(row.facet_slug, []).append(definer_key)
    slug_of = {manifest.module_uuid: manifest.module_slug for manifest in manifests}

    def label(definer: str) -> str:
        return slug_of.get(definer, definer) if definer != REPOSITORY_DEFINER else REPOSITORY_DEFINER

    for facet, definers in sorted(definer_of.items()):
        if len(definers) > 1:
            problems.append(f"the facet {facet} is defined by {' and '.join(sorted(map(label, definers)))}; a facet is defined once")
    # Precedence: the project's own entry, then the root's, then the project's bundles, then the root's.
    _, root_from_bundle, found = _choice_problems((), root_bundled)
    _, project_from_bundle, more = _choice_problems((), project_bundled)
    problems += found + more
    bundled_choices = {facet.facet_slug: facet.handling_variant_slug for _, _, facets in root_bundled for facet in facets}
    bundled_choices |= {facet.facet_slug: facet.handling_variant_slug for _, _, facets in project_bundled for facet in facets}
    direct = {facet.facet_slug: facet.handling_variant_slug for facet in root_selected}
    direct |= {facet.facet_slug: facet.handling_variant_slug for facet in project_selected}
    choices = {**bundled_choices, **direct}
    from_bundle = {facet: bundle for facet, bundle in {**root_from_bundle, **project_from_bundle}.items() if facet not in direct}
    asserted: dict[str, list[str]] = {}
    for manifest in manifests:
        for facet in manifest.asserts_facets:
            asserted.setdefault(facet, []).append(manifest.module_uuid)
    in_force = []
    for facet in sorted(set(choices) | set(asserted)):
        definers = definer_of.get(facet, [])
        if not definers:
            who = "the selection lists" if facet in choices else f"{', '.join(sorted(map(label, asserted[facet])))} asserts"
            problems.append(f"{who} the facet {facet}, which no facet registry in force ({FACET_REGISTRY}) defines")
        definer: str | None = definers[0] if definers else None
        in_force.append(
            FacetInForce(
                facet_slug=facet,
                defined_by=None if definer in (None, REPOSITORY_DEFINER) else definer,
                selected=facet in choices and facet not in from_bundle,
                from_bundle=from_bundle.get(facet),
                asserted_by=tuple(sorted(asserted.get(facet, []))),
                handling_variant_slug=choices.get(facet),
            )
        )
    problems += _facet_rule_problems(manifests, in_force)
    return FacetCheck(tuple(in_force), tuple(problems), tuple(_facet_notices(manifests, in_force)))


def _facet_rule_problems(manifests: Sequence[ModuleManifest], in_force: Sequence[FacetInForce]) -> list[str]:
    """A required facet not in force; a module a conditional part in force cites that is not in force; a handling
    variant chosen that a module with handling variants for its facet does not offer, or that none offers."""
    problems = []
    by_facet = {facet.facet_slug: facet for facet in in_force}
    uuids = {manifest.module_uuid for manifest in manifests}
    for manifest in sorted(manifests, key=lambda manifest: manifest.module_slug):
        problems += [
            f"{manifest.module_slug} requires the facet {facet}, which is not in force; select it, or a standard module that asserts it"
            for facet in manifest.requires_facets
            if facet not in by_facet
        ]
        for entry in manifest.conditional_parts:
            facet = by_facet.get(entry.facet_slug)
            if facet is None:
                continue
            problems += [
                f"{manifest.module_slug}'s conditional parts for the facet {entry.facet_slug} cite {cited.label()}, which is not in force; "
                "select it"
                for cited in entry.cites_modules
                if cited.module_uuid not in uuids
            ]
            choice = facet.handling_variant_slug
            if choice is not None and entry.handling_variants and choice not in entry.handling_variant_slugs:
                problems.append(
                    f"the handling variant {choice} is chosen for the facet {entry.facet_slug}, which {manifest.module_slug} does not "
                    f"offer (it offers {', '.join(entry.handling_variant_slugs)})"
                )
    for facet in in_force:
        offered = [manifest for manifest in manifests if _offers_handling_variants(manifest, facet.facet_slug)]
        if facet.handling_variant_slug is not None and not offered:
            problems.append(
                f"the handling variant {facet.handling_variant_slug} is chosen for the facet {facet.facet_slug}, "
                "but no standard module in force offers handling variants for it"
            )
    return problems


def _offers_handling_variants(manifest: ModuleManifest, facet_slug: str) -> bool:
    found = manifest.conditional_parts_for(facet_slug)
    return found is not None and bool(found.handling_variants)


def _facet_notices(manifests: Sequence[ModuleManifest], in_force: Sequence[FacetInForce]) -> list[str]:
    handled = {entry.facet_slug for manifest in manifests for entry in manifest.conditional_parts}
    return [
        f"the facet {facet.facet_slug} is in force, and no standard module in force has a conditional part for it"
        for facet in in_force
        if facet.facet_slug not in handled
    ]


def unapplied_statements(manifest: ModuleManifest, files: Mapping[str, str], in_force: Mapping[str, str | None]) -> dict[str, str]:
    """The statement words a module defines only in conditional parts that do not apply, each with its part's facet."""
    applied = set(applied_paths(manifest, files, in_force))
    defined_applied = read_statements(manifest.module_slug, {path: files[path] for path in applied}).defined
    unapplied: dict[str, str] = {}
    for path in sorted(set(files) - applied):
        location = part_location(path)
        if location is None:
            continue
        for words in read_statements(manifest.module_slug, {path: files[path]}).defined:
            if words not in defined_applied:
                unapplied.setdefault(words, location.facet_slug)
    return unapplied


def _part_only_statements(manifest: ModuleManifest, files: Mapping[str, str]) -> dict[str, str]:
    """The statement words a module defines in conditional parts and not in its core, each with its part's facet."""
    core = read_statements(manifest.module_slug, {path: text for path, text in files.items() if is_core_path(path)}).defined
    found: dict[str, str] = {}
    for path in sorted(files):
        location = part_location(path)
        if location is not None:
            for words in read_statements(manifest.module_slug, {path: files[path]}).defined:
                if words not in core:
                    found.setdefault(words, location.facet_slug)
    return found


def core_citation_problems(modules: Sequence[tuple[ModuleManifest, Mapping[str, str]]]) -> list[str]:
    """Every citation in a standard module's core of a statement that the cited module (in `modules`) defines only in a
    conditional part: a core stands alone, so it cites only core statements, whatever facets are in force."""
    part_only = {manifest.module_slug: _part_only_statements(manifest, files) for manifest, files in modules}
    problems = []
    for manifest, files in sorted(modules, key=lambda module: module[0].module_slug):
        core = read_statements(manifest.module_slug, {path: text for path, text in files.items() if is_core_path(path)})
        for citation in sorted(set(core.citations), key=lambda citation: (citation.identifier, citation.path)):
            facet = part_only.get(citation.module_slug, {}).get(citation.words)
            if facet is not None:
                problems.append(
                    f"{manifest.module_slug}'s core cites {citation.identifier} ({citation.path}), which {citation.module_slug} defines "
                    f"only in a conditional part for the facet {facet}; a core cites only core statements"
                )
    return problems
