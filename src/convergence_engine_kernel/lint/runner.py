"""Linting one repository: reads each file once and applies every check."""

import os
import re
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from functools import cache
from importlib import metadata
from pathlib import Path, PurePosixPath
from typing import Any

from convergence_engine_kernel.configuration import read_configuration
from convergence_engine_kernel.configuration.keys import kernel_configuration_keys
from convergence_engine_kernel.configuration.old_layout import holds_old_layout
from convergence_engine_kernel.configuration.resolution import (
    CONFIGURATION_DIRECTORY,
    Configuration,
    ResolvedSetting,
    configuration_file_place,
    file_problems,
    group_override_warnings,
    value_problems,
)
from convergence_engine_kernel.configuration.sources import WorkspaceReader, kernel_defaults_by_section, machine_workspace_reader
from convergence_engine_kernel.declarations import WORKSPACE_REPOSITORIES, check_declaration, declared_template_problems, structure_fields
from convergence_engine_kernel.errors import KernelDataMissing, MalformedRecord
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.grants.model import CONDITION_KEYS, COVERED_AS_KEYS, STATEMENT_KEYS, WITHIN_KEYS
from convergence_engine_kernel.grants.workspaces import (
    WORKSPACE_IDENTITY_FILE,
    is_group_workspace,
    is_workspace,
    workspace_identity_problems,
)
from convergence_engine_kernel.harness.definitions import SKILL_DEFINITIONS
from convergence_engine_kernel.kernel_data import KERNEL_DISTRIBUTION, kernel_data_root, read_vocabulary
from convergence_engine_kernel.lint.change_checks import check_change_coverage, check_change_sign_offs
from convergence_engine_kernel.lint.changes import (
    DeletedFile,
    changed_paths,
    deleted_files,
    deleted_texts,
    tracked_paths,
    union_merged_paths,
    untracked_paths,
)
from convergence_engine_kernel.lint.checks import RecordSummary, check_engine_identity, check_record, check_run_log
from convergence_engine_kernel.lint.citation_graph_checks import RelationContext, check_former_names, check_relations_in_prose
from convergence_engine_kernel.lint.config import ENGINE_LINT_SETTINGS, LINT_SECTION, LintConfig, read_config
from convergence_engine_kernel.lint.configuration_checks import (
    CONFIGURATION_KEYS_REGISTRY,
    check_configuration_described,
    check_registry_descriptions,
    parse_key_descriptions,
)
from convergence_engine_kernel.lint.conflict_markers import check_conflict_markers
from convergence_engine_kernel.lint.exception_checks import apply_waivers, check_assumption_gates, read_waivers
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.grant_checks import check_members_and_grants
from convergence_engine_kernel.lint.module_checks import (
    check_bundles,
    check_classifications,
    check_conditional_part_files,
    check_facet_registry,
    check_held_facets,
    check_held_requirements,
    check_held_statements,
    check_module,
    check_modules_together,
    module_root_of,
    module_roots,
)
from convergence_engine_kernel.lint.owned_file_checks import check_owned_files_in_folder, owned_file_paths
from convergence_engine_kernel.lint.principle_checks import (
    check_decision_principles,
    check_ended_principles,
    check_tension_pairs,
    check_undeclared_tensions,
)
from convergence_engine_kernel.lint.read_point_checks import (
    check_read_points,
    declarations_in_tree,
    has_read_points,
    unchecked_findings,
)
from convergence_engine_kernel.lint.relationship_checks import check_relationships
from convergence_engine_kernel.lint.repository_checks import (
    check_draft_after_ratification,
    check_index_registry,
    check_references,
    check_standards_backed,
    check_unique_slugs,
    check_unique_uuids,
    checked_references,
    parse_index_registry,
    records_by_uuid,
)
from convergence_engine_kernel.lint.table_checks import table_order_problems
from convergence_engine_kernel.lint.term_checks import check_overridden_phrases, check_overrides, declared_overrides, overridable_terms
from convergence_engine_kernel.lint.text_checks import (
    CitationIndex,
    build_citation_index,
    build_slug_index,
    check_bare_slugs,
    check_dates_beside_references,
    check_forbidden_terms,
    check_links,
    check_prose_citations,
    check_secrets,
    check_stale_pending,
)
from convergence_engine_kernel.lint.workspace_path_checks import check_workspace_paths
from convergence_engine_kernel.markdown import all_headings, table_values
from convergence_engine_kernel.migrations.steps import MIGRATE_COMMAND, migrated_paths, pending_steps
from convergence_engine_kernel.modules.cache import CACHE_DIRECTORY
from convergence_engine_kernel.modules.facets import (
    CONDITIONAL_PARTS_DIRECTORY,
    FACET_REGISTRY,
    facet_registry_problems,
    part_location,
)
from convergence_engine_kernel.modules.held import held_check_ids, held_procedures, held_providers, manifest_paths_in
from convergence_engine_kernel.modules.loading import LoadedModule, LoadedModules, load_selected_modules, module_standings, no_modules
from convergence_engine_kernel.modules.manifest import (
    MANIFEST_FILE,
    CheckProviderDeclaration,
    ModuleManifest,
    manifest_problems,
    parse_manifest,
)
from convergence_engine_kernel.modules.projects import project_directories, project_of
from convergence_engine_kernel.modules.providers import run_provider
from convergence_engine_kernel.procedures.operations import procedure_set_problems
from convergence_engine_kernel.procedures.store import load_procedure_set
from convergence_engine_kernel.record_kinds import (
    DECLARATION_FILE,
    RUN_LOG_DIRECTORY,
    RecordKinds,
    kernel_declared_kinds,
    kernel_kinds,
    kinds_with_extensions,
    read_declaration,
    referenceable_uuid_versions,
)
from convergence_engine_kernel.review.reviewers import SKILL_PATH as REVIEW_BATTERY_SKILL
from convergence_engine_kernel.review.sign_off import CHANGE_SIGNER
from convergence_engine_kernel.versions import store as version_store
from convergence_engine_kernel.versions.change_records import change_declaration, is_change_record_path
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import refresh as refresh_version_index
from convergence_engine_kernel.vocabularies import CAPABILITIES_VOCABULARY, UNDECLARED_VOCABULARIES, Vocabularies, kernel_vocabularies
from convergence_engine_kernel.vocabulary_extensions import EXTENSIBLE_VOCABULARIES, VocabularyAddition, merged_vocabulary
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

DECISION_REGISTRY = "decisions/registry.md"
# Claude Code's own files keep Claude Code's formats; the record rules never apply to them, wherever they sit.
CLAUDE_CODE_DIRECTORY = ".claude"
CLAUDE_CODE_FILE_NAMES = frozenset({"CLAUDE.md", "CLAUDE.local.md"})
SECTION_SIGN = "§"  # separates a path from a heading in it


def is_claude_code_file(relative: PurePosixPath) -> bool:
    return CLAUDE_CODE_DIRECTORY in relative.parts or relative.name in CLAUDE_CODE_FILE_NAMES


# Vocabularies lint reads that no kind's field names: the run log's battery modes and those a grant's statements use.


def _module_vocabulary(slug: str, modules: LoadedModules) -> frozenset[str] | None:
    holders = [module for module in modules.modules if (module.directory / "registries" / f"{slug}.md").is_file()]
    if len(holders) > 1:
        raise MalformedRecord(
            f"registry:{slug} is defined by several selected modules: {', '.join(m.manifest.module_slug for m in holders)}"
        )
    if not holders:
        return None
    values = table_values(split_front_matter((holders[0].directory / "registries" / f"{slug}.md").read_text(encoding="utf-8")).body)
    if not values:
        raise MalformedRecord(f"registry:{slug} in standard module {holders[0].manifest.module_slug} lists no values")
    return frozenset(values)


