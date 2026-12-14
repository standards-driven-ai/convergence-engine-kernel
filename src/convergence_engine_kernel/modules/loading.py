"""Loading the standard modules in force at a repository's root or in one of its projects, from the cache, for the kernel's tools.

No network: what `engine-module sync` put in the cache is read and checked against the lock, which `engine-module lock`
closed over every requirement; nothing here walks `requires` to find more. A selection the lock does not match, a standard module
missing from the cache or changed there, a malformed manifest, an unmet requirement, a ring of requirements, a slot or a
type broken, a principle defined twice and a kind or check ID claimed twice each stop the tool with a message naming
the fix.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from convergence_engine_kernel.declarations import WORKSPACE_REPOSITORIES, check_declaration, declared_template_problems
from convergence_engine_kernel.errors import MalformedRecord, ModuleResolutionFailed, ModulesNotSynced
from convergence_engine_kernel.kernel_data import kernel_data_root, read_vocabulary
from convergence_engine_kernel.lint.findings import CHECK_IDS
from convergence_engine_kernel.modules.cache import cached_digest, module_directory
from convergence_engine_kernel.modules.facets import (
    CONDITIONAL_PARTS_DIRECTORY,
    FACET_REGISTRY,
    REPOSITORY_DEFINER,
    FacetInstanceInForce,
    FacetRegistry,
    PartLocation,
    applied_markdown,
    applied_part_paths,
    applied_paths,
    instance_slugs,
    parse_facet_registry,
    part_location,
    record_with_parts,
)
from convergence_engine_kernel.modules.lock_checks import principle_problems
from convergence_engine_kernel.modules.manifest import (
    MANIFEST_FILE,
    CheckProviderDeclaration,
    ClosedQuestionProviderDeclaration,
    ModuleManifest,
)
from convergence_engine_kernel.modules.projects import project_directories, project_of
from convergence_engine_kernel.modules.requirements import requirement_problems, requirement_rings
from convergence_engine_kernel.modules.resolution import checked_manifest
from convergence_engine_kernel.modules.selection import (
    LOCK_FILE,
    SELECTION_FILE,
    Lock,
    LockedModule,
    Selection,
    WorkingEngine,
    lock_staleness,
    parse_lock,
    parse_selection,
    selection_digest,
    with_root_sources,
)
from convergence_engine_kernel.modules.slots import SLOT_REGISTRY, SlotVocabulary, slot_problems, slot_vocabulary
from convergence_engine_kernel.modules.types import type_check
from convergence_engine_kernel.record_kinds import (
    DECLARATION_FILE,
    ExtensionDeclaration,
    LocatedRecord,
    RecordKinds,
    accepted_declarations,
    kernel_kinds,
    kinds_with_extensions,
    read_declaration,
    repository_declaration,
)
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

STANDINGS_VOCABULARY = "standings"


@dataclass(frozen=True)
class LoadedModule:
    locked: LockedModule
    manifest: ModuleManifest
    directory: Path  # the standard module's files in the cache
    declaration: Any  # its parsed record-kinds declaration, None when it declares no kinds

    def file(self, relative: str) -> Path:
        return self.directory / relative

    def markdown_files(self) -> dict[str, str]:
        """Every Markdown file of the standard module, by module-relative path, as cached: core and conditional parts."""
        return {
            path.relative_to(self.directory).as_posix(): path.read_text(encoding="utf-8")
            for path in sorted(self.directory.rglob("*.md"))
            if path.is_file()
        }

    def session_paths(self, facet_instances: Iterable[FacetInstanceInForce]) -> tuple[str, ...]:
        """The module-relative Markdown paths a session may be handed while `facet_instances` are in force: the core, then
        the conditional parts that apply. The rest stay in the cache, never handed to a session."""
        return applied_paths(self.markdown_files(), instance_slugs(facet_instances))

    def session_records(self, facet_instances: Iterable[FacetInstanceInForce]) -> dict[str, str]:
        """Each core Markdown file as a session is handed it: its text, with the conditional parts that apply appended."""
        return applied_markdown(self.markdown_files(), instance_slugs(facet_instances))

    @property
    def kind_names(self) -> frozenset[str]:
        return frozenset(kind["name"] for kind in self.declaration["kinds"]) if self.declaration is not None else frozenset()

    @property
    def declaration_label(self) -> str:
        return f"standard module {self.manifest.module_slug}, {self.manifest.record_kinds}"


@dataclass(frozen=True)
class LoadedModules:
    modules: tuple[LoadedModule, ...]
    kinds: RecordKinds  # the kernel's kinds, then each standard module's, then the repository's own
    declarations: tuple[ExtensionDeclaration, ...] = ()  # every declaration read beside the kernel's, in that order
    facet_instances: tuple[FacetInstanceInForce, ...] = ()  # the facet instances in force there, as the lock records them

    def module(self, module_slug: str) -> LoadedModule | None:
        return next((module for module in self.modules if module.manifest.module_slug == module_slug), None)

    def session_records(self, module_slug: str) -> dict[str, str]:
        """A standard module in force's records as a session is handed them (`LoadedModule.session_records`)."""
        module = self.module(module_slug)
        if module is None:
            raise ModuleResolutionFailed(f"no standard module {module_slug} is in force here")
        return module.session_records(self.facet_instances)

    def declared_kinds_besides(self, path: Path) -> list[dict[str, Any]]:
        """The kinds every declaration but the file at `path` states, raw: what that file is checked against."""
        resolved = path.resolve()
        return [kind for declaration in self.declarations if declaration.path != resolved for kind in declaration.kinds]

    def declaring_directory(self, kind_name: str) -> Path | None:
        """The directory a kind's `template` is relative to: the kernel's data root, the selected standard module that declares it,
        or the directory of the repository's (or a project's) own declaration; None for a kind none of them declares."""
        if kind_name in kernel_kinds().names:
            return kernel_data_root()
        for module in self.modules:
            if kind_name in module.kind_names:
                return module.directory
        for declaration in self.declarations:
            if declaration.path is not None and any(kind.get("name") == kind_name for kind in declaration.kinds):
                return declaration.path.parent
        return None

    def providers(self) -> dict[str, tuple[LoadedModule, CheckProviderDeclaration]]:
        return {provider.provider_slug: (module, provider) for module in self.modules for provider in module.manifest.check_providers}

    def closed_question_providers(self) -> dict[str, tuple[LoadedModule, ClosedQuestionProviderDeclaration]]:
        return {
            provider.provider_slug: (module, provider) for module in self.modules for provider in module.manifest.closed_question_providers
        }

    @property
    def module_slug_by_signed_kind(self) -> dict[str, str]:
        """Each kind a selected standard module declares with a `signed_by`, mapped to that module's slug: a grant may name the
        kind's capability qualified by it (guideline:members-and-grants § Grants)."""
        return {kind["name"]: module.manifest.module_slug for module, kind in self._signed_module_kinds()}

    @property
    def signing_capabilities(self) -> frozenset[str]:
        """The capabilities the selected standard modules' kinds are signed by: known capabilities wherever they are selected."""
        return frozenset(kind["signed_by"] for _, kind in self._signed_module_kinds())

    def _signed_module_kinds(self) -> list[tuple[LoadedModule, dict[str, Any]]]:
        return [
            (module, kind)
            for module in self.modules
            if module.declaration is not None
            for kind in module.declaration["kinds"]
            if kind.get("signed_by") is not None
        ]

    @property
    def check_ids(self) -> frozenset[str]:
        return frozenset(
            check_id for module in self.modules for provider in module.manifest.check_providers for check_id in provider.check_ids
        )


