"""Bring a repository's index up to date with its files, then open it for reading.

Files are the source of truth; the index is a cache rebuilt from them, so nothing writes to it but this refresh. Git says what
may have changed: the files changed between the commit last indexed and the one checked out, and every file `git status`
lists. Clean tracked files are compared by blob ID, the rest by modification time and size. When the commit last indexed
no longer exists, every listed file is compared. Outside git, every file is compared by time and size.

A file is read as a document by the kinds in force where it sits, read through the standard module loader lint uses: a
project's own (a directory with its own standard module selection, and its own `document-kinds.yaml`) add to the root's. In a
repository that pins the kernel as an installed package, the kernel's documents are indexed too, in an index of their own
beside the repository's, and every answer is given over both.
"""

import hashlib
import json
import os
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from convergence_engine_kernel.change_trailers.assumption_trailers import never_rests
from convergence_engine_kernel.context_retrieval import git_state, store
from convergence_engine_kernel.context_retrieval.catalog import KindCatalog, ModuleDeclarer, catalog_from_declarations
from convergence_engine_kernel.context_retrieval.commit_sections import section_rows
from convergence_engine_kernel.context_retrieval.considerations import consideration_folder
from convergence_engine_kernel.context_retrieval.extraction import extract
from convergence_engine_kernel.context_retrieval.files import (
    INDEX_DIRECTORY,
    INDEX_FILE,
    PINNED_KERNEL_INDEX_FILE,
    index_directory,
    read_file,
    stamp,
)
from convergence_engine_kernel.declarations import home_field_names
from convergence_engine_kernel.document_kinds import DECLARATION_FILE
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.kernel_data import kernel_data_root, packaged_kernel_data
from convergence_engine_kernel.lint.config import merge_policy_in
from convergence_engine_kernel.modules.cache import CACHE_DIRECTORY
from convergence_engine_kernel.modules.facets import CONDITIONAL_PARTS_DIRECTORY
from convergence_engine_kernel.modules.loading import load_selected_modules
from convergence_engine_kernel.modules.projects import project_of
from convergence_engine_kernel.modules.selection import SELECTION_FILE
from convergence_engine_kernel.versions.change_records import change_declaration, front_matter_fields, is_change_record_path
from convergence_engine_kernel.versions.history import ASSUMPTION_TRAILER, CHANGE_TRAILER, is_shallow, read_blobs
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

INDEXED_COMMIT = "indexed_commit"
HISTORY_COMMIT = "history_commit"  # the HEAD whose history the commit tables hold
HISTORY_SHALLOW = "history_shallow"  # "1" when that history was read in a shallow clone, so it stops at the boundary
HISTORY_SQUASH_SPLIT = "history_squash_split"  # "1" when squash commits were split by `changed_paths`; a change rebuilds
CHANGED_PATHS_FIELD = "changed_paths"
ASSUMPTION_PATHS_FIELD = "assumption_paths"  # the paths a Change stores for each Assumption, read where squash merging is on
NAMED_BY_TRAILER = "trailer"
NAMED_BY_RECORD_ADDED = "adds its record"  # a commit with no trailer belongs to the Changes whose records it adds
CATALOG_KEY = "catalog_key"
BLOB_LOOKUP_BATCH = 500
PINNED_KERNEL_SCHEMA = "pinned_kernel"
MODULE_SCHEMA_PREFIX = "selected_module_"  # then a letter per standard module, since a schema name holds no digits


@dataclass(frozen=True)
class RefreshReport:
    database: Path
    reindexed: int
    removed: int
    full_comparison: bool


@dataclass(frozen=True)
class OpenIndex:
    conn: sqlite3.Connection
    root: Path
    catalog: KindCatalog
    report: RefreshReport
    pinned_kernel: Path | None = None  # the installed kernel's data, indexed beside the repository's files
    # Each kind a selected standard module declares: where that standard module's files sit and its declaration, read from the root.
    declared_by_module: dict[str, ModuleDeclarer] = field(default_factory=dict)
    # For a model-run check: the paths of the workspace sources every answer leaves out (context_retrieval/withholding.py).
    withheld_sources: frozenset[str] = frozenset()


