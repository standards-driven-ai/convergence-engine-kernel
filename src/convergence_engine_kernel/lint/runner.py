"""Linting one repository: reads each file once and applies every check."""

import os
import re
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cache
from importlib import metadata
from pathlib import Path, PurePosixPath
from typing import Any

from convergence_engine_kernel.change_trailers.history_paths import paths_named_in_history
from convergence_engine_kernel.declarations import (
    REPOSITORY_MARKING_FIELD,
    WORKSPACE_REPOSITORIES,
    check_declaration,
    declared_template_problems,
    relationship_field_name_problems,
    structure_fields,
)
from convergence_engine_kernel.document_kinds import (
    DECLARATION_FILE,
    RUN_LOG_DIRECTORY,
    DocumentKind,
    DocumentKinds,
    kernel_declared_kinds,
    kernel_kinds,
    kinds_with_extensions,
    read_declaration,
    referenceable_uuid_versions,
)
from convergence_engine_kernel.document_scopes import SCOPE_KINDS_VOCABULARY, StandardModuleIdentity
from convergence_engine_kernel.documents.guardrails_in_force import guardrails_in_force
from convergence_engine_kernel.documents.written_by import ATTESTATION_KIND, BRIEFS_DIRECTORY, WrittenByContext, definition_documents
from convergence_engine_kernel.errors import KernelDataMissing, KernelError, MalformedDocument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.grants.model import CONDITION_KEYS, COVERED_AS_KEYS, STATEMENT_KEYS, WITHIN_KEYS
from convergence_engine_kernel.grants.workspaces import workspace_identity_problems
from convergence_engine_kernel.group_configuration.options import GROUP_CONFIGURATION_FILE
from convergence_engine_kernel.group_configuration.options import SUBDIRECTORY_HEADING as GROUP_SUBDIRECTORY_HEADING
from convergence_engine_kernel.group_configuration.reading import kernel_options, read_group_settings
from convergence_engine_kernel.group_configuration.settings import GroupConfiguration, group_configuration_problems
from convergence_engine_kernel.harness.definitions import (
    AGENT_DEFINITION_KIND,
    AGENT_DEFINITIONS,
    SHIPPED_DEFINITIONS,
    SKILL_DEFINITIONS,
    parse_agent_definition,
)
from convergence_engine_kernel.harness.known_models import KNOWN_MODELS_FILE, KnownModels, known_models
from convergence_engine_kernel.kernel_data import kernel_data_root, read_vocabulary
from convergence_engine_kernel.lint.agent_definition_checks import check_agent_definitions
from convergence_engine_kernel.lint.change_checks import (
    check_change_conformance,
    check_change_coverage,
    check_change_paths_policy,
    check_change_request_links,
    check_change_sign_offs,
)
from convergence_engine_kernel.lint.changes import (
    DeletedFile,
    changed_paths,
    deleted_files,
    deleted_texts,
    tracked_paths,
    union_merged_paths,
)
from convergence_engine_kernel.lint.checks import (
    DocumentSummary,
    Vocabularies,
    check_document,
    check_engine_identity,
    check_run_log,
    reference_object_problem,
)
from convergence_engine_kernel.lint.citation_graph_checks import RelationContext, check_former_names, check_relations_in_prose
from convergence_engine_kernel.lint.config import CONFIG_FILE, LintConfig, read_config
from convergence_engine_kernel.lint.configuration_checks import (
    CONFIGURATION_KEYS_REGISTRY,
    check_configuration_described,
    check_registry_descriptions,
    parse_key_descriptions,
    subdirectory_heading,
)
from convergence_engine_kernel.lint.conflict_markers import check_conflict_markers
from convergence_engine_kernel.lint.exception_checks import (
    apply_waivers,
    check_asks_and_losses,
    check_assumption_gaps,
    check_assumption_gates,
    check_assumption_lock,
    check_assumption_overturns,
    read_waivers,
)
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.former_titles import former_titles
from convergence_engine_kernel.lint.grant_checks import WorkspaceReader, check_members_and_grants, machine_workspace_reader
from convergence_engine_kernel.lint.known_model_checks import check_known_models
from convergence_engine_kernel.lint.mark_corrections import check_mark_corrections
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
    module_identity,
    module_root_of,
    module_roots,
)
from convergence_engine_kernel.lint.owned_file_checks import check_owned_files_in_folder, owned_file_paths
from convergence_engine_kernel.lint.principle_checks import (
    HeldModule,
    check_decision_principles,
    check_ended_principles,
    check_principle_placement,
    check_principles_stand_alone,
    check_tension_pairs,
    check_tension_requirements,
    check_undeclared_tensions,
)
from convergence_engine_kernel.lint.read_point_checks import (
    VersionLookup,
    check_versions,
    has_versions,
    retired_read_point_findings,
    unchecked_findings,
)
from convergence_engine_kernel.lint.relationship_checks import check_relationships
from convergence_engine_kernel.lint.repository_checks import (
    check_documents_indexed,
    check_index_registry,
    check_references,
    check_standards_backed,
    check_stored_standing,
    check_unique_slugs,
    check_unique_uuids,
    checked_references,
    documents_by_uuid,
    is_index_registry_path,
    parse_index_registry,
)
from convergence_engine_kernel.lint.scope_checks import check_change_scopes, check_scopes_resolve
from convergence_engine_kernel.lint.source_checks import check_sources_unedited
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
    check_own_files_cited_by_path,
    check_prose_citations,
    check_secrets,
    check_stale_pending,
)
from convergence_engine_kernel.lint.written_by_checks import (
    check_attestations,
    check_objections_raised,
    check_stored_briefs,
    check_written_by,
    cited_definition_uuids,
    run_models,
)
from convergence_engine_kernel.markdown import all_headings, table_values
from convergence_engine_kernel.migrations.moves import OLD_KIND_DECLARATION_FILE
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
from convergence_engine_kernel.review.reviewers import SKILL_PATH as REVIEW_BATTERY_SKILL
from convergence_engine_kernel.versions import queries as version_queries
from convergence_engine_kernel.versions.change_records import change_declaration, is_change_record_path
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import refresh as refresh_version_index
from convergence_engine_kernel.vocabulary_extensions import EXTENSIBLE_VOCABULARIES, VocabularyAddition, merged_vocabulary
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

DECISION_REGISTRY = "decisions/registry.md"
# Claude Code's own files keep Claude Code's formats; the document rules never apply to them, wherever they sit.
CLAUDE_CODE_DIRECTORY = ".claude"
CLAUDE_CODE_FILE_NAMES = frozenset({"CLAUDE.md", "CLAUDE.local.md"})
SECTION_SIGN = "§"  # separates a path from a heading in it


