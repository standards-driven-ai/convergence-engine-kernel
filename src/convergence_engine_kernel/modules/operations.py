"""What `engine-module` does: add a standard module to a selection, add an engine's defaults, lock every pin, sync the cache, list
what is in force, and name the lock that governs a path.

Use-case functions. Each reads the selections and locks (the root's and every project's), resolves through git sources,
and writes selections, locks and the cache only once everything has resolved, so a failure leaves them as they were.
Locking always covers the root and every project, since a project's lock lists the root standard modules in force there too.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import InvalidArgument, ModuleResolutionFailed
from convergence_engine_kernel.modules.bundles import expand, unused_without
from convergence_engine_kernel.modules.cache import (
    cache_root,
    cached_digest,
    content_digest,
    files_in_archive,
    files_in_directory,
    module_directory,
    write_module,
)
from convergence_engine_kernel.modules.engine_slots import (
    STANDARDS_DEFAULT_BUNDLE_FIELD,
    STANDARDS_SLOTS_FIELD,
    DefaultBundle,
    EngineSlot,
    parse_default_bundle,
    parse_standards_slots,
)
from convergence_engine_kernel.modules.facets import (
    FacetInstanceInForce,
    SelectedFacetInstance,
    applied_markdown,
    core_citation_problems,
    facet_instances_in_force,
    instance_slugs,
    unapplied_statements,
)
from convergence_engine_kernel.modules.git_source import GitSource
from convergence_engine_kernel.modules.loading import (
    load_selected_modules,
    module_standings,
    read_facet_definitions,
    read_lock,
    read_selection,
    read_slot_vocabulary,
    required_slots,
    scope_digest,
    selection_text,
)
from convergence_engine_kernel.modules.lock_checks import InForce, closed_lock_check
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE, ModuleManifest, ModuleReference
from convergence_engine_kernel.modules.projects import (
    checked_project_directory,
    in_force,
    lock_path,
    project_directories,
    project_of,
)
from convergence_engine_kernel.modules.requirements import requirement_problems
from convergence_engine_kernel.modules.resolution import (
    ModuleSourceReader,
    ResolvedBundle,
    ResolvedModule,
    checked_manifest,
    directories_named,
    find_bundle,
    find_module,
    resolve_bundle,
    resolve_module,
)
from convergence_engine_kernel.modules.selection import (
    LOCK_FILE,
    SELECTION_FILE,
    Lock,
    LockedBundle,
    LockedModule,
    ModuleSource,
    SelectedBundle,
    SelectedModule,
    Selection,
    WorkingEngine,
    is_allowed_url,
    is_module_rev,
    is_rev,
    lock_staleness,
    render_lock,
    render_selection,
    selection_digest,
    with_root_sources,
)
from convergence_engine_kernel.modules.slots import SlotVocabulary, slot_problems
from convergence_engine_kernel.modules.statements import AlteredStatement, altered_statements, markdown_texts, read_statements
from convergence_engine_kernel.modules.types import type_check, unprovided_uses
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

SourceOpener = Callable[[Path, str], ModuleSourceReader]
Scope = str | None  # a project's directory relative to the root, or None for the root
EMPTY_SELECTION = Selection(sources=(), modules=())


def open_git_source(cache: Path, url: str) -> ModuleSourceReader:
    return GitSource(cache, url)


@dataclass(frozen=True)
class ModuleListing:
    locked: LockedModule
    synced: bool
    manifest: ModuleManifest | None  # None until synced


@dataclass(frozen=True)
class ScopePlan:
    """What one selection resolved to: its own standard modules, and every standard module in force there."""

    project: Scope
    selection_text: str
    in_force: tuple[ResolvedModule, ...]
    bundles: tuple[ResolvedBundle, ...]  # every bundle in force there: the root's, then the project's
    vocabulary: SlotVocabulary
    notices: tuple[str, ...] = ()  # reported when the lock is written, never stopping it
    facet_instances: tuple[FacetInstanceInForce, ...] = ()  # every facet instance in force there, with what put it there

    @property
    def filled_slots(self) -> frozenset[str]:
        return frozenset(slot for module in self.in_force for slot in module.manifest.fills_slots)


@dataclass(frozen=True)
class DefaultsApplied:
    bundle: str | None  # the default bundle added to the selection, if any
    declined: tuple[str, ...]  # its members left out because what they fill was already filled
    added: tuple[str, ...]  # slots whose default standard module was added to the selection
    kept: tuple[str, ...]  # slots already filled there, whose selected standard module stays
    without_default: tuple[str, ...]  # slots the engine names no default for, and nothing fills


def _label(project: Scope) -> str:
    return f"{project}/{SELECTION_FILE}" if project else SELECTION_FILE


def _root_sources(root: Path, scope: Scope) -> dict[str, str]:
    """The root's sources, which a project may name as its own."""
    return {} if scope is None else {source.source_slug: source.url for source in (read_selection(root) or EMPTY_SELECTION).sources}


def _sources_for(project: Scope, selection: Selection, root_selection: Selection | None) -> Selection:
    return selection if project is None else with_root_sources(selection, root_selection, _label(project))


