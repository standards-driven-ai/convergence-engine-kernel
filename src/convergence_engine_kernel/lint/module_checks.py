"""Checks on the standard modules a repository holds, where they are written, and where a record inside a standard module sits.

A standard module is wherever its `module.yaml` is, at any depth. Lint finds every one, checks its manifest, that its directory
is named for its slug, that it holds what it says it provides, that its record-kinds declaration keeps the header rules,
and that no UUID or slug is used by two standard modules and no standard module sits inside another (MODULE_MANIFEST); that no ring of
requirements forms among them (MODULE_REQUIRES), with each one's depth and closure size as a notice (MODULE_DEPTH); that
each cites statements only of itself or a standard module it requires directly, and that those resolve (STATEMENT_CITATION); and,
where the repository sets `module_placement_root`, that its classifications are registered and place it (MODULE_CLASSIFICATION).
"""

import re
from collections.abc import Callable, Mapping
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.declarations import check_declaration, declared_template_problems
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.markdown import lines_outside_fences
from convergence_engine_kernel.modules.bundles import BUNDLE_FILE, bundle_problems, parse_bundle
from convergence_engine_kernel.modules.manifest import DOMAIN_KEY, MANIFEST_FILE, ModuleManifest, manifest_problems, parse_manifest
from convergence_engine_kernel.modules.requirements import reaches, requirement_rings
from convergence_engine_kernel.modules.statements import read_statements
from convergence_engine_kernel.record_kinds import read_declaration
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

DOMAIN_REGISTRY = "registries/domains.md"
RESULT_KIND_DIRECTORY = "result-kind"
GENERAL_DIRECTORY = "general"
_REGISTRY_CITATION = re.compile(r"^`registry:([a-z0-9]+(?:-[a-z0-9]+)*)`$")


def module_roots(paths: frozenset[str]) -> tuple[str, ...]:
    """The directories holding a `module.yaml`, deepest first."""
    roots = {str(PurePosixPath(path).parent) for path in paths if PurePosixPath(path).name == MANIFEST_FILE and "/" in path}
    return tuple(sorted(roots, key=lambda root: (-root.count("/"), root)))


def module_root_of(relative: str, roots: tuple[str, ...]) -> str | None:
    """The standard module a path sits in; roots are deepest first, so a nested standard module would win."""
    return next((root for root in roots if relative.startswith(root + "/")), None)


def _declaration_findings(
    root: str, path: str, read_text: Callable[[str], str], exists: Callable[[str], bool], kernel_kinds: list[dict[str, Any]]
) -> list[Finding]:
    """A standard module's declaration meets the header rules and the standard for a specialized kind, and each kind's template,
    a path inside the standard module, matches it (KIND_TEMPLATE)."""
    try:
        raw = read_declaration(read_text(path), path)
    except MalformedRecord as error:
        return [Finding("EXTENSION_DECLARATION", path, str(error))]
    problems = check_declaration(raw, kernel_kinds, specialized=True)
    if problems:
        return [Finding(problem.check_id, path, problem.message) for problem in problems]

    def read_template(template: str) -> str | None:
        return read_text(f"{root}/{template}") if exists(f"{root}/{template}") else None

    return [Finding("KIND_TEMPLATE", path, message) for message in declared_template_problems(raw, read_template)]