def is_claude_code_file(relative: PurePosixPath) -> bool:
    return CLAUDE_CODE_DIRECTORY in relative.parts or relative.name in CLAUDE_CODE_FILE_NAMES


# Vocabularies lint reads that no kind's field names: the run log's battery modes, the scope kinds a `scope` field and a
# grant's statements use, and the rest of those a grant's statements use.
CAPABILITIES_VOCABULARY = "capabilities"
UNDECLARED_VOCABULARIES = ("battery-modes", CAPABILITIES_VOCABULARY, "change-origins", "grant-effects", SCOPE_KINDS_VOCABULARY)


def kernel_vocabularies(kinds: DocumentKinds | None = None) -> Vocabularies:
    """Every vocabulary the kinds name, the run log's battery modes, a Change's origins, the scope kinds, and the vocabularies a
    grant's statements use."""
    kinds = kinds or kernel_kinds()
    slugs = {field.vocabulary for kind in kinds.kinds for field in kind.fields if field.vocabulary} | set(UNDECLARED_VOCABULARIES)
    return Vocabularies({slug: read_vocabulary(slug) for slug in sorted(slugs)})


def _module_vocabulary(slug: str, modules: LoadedModules) -> frozenset[str] | None:
    holders = [module for module in modules.modules if (module.directory / "registries" / f"{slug}.md").is_file()]
    if len(holders) > 1:
        raise MalformedDocument(
            f"registry:{slug} is defined by several selected modules: {', '.join(m.manifest.module_slug for m in holders)}"
        )
    if not holders:
        return None
    values = table_values(split_front_matter((holders[0].directory / "registries" / f"{slug}.md").read_text(encoding="utf-8")).body)
    if not values:
        raise MalformedDocument(f"registry:{slug} in standard module {holders[0].manifest.module_slug} lists no values")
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
        raise MalformedDocument("; ".join(problem.message for problem in problems))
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
        raise MalformedDocument(f"registry:{slug} in {paths[0]} lists no values")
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
    additions are read by lint with its documents). The capabilities are the kernel's and those the selected standard modules'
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
            raise MalformedDocument(
                f"registry:{slug} is declared by {declarer} and again by the repository ({own[0]}); a vocabulary has one declarer"
            )
        found[slug] = values if values is not None else _own_vocabulary(slug, own)
    return Vocabularies(found)


def _vocabularies_named_by_kinds(kinds: DocumentKinds) -> frozenset[str]:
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


def dot_directory_homes(kinds: DocumentKinds) -> tuple[str, ...]:
    """The fixed directories of every Markdown home under a directory whose name starts with a dot, such as an agent
    definition's `.agent-definitions/agents/`. A repository's `governed_dirs` never needs to list them: everything else under
    a dot-directory is skipped as content, so these alone are governed there, wherever a kind declares them."""
    found = []
    for kind in kinds.kinds:
        for home in kind.homes:
            directory = home.split("{", 1)[0].rpartition("/")[0]  # the fixed folders before any named part
            if home.endswith(".md") and directory.startswith("."):
                found.append(directory)
    return tuple(dict.fromkeys(found))


def _governed_dirs(config: LintConfig, kinds: DocumentKinds) -> tuple[str, ...]:
    return (*config.governed_dirs, *dot_directory_homes(kinds))


def _check_documents(
    files: RepositoryFiles,
    texts: dict[str, str],
    config: LintConfig,
    kinds: DocumentKinds,
    vocabularies: Vocabularies,
    changed: frozenset[str] | None,
) -> tuple[list[Finding], list[DocumentSummary]]:
    findings: list[Finding] = []
    summaries: list[DocumentSummary] = []
    versions = referenceable_uuid_versions(kinds)
    governed = sorted(
        path
        for path in files.paths
        if path.endswith(".md") and _in_dirs(path, _governed_dirs(config, kinds)) and not is_claude_code_file(PurePosixPath(path))
    )
    roots = module_roots(files.paths)
    for relative in governed:
        module_root = module_root_of(relative, roots)
        if module_root is not None:
            # Inside a standard module, only a file at a document home (relative to the standard module) is a document;
            # the rest is its content.
            within = PurePosixPath(relative).relative_to(module_root)
            located = kinds.locate(within, enclosing_module=_enclosing_module(files, module_root))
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
                findings.append(Finding("UNRECOGNIZED_DOCUMENT", relative, "not a document kind the kernel knows in this place"))
            continue
        text = texts[relative] if relative in texts else files.text(relative)
        result = check_document(relative, located, text, vocabularies, versions, check_title=changed is None or relative in changed)
        findings.extend(result.findings)
        if result.summary is not None:
            summaries.append(result.summary)
    return findings, summaries


def _enclosing_module(files: RepositoryFiles, module_root: str) -> StandardModuleIdentity:
    return module_identity(files.text(f"{module_root}/{MANIFEST_FILE}"), module_root)


def _known_modules(files: RepositoryFiles, modules: LoadedModules) -> dict[str, str]:
    """The UUID of each standard module this repository holds or selects, mapped to its slug, which a scope may name."""
    held = [_enclosing_module(files, root) for root in module_roots(files.paths)]
    known = {module.standard_module_uuid: module.standard_module_slug for module in held if module.standard_module_uuid}
    known.update({module.manifest.module_uuid: module.manifest.module_slug for module in modules.modules})
    return known


def _check_kind_repository(files: RepositoryFiles, config: LintConfig, kinds: DocumentKinds) -> list[Finding]:
    """A kind declared for workspaces (`repository: workspace` or `group`) has documents only in a workspace, a repository
    whose `.engine-lint.yaml` names its `workspace_identity_file`; anywhere else, wherever the file sits, it is refused
    (KIND_REPOSITORY), so a workspace's documents, personal data among them, never pass in an engine or the kernel. A
    document of a kind held anywhere that marks itself for a workspace (a source's `repository`) is held to the same rule."""
    if config.is_workspace:
        return []
    roots = module_roots(files.paths)
    findings = []
    for relative in sorted(path for path in files.paths if path.endswith(".md")):
        module_root = module_root_of(relative, roots)
        if module_root is not None:
            within = PurePosixPath(relative).relative_to(module_root)
            located = kinds.locate(within, enclosing_module=_enclosing_module(files, module_root))
        else:
            located = kinds.locate(PurePosixPath(relative))
        if located is None:
            continue
        if located.kind.repository in WORKSPACE_REPOSITORIES:
            held_for = f"a {located.kind.name} is held only in a workspace (repository: {located.kind.repository})"
        elif (marking := _workspace_marking(files, relative, located.kind)) is not None:
            held_for = f"this {located.kind.name} is marked repository: {marking}, so only a workspace holds it"
        else:
            continue
        findings.append(
            Finding(
                "KIND_REPOSITORY", relative, f"{held_for}, and this repository is not one (no workspace_identity_file in .engine-lint.yaml)"
            )
        )
    return findings