def no_modules() -> LoadedModules:
    return LoadedModules(modules=(), kinds=kernel_kinds())


def _read_yaml(path: Path, label: str) -> object:
    try:
        return load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedRecord(f"{label} does not parse: {str(error).splitlines()[0]}") from error


def _label(project: str | None, file_name: str) -> str:
    return f"{project}/{file_name}" if project else file_name


def selection_text(root: Path, project: str | None = None) -> str | None:
    """The selection's text as written, at the root or in a project; None when there is none."""
    path = (root / project if project else root) / SELECTION_FILE
    return path.read_text(encoding="utf-8") if path.is_file() else None


def read_selection(root: Path, project: str | None = None) -> Selection | None:
    path = (root / project if project else root) / SELECTION_FILE
    label = _label(project, SELECTION_FILE)
    return parse_selection(_read_yaml(path, label), is_project=project is not None, label=label) if path.is_file() else None


def read_lock(root: Path, project: str | None = None) -> Lock | None:
    path = (root / project if project else root) / LOCK_FILE
    label = _label(project, LOCK_FILE)
    return parse_lock(_read_yaml(path, label), label) if path.is_file() else None


def scope_digest(root: Path, project: str | None, project_text: str | None = None) -> str:
    """The digest a lock records: of the root's selection, then, for a project, of the project's."""
    root_text = selection_text(root) or ""
    if project is None:
        return selection_digest(root_text)
    return selection_digest(root_text, project_text if project_text is not None else selection_text(root, project) or "")