def check_module(
    root: str,
    read_text: Callable[[str], str],
    exists: Callable[[str], bool],
    standings: frozenset[str],
    kernel_kinds: list[dict[str, Any]],
) -> tuple[list[Finding], ModuleManifest | None]:
    """The findings on one standard module, and its manifest when it is in shape."""
    manifest_path = f"{root}/{MANIFEST_FILE}"
    try:
        raw = load_yaml(read_text(manifest_path))
    except YAMLError as error:
        return [Finding("MODULE_MANIFEST", manifest_path, f"does not parse: {str(error).splitlines()[0]}")], None
    problems = manifest_problems(raw, standings)
    if problems:
        return [Finding("MODULE_MANIFEST", manifest_path, problem) for problem in problems], None
    manifest = parse_manifest(raw)
    findings: list[Finding] = []
    if PurePosixPath(root).name != manifest.module_slug:
        findings.append(
            Finding("MODULE_MANIFEST", manifest_path, f"a standard module's directory is named for its slug, {manifest.module_slug}")
        )
    for provided in manifest.provided_paths():
        if not exists(f"{root}/{provided}"):
            findings.append(Finding("MODULE_MANIFEST", manifest_path, f"provides {provided}, which the standard module does not hold"))
    if manifest.record_kinds is not None and exists(f"{root}/{manifest.record_kinds}"):
        declaration_path = f"{root}/{manifest.record_kinds}"
        findings.extend(_declaration_findings(root, declaration_path, read_text, exists, kernel_kinds))
    return findings, manifest


def check_modules_together(identities: dict[str, tuple[str, str]], roots: tuple[str, ...]) -> list[Finding]:
    """No UUID or slug names two standard modules, and no standard module sits inside another."""
    findings: list[Finding] = []
    for position, key in ((0, "UUID"), (1, "slug")):
        holders: dict[str, list[str]] = {}
        for root, identity in sorted(identities.items()):
            holders.setdefault(identity[position], []).append(root)
        findings.extend(
            Finding(
                "MODULE_MANIFEST", f"{held[0]}/{MANIFEST_FILE}", f"the standard module {key} {value} is also used by {', '.join(held[1:])}"
            )
            for value, held in sorted(holders.items())
            if len(held) > 1
        )
    for root in roots:
        outer = module_root_of(root, roots)
        if outer is not None:
            findings.append(
                Finding("MODULE_MANIFEST", f"{root}/{MANIFEST_FILE}", f"a standard module does not sit inside another ({outer})")
            )
    return findings


def check_bundles(paths: frozenset[str], read_text: Callable[[str], str], standings: frozenset[str]) -> list[Finding]:
    """Every `bundle.yaml` the repository holds: its shape, its directory named for its slug, and no UUID or slug used
    by two bundles (BUNDLE_MANIFEST). Whether its standard modules resolve and keep the slot rules together is checked when a
    selection names it, by `engine-module lock`."""
    findings: list[Finding] = []
    holders: dict[tuple[int, str], list[str]] = {}
    for path in sorted(path for path in paths if PurePosixPath(path).name == BUNDLE_FILE and "/" in path):
        try:
            raw = load_yaml(read_text(path))
        except YAMLError as error:
            findings.append(Finding("BUNDLE_MANIFEST", path, f"does not parse: {str(error).splitlines()[0]}"))
            continue
        problems = bundle_problems(raw, standings)
        if problems:
            findings.extend(Finding("BUNDLE_MANIFEST", path, problem) for problem in problems)
            continue
        bundle = parse_bundle(raw)
        if PurePosixPath(path).parent.name != bundle.bundle_slug:
            findings.append(Finding("BUNDLE_MANIFEST", path, f"a bundle's directory is named for its slug, {bundle.bundle_slug}"))
        holders.setdefault((0, bundle.bundle_uuid), []).append(path)
        holders.setdefault((1, bundle.bundle_slug), []).append(path)
    for (position, value), held in sorted(holders.items()):
        if len(held) > 1:
            key = ("UUID", "slug")[position]
            findings.append(Finding("BUNDLE_MANIFEST", held[0], f"the bundle {key} {value} is also used by {', '.join(held[1:])}"))
    return findings


def _manifest_path(root: str) -> str:
    return f"{root}/{MANIFEST_FILE}"