def _extended_by_modules(slug: str, modules: LoadedModules) -> frozenset[str]:
    """An extensible vocabulary: the kernel's values and every selected standard module's, each declared once."""
    additions = [VocabularyAddition("the kernel", read_vocabulary(slug))]
    for module in modules.modules:
        path = module.directory / "registries" / f"{slug}.md"
        if path.is_file():
            values = frozenset(table_values(split_front_matter(path.read_text(encoding="utf-8")).body))
            additions.append(VocabularyAddition(f"standard module {module.manifest.module_slug}", values))
    values, problems = merged_vocabulary(slug, additions)
    if problems:
        raise MalformedRecord("; ".join(problem.message for problem in problems))
    return values


def _own_vocabulary_paths(slug: str, own_roots: Sequence[Path]) -> list[Path]:
    """The repository's own `registries/{slug}.md` (a project's, then the root's); none in the kernel's own repository,
    whose registries are the kernel's vocabularies."""
    kernel_root = kernel_data_root().resolve()
    return [
        root / "registries" / f"{slug}.md"
        for root in own_roots
        if root.resolve() != kernel_root and (root / "registries" / f"{slug}.md").is_file()
    ]


def _own_vocabulary(slug: str, paths: list[Path]) -> frozenset[str]:
    values = table_values(split_front_matter(paths[0].read_text(encoding="utf-8")).body)
    if not values:
        raise MalformedRecord(f"registry:{slug} in {paths[0]} lists no values")
    return frozenset(values)


def known_capabilities(modules: LoadedModules) -> frozenset[str]:
    """The capabilities a grant may name bare where `modules` are selected: the kernel's (registry:capabilities) and those the
    selected standard modules' kinds are signed by."""
    return read_vocabulary(CAPABILITIES_VOCABULARY) | modules.signing_capabilities


def vocabularies_for(modules: LoadedModules, own_roots: Sequence[Path] = ()) -> Vocabularies:
    """Every vocabulary the kinds name: the kernel's own, then a selected standard module's `registries/{slug}.md`, then the
    repository's own (`own_roots`, nearest first), so a repository's own kind can use a vocabulary it holds. A
    vocabulary has one declarer: the repository's own registry of a slug the kernel or a standard module declares stops lint.
    For an extensible vocabulary, the kernel's values and every selected standard module's together (the repository's own
    additions are read by lint with its records). The capabilities are the kernel's and those the selected standard modules'
    kinds are signed by (`signed_by`), so a grant here may name them bare (guideline:members-and-grants § Grants)."""
    slugs = {field.vocabulary for kind in modules.kinds.kinds for field in kind.fields if field.vocabulary} | set(UNDECLARED_VOCABULARIES)
    found: dict[str, frozenset[str]] = {}
    for slug in sorted(slugs):
        if slug in EXTENSIBLE_VOCABULARIES:
            found[slug] = _extended_by_modules(slug, modules)
            continue
        if slug == CAPABILITIES_VOCABULARY:
            found[slug] = known_capabilities(modules)
            continue
        own = _own_vocabulary_paths(slug, own_roots)
        try:
            values: frozenset[str] | None = read_vocabulary(slug)
            declarer = "the kernel"
        except KernelDataMissing:
            values = _module_vocabulary(slug, modules)
            declarer = "a selected standard module"
            if values is None and not own:
                raise
        if values is not None and own and slug in _vocabularies_named_by_kinds(modules.kinds):
            raise MalformedRecord(
                f"registry:{slug} is declared by {declarer} and again by the repository ({own[0]}); a vocabulary has one declarer"
            )
        found[slug] = values if values is not None else _own_vocabulary(slug, own)
    return Vocabularies(found)


def _vocabularies_named_by_kinds(kinds: RecordKinds) -> frozenset[str]:
    return frozenset(field.vocabulary for kind in kinds.kinds for field in kind.fields if field.vocabulary)


@dataclass(frozen=True)
class RepositoryFiles:
    """Every file lint may read, relative to the root."""

    root: Path
    paths: frozenset[str]

    def text(self, relative: str) -> str:
        return (self.root / relative).read_text(encoding="utf-8", errors="replace")

    def exists(self, relative: str) -> bool:
        return relative in self.paths or (self.root / relative).exists()


def _walk(root: Path, excluded_dirs: tuple[str, ...]) -> frozenset[str]:
    found: set[str] = set()
    excluded = {*excluded_dirs, CACHE_DIRECTORY}  # the standard module cache is never the repository's own content
    for directory, subdirectories, file_names in os.walk(root):
        subdirectories[:] = [name for name in subdirectories if name not in excluded]
        relative_directory = os.path.relpath(directory, root)
        prefix = "" if relative_directory == "." else relative_directory.replace(os.sep, "/") + "/"
        found.update(prefix + name for name in file_names)
    return frozenset(found)


def _in_dirs(relative: str, directories: tuple[str, ...]) -> bool:
    return any(relative.startswith(directory.rstrip("/") + "/") for directory in directories)


def _check_records(
    files: RepositoryFiles,
    texts: dict[str, str],
    config: LintConfig,
    kinds: RecordKinds,
    vocabularies: Vocabularies,
    changed: frozenset[str] | None,
) -> tuple[list[Finding], list[RecordSummary]]:
    findings: list[Finding] = []
    summaries: list[RecordSummary] = []
    versions = referenceable_uuid_versions(kinds)
    governed = sorted(
        path
        for path in files.paths
        if path.endswith(".md") and _in_dirs(path, config.governed_dirs) and not is_claude_code_file(PurePosixPath(path))
    )
    roots = module_roots(files.paths)
    for relative in governed:
        module_root = module_root_of(relative, roots)
        if module_root is not None:
            # Inside a standard module, only a file at a record home (relative to the standard module) is a record; the rest is its content.
            within = PurePosixPath(relative).relative_to(module_root)
            located = kinds.locate(within, expected_scope=PurePosixPath(module_root).name)
        else:
            within = PurePosixPath(relative)
            located = kinds.locate(within)
        if located is None:
            outside = kinds.left_outside_month_folders(within)
            if outside is not None:
                findings.append(
                    Finding(
                        "MONTH_FOLDER",
                        relative,
                        f"a {outside.name} sits in {{YYYY}}/{{MM}} folders by its date; {MIGRATE_COMMAND} moves it",
                    )
                )
            elif module_root is None and PurePosixPath(relative).name != "README.md":
                findings.append(Finding("UNRECOGNIZED_RECORD", relative, "not a record kind the kernel knows in this place"))
            continue
        text = texts[relative] if relative in texts else files.text(relative)
        result = check_record(relative, located, text, vocabularies, versions, check_title=changed is None or relative in changed)
        findings.extend(result.findings)
        if result.summary is not None:
            summaries.append(result.summary)
    return findings, summaries


def _check_kind_repository(files: RepositoryFiles, config: LintConfig, kinds: RecordKinds) -> list[Finding]:
    """A kind declared for workspaces (`repository: workspace` or `group`) has records only in a workspace, a repository
    whose `lint.workspace_identity_file` names its identity file; anywhere else, wherever the file sits, it is refused
    (KIND_REPOSITORY), so a workspace's records, personal data among them, never pass in an engine or the kernel."""
    if config.is_workspace:
        return []
    roots = module_roots(files.paths)
    findings = []
    for relative in sorted(path for path in files.paths if path.endswith(".md")):
        module_root = module_root_of(relative, roots)
        if module_root is not None:
            within = PurePosixPath(relative).relative_to(module_root)
            located = kinds.locate(within, expected_scope=PurePosixPath(module_root).name)
        else:
            located = kinds.locate(PurePosixPath(relative))
        if located is None or located.kind.repository not in WORKSPACE_REPOSITORIES:
            continue
        findings.append(
            Finding(
                "KIND_REPOSITORY",
                relative,
                f"a {located.kind.name} is held only in a workspace (repository: {located.kind.repository}), and this "
                "repository is not one (lint.workspace_identity_file is not set)",
            )
        )
    return findings