def _fetch_pinned(sources: dict[str, ModuleSourceReader], pins: dict[str, dict[str, list[str]]]) -> None:
    """For each source, every commit pinned there in one fetch, then every pinned standard module's files in one more."""
    for url, by_commit in pins.items():
        source = sources[url]
        source.fetch(by_commit)
        source.prefetch(
            {
                commit: [directory for slug in slugs for directory in directories_named(source, commit, slug)]
                for commit, slugs in by_commit.items()
            }
        )


def _resolve_selected(
    root: Path,
    selection: Selection,
    previous: tuple[LockedModule, ...],
    update: frozenset[str],
    open_source: SourceOpener,
    sources: dict[str, ModuleSourceReader],
) -> list[ResolvedModule]:
    """`sources` holds the sources already opened in this run, by URL, so each lists its tags only once."""
    standings = module_standings()
    previous_by_uuid = {entry.module_uuid: entry for entry in previous}
    pins: dict[str, dict[str, list[str]]] = {}  # url -> commit -> the module slugs pinned there
    for selected in selection.modules:
        url = selection.source(selected.source_slug).url
        source = sources.setdefault(url, open_source(cache_root(root), url))
        pins.setdefault(url, {}).setdefault(source.resolve_rev(selected.rev), []).append(selected.module_slug)
    _fetch_pinned(sources, pins)
    return [
        resolve_module(
            sources[selection.source(selected.source_slug).url],
            selected,
            (selected.source_slug, selection.source(selected.source_slug).url),
            previous_by_uuid.get(selected.module_uuid),
            selected.module_slug in update,
            standings,
        )
        for selected in selection.modules
    ]


def _module_reader(module: ResolvedModule) -> Callable[[str], str | None]:
    def read(relative: str) -> str | None:
        content = module.files.get(relative)
        return content.decode("utf-8") if content is not None else None

    return read


def _vocabulary(root: Path, modules: Iterable[ResolvedModule]) -> SlotVocabulary:
    return read_slot_vocabulary(root, ((module.manifest.module_slug, _module_reader(module)) for module in modules))


def _declaration_of(module: ResolvedModule) -> Any:
    """A standard module's document-kinds declaration, parsed; None when it declares none or it does not parse (loading reports that)."""
    path = module.manifest.document_kinds
    if path is None or path not in module.files:
        return None
    try:
        return load_yaml(module.files[path].decode("utf-8"))
    except YAMLError, UnicodeDecodeError:
        return None


@dataclass(frozen=True)
class FacetInstanceSelections:
    """The facet instances listed where a lock is written: the root's selection and bundles, then a project's own."""

    root_selected: tuple[SelectedFacetInstance, ...] = ()
    root_bundled: tuple[tuple[str, tuple[SelectedFacetInstance, ...]], ...] = ()
    project_selected: tuple[SelectedFacetInstance, ...] = ()
    project_bundled: tuple[tuple[str, tuple[SelectedFacetInstance, ...]], ...] = ()


def _bundled_facet_instances(bundles: Iterable[ResolvedBundle]) -> tuple[tuple[str, tuple[SelectedFacetInstance, ...]], ...]:
    return tuple(
        (bundle.locked.bundle_uuid, bundle.manifest.contents.facet_instances)
        for bundle in bundles
        if bundle.manifest.contents.facet_instances
    )


def _check_in_force(
    root: Path,
    project: Scope,
    modules: Iterable[ResolvedModule],
    vocabulary: SlotVocabulary,
    engines: list[WorkingEngine],
    listed: FacetInstanceSelections,
) -> tuple[tuple[str, ...], tuple[FacetInstanceInForce, ...]]:
    """Every rule the closed lock keeps there, stopping on the first broken; the notices it gives otherwise, and the
    facet instances in force there. Citations are checked over the text that applies with those facet instances."""
    modules = list(modules)
    manifests = [module.manifest for module in modules]
    where = f"in the project {project}" if project else "at the root"
    definitions = read_facet_definitions(root, ((module.manifest.module_uuid, _module_reader(module)) for module in modules))
    facet_check = facet_instances_in_force(
        manifests, definitions, listed.root_selected, listed.root_bundled, listed.project_selected, listed.project_bundled
    )
    in_force_slugs = instance_slugs(facet_check.facet_instances)
    in_force = []
    texts_of = [(module.manifest, markdown_texts(module.files)) for module in modules]
    for module, (_, texts) in zip(modules, texts_of, strict=True):
        in_force.append(
            InForce(
                module.manifest,
                module.locked.rev,
                applied_markdown(texts, in_force_slugs),
                _declaration_of(module),
                unapplied_statements(module.manifest, texts, in_force_slugs),
            )
        )
    closed = closed_lock_check(in_force, (engine.engine_slug for engine in engines))
    problems = (
        requirement_problems(manifests)
        + slot_problems(manifests, vocabulary, required_slots(engines))
        + list(facet_check.problems)
        + core_citation_problems(texts_of)
        + list(closed.problems)
    )
    if problems:
        raise ModuleResolutionFailed(f"{where}: " + "; ".join(problems))
    return tuple(f"{where}: {notice}" for notice in (*closed.notices, *facet_check.notices)), facet_check.facet_instances