def kernel_declaration() -> Any | None:
    kernel = kernel_data_root().resolve() / DECLARATION_FILE
    if not kernel.is_file():
        return None
    try:
        return load_yaml(kernel.read_text(encoding="utf-8"))
    except YAMLError:
        return None


def declarations_in_force(root: Path, project: str | None = None) -> list[Any]:
    """The kernel's document-kinds declaration, then every declaration the standard module loader accepts at the root or in a
    project (`load_selected_modules`): each selected standard module's, then the repository's own, then the project's own. Lint
    reads its kinds through the same loader, so the context tool reads a document by exactly the kinds lint checks it by,
    and an own declaration that lint reports (EXTENSION_DECLARATION, FIELD_COLLISION) is left out of both."""
    kernel = kernel_declaration()
    loaded = load_selected_modules(root, project)
    return [*([kernel] if kernel is not None else []), *(declaration.raw for declaration in loaded.declarations)]


def load_catalog(declarations: list[Any]) -> KindCatalog:
    return catalog_from_declarations(declarations)


def _canonical(declaration: Any) -> str:
    return json.dumps(declaration, sort_keys=True, default=str)


def catalog_key(declarations: list[Any]) -> str:
    return hashlib.sha256("\0".join([store.SCHEMA_VERSION, *map(_canonical, declarations)]).encode()).hexdigest()


@dataclass(frozen=True)
class ScopedCatalogs:
    """The kinds in force at the root and in each project, and every kind any of them declares, for reading answers."""

    by_project: dict[str | None, KindCatalog]
    combined: KindCatalog
    key: str

    def for_path(self, path: str) -> KindCatalog:
        return self.by_project[project_of(path, [p for p in self.by_project if p is not None])]


def project_directories_listed(root: Path) -> tuple[str, ...]:
    """Every project: a directory below the root holding its own standard module selection, as git lists it (or as the tree
    holds it outside git). Dot directories are never projects."""
    listed = git_state.listed_files(root, f"*{SELECTION_FILE}")
    paths = listed if listed is not None else sorted(_walk(root))
    found = {path.rpartition("/")[0] for path in paths if path.endswith("/" + SELECTION_FILE)}
    return tuple(sorted(p for p in found if not any(part.startswith(".") for part in p.split("/"))))


def scoped_catalogs(root: Path) -> ScopedCatalogs:
    scopes: dict[str | None, list[Any]] = {None: declarations_in_force(root)}
    for project in project_directories_listed(root):
        scopes[project] = declarations_in_force(root, project)
    by_project = {project: load_catalog(declarations) for project, declarations in scopes.items()}
    every_declaration = list({_canonical(raw): raw for declarations in scopes.values() for raw in declarations}.values())
    key = catalog_key([f"{project or ''}\0{len(declarations)}" for project, declarations in scopes.items()] + every_declaration)
    return ScopedCatalogs(by_project, load_catalog(every_declaration), key)


def _discard(database: Path) -> None:
    for suffix in ("", "-wal", "-shm"):
        Path(f"{database}{suffix}").unlink(missing_ok=True)


def _walk(root: Path, skipped_top: tuple[str, ...] = ()) -> set[str]:
    """Every file under `root`; `skipped_top` names directories directly under it that are left out."""
    found: set[str] = set()
    for directory, subdirectories, names in os.walk(root):
        # The standard module cache is never the repository's own content; each selected standard module is indexed apart.
        skipped = (".git", INDEX_DIRECTORY, CACHE_DIRECTORY, *(skipped_top if directory == str(root) else ()))
        subdirectories[:] = [name for name in subdirectories if name not in skipped]
        prefix = os.path.relpath(directory, root).replace(os.sep, "/")
        found.update(name if prefix == "." else f"{prefix}/{name}" for name in names)
    return found