def _check_content_kinds(files: RepositoryFiles, config: LintConfig, kinds: RecordKinds, owned_paths: frozenset[str]) -> list[Finding]:
    """Content is recorded in a registered record kind, from its template (CONTENT_OUTSIDE_KINDS). Every Markdown file
    outside the governed directories (where UNRECOGNIZED_RECORD applies) is a record at its kind's home, a navigation
    `README.md`, a template (`*.template.md`), part of a standard module, Claude Code's own, under a directory whose name starts
    with a dot, listed in `content_exempt_paths`, or a file a record owns (`owned_paths`); anything else is free-form content."""
    roots = module_roots(files.paths)
    findings = []
    for relative in sorted(path for path in files.paths if path.endswith(".md")):
        path = PurePosixPath(relative)
        if (
            _in_dirs(relative, config.governed_dirs)
            or path.name == "README.md"
            or path.name.endswith(".template.md")
            or is_claude_code_file(path)
            or any(part.startswith(".") for part in path.parts[:-1])
            or module_root_of(relative, roots) is not None
            or path.parts[0] == CONDITIONAL_PARTS_DIRECTORY
            or relative in config.content_exempt_paths
            or relative in owned_paths
            or _in_dirs(relative, config.content_exempt_paths)
            or kinds.locate(path) is not None
        ):
            continue
        findings.append(
            Finding(
                "CONTENT_OUTSIDE_KINDS",
                relative,
                "free-form content; record it as a registered record kind, from that kind's template "
                "(artifact-types/registry.md § Content Uses the Record Kinds)",
            )
        )
    return findings


@cache
def installed_kernel_records(kernel_root: Path) -> tuple[RecordSummary, ...]:
    """The pinned kernel's own records, which a repository's references and relationships may name by UUID."""
    kinds = kernel_kinds()
    vocabularies = kernel_vocabularies(kinds)
    versions = referenceable_uuid_versions(kinds)
    summaries = []
    # A record sits one directory down, two where its home names a directory after a field (a pattern's type), or three in
    # month folders (a Decision).
    for path in sorted([*kernel_root.glob("*/*.md"), *kernel_root.glob("*/*/*.md"), *kernel_root.glob("*/*/*/*.md")]):
        relative = path.relative_to(kernel_root).as_posix()
        located = kinds.locate(PurePosixPath(relative))
        if located is not None:
            summary = check_record(relative, located, path.read_text(encoding="utf-8"), vocabularies, versions).summary
            if summary is not None:
                summaries.append(summary)
    return tuple(summaries)


def module_records(module: LoadedModule, kinds: RecordKinds, vocabularies: Vocabularies) -> list[RecordSummary]:
    """A selected standard module's own records, which a repository's references and relationships may name by UUID."""
    versions = referenceable_uuid_versions(kinds)
    summaries = []
    for path in sorted(module.directory.rglob("*.md")):
        relative = path.relative_to(module.directory).as_posix()
        located = kinds.locate(PurePosixPath(relative), expected_scope=module.manifest.module_slug)
        if located is not None:
            label = f"{module.manifest.module_slug}@{module.locked.commit[:12]}/{relative}"
            summary = check_record(label, located, path.read_text(encoding="utf-8"), vocabularies, versions).summary
            if summary is not None:
                summaries.append(replace(summary, selected_module_slug=module.manifest.module_slug))
    return summaries


def _installed_records(root: Path, modules: LoadedModules, vocabularies: Vocabularies) -> list[RecordSummary]:
    kernel_root = kernel_data_root().resolve()
    kernel = [] if kernel_root == root.resolve() else list(installed_kernel_records(kernel_root))
    return kernel + [summary for module in modules.modules for summary in module_records(module, modules.kinds, vocabularies)]


def _held_declarations(files: RepositoryFiles) -> list[tuple[str, str, Any]]:
    """`(module root, declaration path, parsed declaration)` for each standard module the repository holds that declares kinds
    and whose manifest and declaration parse; MODULE_MANIFEST and EXTENSION_DECLARATION report the others."""
    standings = module_standings()
    found = []
    for module_root in sorted(module_roots(files.paths)):
        try:
            raw = load_yaml(files.text(f"{module_root}/{MANIFEST_FILE}"))
        except YAMLError:
            continue
        if manifest_problems(raw, standings):
            continue
        manifest = parse_manifest(raw)
        path = f"{module_root}/{manifest.record_kinds}" if manifest.record_kinds else None
        if path is None or path not in files.paths:
            continue
        try:
            found.append((module_root, path, read_declaration(files.text(path), path)))
        except MalformedRecord:
            continue
    return found


def _with_held_kinds(
    files: RepositoryFiles, modules: LoadedModules, vocabularies: Vocabularies
) -> tuple[RecordKinds, Vocabularies, list[Finding]]:
    """The kinds lint reads records of: the kernel's and the selected standard modules', then those the repository's own standard modules
    declare, so a standard module's parts are linted where they are written. A held standard module's kind that collides with one already
    read is reported (EXTENSION_DECLARATION) and left out; its vocabularies come from that standard module's `registries/`."""
    kinds = modules.kinds
    selected = [(module.declaration_label, module.declaration) for module in modules.modules if module.declaration is not None]
    findings: list[Finding] = []
    values = dict(vocabularies.values)
    kernel_declared = kernel_declared_kinds()
    for module_root, path, declaration in _held_declarations(files):
        if check_declaration(declaration, kernel_declared, specialized=True):
            continue  # MODULE_MANIFEST's checks report what is wrong with it alone
        try:
            extended = kinds_with_extensions([*selected, (path, declaration)])
        except MalformedRecord as error:
            findings.append(Finding("EXTENSION_DECLARATION", path, f"its kinds cannot be read beside those already in force: {error}"))
            continue
        selected.append((path, declaration))
        kinds = extended
        for kind in declaration.get("kinds", []):
            for spec in kind.get("fields", {}).values():
                slug = spec.get("vocabulary") if isinstance(spec, dict) else None
                registry = f"{module_root}/registries/{slug}.md"
                if isinstance(slug, str) and slug not in values and registry in files.paths:
                    values[slug] = frozenset(table_values(split_front_matter(files.text(registry)).body))
    findings += _extend_vocabularies(files, values)
    return kinds, Vocabularies(values), findings


def _extend_vocabularies(files: RepositoryFiles, values: dict[str, frozenset[str]]) -> list[Finding]:
    """Adds to each extensible vocabulary the values the repository's own standard modules and the repository itself declare, in
    `registries/{slug}.md`; a value declared a second time is reported (VOCABULARY_EXTENSION) and the first kept. The
    kernel's own registry is the kernel's values, not an addition."""
    is_kernel = files.root.resolve() == kernel_data_root().resolve()
    findings: list[Finding] = []
    for slug in sorted(EXTENSIBLE_VOCABULARIES):
        registries = [f"{module_root}/registries/{slug}.md" for module_root in module_roots(files.paths)]
        if not is_kernel:
            registries.append(f"registries/{slug}.md")
        additions = [VocabularyAddition("the kernel and the selected standard modules", values.get(slug, frozenset()))]
        additions += [
            VocabularyAddition(path, frozenset(table_values(split_front_matter(files.text(path)).body)))
            for path in registries
            if path in files.paths
        ]
        merged, problems = merged_vocabulary(slug, additions)
        values[slug] = merged
        findings += [Finding("VOCABULARY_EXTENSION", problem.label, problem.message) for problem in problems]
    return findings