def _close(
    root: Path,
    selection: Selection,
    modules: tuple[ResolvedModule, ...],
    previous: Lock | None,
    update: frozenset[str],
    left_out: frozenset[str],
    open_source: SourceOpener,
    sources: dict[str, ModuleSourceReader],
) -> tuple[ResolvedModule, ...]:
    """The standard modules with everything they require, directly or through others, walked level by level through the
    manifests and fetched one level at a time. A required standard module nothing selects is taken from its requirer's source at
    the release the previous lock took (unless `update` names it), else at its newest release. A standard module `left_out`
    (named in `without`) is never brought back; the requirement on it then fails."""
    in_lock = {module.locked.module_uuid: module for module in modules}
    earlier = {entry.module_uuid: entry for entry in previous.modules if entry.required_by is not None} if previous else {}
    frontier = list(modules)
    while frontier:
        needed: dict[str, tuple[ModuleReference, ResolvedModule]] = {}
        for module in sorted(frontier, key=lambda module: module.locked.module_slug):
            for required in module.manifest.requires:
                if required.module_uuid not in in_lock and required.module_uuid not in left_out:
                    needed.setdefault(required.module_uuid, (required, module))
        wanted = []
        for required, requirer in sorted(needed.values(), key=lambda pair: pair[0].module_slug):
            url = requirer.locked.url
            source = sources.setdefault(url, open_source(cache_root(root), url))
            kept = earlier.get(required.module_uuid)
            if kept is not None and kept.url == url and required.module_slug not in update:
                rev: str | None = kept.rev
            else:
                rev = source.newest_release(required.module_slug)
            if rev is None:
                raise ModuleResolutionFailed(
                    f"{requirer.locked.module_slug} requires {required.label()}, which nothing selects and which has no release "
                    f"({required.module_slug}-vMAJOR.MINOR.PATCH) at {url}; select it at a commit"
                )
            wanted.append(SelectedModule(required.module_slug, required.module_uuid, requirer.locked.source_slug, rev))
        level = _resolve_selected(
            root, replace(selection, modules=tuple(wanted)), previous.modules if previous else (), update, open_source, sources
        )
        frontier = [
            replace(module, locked=replace(module.locked, required_by=needed[module.locked.module_uuid][1].locked.module_uuid))
            for module in level
        ]
        in_lock.update((module.locked.module_uuid, module) for module in frontier)
    return tuple(in_lock.values())


def _resolve_bundles(
    root: Path,
    selection: Selection,
    previous: tuple[LockedBundle, ...],
    update: frozenset[str],
    open_source: SourceOpener,
    sources: dict[str, ModuleSourceReader],
) -> list[ResolvedBundle]:
    standings = module_standings()
    previous_by_uuid = {entry.bundle_uuid: entry for entry in previous}
    pinned: dict[str, set[str]] = {}
    for wanted in selection.bundles:
        url = selection.source(wanted.source_slug).url
        source = sources.setdefault(url, open_source(cache_root(root), url))
        pinned.setdefault(url, set()).add(source.resolve_rev(wanted.rev))
    for url, commits in pinned.items():
        sources[url].fetch(commits)  # every bundle's commit from one source in one fetch; each reads only its bundle.yaml
    resolved = []
    for wanted in selection.bundles:
        url = selection.source(wanted.source_slug).url
        source = sources[url]
        resolved.append(
            resolve_bundle(
                source,
                wanted,
                (wanted.source_slug, url),
                previous_by_uuid.get(wanted.bundle_uuid),
                wanted.bundle_slug in update,
                standings,
            )
        )
    return resolved


def _resolve_scope(
    root: Path,
    selection: Selection,
    previous: Lock | None,
    update: frozenset[str],
    open_source: SourceOpener,
    sources: dict[str, ModuleSourceReader],
) -> tuple[tuple[ResolvedModule, ...], tuple[ResolvedBundle, ...], frozenset[str]]:
    """One selection's own standard modules, its bundles' members among them, each marked with the bundle it came from; its
    bundles; and the `without` entries a bundle member used."""
    bundles = _resolve_bundles(root, selection, previous.bundles if previous else (), update, open_source, sources)
    expanded = expand(selection, [(bundle.wanted, bundle.manifest) for bundle in bundles])
    resolved = _resolve_selected(root, expanded.selection, previous.modules if previous else (), update, open_source, sources)
    own = tuple(
        replace(module, locked=replace(module.locked, from_bundle=expanded.from_bundle.get(module.locked.module_uuid)))
        for module in resolved
    )
    return own, tuple(bundles), expanded.declined