@dataclass(frozen=True)
class _Plan:
    working_tree: set[str]  # compare by time and size
    committed: dict[str, str]  # path -> blob ID; compare by blob
    gone: set[str]  # stored, no longer listed
    full_comparison: bool


def _blobs_of(root: Path, paths: list[str]) -> dict[str, str]:
    blobs: dict[str, str] = {}
    for start in range(0, len(paths), BLOB_LOOKUP_BATCH):
        blobs.update(git_state.tracked_blobs(root, paths[start : start + BLOB_LOOKUP_BATCH]) or {})
    return blobs


def _plan(
    conn: sqlite3.Connection,
    root: Path,
    stored: dict[str, store.StoredFile],
    head: str | None,
    use_git: bool,
    skipped_top: tuple[str, ...] = (),
) -> _Plan:
    if not use_git or not git_state.is_repository(root):
        listed = _walk(root, skipped_top)
        return _Plan(listed, {}, set(stored) - listed, True)
    dirty = git_state.dirty_paths(root) or set()
    indexed = store.meta(conn, INDEXED_COMMIT)
    if indexed and head and git_state.commit_exists(root, indexed):
        candidates = set(git_state.changed_between(root, indexed, head) or []) if indexed != head else set()
        candidates |= dirty | {path for path, state in stored.items() if state.blob is None}
        committed = _blobs_of(root, sorted(candidates - dirty))
        working = {path for path in candidates if path not in committed}
        return _Plan(working, committed, set(), False)
    blobs = git_state.tracked_blobs(root) or {}
    untracked = set(git_state.untracked_files(root) or [])
    committed = {path: blob for path, blob in blobs.items() if path not in dirty}
    working = untracked | (dirty & set(blobs))
    return _Plan(working, committed, set(stored) - set(blobs) - untracked, True)


def _reindex(conn: sqlite3.Connection, root: Path, catalogs: ScopedCatalogs, path: str, blob: str | None) -> bool:
    """Read one file into the index; False when it no longer exists."""
    read = read_file(root, path)
    if read is None:
        return False
    file_id = store.insert_file(conn, path, blob, (read.mtime_ns, read.size), read.skipped_because)
    if read.text is not None:
        extracted = extract(path, read.text, catalogs.for_path(path))
        store.insert_extracted(conn, file_id, extracted, consideration_folder(path), len(read.text))
    return True


def _apply(
    conn: sqlite3.Connection, root: Path, catalogs: ScopedCatalogs, head: str | None, use_git: bool, skipped_top: tuple[str, ...] = ()
) -> RefreshReport:
    stored = store.stored_files(conn)
    plan = _plan(conn, root, stored, head, use_git, skipped_top)
    reindexed = removed = 0
    for path in sorted(plan.gone):
        store.delete_file(conn, stored[path].file_id)
        removed += 1
    for path in sorted(plan.working_tree | set(plan.committed)):
        before = stored.get(path)
        blob = plan.committed.get(path)
        if before is not None:
            unchanged = (
                before.blob == blob if blob is not None else before.blob is None and (before.mtime_ns, before.size) == stamp(root, path)
            )
            if unchanged:
                continue
            store.delete_file(conn, before.file_id)
        if _reindex(conn, root, catalogs, path, blob):
            reindexed += 1
        elif before is not None:
            removed += 1
    _document_renames(conn, root, catalogs.combined, store.meta(conn, INDEXED_COMMIT), head)
    if head:
        store.set_meta(conn, INDEXED_COMMIT, head)
        refresh_history(conn, root, head)
    return RefreshReport(Path(), reindexed, removed, plan.full_comparison)