def _held_module_standings(files: RepositoryFiles) -> list[tuple[str, str, str]]:
    """Each standard module this repository holds: its directory, its manifest's path and the standing it states; a
    manifest that does not parse or states no standing is left to MODULE_MANIFEST."""
    found = []
    for root in module_roots(files.paths):
        manifest_path = f"{root}/{MANIFEST_FILE}"
        try:
            raw = load_yaml(files.text(manifest_path))
        except YAMLError:
            continue
        if isinstance(raw, dict) and isinstance(raw.get("standing"), str):
            found.append((root, manifest_path, raw["standing"]))
    return found


def _own_facet_instances(files: RepositoryFiles) -> tuple[frozenset[str], list[Finding]]:
    """The facet instances this repository's own `registries/facets.md` defines, and the findings on it (FACET_REGISTRY)."""
    if FACET_REGISTRY not in files.paths:
        return frozenset(), []
    registry, findings = check_facet_registry(FACET_REGISTRY, files.text(FACET_REGISTRY))
    return frozenset(instance.facet_instance_slug for instance in registry.facet_instances), findings


def _check_own_conditional_parts(files: RepositoryFiles, modules: LoadedModules) -> list[Finding]:
    """The repository's own facet registry, and the conditional parts of its own records: each extends a record here and
    is keyed to a facet instance a standard module in force or the repository's own registry defines (FACET_MANIFEST)."""
    own, findings = _own_facet_instances(files)
    findings += check_conditional_part_files("", files.paths, files.text, None)
    defined = set(own) | {instance for module in modules.modules for instance in _module_facet_instances(module)}
    for path in sorted(path for path in files.paths if path.startswith(f"{CONDITIONAL_PARTS_DIRECTORY}/")):
        location = part_location(path)
        if location is not None and location.facet_instance_slug not in defined:
            findings.append(
                Finding(
                    "FACET_MANIFEST",
                    path,
                    f"is keyed to the facet instance {location.facet_instance_slug}, which no standard module in force nor this "
                    f"repository's {FACET_REGISTRY} defines",
                )
            )
    return findings


def _module_facet_instances(module: LoadedModule) -> list[str]:
    registry = module.file(FACET_REGISTRY)
    if not registry.is_file():
        return []
    return [row.facet_instance_slug for row in facet_registry_problems(registry.read_text(encoding="utf-8"))[0].facet_instances]


def _check_modules_held(files: RepositoryFiles, config: LintConfig) -> list[Finding]:
    """Every standard module this repository holds, alone and together (MODULE_MANIFEST)."""
    roots = module_roots(files.paths)
    if not roots:
        return []
    standings = module_standings()
    kernel_declared = kernel_declared_kinds()
    findings: list[Finding] = []
    held: dict[str, ModuleManifest] = {}
    for root in roots:
        found, manifest = check_module(root, files.text, lambda relative: relative in files.paths, standings, kernel_declared)
        findings.extend(found)
        if manifest is not None:
            held[root] = manifest
    identities = {root: (manifest.module_uuid, manifest.module_slug) for root, manifest in held.items()}
    markdown = {
        root: {
            path.removeprefix(root + "/"): files.text(path) for path in files.paths if path.startswith(root + "/") and path.endswith(".md")
        }
        for root in held
    }
    findings += check_modules_together(identities, roots)
    findings += check_held_requirements(held)
    findings += check_held_statements(held, markdown)
    findings += check_held_facets(held, files.text, files.paths, _own_facet_instances(files)[0])
    if config.module_placement_root is not None:
        findings += check_classifications(held, config.module_placement_root, files.text, files.paths)
    return findings


def _run_providers(
    root: Path, config: LintConfig, modules: LoadedModules, files: RepositoryFiles, local: list[RecordSummary]
) -> list[Finding]:
    """The check providers listed under `extensions:`, each over the records of its standard module's kinds: a selected standard module's
    from the cache, a standard module the repository holds from its own tree. One provider slug names one provider."""
    sites: dict[str, list[tuple[Path, frozenset[str], CheckProviderDeclaration]]] = {}
    for slug, (module, provider) in modules.providers().items():
        sites.setdefault(slug, []).append((module.directory, module.kind_names, provider))
    for held in held_providers(root, manifest_paths_in(files.paths), module_standings()):
        sites.setdefault(held.provider.provider_slug, []).append((held.module_directory, held.kind_names, held.provider))
    findings: list[Finding] = []
    for provider_slug in config.extensions:
        if provider_slug not in sites:
            raise MalformedRecord(f"{LINT_SECTION}: extensions lists {provider_slug}, which no selected or held standard module provides")
        if len(sites[provider_slug]) > 1:
            raise MalformedRecord(f"{LINT_SECTION}: the check provider {provider_slug} is offered by more than one standard module")
        ((directory, kind_names, provider),) = sites[provider_slug]
        record_paths = tuple(sorted(summary.path for summary in local if summary.kind_name in kind_names))
        findings.extend(run_provider(directory, provider, root, record_paths))
    return findings


def _check_index_registries(
    files: RepositoryFiles, config: LintConfig, kinds: RecordKinds, summaries: list[RecordSummary]
) -> list[Finding]:
    findings: list[Finding] = []
    for registry_path, kind_name in config.index_registries.items():
        if registry_path not in files.paths:
            findings.append(Finding("REGISTRY_SYNC", registry_path, "the index registry named in the lint configuration is missing"))
            continue
        directory = PurePosixPath(registry_path).parent
        # A kind whose home names a directory after a field (patterns under their type) is listed from below its index.
        present = {
            summary.slug
            for summary in summaries
            if summary.kind_name == kind_name and directory in PurePosixPath(summary.path).parents and summary.path != registry_path
        }
        index = parse_index_registry(registry_path, files.text(registry_path))
        findings.extend(check_index_registry(index, kind_name, kinds[kind_name].cited_as, present))
    return findings


def _structure_reference_problems(files: RepositoryFiles, raw: Any, known_check_ids: frozenset[str]) -> list[str]:
    """Each structure field's `defined_in` names a file here (and a heading in it, after ` § `), and its `checked_by` a
    check that runs here."""
    problems = []
    for kind_name, field_name, defined_in, checked_by in structure_fields(raw["kinds"]):
        where = f"kind {kind_name}, field {field_name}"
        path, _, heading = defined_in.partition(SECTION_SIGN)
        path = path.strip()
        if not files.exists(path):
            problems.append(f"{where}: defined_in names `{path}`, which does not exist")
        elif heading.strip() and heading.strip() not in all_headings(files.text(path)):
            problems.append(f"{where}: defined_in names the heading `{heading.strip()}`, which `{path}` does not hold")
        if checked_by not in known_check_ids:
            problems.append(f"{where}: checked_by names {checked_by}, which is not a check that runs here")
    return problems


def _check_declaration(files: RepositoryFiles, modules: LoadedModules, known_check_ids: frozenset[str]) -> list[Finding]:
    """A repository's own `record-kinds.yaml` keeps the header rules and collides with no kernel or standard module field, and
    each structure field names where its shape is defined and the check that enforces it.

    The kernel's own file is the declaration it reads; any other repository's is checked against the kernel's kinds and
    every other declaration in force here (the selected standard modules', and the root's own for a project)."""
    if DECLARATION_FILE not in files.paths:
        return []
    try:
        raw = read_declaration(files.text(DECLARATION_FILE), DECLARATION_FILE)
    except MalformedRecord as error:
        return [Finding("EXTENSION_DECLARATION", DECLARATION_FILE, str(error))]
    kernel_root = kernel_data_root().resolve()
    existing = []
    if kernel_root != files.root.resolve():
        existing = [*kernel_declared_kinds(), *modules.declared_kinds_besides(files.root / DECLARATION_FILE)]
    problems = check_declaration(raw, existing, specialized=kernel_root != files.root.resolve())
    findings = [Finding(problem.check_id, DECLARATION_FILE, problem.message) for problem in problems]
    if not problems:
        findings += [
            Finding("EXTENSION_DECLARATION", DECLARATION_FILE, message)
            for message in _structure_reference_problems(files, raw, known_check_ids)
        ]
        findings += [
            Finding("KIND_TEMPLATE", DECLARATION_FILE, message)
            for message in declared_template_problems(raw, lambda path: files.text(path) if files.exists(path) else None)
        ]
    return findings