def _plan(
    root: Path,
    pending: dict[Scope, Selection],
    update: frozenset[str],
    open_source: SourceOpener,
    sources: dict[str, ModuleSourceReader],
    check: bool = True,
) -> list[ScopePlan]:
    """Resolve the root's selection and every project's, with `pending` standing in for selections not yet written.
    `check` False skips the slot and requirement rules, to see what a selection would bring in before settling it."""
    projects = set(project_directories(root)) | {project for project in pending if project is not None}
    scopes: list[Scope] = [None, *sorted(projects)]
    selections = {scope: pending[scope] if scope in pending else read_selection(root, scope) for scope in scopes}
    if all(selection is None for selection in selections.values()):
        raise InvalidArgument(f"{root} has no {SELECTION_FILE}; select a standard module with `engine-module add`")
    previous_locks = {scope: read_lock(root, scope) for scope in scopes}
    selected_slugs = {
        slug
        for selection in selections.values()
        if selection
        for slug in (*(module.module_slug for module in selection.modules), *(bundle.bundle_slug for bundle in selection.bundles))
    } | {entry.module_slug for lock in previous_locks.values() if lock for entry in lock.modules if entry.required_by is not None}
    unknown = sorted(update - selected_slugs)
    if unknown:
        raise InvalidArgument(f"--update names standard modules or bundles that are not selected: {', '.join(unknown)}")
    plans = []
    root_in_force: tuple[ResolvedModule, ...] = ()
    root_bundles: tuple[ResolvedBundle, ...] = ()
    root_engines: list[WorkingEngine] = []
    root_listed = FacetInstanceSelections()
    for scope in scopes:
        selection = selections[scope]
        if selection is None:
            continue
        with_sources = _sources_for(scope, selection, selections[None])
        own, bundles, declined = _resolve_scope(root, with_sources, previous_locks[scope], update, open_source, sources)
        vocabulary = _vocabulary(root, (*root_in_force, *own))
        if scope is None:
            unused = unused_without(selection.without, declined, frozenset())
            if unused:
                raise ModuleResolutionFailed(f"at the root: without names {', '.join(unused)}, which no selected bundle holds")
            modules = own
        else:
            modules = tuple(in_force(root_in_force, own, selection.without, lambda module: module.manifest, vocabulary, declined))
        left_out = frozenset(reference.module_uuid for reference in selection.without)
        modules = _close(root, with_sources, modules, previous_locks[scope], update, left_out, open_source, sources)
        vocabulary = _vocabulary(root, modules)
        engines = [*root_engines, *selection.engines] if scope is not None else list(selection.engines)
        if scope is None:
            listed = FacetInstanceSelections(root_selected=selection.facet_instances, root_bundled=_bundled_facet_instances(bundles))
        else:
            listed = replace(root_listed, project_selected=selection.facet_instances, project_bundled=_bundled_facet_instances(bundles))
        notices, facet_instances = _check_in_force(root, scope, modules, vocabulary, engines, listed) if check else ((), ())
        if scope is None:
            root_in_force, root_bundles, root_engines, root_listed = modules, bundles, list(selection.engines), listed
        text = render_selection(selection) if scope in pending else selection_text(root, scope) or ""
        in_force_bundles = bundles if scope is None else (*root_bundles, *bundles)
        plans.append(ScopePlan(scope, text, modules, in_force_bundles, vocabulary, notices, facet_instances))
    return plans


def _commit(root: Path, plans: list[ScopePlan], written: Iterable[Scope]) -> dict[Scope, Lock]:
    """Write the cache, the selections in `written`, and every lock."""
    written = set(written)
    for plan in plans:
        for module in plan.in_force:
            if cached_digest(root, module.locked.module_uuid, module.locked.commit) != module.locked.content_sha256:
                write_module(module_directory(root, module.locked.module_uuid, module.locked.commit), module.files)
    root_text = next((plan.selection_text for plan in plans if plan.project is None), "")
    locks = {}
    for plan in plans:
        if plan.project in written:
            (root / plan.project if plan.project else root).joinpath(SELECTION_FILE).write_text(plan.selection_text, encoding="utf-8")
        digest = selection_digest(root_text) if plan.project is None else selection_digest(root_text, plan.selection_text)
        lock = Lock(
            selection_sha256=digest,
            modules=tuple(module.locked for module in plan.in_force),
            bundles=tuple(bundle.locked for bundle in plan.bundles),
            facet_instances=plan.facet_instances,
        )
        lock_path(root, plan.project).write_text(render_lock(lock), encoding="utf-8")
        locks[plan.project] = lock
    return locks


@dataclass(frozen=True)
class LockReport:
    """What writing the locks found: each lock, the notices the rules gave, and, for each standard module whose pin moved, the
    statements whose text changed, appeared or went (a consumer's own list of what the release altered)."""

    locks: dict[Scope, Lock]
    notices: tuple[str, ...]
    altered: dict[str, tuple[AlteredStatement, ...]]  # module_slug -> its altered statements


def _altered(root: Path, plans: list[ScopePlan]) -> dict[str, tuple[AlteredStatement, ...]]:
    """For each standard module whose locked commit moved, its statements compared between the old cached state and the new.
    A standard module whose old state is not in the cache is compared with nothing and left out."""
    altered: dict[str, tuple[AlteredStatement, ...]] = {}
    for plan in plans:
        previous = read_lock(root, plan.project)
        old_commits = {entry.module_uuid: entry.commit for entry in previous.modules} if previous else {}
        for module in plan.in_force:
            locked = module.locked
            old_commit = old_commits.get(locked.module_uuid)
            old_directory = module_directory(root, locked.module_uuid, old_commit) if old_commit else None
            if old_commit is None or old_commit == locked.commit or old_directory is None or not old_directory.is_dir():
                continue
            before = read_statements(locked.module_slug, markdown_texts(files_in_directory(old_directory)))
            after = read_statements(locked.module_slug, markdown_texts(module.files))
            changes = altered_statements(before, after)
            if changes:
                altered[locked.module_slug] = tuple(changes)
    return altered