def _workspace_marking(files: RepositoryFiles, relative: str, kind: DocumentKind) -> str | None:
    """The document's own marking for a workspace (`workspace` or `group`), where its kind takes one; an unreadable header
    is reported by the header checks."""
    if REPOSITORY_MARKING_FIELD not in kind.allowed_field_set:
        return None
    front_matter = split_front_matter(files.text(relative)).front_matter_text
    fields = parse_front_matter(front_matter).fields if front_matter is not None else None
    marking = fields.get(REPOSITORY_MARKING_FIELD) if fields is not None else None
    return marking if isinstance(marking, str) and marking in WORKSPACE_REPOSITORIES else None


def _check_content_kinds(files: RepositoryFiles, config: LintConfig, kinds: DocumentKinds, owned_paths: frozenset[str]) -> list[Finding]:
    """Content is recorded in a registered document kind, from its template (CONTENT_OUTSIDE_KINDS). Every Markdown file
    outside the governed directories (where UNRECOGNIZED_DOCUMENT applies) is a document at its kind's home, a navigation
    `README.md`, a template (`*.template.md`), part of a standard module, Claude Code's own, under a directory whose name starts
    with a dot, listed in `content_exempt_paths`, or a file a document owns (`owned_paths`); anything else is free-form content."""
    roots = module_roots(files.paths)
    findings = []
    for relative in sorted(path for path in files.paths if path.endswith(".md")):
        path = PurePosixPath(relative)
        if (
            _in_dirs(relative, _governed_dirs(config, kinds))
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
                "free-form content; record it as a registered document kind, from that kind's template "
                "(artifact-types/registry.md § Content Uses the Document Kinds)",
            )
        )
    return findings


@cache
def installed_kernel_documents(kernel_root: Path) -> tuple[DocumentSummary, ...]:
    """The pinned kernel's own documents, which a repository's references and relationships may name by UUID."""
    kinds = kernel_kinds()
    vocabularies = kernel_vocabularies(kinds)
    versions = referenceable_uuid_versions(kinds)
    summaries = []
    # A document sits one directory down, two where its home names a directory after a field (a pattern's type), or three in
    # month folders (a Decision).
    for path in sorted([*kernel_root.glob("*/*.md"), *kernel_root.glob("*/*/*.md"), *kernel_root.glob("*/*/*/*.md")]):
        relative = path.relative_to(kernel_root).as_posix()
        located = kinds.locate(PurePosixPath(relative))
        if located is not None:
            summary = check_document(relative, located, path.read_text(encoding="utf-8"), vocabularies, versions).summary
            if summary is not None:
                summaries.append(summary)
    return tuple(summaries)


def module_documents(module: LoadedModule, kinds: DocumentKinds, vocabularies: Vocabularies) -> list[DocumentSummary]:
    """A selected standard module's own documents, which a repository's references and relationships may name by UUID."""
    versions = referenceable_uuid_versions(kinds)
    summaries = []
    for path in sorted(module.directory.rglob("*.md")):
        relative = path.relative_to(module.directory).as_posix()
        identity = StandardModuleIdentity(module.manifest.module_uuid, module.manifest.module_slug)
        located = kinds.locate(PurePosixPath(relative), enclosing_module=identity)
        if located is not None:
            label = f"{module.manifest.module_slug}@{module.locked.commit[:12]}/{relative}"
            summary = check_document(label, located, path.read_text(encoding="utf-8"), vocabularies, versions).summary
            if summary is not None:
                summaries.append(replace(summary, selected_module_slug=module.manifest.module_slug))
    return summaries


def _installed_documents(root: Path, modules: LoadedModules, vocabularies: Vocabularies) -> list[DocumentSummary]:
    kernel_root = kernel_data_root().resolve()
    kernel = [] if kernel_root == root.resolve() else list(installed_kernel_documents(kernel_root))
    return kernel + [summary for module in modules.modules for summary in module_documents(module, modules.kinds, vocabularies)]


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
        path = f"{module_root}/{manifest.document_kinds}" if manifest.document_kinds else None
        if path is None or path not in files.paths:
            continue
        try:
            found.append((module_root, path, read_declaration(files.text(path), path)))
        except MalformedDocument:
            continue
    return found


def _with_held_kinds(
    files: RepositoryFiles, modules: LoadedModules, vocabularies: Vocabularies
) -> tuple[DocumentKinds, Vocabularies, list[Finding]]:
    """The kinds lint reads documents of: the kernel's and the selected standard modules', then those the repository's own standard modules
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
        except MalformedDocument as error:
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


def _held_modules_for_principles(files: RepositoryFiles) -> dict[str, HeldModule]:
    """Each standard module this repository holds whose manifest is valid, by its directory: what the principle checks
    compare a tension with. MODULE_MANIFEST reports the others."""
    standings = module_standings()
    held = {}
    for root in module_roots(files.paths):
        manifest_path = f"{root}/{MANIFEST_FILE}"
        try:
            raw = load_yaml(files.text(manifest_path))
        except YAMLError:
            continue
        if manifest_problems(raw, standings):
            continue
        manifest = parse_manifest(raw)
        held[root] = HeldModule(manifest_path, manifest.module_slug, frozenset(required.module_slug for required in manifest.requires))
    return held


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
    """The repository's own facet registry, and the conditional parts of its own documents: each extends a document here and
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
    root: Path, config: LintConfig, modules: LoadedModules, files: RepositoryFiles, local: list[DocumentSummary]
) -> list[Finding]:
    """The check providers listed under `extensions:`, each over the documents of its standard module's kinds: a selected standard module's
    from the cache, a standard module the repository holds from its own tree. One provider slug names one provider."""
    sites: dict[str, list[tuple[Path, frozenset[str], CheckProviderDeclaration]]] = {}
    for slug, (module, provider) in modules.providers().items():
        sites.setdefault(slug, []).append((module.directory, module.kind_names, provider))
    for held in held_providers(root, manifest_paths_in(files.paths), module_standings()):
        sites.setdefault(held.provider.provider_slug, []).append((held.module_directory, held.kind_names, held.provider))
    findings: list[Finding] = []
    for provider_slug in config.extensions:
        if provider_slug not in sites:
            raise MalformedDocument(f"{CONFIG_FILE}: extensions lists {provider_slug}, which no selected or held standard module provides")
        if len(sites[provider_slug]) > 1:
            raise MalformedDocument(f"{CONFIG_FILE}: the check provider {provider_slug} is offered by more than one standard module")
        ((directory, kind_names, provider),) = sites[provider_slug]
        document_paths = tuple(sorted(summary.path for summary in local if summary.kind_name in kind_names))
        findings.extend(run_provider(directory, provider, root, document_paths))
    return findings