def _check_engine_identity(files: RepositoryFiles, config: LintConfig) -> list[Finding]:
    if config.engine_identity_file is None:
        return []
    if config.engine_identity_file not in files.paths:
        return [Finding("ENGINE_IDENTITY", config.engine_identity_file, "the engine identity file is missing")]
    try:
        identity = load_yaml(files.text(config.engine_identity_file))
    except YAMLError as error:
        return [Finding("ENGINE_IDENTITY", config.engine_identity_file, f"does not parse: {str(error).splitlines()[0]}")]
    return check_engine_identity(config.engine_identity_file, identity)


def _check_configuration_described(files: RepositoryFiles) -> list[Finding]:
    """Every row of the kernel's registry of settings carries a description (in the kernel's own repository), and every key
    a configuration file named by a heading of its own, such as `selected-modules.yaml`, sets is described there. The
    configuration files are checked against the settings' facts (`_check_settings_files`)."""
    kernel_root = kernel_data_root().resolve()
    registry = kernel_root / CONFIGURATION_KEYS_REGISTRY
    if not registry.is_file():
        return [Finding("CONFIGURATION_DESCRIBED", CONFIGURATION_KEYS_REGISTRY, "the kernel's configuration key registry is missing")]
    described = parse_key_descriptions(registry.read_text(encoding="utf-8"))
    findings = check_registry_descriptions(described, CONFIGURATION_KEYS_REGISTRY) if kernel_root == files.root.resolve() else []
    for file_name in described:
        if not file_name.endswith(".yaml") or file_name not in files.paths:
            continue
        try:
            configuration = load_yaml(files.text(file_name))
        except YAMLError:
            continue  # the tool that reads the file reports it
        findings.extend(check_configuration_described(file_name, configuration, described))
    return findings


def _change_signer(root: Path) -> Callable[[str], ResolvedSetting]:
    """Each path's `review.change_signer`, read through the settings once they are asked for."""
    settings: list[Configuration] = []

    def resolve(path: str) -> ResolvedSetting:
        if not settings:
            settings.append(read_configuration(root))
        return settings[0].get(CHANGE_SIGNER, path)

    return resolve


def _check_settings_files(files: RepositoryFiles, config: LintConfig) -> list[Finding]:
    """Every file of every `.engine-configuration/` against the settings the kernel knows: a key it does not describe
    (CONFIGURATION_DESCRIBED); a file out of place, a key set where its layer may not set it, or a value outside its
    values (SETTINGS_FILE); the group's own choice of a key the engines set, or an entry it takes out of a guard list,
    which could break an engine (GROUP_ENGINE_OVERRIDE, a warning). A file of the layout before the configuration directory is
    reported with the command that moves it."""
    keys = kernel_configuration_keys()
    is_group = is_group_workspace(
        holds_workspace_identity=(files.root / WORKSPACE_IDENTITY_FILE).is_file(),
        workspace_identity_file=config.workspace_identity_file,
        members_and_grants_workspace_uuid=config.members_and_grants_workspace_uuid,
    )
    findings = [
        Finding("SETTINGS_FILE", path, f"holds settings in the layout before .engine-configuration/; move them with `{MIGRATE_COMMAND}`")
        for path in holds_old_layout(sorted(files.paths))
    ]
    for path in sorted(files.paths):
        placed = configuration_file_place(path, is_group)
        if placed is None:
            continue
        if isinstance(placed, str):
            findings.append(Finding("SETTINGS_FILE", path, placed))
            continue
        layer, section = placed
        if section not in keys.sections():
            continue  # an engine's own section, which that engine checks against its own registry
        try:
            raw = load_yaml(files.text(path))
        except YAMLError as error:
            findings.append(Finding("SETTINGS_FILE", path, f"does not parse: {str(error).splitlines()[0]}"))
            continue
        for problem in file_problems(keys, raw, section, layer):
            findings.append(Finding("CONFIGURATION_DESCRIBED" if problem.undescribed_key else "SETTINGS_FILE", path, problem.message))
        findings.extend(Finding("SETTINGS_FILE", path, problem) for problem in value_problems(keys, raw, section))
        overrides = group_override_warnings(keys, raw, section, layer, path)
        findings.extend(Finding("GROUP_ENGINE_OVERRIDE", path, warning) for warning in overrides)
    return findings


def _engine_uuid(files: RepositoryFiles, config: LintConfig) -> str | None:
    """This engine's UUID, which a grant may narrow by; None outside an engine or when the identity file is unreadable."""
    if config.engine_identity_file is None or config.engine_identity_file not in files.paths:
        return None
    try:
        identity = load_yaml(files.text(config.engine_identity_file))
    except YAMLError:
        return None
    engine_uuid = identity.get("engine_uuid") if isinstance(identity, dict) else None
    return engine_uuid if isinstance(engine_uuid, str) else None


def _check_workspace_paths(files: RepositoryFiles, config: LintConfig) -> list[Finding]:
    """WORKSPACE_PATH_TRACKED over what git tracks or would commit; nothing outside a git repository."""
    tracked = tracked_paths(files.root)
    if tracked is None:
        return []
    committed = {path for path in [*tracked, *(untracked_paths(files.root) or [])] if (files.root / path).is_file()}
    is_engine = config.engine_identity_file is not None
    engine_names_workspace = ENGINE_LINT_SETTINGS if is_engine and config.members_and_grants_workspace_uuid is not None else None
    # An engine's committed identity file does not make it a workspace: its lint settings say what it is, and the file is
    # reported as tracked where it should not be.
    workspace = is_workspace(
        holds_workspace_identity=WORKSPACE_IDENTITY_FILE in committed and not is_engine,
        workspace_identity_file=config.workspace_identity_file,
    )
    return check_workspace_paths(committed, workspace, files.text, engine_names_workspace)


def _check_workspace_identity(files: RepositoryFiles, config: LintConfig) -> list[Finding]:
    path = config.workspace_identity_file
    if path is None:
        return []
    if path not in files.paths:
        return [Finding("WORKSPACE_IDENTITY", path, "the workspace identity file is missing")]
    try:
        identity = load_yaml(files.text(path))
    except YAMLError as error:
        return [Finding("WORKSPACE_IDENTITY", path, f"does not parse: {str(error).splitlines()[0]}")]
    return [Finding("WORKSPACE_IDENTITY", path, problem) for problem in workspace_identity_problems(identity)]


def _check_signing_capabilities(kinds: RecordKinds, vocabularies: Vocabularies) -> list[Finding]:
    """Every kind the kernel declares is signed under a capability its registry holds. A standard module's kind names, in its
    `signed_by`, the capability it registers, which the kernel's registry does not list."""
    capabilities = vocabularies.of(CAPABILITIES_VOCABULARY)
    kernel_declared = {raw["name"] for raw in kernel_declared_kinds()}
    return [
        Finding(
            "EXTENSION_DECLARATION", DECLARATION_FILE, f"kind {kind.name}: signed_by `{kind.signed_by}` is not in registry:capabilities"
        )
        for kind in kinds.kinds
        if kind.name in kernel_declared and kind.signed_by is not None and kind.signed_by not in capabilities
    ]


def _check_procedures(files: RepositoryFiles, modules: LoadedModules) -> list[Finding]:
    """Every procedure in `procedures/`, every procedure a standard module held here ships, and every run in `procedure-runs/`,
    alone and read together, with the procedures the standard modules in force ship."""
    held = held_procedures(files.root, manifest_paths_in(files.paths), module_standings())
    procedure_set = load_procedure_set(files.root, modules.modules, held)
    return [Finding(problem.check_id, problem.path, problem.message) for problem in procedure_set_problems(procedure_set)]