def _commit_rows(root: Path, logged: list[git_state.LoggedCommit], split_squashes: bool) -> list[store.CommitRow]:
    """Each commit with the Changes it names: by its trailers, or, with none, by the Change records it adds (a squash).
    With `split_squashes` (squash merging is on), a commit naming several Changes gives each path to the Changes whose
    stored `changed_paths` list it, and the paths a Change record stores for an Assumption are held under it."""
    added = {
        commit.commit: [f"{commit.commit}:{path}" for status, path in commit.paths if status == "A" and is_change_record_path(path)]
        for commit in logged
        if not commit.trailer_change_uuids
    }
    documents = {
        commit.commit: [f"{commit.commit}:{path}" for status, path in commit.paths if status != "D" and is_change_record_path(path)]
        for commit in logged
        if split_squashes
    }
    texts = read_blobs(root, {spec for specs in [*added.values(), *documents.values()] for spec in specs})
    rows = []
    for commit in logged:
        named = [(change_uuid, NAMED_BY_TRAILER) for change_uuid in commit.trailer_change_uuids]
        for spec in added.get(commit.commit, []):
            declaration = change_declaration(texts.get(spec, ""))
            if declaration is not None:
                named.append((declaration.change_uuid, NAMED_BY_RECORD_ADDED))
        paths = tuple(dict.fromkeys(path for _, path in commit.paths))
        split = _split_by_changed_paths(paths, {change_uuid for change_uuid, _ in named}, documents.get(commit.commit, []), texts)
        held = _assumption_paths(paths, commit.trailer_assumption_uuids, documents.get(commit.commit, []), texts)
        held = tuple(sorted(set(held) | {pair for pair in commit.repairs if not never_rests(pair[1])}))
        rows.append(store.CommitRow(commit.commit, commit.committed_at, commit.summary, tuple(named), paths, split, held, commit.releases))
    return rows


def _assumption_paths(
    paths: tuple[str, ...], trailer_assumptions: tuple[str, ...], document_specs: list[str], texts: dict[str, str]
) -> tuple[tuple[str, str], ...]:
    """(Assumption, path) for each path the commit holds under an Assumption: every path, for each Assumption its trailers
    name; and each path it changed that a Change record it holds stores for an Assumption in `assumption_paths`, read
    only where squash merging is on, since a squash keeps none of the branch's trailers."""
    held = {(assumption_uuid, path) for assumption_uuid in trailer_assumptions for path in paths}
    changed = set(paths)
    for spec in document_specs:
        stored = (front_matter_fields(texts.get(spec, "")) or {}).get(ASSUMPTION_PATHS_FIELD)
        if isinstance(stored, dict):
            for assumption_uuid, listed in stored.items():
                if isinstance(listed, list):
                    held |= {(str(assumption_uuid), str(path)) for path in listed if str(path) in changed}
    return tuple(sorted(held))


def _split_by_changed_paths(
    paths: tuple[str, ...], named: set[str], document_specs: list[str], texts: dict[str, str]
) -> tuple[tuple[str, str], ...]:
    """(path, Change) for each path of a commit naming several Changes that a named Change's `changed_paths` lists, read
    from the Change records the commit holds; none when it names one Change or no named Change stores its paths."""
    if len(named) < 2:
        return ()
    stored: dict[str, frozenset[str]] = {}
    for spec in document_specs:
        text = texts.get(spec, "")
        declaration = change_declaration(text)
        listed = (front_matter_fields(text) or {}).get(CHANGED_PATHS_FIELD)
        if declaration is not None and declaration.change_uuid in named and isinstance(listed, list):
            stored[declaration.change_uuid] = frozenset(str(path) for path in listed)
    return tuple((path, change_uuid) for path in paths for change_uuid in sorted(stored) if path in stored[change_uuid])