def _root_index_registries(files: RepositoryFiles, kinds: DocumentKinds) -> dict[str, str]:
    """The index registries at the repository's root, each indexed kind's where it is held, and the kind each lists. One
    that is missing lists nothing, so DOCUMENT_INDEXED reports each document of its kind here."""
    return {path: kind_name for path, kind_name in kinds.index_registries.items() if path in files.paths}


def _check_index_registries(files: RepositoryFiles, kinds: DocumentKinds, summaries: list[DocumentSummary]) -> list[Finding]:
    findings: list[Finding] = []
    held_module_roots = module_roots(files.paths)
    for registry_path, kind_name in _root_index_registries(files, kinds).items():
        directory = PurePosixPath(registry_path).parent
        # A kind whose home names a directory after a field (patterns under their type) is listed from below its index; a
        # standard module that keeps no index of its own is listed in its section of this one.
        present = {
            summary.slug
            for summary in summaries
            if summary.kind_name == kind_name
            and summary.path != registry_path
            and _listed_under(summary.path, directory, module_root_of(summary.path, held_module_roots), files.paths)
        }
        index = parse_index_registry(registry_path, files.text(registry_path))
        findings.extend(check_index_registry(index, kind_name, kinds[kind_name].cited_as, present))
    return findings


def _listed_under(path: str, directory: PurePosixPath, module_root: str | None, paths: frozenset[str]) -> bool:
    """Whether the repository's index of `directory` lists the document at `path`: one under the directory itself, or under the
    same directory of a standard module that keeps no index there of its own."""
    parents = PurePosixPath(path).parents
    if module_root is None:
        return directory in parents
    return f"{module_root}/{directory}/registry.md" not in paths and PurePosixPath(module_root) / directory in parents


def _check_documents_indexed(
    files: RepositoryFiles, config: LintConfig, kinds: DocumentKinds, local: list[DocumentSummary]
) -> list[Finding]:
    held_module_roots = module_roots(files.paths)
    listed: dict[str, frozenset[tuple[str, str]]] = {}

    def listed_in(index: str) -> frozenset[tuple[str, str]]:
        if index not in listed:
            listed[index] = frozenset(parse_index_registry(index, files.text(index)).listed) if index in files.paths else frozenset()
        return listed[index]

    return check_documents_indexed(
        local,
        {kind.name: kind.index_registry for kind in kinds.kinds},
        lambda path: module_root_of(path, held_module_roots),
        lambda path: path in files.paths,
        listed_in,
        frozenset(_root_index_registries(files, kinds)),
    )


def _index_registry_paths(files: RepositoryFiles, config: LintConfig, kinds: DocumentKinds) -> set[str]:
    """The index registries here: those the lint configuration names, and each indexed kind's at the root or a standard
    module's."""
    declared = [kind.index_registry for kind in kinds.kinds if kind.index_registry is not None]
    held_module_roots = module_roots(files.paths)
    return {path for path in files.paths if is_index_registry_path(path, declared, held_module_roots)}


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


def _check_declaration(
    files: RepositoryFiles, modules: LoadedModules, known_check_ids: frozenset[str], vocabularies: Vocabularies
) -> list[Finding]:
    """A repository's own `document-kinds.yaml` keeps the header rules and collides with no kernel or standard module field,
    each structure field names where its shape is defined and the check that enforces it, and each reference field is
    named by the naming form of a relationship field (RELATIONSHIP_FIELD_NAME).

    The kernel's own file is the declaration it reads; any other repository's is checked against the kernel's kinds and
    every other declaration in force here (the selected standard modules', and the root's own for a project)."""
    if DECLARATION_FILE not in files.paths:
        return []
    try:
        raw = read_declaration(files.text(DECLARATION_FILE), DECLARATION_FILE)
    except MalformedDocument as error:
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
            for message in declared_template_problems(
                raw, lambda path: files.text(path) if files.exists(path) else None, lambda slug: vocabularies.of(slug) or None
            )
        ]
        findings += [Finding("RELATIONSHIP_FIELD_NAME", DECLARATION_FILE, message) for message in relationship_field_name_problems(raw)]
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
    """Every key the repository's configuration files set is described in the kernel's registry, at the pinned commit.

    The registry names the configuration files, one heading each; each one the repository holds is checked.
    """
    kernel_root = kernel_data_root().resolve()
    registry = kernel_root / CONFIGURATION_KEYS_REGISTRY
    if not registry.is_file():
        return [Finding("CONFIGURATION_DESCRIBED", CONFIGURATION_KEYS_REGISTRY, "the kernel's configuration key registry is missing")]
    described = parse_key_descriptions(registry.read_text(encoding="utf-8"))
    findings = check_registry_descriptions(described, CONFIGURATION_KEYS_REGISTRY) if kernel_root == files.root.resolve() else []
    for file_name in described:
        if file_name in (GROUP_CONFIGURATION_FILE, GROUP_SUBDIRECTORY_HEADING) or not (files.root / file_name).is_file():
            continue
        try:
            configuration = load_yaml(files.text(file_name))
        except YAMLError:
            continue  # the tool that reads the file reports it
        findings.extend(check_configuration_described(file_name, configuration, described))
    for path in sorted(files.paths):
        heading = subdirectory_heading(path, described)
        if heading is None or heading == GROUP_SUBDIRECTORY_HEADING:
            continue
        try:
            configuration = load_yaml(files.text(path))
        except YAMLError:
            continue  # the tool that reads the file reports it
        findings.extend(check_configuration_described(heading, configuration, described, path))
    return findings