def lock_report(root: Path, update: frozenset[str] = frozenset(), open_source: SourceOpener = open_git_source) -> LockReport:
    """Resolve every pin at the root and in every project, close each lock over what its standard modules require, check it,
    and write each lock and the cache. A tag that moved since the last lock is refused unless its standard module is named in
    `update`."""
    plans = _plan(root, {}, update, open_source, {})
    altered = _altered(root, plans)
    locks = _commit(root, plans, written=())
    return LockReport(locks, tuple(notice for plan in plans for notice in plan.notices), altered)


def lock_modules(root: Path, update: frozenset[str] = frozenset(), open_source: SourceOpener = open_git_source) -> dict[Scope, Lock]:
    """`lock_report`'s locks."""
    return lock_report(root, update, open_source).locks


def _project_scope(root: Path, project: str | None) -> Scope:
    if project is None:
        return None
    scope = checked_project_directory(root, project)
    enclosing = project_of(scope, [other for other in project_directories(root) if other != scope])
    if enclosing is not None:
        raise InvalidArgument(f"--project {scope} sits inside the project {enclosing}; a project never sits inside another")
    inside = [other for other in project_directories(root) if other.startswith(scope + "/")]
    if inside:
        raise InvalidArgument(f"--project {scope} holds the project {inside[0]}; a project never sits inside another")
    return scope


def add_module(
    root: Path,
    module_slug: str,
    source_slug: str,
    rev: str | None = None,
    url: str | None = None,
    open_source: SourceOpener = open_git_source,
    project: str | None = None,
) -> LockedModule:
    """Select one standard module; `add_modules`."""
    return add_modules(root, [(module_slug, rev)], source_slug, url, open_source, project)[0]


def add_modules(
    root: Path,
    wanted: list[tuple[str, str | None]],
    source_slug: str,
    url: str | None = None,
    open_source: SourceOpener = open_git_source,
    project: str | None = None,
) -> list[LockedModule]:
    """Select several standard modules from one source, each `(module_slug, rev)`, at the root or in `project` (a directory
    below the root, which this makes a project if it is not one yet), filling in each UUID from its manifest; a rev of
    None takes the standard module's newest release. Then close and lock everything once, so what they require comes too."""
    scope = _project_scope(root, project)
    selection = read_selection(root, scope) or EMPTY_SELECTION
    source_url, with_source = _with_source(root, scope, selection, source_slug, url)
    slugs = [module_slug for module_slug, _ in wanted]
    if not slugs or len(set(slugs)) != len(slugs):
        raise InvalidArgument("name each standard module to add once")
    already = sorted(set(slugs) & {module.module_slug for module in selection.modules})
    if already:
        raise InvalidArgument(f"{', '.join(already)} is already selected; change its rev in {_label(scope)} and run `engine-module lock`")
    sources: dict[str, ModuleSourceReader] = {}
    source = sources.setdefault(source_url, open_source(cache_root(root), source_url))
    pinned: list[tuple[str, str, str]] = []  # (module_slug, pin, commit)
    for module_slug, rev in wanted:
        pin = rev if rev is not None else source.newest_release(module_slug)
        if pin is None:
            raise InvalidArgument(f"{module_slug} has no release ({module_slug}-vMAJOR.MINOR.PATCH) at {source_url}; give its rev")
        if not is_module_rev(module_slug, pin):
            raise InvalidArgument(f"{pin} is neither a full commit nor {module_slug}'s own release tag ({module_slug}-vMAJOR.MINOR.PATCH)")
        pinned.append((module_slug, pin, source.resolve_rev(pin)))
    by_commit: dict[str, list[str]] = {}
    for module_slug, _, commit in pinned:
        by_commit.setdefault(commit, []).append(module_slug)
    _fetch_pinned(sources, {source_url: by_commit})
    added = []
    for module_slug, pin, commit in pinned:
        _, manifest = find_module(source, commit, module_slug, f"{source_url} at {pin}", module_standings())
        added.append(SelectedModule(module_slug, manifest.module_uuid, source_slug, pin))
    extended = replace(with_source, modules=(*selection.modules, *added))
    locks = _commit(root, _plan(root, {scope: extended}, frozenset(), open_source, sources), written=(scope,))
    by_uuid = {entry.module_uuid: entry for entry in locks[scope].modules}
    return [by_uuid[module.module_uuid] for module in added]