def _check_run_logs(files: RepositoryFiles, vocabularies: Vocabularies) -> list[Finding]:
    """Every run log in `guard-log/`, and that no two share a UUID."""
    findings: list[Finding] = []
    paths_by_uuid: dict[str, list[str]] = {}
    for relative in sorted(path for path in files.paths if PurePosixPath(path).parent == PurePosixPath(RUN_LOG_DIRECTORY)):
        if not relative.endswith(".yaml"):
            continue
        try:
            record = load_yaml(files.text(relative))
        except YAMLError as error:
            findings.append(Finding("RUN_LOG", relative, f"does not parse: {str(error).splitlines()[0]}"))
            continue
        findings.extend(check_run_log(relative, record, vocabularies))
        if isinstance(record, dict) and isinstance(record.get("run_log_uuid"), str):
            paths_by_uuid.setdefault(record["run_log_uuid"], []).append(relative)
    findings += [
        Finding("UUID_UNIQUE", paths[0], f"the same UUID is used by {', '.join(paths)}")
        for paths in paths_by_uuid.values()
        if len(paths) > 1
    ]
    return findings


def _retired_records(kinds: RecordKinds, deleted: list[DeletedFile], present: frozenset[str]) -> set[tuple[str, str]]:
    """Records retired by deleting their file (a backlog item, once resolved), so citations written before still resolve."""
    retired = set()
    for path in {file.path for file in deleted} - present:
        located = kinds.locate(PurePosixPath(path))
        if located is not None:
            retired.add((located.kind.cited_as, located.expected_slug))
    return retired


def _retired_summaries(
    files: RepositoryFiles, kinds: RecordKinds, vocabularies: Vocabularies, deleted: list[DeletedFile], wanted: frozenset[str]
) -> dict[str, RecordSummary]:
    """Each record retired by deleting its file whose UUID is `wanted`, as its last text in history read it. Every
    deletion of a path is read, since a path may have held more than one record; one `git cat-file --batch` reads them
    all, and only a text whose UUID line names a wanted UUID is parsed."""
    versions = referenceable_uuid_versions(kinds)
    records = []
    for file in deleted:
        located = kinds.locate(PurePosixPath(file.path))
        if file.path.endswith(".md") and file.path not in files.paths and located is not None:
            records.append((file, located))
    texts = deleted_texts(files.root, [file for file, _ in records])
    retired: dict[str, RecordSummary] = {}
    for file, located in records:
        text = texts.get(file)
        uuid_line = None if text is None else re.search(rf"^{located.kind.uuid_field}:\s*(\S+)", text, re.MULTILINE)
        if uuid_line is None or uuid_line.group(1) not in wanted or uuid_line.group(1) in retired:
            continue  # the newest deletion of a record is the one read
        summary = check_record(file.path, located, texts[file], vocabularies, versions).summary
        if summary is not None:
            retired[summary.record_uuid] = summary
    return retired


def _check_references(
    files: RepositoryFiles,
    kinds: RecordKinds,
    vocabularies: Vocabularies,
    local: list[RecordSummary],
    by_uuid: dict[str, RecordSummary],
    deleted: list[DeletedFile],
) -> list[Finding]:
    """Reference objects; history is read only when one of them names a record that is not present."""
    unresolved = frozenset(reference.record_uuid for _, reference in checked_references(local)) - by_uuid.keys()
    retired = _retired_summaries(files, kinds, vocabularies, deleted, unresolved) if unresolved else {}
    return check_references(local, by_uuid, retired)


def _source_findings(files: RepositoryFiles, summary: RecordSummary, citable: frozenset[tuple[str, str]]) -> list[Finding]:
    """Every path a `paths` field states (`related_paths`, a guardrail's `mechanism`), and a repository path or citation
    in a mark's `source`, resolve."""
    findings = [
        Finding("REF_RESOLVES", summary.path, f"{field_name}: `{path}` does not exist")
        for field_name, path in summary.stated_paths
        if not files.exists(path)
    ]
    for source in summary.sources:
        if source.startswith(("http://", "https://")):
            continue
        prefix, _, slug = source.strip("`").partition(":")
        if slug and "/" not in source:
            if (prefix, slug) not in citable:
                findings.append(Finding("REF_RESOLVES", summary.path, f"ratified.source: `{source}` names no record"))
        elif not files.exists(source):
            findings.append(Finding("REF_RESOLVES", summary.path, f"ratified.source: `{source}` does not exist"))
    return findings


# The repository's tool configurations, whose keys may be written in backticks in prose and equal a record's slug: every
# configuration file, and the context recipes.
CONTEXT_RECIPES = "context-recipes.yaml"
# The settings sections whose keys are ordinary words; another section's key that equals a slug is still a bare slug.
ORDINARY_WORD_SECTIONS = ("lint", "review")


def tool_names(files: RepositoryFiles) -> set[str]:
    """The commands the kernel and this repository install, named in prose as tools (`engine-lint`), never as records."""
    try:
        names = {entry.name for entry in metadata.distribution(KERNEL_DISTRIBUTION).entry_points if entry.group == "console_scripts"}
    except metadata.PackageNotFoundError:
        names = set()
    for project in sorted(path for path in files.paths if PurePosixPath(path).name == "pyproject.toml" and path.count("/") <= 1):
        try:
            scripts = tomllib.loads(files.text(project)).get("project", {}).get("scripts", {})
        except tomllib.TOMLDecodeError:
            continue
        if isinstance(scripts, dict):
            names |= {str(name) for name in scripts}
    return names


# Keys inside the kernel's structured fields (a grant's statements and a mark's coverage), named in prose as fields.
STRUCTURE_KEYS = STATEMENT_KEYS | CONDITION_KEYS | frozenset(WITHIN_KEYS) | COVERED_AS_KEYS


def skill_names(root: Path) -> set[str]:
    """The skills invoked by name, never records: the kernel's review-battery skill, which every repository installs,
    and each skill this repository defines for every harness."""
    skills = root / SKILL_DEFINITIONS
    defined = {entry.stem for entry in skills.glob("*.md")} if skills.is_dir() else set()
    return defined | {PurePosixPath(REVIEW_BATTERY_SKILL).stem}


def _keys(value: object) -> set[str]:
    if isinstance(value, dict):
        return {str(key) for key in value} | {key for item in value.values() for key in _keys(item)}
    if isinstance(value, list):
        return {key for item in value for key in _keys(item)}
    return set()


def ordinary_words(files: RepositoryFiles, kinds: RecordKinds, vocabularies: Vocabularies) -> frozenset[str]:
    """Backticked words that are not citations even when they equal a slug: vocabulary values, field names and the keys
    inside structured fields, the keys of the `lint` and `review` settings and of the context recipes, and tool and skill
    names (decision:2026-12-07-a-bare-slug-in-prose-is-flagged-unless-it-is-an-ordinary-word § Decision, 2)."""
    words = {value for values in vocabularies.values.values() for value in values}
    words |= {field.name for kind in kinds.kinds for field in kind.fields}
    words |= {name for kind in kinds.kinds for name in (kind.name, kind.cited_as)}  # a kind is named in backticks, as `decision`
    words |= tool_names(files) | skill_names(files.root) | STRUCTURE_KEYS
    in_sections = [setting for setting in kernel_configuration_keys().keys.values() if setting.section in ORDINARY_WORD_SECTIONS]
    words |= {setting.key for setting in in_sections} | {child for setting in in_sections for child in setting.children}
    defaults = kernel_defaults_by_section()
    words |= {key for section in ORDINARY_WORD_SECTIONS for key in _keys(defaults(section))}  # the defaults every repository lies over
    section_files = {f"{section}.yaml" for section in ORDINARY_WORD_SECTIONS}
    own = [path for path in files.paths if f"/{CONFIGURATION_DIRECTORY}/" in f"/{path}" and PurePosixPath(path).name in section_files]
    for configuration in [CONTEXT_RECIPES, *own]:
        if configuration in files.paths:
            try:
                words |= _keys(load_yaml(files.text(configuration)))
            except YAMLError:
                continue
    return frozenset(words)