def check_held_requirements(held: Mapping[str, ModuleManifest]) -> list[Finding]:
    """No ring of requirements among the standard modules a repository holds (MODULE_REQUIRES), and each standard module's depth and
    closure size, reported as a notice (MODULE_DEPTH). Depth is reported, never capped."""
    root_of = {manifest.module_uuid: root for root, manifest in held.items()}
    manifests = list(held.values())
    rings = requirement_rings(manifests)
    if rings:
        first = min(held, key=lambda root: held[root].module_slug)
        return [Finding("MODULE_REQUIRES", _manifest_path(first), ring) for ring in rings]
    return [
        Finding("MODULE_DEPTH", _manifest_path(root_of[uuid]), f"depth {reach.depth}, bringing in {reach.closure_size} standard module(s)")
        for uuid, reach in sorted(reaches(manifests).items(), key=lambda item: root_of[item[0]])
        if reach.closure_size
    ]


def check_held_statements(held: Mapping[str, ModuleManifest], markdown: Mapping[str, Mapping[str, str]]) -> list[Finding]:
    """Each standard module the repository holds cites statements only of itself or of a standard module it requires directly; a cited
    statement of a standard module held here is defined and not retired; no statement is defined twice, and none both defined and
    retired (STATEMENT_CITATION)."""
    statements = {root: read_statements(manifest.module_slug, markdown.get(root, {})) for root, manifest in held.items()}
    by_slug = {manifest.module_slug: root for root, manifest in held.items()}
    findings: list[Finding] = []
    for root, manifest in sorted(held.items()):
        own = statements[root]
        retired = frozenset(manifest.retired_statements)
        findings += [
            Finding("STATEMENT_CITATION", f"{root}/{MANIFEST_FILE}", f"{manifest.module_slug}#{words} is defined twice")
            for words in own.defined_twice
        ]
        findings += [
            Finding("STATEMENT_CITATION", f"{root}/{MANIFEST_FILE}", f"{manifest.module_slug}#{words} is retired but still defined")
            for words in sorted(retired & set(own.defined))
        ]
        reachable = {manifest.module_slug} | {required.module_slug for required in manifest.requires}
        for citation in sorted(set(own.citations), key=lambda citation: (citation.path, citation.identifier)):
            path = f"{root}/{citation.path}"
            if citation.module_slug not in reachable:
                findings.append(
                    Finding(
                        "STATEMENT_CITATION",
                        path,
                        f"cites {citation.identifier}; a part cites only its own standard module or one it requires directly",
                    )
                )
                continue
            cited_root = by_slug.get(citation.module_slug)
            if cited_root is None:
                continue  # a standard module published elsewhere: the lock that selects both checks it
            if citation.words in held[cited_root].retired_statements:
                findings.append(Finding("STATEMENT_CITATION", path, f"cites {citation.identifier}, which is retired"))
            elif citation.words not in statements[cited_root].defined:
                findings.append(
                    Finding("STATEMENT_CITATION", path, f"cites {citation.identifier}, which {citation.module_slug} does not define")
                )
    return findings


def _registry_rows(text: str) -> list[list[str]]:
    """The cells of each table row whose first cell is a backticked value."""
    rows = []
    for line in lines_outside_fences(split_front_matter(text).body):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if cells and len(cells[0]) > 2 and cells[0].startswith("`") and cells[0].endswith("`"):
            rows.append(cells)
    return rows