def add_bundle(
    root: Path,
    bundle_slug: str,
    rev: str,
    source_slug: str,
    url: str | None = None,
    open_source: SourceOpener = open_git_source,
    project: str | None = None,
) -> LockedBundle:
    """Select a bundle a source publishes, at a tag or a full commit, at the root or in `project`, filling in its UUID from
    its `bundle.yaml`; then close and lock everything, so its standard modules come into force with it."""
    scope = _project_scope(root, project)
    selection = read_selection(root, scope) or EMPTY_SELECTION
    source_url, with_source = _with_source(root, scope, selection, source_slug, url)
    if not is_rev(rev):
        raise InvalidArgument(f"{rev} is not a tag or a full commit")
    if any(selected.bundle_slug == bundle_slug for selected in selection.bundles):
        raise InvalidArgument(
            f"the bundle {bundle_slug} is already selected; change its rev in {_label(scope)} and run `engine-module lock`"
        )
    sources: dict[str, ModuleSourceReader] = {}
    source = sources.setdefault(source_url, open_source(cache_root(root), source_url))
    commit = source.resolve_rev(rev)
    source.fetch([commit])
    _, _, manifest = find_bundle(source, commit, bundle_slug, f"{source_url} at {rev}", module_standings())
    wanted = SelectedBundle(bundle_slug, manifest.bundle_uuid, source_slug, rev)
    extended = replace(with_source, bundles=(*selection.bundles, wanted))
    locks = _commit(root, _plan(root, {scope: extended}, frozenset(), open_source, sources), written=(scope,))
    return next(entry for entry in locks[scope].bundles if entry.bundle_uuid == manifest.bundle_uuid)


def _with_source(root: Path, scope: Scope, selection: Selection, source_slug: str, url: str | None) -> tuple[str, Selection]:
    """The URL of the source named, and the selection with it: one already known keeps its URL, a new one needs `url`."""
    known = _root_sources(root, scope) | {source.source_slug: source.url for source in selection.sources}
    if source_slug not in known and url is None:
        raise InvalidArgument(f"the source {source_slug} is new; give its --url")
    if url is not None and source_slug in known and known[source_slug] != url:
        raise InvalidArgument(f"the source {source_slug} is already {known[source_slug]}; a source has one URL")
    if url is not None and not is_allowed_url(url):
        raise InvalidArgument(f"{url} must be an https://, ssh://, user@host:path or file:/// git URL")
    if source_slug in known:
        return known[source_slug], selection
    return str(url), replace(selection, sources=(*selection.sources, ModuleSource(source_slug, str(url))))


@dataclass(frozen=True)
class EngineStandards:
    """What an engine's `engine.yaml` says about the standards it works under."""

    engine_slug: str
    engine_uuid: str
    slots: tuple[EngineSlot, ...]
    default_bundle: DefaultBundle | None

    @property
    def working(self) -> WorkingEngine:
        return WorkingEngine(self.engine_slug, self.engine_uuid, tuple(slot.slot_slug for slot in self.slots if slot.required))


def read_engine_standards(engine_file: Path) -> EngineStandards:
    """An engine's slug, UUID, `standards_slots` and `standards_default_bundle`, from its `engine.yaml`."""
    try:
        raw = load_yaml(engine_file.read_text(encoding="utf-8"))
    except (OSError, YAMLError) as error:
        raise InvalidArgument(f"{engine_file} cannot be read as an engine identity file: {error}") from error
    if not isinstance(raw, dict) or not isinstance(raw.get("engine_slug"), str) or not isinstance(raw.get("engine_uuid"), str):
        raise InvalidArgument(f"{engine_file} is not an engine identity file")
    if STANDARDS_SLOTS_FIELD not in raw:
        raise InvalidArgument(f"{engine_file} declares no {STANDARDS_SLOTS_FIELD}, so the engine has no defaults")
    bundle = raw.get(STANDARDS_DEFAULT_BUNDLE_FIELD)
    return EngineStandards(
        engine_slug=raw["engine_slug"],
        engine_uuid=raw["engine_uuid"],
        slots=parse_standards_slots(raw[STANDARDS_SLOTS_FIELD], str(engine_file)),
        default_bundle=parse_default_bundle(bundle, str(engine_file)) if bundle is not None else None,
    )


def _in_scope(plans: list[ScopePlan], scope: Scope) -> ScopePlan:
    return next(plan for plan in plans if plan.project == scope)


def _known_sources(root: Path, scope: Scope, selection: Selection) -> dict[str, str]:
    return _root_sources(root, scope) | {source.source_slug: source.url for source in selection.sources}


def _source_for_default(root: Path, scope: Scope, selection: Selection, engine_slug: str, source_slug: str, url: str) -> Selection:
    """The selection with the default's source added if it is new; a source already there must have the same URL."""
    known = _known_sources(root, scope, selection)
    if source_slug in known and known[source_slug] != url:
        raise ModuleResolutionFailed(
            f"{engine_slug}'s default names the source {source_slug} as {url}, but {_label(scope)} has it as {known[source_slug]}"
        )
    return selection if source_slug in known else replace(selection, sources=(*selection.sources, ModuleSource(source_slug, url)))