def module_standings() -> frozenset[str]:
    return read_vocabulary(STANDINGS_VOCABULARY)


FileReader = Callable[[str], str | None]  # a module-relative or repository-relative path's text; None when absent


def read_slot_vocabulary(root: Path, modules: Iterable[tuple[str, FileReader]]) -> SlotVocabulary:
    """The slots defined in force: in the repository's own `registries/`, then in each standard module's."""

    def own(relative: str) -> str | None:
        path = root / relative
        return path.read_text(encoding="utf-8") if path.is_file() else None

    readers = [("this repository", own), *((f"standard module {slug}", reader) for slug, reader in modules)]
    found: list[tuple[str, str]] = []
    for where, reader in readers:
        text = reader(SLOT_REGISTRY)
        if text is not None:
            found.append((f"{SLOT_REGISTRY} in {where}", text))
    return slot_vocabulary(found)


def read_facet_definitions(root: Path, modules: Iterable[tuple[str, FileReader]]) -> dict[str, FacetRegistry]:
    """The facet types and instances defined in force, by definer: each standard module's facet registry (by module_uuid), then the
    repository's own (`REPOSITORY_DEFINER`). A malformed registry stops the tool, naming it."""
    found: dict[str, FacetRegistry] = {}
    own = root / FACET_REGISTRY
    readers: list[tuple[str, str, FileReader]] = [
        *((module_uuid, f"{FACET_REGISTRY} in standard module {module_uuid}", reader) for module_uuid, reader in modules),
        (REPOSITORY_DEFINER, f"{FACET_REGISTRY} in this repository", lambda _: own.read_text(encoding="utf-8") if own.is_file() else None),
    ]
    for definer, label, reader in readers:
        text = reader(FACET_REGISTRY)
        if text is not None:
            found[definer] = parse_facet_registry(text, label)
    return found


def _repository_parts(root: Path, record_path: str, in_force: frozenset[str]) -> list[tuple[PartLocation, str]]:
    """The repository's own conditional parts for one of its records that apply while `in_force`."""
    candidates = [f"{CONDITIONAL_PARTS_DIRECTORY}/{instance}/{record_path}" for instance in in_force]
    present = [path for path in candidates if (root / path).is_file()]
    return [
        (location, (root / path).read_text(encoding="utf-8"))
        for path in applied_part_paths(present, in_force)
        if (location := part_location(path)) is not None
    ]


def session_text(root: Path, relative: str, projects: Sequence[str] = ()) -> str | None:
    """A record as a session is handed it: its text with the conditional parts in force appended, for a core record of a
    standard module in the cache or one of the repository's own; None for any other file, or one with no part applied."""
    project = project_of(relative, projects)
    loaded = load_selected_modules(root, project)
    in_force = instance_slugs(loaded.facet_instances)
    if not in_force or not relative.endswith(".md"):
        return None
    path = root / relative
    for module in loaded.modules:
        directory = module.directory.resolve()
        if path.resolve().is_relative_to(directory):
            module_relative = path.resolve().relative_to(directory).as_posix()
            text = module.session_records(loaded.facet_instances).get(module_relative)
            return text if text is not None and text != module.file(module_relative).read_text(encoding="utf-8") else None
    if part_location(relative) is not None or not path.is_file():
        return None
    own_root = root / project if project is not None else root
    record_path = path.relative_to(own_root).as_posix()
    parts = _repository_parts(own_root, record_path, in_force)
    return record_with_parts(path.read_text(encoding="utf-8"), parts) if parts else None


def required_slots(engines: Iterable[WorkingEngine]) -> dict[str, Sequence[str]]:
    return {engine.engine_slug: engine.required_slots for engine in engines}


def _directory_reader(directory: Path) -> FileReader:
    def read(relative: str) -> str | None:
        path = directory / relative
        return path.read_text(encoding="utf-8") if path.is_file() else None

    return read