def _check_group_configuration(files: RepositoryFiles) -> list[Finding]:
    """Every `group-configuration.yaml`, at the root and in subdirectories, against the options the kernel's registry
    describes (GROUP_CONFIGURATION; a key no option describes, CONFIGURATION_DESCRIBED)."""
    found = sorted(path for path in files.paths if PurePosixPath(path).name == GROUP_CONFIGURATION_FILE)
    if not found:
        return []
    try:
        options = kernel_options()
    except MalformedDocument as error:
        return [Finding("GROUP_CONFIGURATION", CONFIGURATION_KEYS_REGISTRY, str(error))]
    findings = []
    for path in found:
        try:
            raw = load_yaml(files.text(path))
        except YAMLError as error:
            findings.append(Finding("GROUP_CONFIGURATION", path, f"does not parse: {str(error).splitlines()[0]}"))
            continue
        problems = group_configuration_problems(raw, options, path, at_root=path == GROUP_CONFIGURATION_FILE)
        findings.extend(Finding(problem.check_id, path, problem.message) for problem in problems)
    return findings


def _known_models(root: Path) -> KnownModels | None:
    """The models a document may name as what made it; None where the list cannot be read, which KNOWN_MODELS reports."""
    try:
        return known_models(root)
    except KernelError:
        return None


def _check_known_models(root: Path, local: list[DocumentSummary], texts: Callable[[str], str], kinds: DocumentKinds) -> list[Finding]:
    """Pins and agent definitions name known models (KNOWN_MODELS); in the kernel, every tested model has made a document."""
    from convergence_engine_kernel.harness.install import pinned_model_ids  # reads the lint configuration

    try:
        known = known_models(root)
    except KernelError as error:
        return [Finding("KNOWN_MODELS", KNOWN_MODELS_FILE, str(error))]
    try:
        pinned = pinned_model_ids(root)
    except KernelError:
        pinned = frozenset()  # the pins' own checks report them
    definitions = []
    for summary in local:
        if summary.kind_name == AGENT_DEFINITION_KIND:
            try:
                definitions.append((summary.path, parse_agent_definition(summary.slug, texts(summary.path))))
            except MalformedDocument:
                continue  # AGENT_DEFINITION reports it
    is_kernel = (root / KNOWN_MODELS_FILE).resolve() == (kernel_data_root() / KNOWN_MODELS_FILE).resolve()
    return check_known_models(known, pinned, definitions, run_models(local, texts, kinds) if is_kernel else None)


def _attestation_unsigned(local: list[DocumentSummary]) -> list[Finding]:
    """An attestation backs the documents that cite it only once its member signs it (ATTESTATION_UNSIGNED)."""
    return [
        Finding(
            "ATTESTATION_UNSIGNED",
            summary.path,
            "pending until the member it names ratifies it: the documents citing it in attested_in stand on it",
        )
        for summary in local
        if summary.kind_name == ATTESTATION_KIND and not summary.ratified
    ]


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


def _check_signing_capabilities(kinds: DocumentKinds, vocabularies: Vocabularies) -> list[Finding]:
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


def _configuration_reader(files: RepositoryFiles) -> Callable[[str], Mapping[str, Any] | None]:
    """Reads a configuration file as it stands in the repository; one that does not parse is refused by the caller."""

    def read(relative: str) -> Mapping[str, Any] | None:
        if relative not in files.paths:
            return None
        parsed = load_yaml(files.text(relative))
        if not isinstance(parsed, Mapping):
            raise MalformedDocument(f"{relative} must be a mapping")
        return parsed

    return read


GAP_IN_OPTIONAL_KEY = "advanced.assumptions.gap_in_optional"


def gap_in_optional_reader(root: Path) -> Callable[[str | None], bool]:
    """Whether `gap_in` is optional for a member (the group's value for None), the group's settings read once and only when
    an Assumption without it is met; where they cannot be read, the default, required, holds."""
    settings: list[GroupConfiguration | None] = []

    def optional_for(member_uuid: str | None) -> bool:
        if not settings:
            try:
                settings.append(read_group_settings(root).configuration)
            except KernelError:
                settings.append(None)
        configuration = settings[0]
        return configuration is not None and configuration.setting(GAP_IN_OPTIONAL_KEY, member_uuid).value is True

    return optional_for


def accepted_overturns_unasked_reader(root: Path, summaries: list[DocumentSummary], texts: Callable[[str], str]) -> Callable[[str], bool]:
    """Whether `advanced.assumptions.unasked_overturns_of_accepted` is on for an Assumption's files, the settings and the
    files read only when an accepted Assumption's unaccepted replacement is met; where they cannot be read, off."""
    from convergence_engine_kernel.context_retrieval.assumption_files import danger_setting_paths
    from convergence_engine_kernel.grants.documents import fields_of
    from convergence_engine_kernel.group_configuration.assumption_settings import group_assumption_settings

    def on_for(assumption_uuid: str) -> bool:
        relying = [
            summary.document_uuid
            for summary in summaries
            if summary.kind_name == "change"
            and assumption_uuid in str((fields_of(texts(summary.path)) or {}).get("relies_on_assumptions", ""))
        ]
        try:
            paths = danger_setting_paths(root, {assumption_uuid: relying})[assumption_uuid]
        except KernelError:
            return False
        return group_assumption_settings(root).overturns_unasked(True, paths)

    return on_for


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
            document = load_yaml(files.text(relative))
        except YAMLError as error:
            findings.append(Finding("RUN_LOG", relative, f"does not parse: {str(error).splitlines()[0]}"))
            continue
        findings.extend(check_run_log(relative, document, vocabularies))
        if isinstance(document, dict) and isinstance(document.get("run_log_uuid"), str):
            paths_by_uuid.setdefault(document["run_log_uuid"], []).append(relative)
    findings += [
        Finding("UUID_UNIQUE", paths[0], f"the same UUID is used by {', '.join(paths)}")
        for paths in paths_by_uuid.values()
        if len(paths) > 1
    ]
    return findings


def _retired_documents(kinds: DocumentKinds, deleted: list[DeletedFile], present: frozenset[str]) -> set[tuple[str, str]]:
    """Documents retired by deleting their file (a backlog item, once resolved), so citations written before still resolve."""
    retired = set()
    for path in {file.path for file in deleted} - present:
        located = kinds.locate(PurePosixPath(path))
        if located is not None:
            retired.add((located.kind.cited_as, located.expected_slug))
    return retired