def _check_text(
    files: RepositoryFiles,
    texts: dict[str, str],
    config: LintConfig,
    kinds: RecordKinds,
    vocabularies: Vocabularies,
    local: list[RecordSummary],
    installed: list[RecordSummary],
    deleted: list[DeletedFile],
) -> list[Finding]:
    slugs = build_slug_index([*local, *installed], ordinary_words(files, kinds, vocabularies))
    citations = build_citation_index(
        (kind.cited_as for kind in kinds.kinds),
        [*local, *installed],
        _retired_records(kinds, deleted, files.paths),
        config.pending_citations,
    )
    findings = check_stale_pending(config.pending_citations, citations, ENGINE_LINT_SETTINGS)
    for relative, text in sorted(texts.items()):
        if relative not in config.forbidden_term_exempt_files:
            findings.extend(check_forbidden_terms(relative, text, config.forbidden_terms))
        findings.extend(check_secrets(relative, text))
        if relative.endswith(".md") and not _in_dirs(relative, config.prose_citation_exempt_dirs):
            findings.extend(check_links(relative, text, files.exists))
            findings.extend(check_prose_citations(relative, text, citations))
            findings.extend(check_dates_beside_references(relative, text, citations))
            findings.extend(check_bare_slugs(relative, text, slugs))
    findings.extend(_check_citation_graph(files, texts, kinds, local, installed, deleted, citations))
    citable = citations.current | citations.retired | citations.pending
    for summary in local:
        findings.extend(_source_findings(files, summary, citable))
    return findings


def _renamed_records(
    files: RepositoryFiles,
    kinds: RecordKinds,
    present: list[RecordSummary],
    deleted: list[DeletedFile],
    cited: set[tuple[str, str]],
) -> dict[tuple[str, str], tuple[str, str]]:
    """Each cited former name of a record still present under another: a deleted file whose UUID a present record holds.
    History is read only for the deleted files the cited names point at."""
    by_uuid = {summary.record_uuid: (summary.cited_as, summary.slug) for summary in present}
    wanted = []
    for file in deleted:
        located = kinds.locate(PurePosixPath(file.path))
        if located is not None and file.path not in files.paths and (located.kind.cited_as, located.expected_slug) in cited:
            wanted.append((file, located))
    texts = deleted_texts(files.root, [file for file, _ in wanted])
    renamed: dict[tuple[str, str], tuple[str, str]] = {}
    for file, located in wanted:
        text = texts.get(file)
        uuid_line = None if text is None else re.search(rf"^{located.kind.uuid_field}:\s*(\S+)", text, re.MULTILINE)
        current = by_uuid.get(uuid_line.group(1)) if uuid_line else None
        former = (located.kind.cited_as, located.expected_slug)
        if current is not None and current != former:
            renamed.setdefault(former, current)
    return renamed


def _check_citation_graph(
    files: RepositoryFiles,
    texts: dict[str, str],
    kinds: RecordKinds,
    local: list[RecordSummary],
    installed: list[RecordSummary],
    deleted: list[DeletedFile],
    citations: CitationIndex,
) -> list[Finding]:
    """Inside records: no citation names a former name (REF_FORMER_NAME), and a relation stated in prose has its typed
    field (RELATION_IN_PROSE)."""
    record_texts = {summary.path: texts[summary.path] for summary in local if summary.path in texts}
    pattern = citations.pattern()
    retired_only = {
        cited
        for text in record_texts.values()
        for cited in pattern.findall(text)
        if cited in citations.retired and cited not in citations.current
    }
    renamed = _renamed_records(files, kinds, [*local, *installed], deleted, retired_only) if retired_only else {}
    context = RelationContext(
        uuid_of={(summary.cited_as, summary.slug): summary.record_uuid for summary in [*local, *installed]},
        kind_governed_by={kind.name: frozenset(item.partition(" § ")[0] for item in kind.governed_by) for kind in kinds.kinds},
    )
    findings: list[Finding] = []
    for summary in local:
        text = record_texts.get(summary.path)
        if text is None:
            continue
        if renamed:
            findings.extend(check_former_names(summary.path, text, citations, renamed))
        findings.extend(check_relations_in_prose(summary, text, citations, context))
    return findings


def _check_read_points(files: RepositoryFiles, local: list[RecordSummary]) -> list[Finding]:
    """Citations are read at merged commits, or after a Change of the same request that declares the record.

    Needs the version index, so it runs only when a record carries a read point; where git cannot answer (a shallow
    clone, no default branch), each such record is reported as unchecked instead.
    """
    if not has_read_points(local):
        return []
    try:
        index = refresh_version_index(files.root)
    except HistoryUnavailable as error:
        return unchecked_findings(local, str(error))
    tree_declarations = {}
    for path in sorted(path for path in files.paths if is_change_record_path(path)):
        declaration = change_declaration(files.text(path))
        if declaration is not None:
            tree_declarations[declaration.change_uuid] = frozenset(item.record_uuid for item in declaration.covered)

    def merged(change_uuid: str) -> frozenset[str] | None:
        if version_store.change_seq(index.conn, change_uuid) is None:
            return None
        return frozenset(row.record_uuid for row in version_store.covered_by_change(index.conn, change_uuid))

    return check_read_points(
        local,
        frozenset(summary.record_uuid for summary in local),
        lambda commit: version_store.line_seq(index.conn, commit) is not None,
        declarations_in_tree(tree_declarations, merged),
    )


def _check_union_tables(files: RepositoryFiles, texts: dict[str, str]) -> list[Finding]:
    """Every Markdown table git merges by union keeps its keys unique and its rows in order (`TABLE_ORDER`)."""
    union = union_merged_paths(files.root, sorted(path for path in files.paths if path.endswith(".md")))
    return [
        Finding("TABLE_ORDER", path, problem)
        for path in sorted(union)
        for problem in table_order_problems(texts[path] if path in texts else files.text(path))
    ]


def _check_shapes_current(files: RepositoryFiles) -> list[Finding]:
    """No machine-read file is in a shape an older kernel read: a stray file merged from another branch is caught here."""
    findings = []
    for name in migrated_paths(sorted(files.paths)):
        needed = pending_steps(name, files.text(name))
        if needed:
            message = f"is in an older shape ({', '.join(needed)}): run `{MIGRATE_COMMAND}`"
            findings.append(Finding("SHAPE_CURRENT", name, message))
    return findings


def _check_conflict_markers(files: RepositoryFiles, excluded_subtrees: tuple[str, ...]) -> list[Finding]:
    """Every tracked text file (every file lint walks, outside git) is free of leftover conflict markers."""
    tracked = tracked_paths(files.root)
    findings = []
    candidates = [path for path in tracked if project_of(path, excluded_subtrees) is None] if tracked is not None else sorted(files.paths)
    for relative in candidates:
        try:
            text = (files.root / relative).read_bytes().decode("utf-8")
        except OSError, UnicodeDecodeError:  # a deleted, unreadable or binary file holds no text to check
            continue
        findings.extend(check_conflict_markers(relative, text))
    return findings


TERMS_REGISTRY = "registries/terms.md"