def _with_default_bundle(
    root: Path,
    scope: Scope,
    selection: Selection,
    engine: EngineStandards,
    filled: frozenset[str],
    open_source: SourceOpener,
    sources: dict[str, ModuleSourceReader],
) -> tuple[Selection, tuple[str, ...]]:
    """The selection with the engine's default bundle added, leaving out (`without`) each member whose slots are all
    filled there already: the workspace's own choice wins over the engine's default."""
    bundle = engine.default_bundle
    if bundle is None or any(selected.bundle_uuid == bundle.bundle_uuid for selected in selection.bundles):
        return selection, ()
    selection = _source_for_default(root, scope, selection, engine.engine_slug, bundle.source_slug, bundle.url)
    wanted = SelectedBundle(bundle.bundle_slug, bundle.bundle_uuid, bundle.source_slug, bundle.rev)
    selection = replace(selection, bundles=(*selection.bundles, wanted))
    trial = _in_scope(_plan(root, {scope: selection}, frozenset(), open_source, sources, check=False), scope)
    declined = [
        module.manifest
        for module in trial.in_force
        if module.locked.from_bundle == bundle.bundle_uuid and module.manifest.fills_slots and set(module.manifest.fills_slots) <= filled
    ]
    without = (*selection.without, *(ModuleReference(entry.module_uuid, entry.module_slug) for entry in declined))
    return replace(selection, without=without), tuple(entry.module_slug for entry in declined)


def apply_engine_defaults(
    root: Path, engine_file: Path, open_source: SourceOpener = open_git_source, project: str | None = None
) -> DefaultsApplied:
    """Put an engine's defaults in force at the root, or in `project`, and record that the engine works there with the
    slots it requires: first its default bundle, less the members whose slots are filled there already, then its
    default standard module for each slot still unfilled. A slot already filled keeps the standard module selected for it. Then lock
    everything; a required slot nothing fills stops it, so the engine is never left unusable."""
    engine = read_engine_standards(engine_file)
    scope = _project_scope(root, project)
    sources: dict[str, ModuleSourceReader] = {}
    selection = read_selection(root, scope) or EMPTY_SELECTION
    filled = _in_scope(_plan(root, {scope: selection}, frozenset(), open_source, sources, check=False), scope).filled_slots
    had_bundles = {selected.bundle_uuid for selected in selection.bundles}
    selection, declined = _with_default_bundle(root, scope, selection, engine, filled, open_source, sources)
    bundle = engine.default_bundle
    bundle_added = bundle.bundle_slug if bundle is not None and bundle.bundle_uuid not in had_bundles else None
    now_filled = _in_scope(_plan(root, {scope: selection}, frozenset(), open_source, sources, check=False), scope).filled_slots
    added, kept, without_default = [], [], []
    default_for: dict[str, str] = {}
    for slot in engine.slots:
        if slot.slot_slug in filled:
            kept.append(slot.slot_slug)
            continue
        if slot.slot_slug in now_filled:
            continue
        default = slot.default_module
        if default is None:
            without_default.append(slot.slot_slug)
            continue
        selection = _source_for_default(root, scope, selection, engine.engine_slug, default.source_slug, default.url)
        selected = SelectedModule(default.module_slug, default.module_uuid, default.source_slug, default.rev)
        selection = replace(selection, modules=(*selection.modules, selected))
        added.append(slot.slot_slug)
        default_for[slot.slot_slug] = default.module_uuid
    others = tuple(working for working in selection.engines if working.engine_slug != engine.engine_slug)
    selection = replace(selection, engines=(*others, engine.working))
    plans = _plan(root, {scope: selection}, frozenset(), open_source, sources)
    in_force_there = {module.locked.module_uuid: module.manifest for module in _in_scope(plans, scope).in_force}
    unfilled = [slot for slot in added if slot not in in_force_there[default_for[slot]].fills_slots]
    if unfilled:
        raise ModuleResolutionFailed(
            f"{engine.engine_slug}'s default standard modules for {', '.join(unfilled)} do not list that slot in fills_slots"
        )
    _commit(root, plans, written=(scope,))
    return DefaultsApplied(bundle_added, declined, tuple(added), tuple(kept), tuple(without_default))


def _checked_lock(root: Path, scope: Scope, selection: Selection) -> Lock:
    selection = _sources_for(scope, selection, read_selection(root))
    lock = read_lock(root, scope)
    if lock is None:
        raise ModuleResolutionFailed(f"{_label(scope)} has no {LOCK_FILE}; run `engine-module lock`")
    stale = lock_staleness(selection, lock, scope_digest(root, scope), is_project=scope is not None)
    if stale:
        raise ModuleResolutionFailed(
            f"the lock beside {_label(scope)} does not match the selections: " + "; ".join(stale) + "; run `engine-module lock`"
        )
    return lock