def _retired_summaries(
    files: RepositoryFiles, kinds: DocumentKinds, vocabularies: Vocabularies, deleted: list[DeletedFile], wanted: frozenset[str]
) -> dict[str, DocumentSummary]:
    """Each document retired by deleting its file whose UUID is `wanted`, as its last text in history read it. Every
    deletion of a path is read, since a path may have held more than one document; one `git cat-file --batch` reads them
    all, and only a text whose UUID line names a wanted UUID is parsed."""
    versions = referenceable_uuid_versions(kinds)
    documents = []
    for file in deleted:
        located = kinds.locate(PurePosixPath(file.path))
        if file.path.endswith(".md") and file.path not in files.paths and located is not None:
            documents.append((file, located))
    texts = deleted_texts(files.root, [file for file, _ in documents])
    retired: dict[str, DocumentSummary] = {}
    for file, located in documents:
        text = texts.get(file)
        uuid_line = None if text is None else re.search(rf"^{located.kind.uuid_field}:\s*(\S+)", text, re.MULTILINE)
        if uuid_line is None or uuid_line.group(1) not in wanted or uuid_line.group(1) in retired:
            continue  # the newest deletion of a document is the one read
        summary = check_document(file.path, located, texts[file], vocabularies, versions).summary
        if summary is not None:
            retired[summary.document_uuid] = summary
    return retired


def _check_references(
    files: RepositoryFiles,
    kinds: DocumentKinds,
    vocabularies: Vocabularies,
    local: list[DocumentSummary],
    by_uuid: dict[str, DocumentSummary],
    deleted: list[DeletedFile],
) -> list[Finding]:
    """Reference objects; history is read only when one of them names a document that is not present."""
    unresolved = frozenset(reference.document_uuid for _, reference in checked_references(local)) - by_uuid.keys()
    retired = _retired_summaries(files, kinds, vocabularies, deleted, unresolved) if unresolved else {}
    return check_references(local, by_uuid, retired, _former_titles_reader(files.root))


def _definition_titles(
    files: RepositoryFiles, kinds: DocumentKinds, vocabularies: Vocabularies, local: list[DocumentSummary], deleted: list[DeletedFile]
) -> dict[str, tuple[str, str]]:
    """Each agent definition's title and path, by UUID: those here and in the pinned kernel, then, for a UUID a document's
    `written_by` names that neither holds, one retired by deleting its file, as its last text in history read it."""
    found = {
        definition.document_uuid: (definition.title, _definition_path(files, definition.slug))
        for definition in definition_documents(files.root).values()
    }
    cited = frozenset(cited_definition_uuids(local, files.text)) - found.keys()
    retired = _retired_summaries(files, kinds, vocabularies, deleted, cited) if cited else {}
    found.update(
        {
            document_uuid: (summary.title, summary.path)
            for document_uuid, summary in retired.items()
            if summary.kind_name == AGENT_DEFINITION_KIND and summary.title
        }
    )
    return found


def _definition_path(files: RepositoryFiles, slug: str) -> str:
    """Where an agent definition sits in this repository: its own home, else the kernel's shipped one."""
    own = (AGENT_DEFINITIONS / f"{slug}.md").as_posix()
    return own if files.exists(own) else (SHIPPED_DEFINITIONS / AGENT_DEFINITIONS.name / f"{slug}.md").as_posix()


def _former_titles_reader(root: Path) -> Callable[[DocumentSummary], frozenset[str]]:
    """The titles a document held before, read from its file's history once per document and only when asked."""
    read = cache(lambda path: former_titles(root, path))
    return lambda target: read(target.path)


def _stated_path_findings(files: RepositoryFiles, summary: DocumentSummary) -> list[Finding]:
    """Every path a `paths` field states (a guardrail's `mechanism`) resolves."""
    return [
        Finding("REF_RESOLVES", summary.path, f"{field_name}: `{path}` does not exist")
        for field_name, path in summary.stated_paths
        if not files.exists(path)
    ]


# The repository's tool configurations, whose keys may be written in backticks in prose and equal a document's slug.
CONFIGURATION_FILES = (CONFIG_FILE, ".engine-review.yaml", "context-recipes.yaml")
KERNEL_DISTRIBUTION = "convergence-engine-kernel"