def refresh_history(conn: sqlite3.Connection, root: Path, head: str) -> None:
    """Bring the commit tables up to HEAD: the commits since the HEAD last read when that is an ancestor of this one,
    else every commit HEAD reaches. Where squash merging is on (`squash_merge_allowed`), a squash's paths are split by
    each Change's `changed_paths`; turning it on or off reads the history again. Git cannot answer only when the
    repository is broken, which stops the tool."""
    split = "1" if merge_policy_in(root).squash_merge_allowed else "0"
    stored = store.meta(conn, HISTORY_COMMIT)
    if stored == head and store.meta(conn, HISTORY_SQUASH_SPLIT) == split:
        return
    same_split = store.meta(conn, HISTORY_SQUASH_SPLIT) == split
    resumable = stored is not None and same_split and git_state.commit_exists(root, stored) and git_state.is_ancestor(root, stored, head)
    since = stored if resumable else None
    if since is None:
        store.clear_history(conn)
    logged = git_state.commit_history(root, head, since, CHANGE_TRAILER, ASSUMPTION_TRAILER)
    renames = git_state.renames_in_history(root, head, since)
    if logged is None or renames is None:
        raise KernelError(f"git could not read the history of {head}, which the index of commits and their Changes needs")
    store.insert_history(conn, _commit_rows(root, logged, split == "1"), [store.RenameRow(old, new, at) for old, new, at in renames])
    store.insert_sections(conn, section_rows(root, head, since))
    store.set_meta(conn, HISTORY_COMMIT, head)
    store.set_meta(conn, HISTORY_SHALLOW, "1" if is_shallow(root) else "0")
    store.set_meta(conn, HISTORY_SQUASH_SPLIT, split)


def _home_pattern(home: str) -> re.Pattern[str] | None:
    if "{slug}" not in home:
        return None
    pattern = re.escape(home).replace(re.escape("{slug}"), "(?P<slug>[^/]+)")
    for placeholder, digits in (("{YYYY}", r"\d{4}"), ("{MM}", r"\d{2}"), ("{DD}", r"\d{2}")):  # dated or month folders
        pattern = pattern.replace(re.escape(placeholder), digits)
    for name in home_field_names(home):  # a directory named after a field, such as a pattern's type
        pattern = pattern.replace(re.escape(f"{{{name}}}"), "[^/]+")
    return re.compile("^" + pattern + "$")


def former_id(catalog: KindCatalog, path: str) -> str | None:
    """The ID a document at this path had, read from where it sat."""
    for kind in catalog.kinds:
        for home in kind.homes:
            pattern = _home_pattern(home)
            if pattern and (match := pattern.match(path)):
                return f"{kind.cited_as}:{match.group('slug')}"
    return None


def _document_renames(conn: sqlite3.Connection, root: Path, catalog: KindCatalog, indexed: str | None, head: str | None) -> None:
    if head is None or indexed == head:
        return
    since = indexed if indexed and git_state.commit_exists(root, indexed) else None
    for old_path, new_path in git_state.renamed_paths(root, since):
        old_id = former_id(catalog, old_path)
        if old_id is not None and old_id != former_id(catalog, new_path):
            store.replace_former_id(conn, old_id, old_path, new_path)


def refresh(
    root: Path, catalogs: ScopedCatalogs, database: Path | None = None, use_git: bool = True, skipped_top: tuple[str, ...] = ()
) -> RefreshReport:
    """Re-read what changed, in one write transaction; a second session waits, then finds nothing left to do.

    `database` is the repository's own index unless given; `use_git` False compares every file under `root` by time and
    size, as for the installed kernel's files, which sit in a directory git does not track; `skipped_top` names
    directories directly under `root` left out of a walk (a standard module's conditional parts)."""
    store.check_sqlite_version()
    database = database or index_directory(root) / INDEX_FILE
    key = catalogs.key
    conn = store.open_database(database)
    if store.has_tables(conn) and (store.meta(conn, "schema_version") != store.SCHEMA_VERSION or store.meta(conn, CATALOG_KEY) != key):
        conn.close()
        _discard(database)
        conn = store.open_database(database)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if not store.has_tables(conn):
            store.create_tables(conn)
            store.set_meta(conn, CATALOG_KEY, key)
        report = _apply(conn, root, catalogs, git_state.head_commit(root) if use_git else None, use_git, skipped_top)
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
    return RefreshReport(database, report.reindexed, report.removed, report.full_comparison)