def _provider_collisions(modules: tuple[LoadedModule, ...]) -> list[str]:
    """A provider slug or check ID claimed twice, or a check ID the kernel already has."""
    problems = []
    seen_providers: dict[str, str] = {}
    seen_checks: dict[str, str] = {check_id: "the kernel" for check_id in CHECK_IDS}
    seen_closed_question_providers: dict[str, str] = {}
    for module in modules:
        claimant = module.manifest.module_slug
        for closed_question_provider in module.manifest.closed_question_providers:
            slug = closed_question_provider.provider_slug
            earlier = seen_closed_question_providers.get(slug)
            if earlier is not None:
                problems.append(f"the closed-question provider {slug} is claimed by {earlier} and {claimant}")
            seen_closed_question_providers[slug] = claimant
        for provider in module.manifest.check_providers:
            earlier = seen_providers.get(provider.provider_slug)
            if earlier is not None:
                problems.append(f"the check provider {provider.provider_slug} is claimed by {earlier} and {claimant}")
            seen_providers[provider.provider_slug] = claimant
        for check_id in module.manifest.check_ids:
            if check_id in seen_checks:
                problems.append(f"the check ID {check_id} is claimed by {seen_checks[check_id]} and {claimant}")
            seen_checks[check_id] = claimant
    return problems


def _require_templates(directory: Path, label: str, declaration: Any) -> None:
    """A selected standard module's kinds each have the template they name, matching them; the selecting repository cannot fix
    one that does not, so loading stops (guideline:record-kind-standard)."""
    if check_declaration(declaration):
        return  # the kind checks that follow name what is wrong with the declaration itself

    def read_template(template: str) -> str | None:
        path = directory / template
        return path.read_text(encoding="utf-8") if path.is_file() else None

    problems = declared_template_problems(declaration, read_template)
    if problems:
        raise MalformedRecord(f"{label}: KIND_TEMPLATE: " + "; ".join(problems))


def _load_module(root: Path, locked: LockedModule, standings: frozenset[str]) -> LoadedModule:
    directory = module_directory(root, locked.module_uuid, locked.commit)
    digest = cached_digest(root, locked.module_uuid, locked.commit)
    if digest is None:
        raise ModulesNotSynced(f"{locked.module_slug} is locked but not in the cache; run `engine-module sync`")
    if digest != locked.content_sha256:
        raise ModulesNotSynced(f"{locked.module_slug}'s cached files differ from the lock; run `engine-module sync` to fetch them again")
    manifest = checked_manifest(
        _read_yaml(directory / MANIFEST_FILE, f"{locked.module_slug}/{MANIFEST_FILE}"), locked.module_slug, standings
    )
    if manifest.reference != locked.reference:
        raise ModulesNotSynced(f"{locked.module_slug}'s cached manifest does not match the lock; run `engine-module lock`")
    declaration = None
    if manifest.record_kinds is not None:
        label = f"standard module {manifest.module_slug}, {manifest.record_kinds}"
        declaration = read_declaration((directory / manifest.record_kinds).read_text(encoding="utf-8"), label)
        _require_templates(directory, label, declaration)
    return LoadedModule(locked=locked, manifest=manifest, directory=directory, declaration=declaration)


def load_modules(
    root: Path, selection: Selection, lock: Lock, project: str | None = None, engines: Iterable[WorkingEngine] = ()
) -> LoadedModules:
    """The standard modules `lock` lists, from the cache at `root`; `project` names the project whose selection it is, and
    `engines` every engine working there (the root's and the project's)."""
    stale = lock_staleness(selection, lock, scope_digest(root, project), is_project=project is not None)
    if stale:
        raise ModuleResolutionFailed(
            f"{_label(project, LOCK_FILE)} does not match the selections: " + "; ".join(stale) + "; run `engine-module lock`"
        )
    standings = module_standings()
    modules = tuple(_load_module(root, entry, standings) for entry in sorted(lock.modules, key=lambda entry: entry.module_slug))
    manifests = [module.manifest for module in modules]
    vocabulary = read_slot_vocabulary(root, ((module.manifest.module_slug, _directory_reader(module.directory)) for module in modules))
    engines = list(engines)
    paths = (
        (module.manifest.module_slug, (path.relative_to(module.directory).as_posix() for path in module.directory.rglob("*.md")))
        for module in modules
    )
    problems = (
        requirement_problems(manifests)
        + requirement_rings(manifests)
        + slot_problems(manifests, vocabulary, required_slots(engines))
        + _provider_collisions(modules)
        + principle_problems(paths)
        + list(type_check(manifests, (engine.engine_slug for engine in engines)).problems)
    )
    if problems:
        raise ModuleResolutionFailed("; ".join(problems))
    declarations = [(module.declaration_label, module.declaration) for module in modules if module.declaration is not None]
    return LoadedModules(
        modules=modules,
        kinds=kinds_with_extensions(declarations),
        declarations=tuple(ExtensionDeclaration(label=label, raw=raw) for label, raw in declarations),
        facet_instances=lock.facet_instances,
    )