def _check_terms(files: RepositoryFiles, texts: dict[str, str], config: LintConfig) -> list[Finding]:
    """The terms this repository overrides in its own terms registry are overridable kernel terms (TERM_OVERRIDABLE),
    and each overridden phrase is reported where it appears, naming the replacement (TERM_OVERRIDE)."""
    kernel_registry = kernel_data_root().resolve() / TERMS_REGISTRY
    if TERMS_REGISTRY not in files.paths or (files.root / TERMS_REGISTRY).resolve() == kernel_registry:
        return []
    kernel_terms = overridable_terms(split_front_matter(kernel_registry.read_text(encoding="utf-8")).body)
    own_body = split_front_matter(files.text(TERMS_REGISTRY)).body
    findings, overrides = check_overrides(TERMS_REGISTRY, declared_overrides(own_body), kernel_terms)
    exempt = {TERMS_REGISTRY, *config.forbidden_term_exempt_files}
    for relative, text in sorted(texts.items()):
        if relative not in exempt:
            findings.extend(check_overridden_phrases(relative, text, overrides))
    return findings


def lint_scope(
    root: Path,
    config: LintConfig,
    vocabularies: Vocabularies,
    changed: frozenset[str] | None = None,
    modules: LoadedModules | None = None,
    excluded_subtrees: tuple[str, ...] = (),
    known_records: Sequence[RecordSummary] = (),
    read_workspace: WorkspaceReader | None = None,
) -> tuple[list[Finding], list[RecordSummary]]:
    """Every check over the files under `root` but outside `excluded_subtrees` (the projects below it, each linted with
    the standard modules in force there), and the records found. `known_records` are records elsewhere in the repository that
    these may cite. `read_workspace` reads another workspace's members and grants (default: through this
    machine's directory)."""
    modules = modules or no_modules()
    paths = frozenset(path for path in _walk(root, config.excluded_dirs) if project_of(path, excluded_subtrees) is None)
    files = RepositoryFiles(root=root, paths=paths)
    texts = {path: files.text(path) for path in files.paths if PurePosixPath(path).suffix in config.scanned_suffixes}
    kinds, vocabularies, declaration_findings = _with_held_kinds(files, modules, vocabularies)

    findings, local = _check_records(files, texts, config, kinds, vocabularies, changed)
    # Only a workspace reads the files a record lists in owned_files as the record's; elsewhere they are content as before.
    owned_paths = owned_file_paths(local) if config.is_workspace else frozenset()
    findings = [finding for finding in findings if not (finding.check_id == "UNRECOGNIZED_RECORD" and finding.path in owned_paths)]
    if config.is_workspace:
        findings.extend(check_owned_files_in_folder(local))
    findings.extend(declaration_findings)
    installed = [*_installed_records(root, modules, vocabularies), *known_records]
    by_uuid = records_by_uuid(local, installed)
    deleted = deleted_files(root)
    findings.extend(_check_kind_repository(files, config, kinds))
    findings.extend(_check_content_kinds(files, config, kinds, owned_paths))
    findings.extend(_check_declaration(files, modules, frozenset(config.severities)))
    findings.extend(_check_modules_held(files, config))
    findings.extend(_check_own_conditional_parts(files, modules))
    findings.extend(check_bundles(files.paths, files.text, module_standings()))
    findings.extend(check_unique_uuids(local, installed))
    findings.extend(check_unique_slugs(local))
    findings.extend(_check_references(files, kinds, vocabularies, local, by_uuid, deleted))
    findings.extend(check_relationships(local, installed, by_uuid))
    findings.extend(check_decision_principles(local, config.decisions_require_principles, DECISION_REGISTRY))
    findings.extend(check_tension_pairs(local))
    findings.extend(check_undeclared_tensions(local, installed))
    findings.extend(check_ended_principles(local, by_uuid))
    findings.extend(_check_index_registries(files, config, kinds, local))
    findings.extend(check_standards_backed(local, texts, config.index_registries))
    findings.extend(check_draft_after_ratification(local, installed, texts, config.index_registries, _held_module_standings(files)))
    findings.extend(_check_configuration_described(files))
    findings.extend(_check_settings_files(files, config))
    findings.extend(_check_engine_identity(files, config))
    findings.extend(_check_workspace_identity(files, config))
    findings.extend(_check_workspace_paths(files, config))
    findings.extend(_check_signing_capabilities(kinds, vocabularies))
    findings.extend(
        check_members_and_grants(
            local,
            lambda path: texts[path] if path in texts else files.text(path),
            config,
            kinds,
            vocabularies,
            _engine_uuid(files, config),
            changed,
            read_workspace or machine_workspace_reader(root),
            modules.module_slug_by_signed_kind,
            config.members_and_grants_govern(root),
        )
    )
    findings.extend(
        check_change_sign_offs(local, lambda path: texts[path] if path in texts else files.text(path), _change_signer(files.root))
    )
    findings.extend(check_change_coverage(local, lambda path: texts[path] if path in texts else files.text(path)))
    findings.extend(_check_run_logs(files, vocabularies))
    findings.extend(_check_procedures(files, modules))
    findings.extend(_check_conflict_markers(files, excluded_subtrees))
    findings.extend(_check_text(files, texts, config, kinds, vocabularies, local, installed, deleted))
    findings.extend(_check_terms(files, texts, config))
    findings.extend(_run_providers(root, config, modules, files, local))
    findings.extend(_check_read_points(files, local))
    findings.extend(_check_union_tables(files, texts))
    findings.extend(_check_shapes_current(files))
    record_text = lambda path: texts[path] if path in texts else files.text(path)  # noqa: E731
    findings.extend(check_assumption_gates(local, record_text))
    guardrail_slugs = frozenset(summary.slug for summary in local if summary.kind_name == "guardrail")
    waivers, waiver_findings = read_waivers(local, record_text, guardrail_slugs, files.exists)
    findings = apply_waivers([*findings, *waiver_findings], waivers)
    kept = [finding for finding in findings if config.severities[finding.check_id] != "off"]
    return sorted(kept, key=lambda finding: (finding.path, finding.check_id, finding.message)), local


def lint_repository(
    root: Path,
    config: LintConfig,
    vocabularies: Vocabularies,
    changed: frozenset[str] | None = None,
    kinds: RecordKinds | None = None,
    modules: LoadedModules | None = None,
    read_workspace: WorkspaceReader | None = None,
) -> list[Finding]:
    """Every check over the repository. `changed`, when given, limits the title check to those paths. `modules` are
    the selected standard modules, loaded; their kinds are read as records and their listed check providers run."""
    modules = modules or no_modules()
    if kinds is not None:
        modules = replace(modules, kinds=kinds)
    return lint_scope(root, config, vocabularies, changed, modules, read_workspace=read_workspace)[0]


def lint_every_scope(root: Path, since: str, all_titles: bool) -> list[tuple[Finding, str]]:
    """The root, outside its projects, with the root's standard modules; then each project, as its own tree, with the standard modules in
    force there. A project's records may cite the root's. A project's own `engine-managed/lint.yaml` lies over the repository's."""
    projects = project_directories(root)
    modules = load_selected_modules(root)
    config = read_config(root, modules.kinds, modules.check_ids | held_check_ids(root, module_standings()))
    changed = None if all_titles else changed_paths(root, since)
    root_findings, root_records = lint_scope(root, config, vocabularies_for(modules, [root]), changed, modules, excluded_subtrees=projects)
    findings = [(finding, config.severities[finding.check_id]) for finding in root_findings]
    for project in projects:
        project_root = root / project
        project_modules = load_selected_modules(root, project)
        held = held_check_ids(project_root, module_standings())
        project_config = read_config(root, project_modules.kinds, project_modules.check_ids | held, project=project)
        project_changed = None if all_titles else changed_paths(project_root, since)
        project_findings, _ = lint_scope(
            project_root,
            project_config,
            vocabularies_for(project_modules, [project_root, root]),
            project_changed,
            project_modules,
            known_records=root_records,
        )
        findings.extend(
            (replace(finding, path=f"{project}/{finding.path}"), project_config.severities[finding.check_id])
            for finding in project_findings
        )
    return findings