def installed_kernel_data(root: Path) -> Path | None:
    """The kernel's documents as the repository pins them: the data an installed kernel package carries, unless the
    repository is the kernel itself. None for an editable kernel, which reads the kernel repository's own files."""
    packaged = packaged_kernel_data()
    if packaged is None or packaged.resolve() == root.resolve():
        return None
    return packaged


def kernel_catalogs() -> ScopedCatalogs:
    declarations = [kernel] if (kernel := kernel_declaration()) is not None else []
    catalog = load_catalog(declarations)
    return ScopedCatalogs({None: catalog}, catalog, catalog_key(declarations))


def open_current_index(root: Path, pinned_kernel: Path | None = None, find_pinned_kernel: bool = True) -> OpenIndex:
    """A read-only connection over an up-to-date index of the repository at `root`, and of the pinned kernel's documents
    beside it (`pinned_kernel`, or the installed kernel's when `find_pinned_kernel`)."""
    catalogs = scoped_catalogs(root)
    report = refresh(root, catalogs)
    kernel = pinned_kernel or (installed_kernel_data(root) if find_pinned_kernel else None)
    conn = store.open_database(report.database)
    try:
        attached: list[store.AttachedIndex] = []
        if kernel is not None:
            kernel_database = index_directory(root) / PINNED_KERNEL_INDEX_FILE
            refresh(kernel, kernel_catalogs(), kernel_database, use_git=False)
            prefix = Path(os.path.relpath(kernel.resolve(), root.resolve())).as_posix()
            attached.append(store.AttachedIndex(PINNED_KERNEL_SCHEMA, kernel_database, prefix))
        module_indexes, declared_by_module = _selected_module_indexes(root, len(attached))
        store.attach_indexes(conn, [*attached, *module_indexes])
        conn.execute("PRAGMA query_only = ON")
    except BaseException:
        conn.close()
        raise
    return OpenIndex(conn, root, catalogs.combined, report, kernel, declared_by_module)


def _selected_module_indexes(root: Path, already_attached: int) -> tuple[list[store.AttachedIndex], dict[str, ModuleDeclarer]]:
    """An index of each selected standard module that declares kinds, from the standard module cache, so its declaration, definition and
    template are answered over with the repository's files; and, for each kind it declares, where they sit. A standard module
    is indexed with the kernel's kinds and its own. More standard modules than may be attached stops the tool, never drops one."""
    declaring = [module for module in load_selected_modules(root).modules if module.declaration is not None]
    if already_attached + len(declaring) > store.MAXIMUM_SOURCES:
        raise ValueError(
            f"{len(declaring)} selected standard modules declare kinds; the index answers over at most "
            f"{store.MAXIMUM_SOURCES - already_attached}"
        )
    kernel = [declaration] if (declaration := kernel_declaration()) is not None else []
    indexes: list[store.AttachedIndex] = []
    declared: dict[str, ModuleDeclarer] = {}
    for number, module in enumerate(declaring):
        catalog = load_catalog([*kernel, module.declaration])
        database = index_directory(root) / f"module-{module.locked.module_uuid}-{module.locked.commit}.sqlite"
        # A conditional part is never a file of its own to a session: `read` hands it appended to its document, when in force.
        refresh(
            module.directory,
            ScopedCatalogs({None: catalog}, catalog, catalog_key([*kernel, module.declaration])),
            database,
            use_git=False,
            skipped_top=(CONDITIONAL_PARTS_DIRECTORY,),
        )
        prefix = Path(os.path.relpath(module.directory.resolve(), root.resolve())).as_posix()
        indexes.append(store.AttachedIndex(MODULE_SCHEMA_PREFIX + chr(ord("a") + number), database, prefix))
        declarer = ModuleDeclarer(prefix, f"{prefix}/{module.manifest.document_kinds}")
        declared.update({name: declarer for name in module.kind_names})
    return indexes, declared