def with_own_kinds(loaded: LoadedModules, root: Path, project: str | None = None) -> LoadedModules:
    """`loaded`, with the kinds the repository declares in its own `record-kinds.yaml` after the standard modules' (and a
    project's own after the root's). An own declaration that breaks a header rule or collides is left out here and
    reported by lint (decision:2026-11-26-record-kinds-are-extended-by-declaration)."""
    own = [repository_declaration(root)]
    if project is not None:
        own.append(repository_declaration(root / project, f"{project}/{DECLARATION_FILE}"))
    module_declarations = [declaration for declaration in loaded.declarations if declaration.path is None]
    kinds, taken = accepted_declarations(module_declarations, [declaration for declaration in own if declaration is not None])
    return LoadedModules(modules=loaded.modules, kinds=kinds, declarations=taken, facet_instances=loaded.facet_instances)


def with_declaring_repository_kinds(loaded: LoadedModules, declaring_root: Path) -> LoadedModules:
    """`loaded`, the kinds in force in a workspace, with the kinds the repository at `declaring_root` declares in its own
    `record-kinds.yaml` for workspaces (`repository: workspace` or `group`), after the workspace's own. Their templates stay
    relative to the declaring repository. So an engine that declares a kind its records keep in a workspace, such as a
    brief, can create one there; its other kinds are never offered in a workspace. A declaration that breaks a header rule
    or collides with a kind already in force is left out, as a repository's own is."""
    declaration = repository_declaration(declaring_root, f"{declaring_root.name}/{DECLARATION_FILE}")
    if declaration is None:
        return loaded
    held = [kind for kind in declaration.kinds if kind.get("repository") in WORKSPACE_REPOSITORIES]
    if not held:
        return loaded
    workspace_held = ExtensionDeclaration(label=declaration.label, raw={**declaration.raw, "kinds": held}, path=declaration.path)
    module_declarations = [taken for taken in loaded.declarations if taken.path is None]
    own_declarations = [taken for taken in loaded.declarations if taken.path is not None]
    kinds, taken = accepted_declarations(module_declarations, [*own_declarations, workspace_held])
    return LoadedModules(modules=loaded.modules, kinds=kinds, declarations=taken, facet_instances=loaded.facet_instances)


@dataclass(frozen=True)
class KindsInForce:
    """The kinds in force at each path of a repository, as lint reads them: a project's own for a path inside that project,
    read relative to it, and the root's everywhere else."""

    root_kinds: RecordKinds
    project_kinds: Mapping[str, RecordKinds]

    def locate(self, relative_path: PurePosixPath) -> LocatedRecord | None:
        project = project_of(relative_path.as_posix(), tuple(self.project_kinds))
        if project is None:
            return self.root_kinds.locate(relative_path)
        return self.project_kinds[project].locate(relative_path.relative_to(project))


def kinds_in_force(root: Path) -> KindsInForce:
    """The kinds in force at `root` and in each of its projects, the selected standard modules' included. Standard modules that
    cannot be loaded stop the tool, so no record of theirs goes unrecognised."""
    return KindsInForce(
        load_selected_modules(root).kinds,
        {project: load_selected_modules(root, project).kinds for project in project_directories(root)},
    )


def load_selected_modules(root: Path, project: str | None = None) -> LoadedModules:
    """The standard modules in force at `root`, or in `project` (a directory below it with its own selection), loaded from the
    cache at `root`, with the kinds the repository declares itself; no standard modules when there is no selection there."""
    return with_own_kinds(_load_selected(root, project), root, project)


def _load_selected(root: Path, project: str | None) -> LoadedModules:
    selection = read_selection(root, project)
    if selection is None:
        return no_modules()
    engines = list(selection.engines)
    if project is not None:
        root_selection = read_selection(root)
        selection = with_root_sources(selection, root_selection, _label(project, SELECTION_FILE))
        engines = [*(root_selection.engines if root_selection else ()), *engines]
    lock = read_lock(root, project)
    if lock is None:
        raise ModulesNotSynced(f"{_label(project, SELECTION_FILE)} has no {LOCK_FILE}; run `engine-module lock`")
    return load_modules(root, selection, lock, project, engines)