def sync_modules(root: Path, open_source: SourceOpener = open_git_source) -> list[tuple[LockedModule, bool]]:
    """Put every standard module locked at the root or in a project in the cache exactly as locked. Each pair says whether it
    had to be fetched. A repository with no selection has nothing to sync."""
    locked: dict[tuple[str, str], LockedModule] = {}
    for scope in [None, *project_directories(root)]:
        selection = read_selection(root, scope)
        if selection is not None:
            for entry in _checked_lock(root, scope, selection).modules:
                locked.setdefault((entry.module_uuid, entry.commit), entry)
    entries = list(locked.values())
    missing = [entry for entry in entries if cached_digest(root, entry.module_uuid, entry.commit) != entry.content_sha256]
    sources: dict[str, ModuleSourceReader] = {}
    by_source: dict[str, dict[str, list[str]]] = {}  # url -> commit -> the locked paths there
    for entry in missing:
        sources.setdefault(entry.url, open_source(cache_root(root), entry.url))
        by_source.setdefault(entry.url, {}).setdefault(entry.commit, []).append(entry.path)
    for url, by_commit in by_source.items():
        sources[url].fetch(by_commit)
        sources[url].prefetch(by_commit)
    results = [(entry, False) for entry in entries if entry not in missing]
    for entry in missing:
        source = sources[entry.url]
        if source.tree(entry.commit, entry.path) != entry.tree:
            raise ModuleResolutionFailed(f"{entry.module_slug}: {entry.path} at {entry.commit} is not the tree the lock records")
        files = files_in_archive(source.archive(entry.commit, entry.path))
        if content_digest(files) != entry.content_sha256:
            raise ModuleResolutionFailed(f"{entry.module_slug}: the files at {entry.commit} do not match the lock's digest")
        write_module(module_directory(root, entry.module_uuid, entry.commit), files)
        results.append((entry, True))
    return results


def list_modules(root: Path, project: str | None = None) -> list[ModuleListing]:
    """Every standard module in force at the root or in `project`, whether it is in the cache, and its manifest when it is."""
    scope = _project_scope(root, project)
    standings = module_standings()
    listings = []
    lock = read_lock(root, scope)
    for entry in lock.modules if lock else ():
        synced = cached_digest(root, entry.module_uuid, entry.commit) == entry.content_sha256
        manifest = None
        if synced:
            raw = load_yaml((module_directory(root, entry.module_uuid, entry.commit) / MANIFEST_FILE).read_text(encoding="utf-8"))
            manifest = checked_manifest(raw, entry.module_slug, standings)
        listings.append(ModuleListing(locked=entry, synced=synced, manifest=manifest))
    return listings


def list_facet_instances(root: Path, project: str | None = None) -> tuple[tuple[FacetInstanceInForce, ...], dict[str, str]]:
    """The facet instances in force at the root or in `project`, as its lock records them, with what put each there; and the slug
    of each bundle and standard module the lock names, by uuid, to show them by."""
    lock = read_lock(root, _project_scope(root, project))
    if lock is None:
        return (), {}
    slugs = {entry.module_uuid: entry.module_slug for entry in lock.modules}
    slugs |= {bundle.bundle_uuid: bundle.bundle_slug for bundle in lock.bundles}
    return lock.facet_instances, slugs


def governing_lock(root: Path, path: Path) -> Path:
    """The lock listing what is in force for a path: its project's, else the root's. A tool given this lock reads only
    the standard modules in force there."""
    absolute = path.resolve() if path.is_absolute() else (root / path).resolve()
    try:
        relative = absolute.relative_to(root.resolve()).as_posix()
    except ValueError:
        raise InvalidArgument(f"{path} is not inside {root}") from None
    return lock_path(root, project_of(relative, project_directories(root)))


@dataclass(frozen=True)
class TypeReport:
    provided: dict[str, str]  # type_slug -> the standard module that provides it
    fulfilments: dict[str, tuple[str, ...]]  # type_slug -> "for {engine}[ ({variant})]: {module}"
    notices: tuple[str, ...]
    unprovided: tuple[str, ...]  # values a design uses that nothing in force provides


def type_report(root: Path, project: str | None = None, uses: Iterable[str] = ()) -> TypeReport:
    """The type values in force at the root or in `project`, read from the cache through the lock, and which of `uses`
    (the values a design uses) nothing in force provides. Run when a design changes as well as when the lock does."""
    scope = _project_scope(root, project)
    loaded = load_selected_modules(root, scope)
    manifests = [module.manifest for module in loaded.modules]
    engines = [engine.engine_slug for engine in _engines_in_force(root, scope)]
    provided = {entry.type_slug: manifest.module_slug for manifest in manifests for entry in manifest.provides_types}
    fulfilments: dict[str, list[str]] = {}
    for manifest in manifests:
        for fulfilment in manifest.fulfils_types:
            where = f" ({fulfilment.variant_slug})" if fulfilment.variant_slug else ""
            fulfilments.setdefault(fulfilment.type_slug, []).append(f"for {fulfilment.engine_slug}{where}: {manifest.module_slug}")
    return TypeReport(
        provided=provided,
        fulfilments={type_slug: tuple(sorted(entries)) for type_slug, entries in fulfilments.items()},
        notices=type_check(manifests, engines).notices,
        unprovided=tuple(unprovided_uses(manifests, uses)),
    )


def _engines_in_force(root: Path, scope: Scope) -> list[WorkingEngine]:
    root_selection = read_selection(root)
    engines = list(root_selection.engines) if root_selection else []
    if scope is not None:
        project_selection = read_selection(root, scope)
        engines += list(project_selection.engines) if project_selection else []
    return engines