def _domain_registry(read_text: Callable[[str], str], paths: frozenset[str]) -> tuple[dict[str, tuple[str, frozenset[str]]], list[Finding]]:
    """Each registered domain's sub-classification and its values: `| \\`domain\\` | \\`sub-classification\\` |
    \\`registry:slug\\` | definition | membership test |`, the values in `registries/{slug}.md`."""
    if DOMAIN_REGISTRY not in paths:
        return {}, [
            Finding(
                "MODULE_CLASSIFICATION",
                DOMAIN_REGISTRY,
                "standard module placement is checked against the domain registry, which is missing",
            )
        ]
    domains: dict[str, tuple[str, frozenset[str]]] = {}
    findings = []
    for cells in _registry_rows(read_text(DOMAIN_REGISTRY)):
        domain = cells[0].strip("`")
        registry = _REGISTRY_CITATION.match(cells[2]) if len(cells) == 5 else None
        if registry is None or not all(cells) or not cells[1].startswith("`"):
            findings.append(
                Finding(
                    "MODULE_CLASSIFICATION",
                    DOMAIN_REGISTRY,
                    f"the row for {domain} holds the domain, its sub-classification, the `registry:` of its values, "
                    "a definition and a membership test",
                )
            )
            continue
        values_path = f"registries/{registry.group(1)}.md"
        if values_path not in paths:
            findings.append(Finding("MODULE_CLASSIFICATION", DOMAIN_REGISTRY, f"{domain}'s values are in {values_path}, which is missing"))
            continue
        domains[domain] = (cells[1].strip("`"), frozenset(cells[0].strip("`") for cells in _registry_rows(read_text(values_path))))
    return domains, findings


def _placed(parts: list[str], expected: list[str]) -> bool:
    """Whether a standard module's directory parts are the expected names in order, each after the first optionally preceded by
    single-letter directories spelling its first letters (a directory split past 100 entries, one letter at a time)."""
    position = 0
    for index, name in enumerate(expected):
        if index > 0:
            letter = 0
            while position < len(parts) and parts[position] != name and letter < len(name) and parts[position] == name[letter]:
                position += 1
                letter += 1
        if position >= len(parts) or parts[position] != name:
            return False
        position += 1
    return position == len(parts)


def _expected_places(manifest: ModuleManifest) -> list[list[str]]:
    if manifest.defines_result_kind is not None:
        return [[RESULT_KIND_DIRECTORY, manifest.module_slug]]
    if not manifest.domains:
        return [[GENERAL_DIRECTORY, manifest.module_slug]]
    variants = sorted(manifest.variants)
    middle = variants[0] if len(variants) == 1 else GENERAL_DIRECTORY
    return [[domain, middle, manifest.module_slug] for domain in manifest.domains]


def check_classifications(
    held: Mapping[str, ModuleManifest], placement_root: str, read_text: Callable[[str], str], paths: frozenset[str]
) -> list[Finding]:
    """Each standard module's classification values are registered, and its directory follows them (MODULE_CLASSIFICATION):
    `result-kind/` for a standard module that defines a result kind; else `{domain}/{variant}/` for one domain in its set and
    its one variant, or `{domain}/general/` with several or none; else `general/`, meaning it holds in every line of
    work."""
    domains, findings = _domain_registry(read_text, paths)
    for root, manifest in sorted(held.items()):
        where = _manifest_path(root)
        for domain in manifest.domains:
            if domain not in domains:
                findings.append(Finding("MODULE_CLASSIFICATION", where, f"the domain {domain} is not in {DOMAIN_REGISTRY}"))
        allowed = {domains[domain][0]: domains[domain][1] for domain in manifest.domains if domain in domains}
        for key, values in manifest.classifications:
            if key == DOMAIN_KEY:
                continue
            if key not in allowed:
                findings.append(Finding("MODULE_CLASSIFICATION", where, f"{key} is the sub-classification of none of its domains"))
                continue
            findings += [
                Finding("MODULE_CLASSIFICATION", where, f"{value} is not a registered {key}")
                for value in values
                if value not in allowed[key]
            ]
        if not root.startswith(placement_root + "/"):
            findings.append(Finding("MODULE_CLASSIFICATION", where, f"a classified standard module sits under {placement_root}/"))
            continue
        parts = root.removeprefix(placement_root + "/").split("/")
        places = _expected_places(manifest)
        if not any(_placed(parts, place) for place in places):
            expected = " or ".join(f"{placement_root}/{'/'.join(place)}" for place in places)
            findings.append(Finding("MODULE_CLASSIFICATION", where, f"its classifications place it at {expected}"))
    return findings
