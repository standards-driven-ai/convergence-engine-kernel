"""The scope `engine-document new` writes: from where `--root` sits, from `--scope`, and for a Change from the documents it covers
(artifact-types/registry.md § The Document Header, rule 8).

`--scope` is `repository-wide` or a standard module's slug. Inside a standard module (`--root` is its directory) every document
has that module's scope. At the repository's home a governing kind's document is repository-wide; any other document may name a
standard module the repository holds or selects. A Change takes the scope its covered documents share; where they span several,
`--scope` chooses one of theirs or repository-wide.
"""

import os
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.document_kinds import DocumentKinds
from convergence_engine_kernel.document_scopes import (
    REPOSITORY_WIDE,
    REPOSITORY_WIDE_SCOPE,
    SCOPE_FIELD,
    DocumentScope,
    StandardModuleIdentity,
    module_scope,
    parsed_scope,
    placement_problem,
    scopes_a_change_may_state,
)
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.lint.module_checks import module_identity
from convergence_engine_kernel.modules.loading import LoadedModules
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE

CHANGE_KIND = "change"
_SKIPPED_DIRECTORIES = frozenset({"node_modules", "__pycache__"})


def _walk(root: Path) -> list[str]:
    """Every file under `root`, relative to it, outside dot-directories (git's data, caches, fetched standard modules)."""
    found: list[str] = []
    for directory, subdirectories, file_names in os.walk(root):
        subdirectories[:] = [name for name in subdirectories if not name.startswith(".") and name not in _SKIPPED_DIRECTORIES]
        relative = Path(directory).relative_to(root)
        found.extend((relative / name).as_posix() for name in file_names)
    return sorted(found)


def _module_roots(paths: Iterable[str]) -> list[str]:
    """The directories holding a standard module's manifest, deepest first (the repository's root is never one)."""
    roots = {str(PurePosixPath(path).parent) for path in paths if PurePosixPath(path).name == MANIFEST_FILE and "/" in path}
    return sorted(roots, key=lambda found: (-found.count("/"), found))


def _identity(root: Path, module_root: str) -> StandardModuleIdentity:
    return module_identity((root / module_root / MANIFEST_FILE).read_text(encoding="utf-8"), module_root)


def module_at(root: Path) -> StandardModuleIdentity | None:
    """The standard module whose directory `root` is; None when it is not one."""
    manifest = root / MANIFEST_FILE
    return module_identity(manifest.read_text(encoding="utf-8"), root.name) if manifest.is_file() else None


def known_modules(root: Path, modules: LoadedModules) -> dict[str, StandardModuleIdentity]:
    """Each standard module the repository at `root` holds or selects, by slug."""
    held = [_identity(root, module_root) for module_root in _module_roots(_walk(root))]
    selected = [StandardModuleIdentity(module.manifest.module_uuid, module.manifest.module_slug) for module in modules.modules]
    return {module.standard_module_slug: module for module in [*held, *selected] if module.standard_module_uuid}


def requested_scope(root: Path, kind_name: str, requested: str | None, modules: LoadedModules) -> DocumentScope:
    """The scope `--scope` asks for, checked against where `--root` sits and the kind; left out, where `--root` sits gives it."""
    enclosing = module_at(root)
    if requested is None:
        return REPOSITORY_WIDE_SCOPE if enclosing is None else module_scope(enclosing)
    if requested == REPOSITORY_WIDE:
        scope = REPOSITORY_WIDE_SCOPE
    elif enclosing is not None and requested == enclosing.standard_module_slug:
        scope = module_scope(enclosing)
    else:
        module = known_modules(root, modules).get(requested)
        if module is None:
            raise InvalidArgument(f"--scope {requested}: neither {REPOSITORY_WIDE} nor a standard module this repository holds or selects")
        scope = module_scope(module)
    problem = placement_problem(scope, kind_name, enclosing)
    if problem is not None:
        raise InvalidArgument(f"--scope {requested}: scope {problem}")
    return scope


def document_scopes(root: Path, kinds: DocumentKinds) -> dict[str, DocumentScope]:
    """The scope of each document in the repository at `root`, by UUID: the one it states, or, for a kind with no `scope` field,
    the one where it sits gives it."""
    paths = _walk(root)
    module_roots = _module_roots(paths)
    identities = {module_root: _identity(root, module_root) for module_root in module_roots}
    found: dict[str, DocumentScope] = {}
    for relative in (path for path in paths if path.endswith(".md")):
        module_root = next((candidate for candidate in module_roots if relative.startswith(candidate + "/")), None)
        enclosing = identities[module_root] if module_root is not None else None
        within = PurePosixPath(relative).relative_to(module_root) if module_root is not None else PurePosixPath(relative)
        located = kinds.locate(within, enclosing_module=enclosing)
        if located is None:
            continue
        front_matter = split_front_matter((root / relative).read_text(encoding="utf-8")).front_matter_text
        fields = parse_front_matter(front_matter).fields if front_matter is not None else None
        document_uuid = fields.get(located.kind.uuid_field) if fields else None
        if not fields or not isinstance(document_uuid, str):
            continue
        scope = parsed_scope(fields[SCOPE_FIELD]) if SCOPE_FIELD in fields else None
        if SCOPE_FIELD not in fields:
            scope = REPOSITORY_WIDE_SCOPE if enclosing is None else module_scope(enclosing)
        if scope is not None:
            found[document_uuid] = scope
    return found


def change_scope(covered: Iterable[DocumentScope], requested: DocumentScope | None) -> DocumentScope:
    """A Change's scope from the scopes of the documents it covers: theirs when they share one; where they span several, the
    one `--scope` chose among theirs and repository-wide. Covering no document whose scope is known, `--scope` or
    repository-wide."""
    allowed = scopes_a_change_may_state(covered)
    if not allowed:
        return requested or REPOSITORY_WIDE_SCOPE
    listing = "; ".join(sorted(scope.described() for scope in allowed))
    if requested is None:
        if len(allowed) == 1:
            return next(iter(allowed))
        raise InvalidArgument(f"the documents it covers span several scopes; choose its scope with --scope, one of: {listing}")
    if requested not in allowed:
        raise InvalidArgument(f"--scope is {requested.described()}, but the documents it covers allow only: {listing}")
    return requested


def scope_of_new_change(
    root: Path,
    covered_uuids: Iterable[str],
    requested: str | None,
    modules: LoadedModules,
    scopes: Mapping[str, DocumentScope] | None = None,
) -> DocumentScope:
    """The scope `engine-document new change` writes for the documents `covered_uuids` names, read from the repository."""
    by_uuid = document_scopes(root, modules.kinds) if scopes is None else scopes
    chosen = None if requested is None else requested_scope(root, CHANGE_KIND, requested, modules)
    return change_scope((by_uuid[document_uuid] for document_uuid in covered_uuids if document_uuid in by_uuid), chosen)