def tool_names(files: RepositoryFiles) -> set[str]:
    """The commands the kernel and this repository install, named in prose as tools (`engine-lint`), never as documents."""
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
    """The skills invoked by name, never documents: the kernel's review-battery skill, which every repository installs,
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


def ordinary_words(files: RepositoryFiles, kinds: DocumentKinds, vocabularies: Vocabularies) -> frozenset[str]:
    """Backticked words that are not citations even when they equal a slug: vocabulary values, field names and the keys
    inside structured fields, configuration keys, and tool and skill names."""
    words = {value for values in vocabularies.values.values() for value in values}
    words |= {field.name for kind in kinds.kinds for field in kind.fields}
    words |= {name for kind in kinds.kinds for name in (kind.name, kind.cited_as)}  # a kind is named in backticks, as `decision`
    words |= tool_names(files) | skill_names(files.root) | STRUCTURE_KEYS
    for configuration in CONFIGURATION_FILES:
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
    kinds: DocumentKinds,
    vocabularies: Vocabularies,
    local: list[DocumentSummary],
    installed: list[DocumentSummary],
    deleted: list[DeletedFile],
) -> list[Finding]:
    slugs = build_slug_index([*local, *installed], ordinary_words(files, kinds, vocabularies))
    citations = build_citation_index(
        (kind.cited_as for kind in kinds.kinds),
        [*local, *installed],
        _retired_documents(kinds, deleted, files.paths),
        config.pending_citations,
    )
    findings = check_stale_pending(config.pending_citations, citations, CONFIG_FILE)
    for relative, text in sorted(texts.items()):
        if relative not in config.forbidden_term_exempt_files:
            findings.extend(check_forbidden_terms(relative, text, config.forbidden_terms))
        findings.extend(check_secrets(relative, text))
        if not _in_dirs(relative, config.prose_citation_exempt_dirs):
            findings.extend(check_own_files_cited_by_path(relative, text, config.code_host))
        if relative.endswith(".md") and not _in_dirs(relative, config.prose_citation_exempt_dirs):
            findings.extend(check_links(relative, text, files.exists))
            findings.extend(check_prose_citations(relative, text, citations))
            findings.extend(check_dates_beside_references(relative, text, citations))
            findings.extend(check_bare_slugs(relative, text, slugs))
    findings.extend(_check_citation_graph(files, texts, kinds, local, installed, deleted, citations))
    for summary in local:
        findings.extend(_stated_path_findings(files, summary))
    return findings


def _renamed_documents(
    files: RepositoryFiles,
    kinds: DocumentKinds,
    present: list[DocumentSummary],
    deleted: list[DeletedFile],
    cited: set[tuple[str, str]],
) -> dict[tuple[str, str], tuple[str, str]]:
    """Each cited former name of a document still present under another: a deleted file whose UUID a present document holds.
    History is read only for the deleted files the cited names point at."""
    by_uuid = {summary.document_uuid: (summary.cited_as, summary.slug) for summary in present}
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
    kinds: DocumentKinds,
    local: list[DocumentSummary],
    installed: list[DocumentSummary],
    deleted: list[DeletedFile],
    citations: CitationIndex,
) -> list[Finding]:
    """Inside documents: no citation names a former name (REF_FORMER_NAME), and a relation stated in prose has its typed
    field (RELATION_IN_PROSE)."""
    document_texts = {summary.path: texts[summary.path] for summary in local if summary.path in texts}
    pattern = citations.pattern()
    retired_only = {
        cited
        for text in document_texts.values()
        for cited in pattern.findall(text)
        if cited in citations.retired and cited not in citations.current
    }
    renamed = _renamed_documents(files, kinds, [*local, *installed], deleted, retired_only) if retired_only else {}
    context = RelationContext(
        uuid_of={(summary.cited_as, summary.slug): summary.document_uuid for summary in [*local, *installed]},
        kind_governed_by={kind.name: frozenset(item.partition(" § ")[0] for item in kind.governed_by) for kind in kinds.kinds},
    )
    findings: list[Finding] = []
    for summary in local:
        text = document_texts.get(summary.path)
        if text is None:
            continue
        if renamed:
            findings.extend(check_former_names(summary.path, text, citations, renamed))
        findings.extend(check_relations_in_prose(summary, text, citations, context))
    return findings


def _check_citation_versions(files: RepositoryFiles, local: list[DocumentSummary]) -> list[Finding]:
    """Citations name a version the document has had, or a pending one whose Change is here or merged; no result keeps
    the retired read-at commit.

    Needs the version index, so it runs only when a citation names a version; where git cannot answer (a shallow clone,
    no default branch), each such document is reported as unchecked instead.
    """
    retired = retired_read_point_findings(local)
    local_uuids = frozenset(summary.document_uuid for summary in local)
    if not has_versions(local, local_uuids):
        return retired
    try:
        index = refresh_version_index(files.root)
    except HistoryUnavailable as error:
        return retired + unchecked_findings(local, str(error), local_uuids)
    open_covering: dict[str, set[str]] = {}
    for path in sorted(path for path in files.paths if is_change_record_path(path)):
        declaration = change_declaration(files.text(path))
        if declaration is not None:
            for item in declaration.covered:
                open_covering.setdefault(item.document_uuid, set()).add(declaration.change_uuid)

    def merged_changes(document_uuid: str) -> dict[str, int]:
        history = version_queries.document_history(index, document_uuid)
        return {row.change_uuid: history.number_at(row.seq) for row in history.rows}

    lookup = VersionLookup(
        current_number=lambda document_uuid: version_queries.document_number(index, document_uuid),
        merged_changes=merged_changes,
        open_changes=lambda document_uuid: frozenset(open_covering.get(document_uuid, ())),
    )
    return retired + check_versions(local, local_uuids, lookup)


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
    findings = [
        Finding("SHAPE_CURRENT", name, f"is a kinds declaration under its old name, read by no tool: run `{MIGRATE_COMMAND}`")
        for name in sorted(files.paths)
        if PurePosixPath(name).name == OLD_KIND_DECLARATION_FILE
    ]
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
    known_documents: Sequence[DocumentSummary] = (),
    read_workspace: WorkspaceReader | None = None,
) -> tuple[list[Finding], list[DocumentSummary]]:
    """Every check over the files under `root` but outside `excluded_subtrees` (the projects below it, each linted with
    the standard modules in force there), and the documents found. `known_documents` are documents elsewhere in the repository that
    these may cite. `read_workspace` reads another workspace's members and grants (default: through this
    machine's directory)."""
    modules = modules or no_modules()
    paths = frozenset(path for path in _walk(root, config.excluded_dirs) if project_of(path, excluded_subtrees) is None)
    files = RepositoryFiles(root=root, paths=paths)
    texts = {path: files.text(path) for path in files.paths if PurePosixPath(path).suffix in config.scanned_suffixes}
    kinds, vocabularies, declaration_findings = _with_held_kinds(files, modules, vocabularies)

    findings, local = _check_documents(files, texts, config, kinds, vocabularies, changed)
    # Only a workspace reads the files a document lists in owned_files as the document's; elsewhere they are content as before.
    owned_paths = owned_file_paths(local) if config.is_workspace else frozenset()
    findings = [finding for finding in findings if not (finding.check_id == "UNRECOGNIZED_DOCUMENT" and finding.path in owned_paths)]
    if config.is_workspace:
        findings.extend(check_owned_files_in_folder(local))
    findings.extend(declaration_findings)
    installed = [*_installed_documents(root, modules, vocabularies), *known_documents]
    by_uuid = documents_by_uuid(local, installed)
    deleted = deleted_files(root)
    findings.extend(_check_kind_repository(files, config, kinds))
    findings.extend(_check_content_kinds(files, config, kinds, owned_paths))
    findings.extend(_check_declaration(files, modules, frozenset(config.severities), vocabularies))
    findings.extend(_check_modules_held(files, config))
    findings.extend(_check_own_conditional_parts(files, modules))
    findings.extend(check_bundles(files.paths, files.text, module_standings()))
    findings.extend(check_unique_uuids(local, installed))
    findings.extend(check_unique_slugs(local))
    findings.extend(_check_references(files, kinds, vocabularies, local, by_uuid, deleted))
    findings.extend(check_mark_corrections(files.root, local))
    findings.extend(check_sources_unedited(files.root, local))
    findings.extend(check_relationships(local, installed, by_uuid))
    findings.extend(check_decision_principles(local, config.decisions_require_principles, DECISION_REGISTRY))
    held_module_roots = module_roots(files.paths)
    findings.extend(
        check_principle_placement(
            local, kernel_data_root().resolve() == root.resolve(), lambda path: module_root_of(path, held_module_roots) is not None
        )
    )
    findings.extend(check_tension_pairs(local))
    held_principle_modules = _held_modules_for_principles(files)
    findings.extend(check_principles_stand_alone(local, lambda path: module_root_of(path, held_module_roots), held_principle_modules))
    findings.extend(
        check_tension_requirements(local, installed, lambda path: module_root_of(path, held_module_roots), held_principle_modules)
    )
    findings.extend(check_undeclared_tensions(local, installed))
    findings.extend(check_ended_principles(local, by_uuid))
    findings.extend(_check_index_registries(files, kinds, local))
    findings.extend(_check_documents_indexed(files, config, kinds, local))
    findings.extend(check_standards_backed(local, texts, _index_registry_paths(files, config, kinds)))
    findings.extend(check_stored_standing(local, _held_module_standings(files)))
    findings.extend(_check_configuration_described(files))
    findings.extend(_check_group_configuration(files))
    findings.extend(_check_engine_identity(files, config))
    findings.extend(_check_workspace_identity(files, config))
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
            read_workspace or machine_workspace_reader(),
            modules.module_slug_by_signed_kind,
        )
    )
    change_text = lambda path: texts[path] if path in texts else files.text(path)  # noqa: E731
    findings.extend(check_change_sign_offs(local, change_text, _configuration_reader(files), lambda: paths_named_in_history(root)))
    findings.extend(check_change_paths_policy(local, change_text, config.squash_merge_allowed))
    reference_versions = referenceable_uuid_versions(kinds)
    findings.extend(
        check_change_request_links(
            local,
            change_text,
            vocabularies.of("change-origins"),
            lambda entry: reference_object_problem(entry, reference_versions, ()),
        )
    )
    findings.extend(check_change_conformance(local, change_text))
    findings.extend(check_change_coverage(local, lambda path: texts[path] if path in texts else files.text(path)))
    findings.extend(check_change_scopes(local, change_text))
    roots = module_roots(files.paths)
    findings.extend(check_scopes_resolve(local, _known_modules(files, modules), lambda path: module_root_of(path, roots) is not None))
    findings.extend(check_agent_definitions(local, change_text))
    attestations = {summary.document_uuid: summary.title for summary in [*local, *known_documents] if summary.kind_name == ATTESTATION_KIND}
    definitions = _definition_titles(files, kinds, vocabularies, local, deleted)
    written_by_context = WrittenByContext(
        _known_models(root),
        not config.is_workspace,
        lambda entry: reference_object_problem(entry, reference_versions, ()),
        lambda document_uuid: definitions[document_uuid][0] if document_uuid in definitions else None,
        lambda document_uuid: attestations.get(document_uuid),
        # An official repository's briefs are kept in a member's own workspace, which it never reads: a digest is checked
        # only where the brief is stored here.
        lambda digest: not config.is_workspace or f"{BRIEFS_DIRECTORY}/{digest}.yaml" in files.paths,
    )
    findings.extend(
        check_written_by(
            local, change_text, kinds, written_by_context, definitions, cache(lambda document_uuid, path: former_titles(files.root, path))
        )
    )
    findings.extend(check_attestations(local, change_text, kinds, written_by_context))
    findings.extend(check_objections_raised(local, change_text))
    findings.extend(
        check_stored_briefs(
            sorted(files.paths), files.text, config.personal_data_permitted, tuple(term.term for term in config.forbidden_terms)
        )
    )
    findings.extend(_check_known_models(root, local, change_text, kinds))
    findings.extend(_attestation_unsigned(local))
    findings.extend(_check_run_logs(files, vocabularies))
    findings.extend(_check_procedures(files, modules))
    findings.extend(_check_conflict_markers(files, excluded_subtrees))
    findings.extend(_check_text(files, texts, config, kinds, vocabularies, local, installed, deleted))
    findings.extend(_check_terms(files, texts, config))
    findings.extend(_run_providers(root, config, modules, files, local))
    findings.extend(_check_citation_versions(files, local))
    findings.extend(_check_union_tables(files, texts))
    findings.extend(_check_shapes_current(files))
    document_text = lambda path: texts[path] if path in texts else files.text(path)  # noqa: E731
    findings.extend(check_assumption_gates(local, document_text))
    findings.extend(check_assumption_gaps(local, document_text, gap_in_optional_reader(root)))
    findings.extend(check_assumption_overturns(local, document_text, lambda entry: reference_object_problem(entry, reference_versions, ())))
    findings.extend(check_asks_and_losses(local, document_text, read_vocabulary("ask-answers")))
    findings.extend(check_assumption_lock(local, document_text, accepted_overturns_unasked_reader(root, local, document_text)))
    waivers, waiver_findings = read_waivers(local, document_text, by_uuid, files.exists, guardrails_in_force(root, modules))
    findings = apply_waivers([*findings, *waiver_findings], waivers)
    kept = [finding for finding in findings if config.severities[finding.check_id] != "off"]
    return sorted(kept, key=lambda finding: (finding.path, finding.check_id, finding.message)), local


def lint_repository(
    root: Path,
    config: LintConfig,
    vocabularies: Vocabularies,
    changed: frozenset[str] | None = None,
    kinds: DocumentKinds | None = None,
    modules: LoadedModules | None = None,
    read_workspace: WorkspaceReader | None = None,
) -> list[Finding]:
    """Every check over the repository. `changed`, when given, limits the title check to those paths. `modules` are
    the selected standard modules, loaded; their kinds are read as documents and their listed check providers run."""
    modules = modules or no_modules()
    if kinds is not None:
        modules = replace(modules, kinds=kinds)
    return lint_scope(root, config, vocabularies, changed, modules, read_workspace=read_workspace)[0]


def lint_every_scope(root: Path, since: str, all_titles: bool) -> list[tuple[Finding, str]]:
    """The root, outside its projects, with the root's standard modules; then each project, as its own tree, with the standard modules in
    force there. A project's documents may cite the root's. A project with its own `.engine-lint.yaml` is linted by it."""
    projects = project_directories(root)
    modules = load_selected_modules(root)
    config = read_config(root, modules.kinds, modules.check_ids | held_check_ids(root, module_standings()))
    changed = None if all_titles else changed_paths(root, since)
    root_findings, root_documents = lint_scope(
        root, config, vocabularies_for(modules, [root]), changed, modules, excluded_subtrees=projects
    )
    findings = [(finding, config.severities[finding.check_id]) for finding in root_findings]
    for project in projects:
        project_root = root / project
        project_modules = load_selected_modules(root, project)
        configured_at = project_root if (project_root / CONFIG_FILE).is_file() else root
        held = held_check_ids(project_root, module_standings())
        project_config = read_config(configured_at, project_modules.kinds, project_modules.check_ids | held)
        project_changed = None if all_titles else changed_paths(project_root, since)
        project_findings, _ = lint_scope(
            project_root,
            project_config,
            vocabularies_for(project_modules, [project_root, root]),
            project_changed,
            project_modules,
            known_documents=root_documents,
        )
        findings.extend(
            (replace(finding, path=f"{project}/{finding.path}"), project_config.severities[finding.check_id])
            for finding in project_findings
        )
    return findings
