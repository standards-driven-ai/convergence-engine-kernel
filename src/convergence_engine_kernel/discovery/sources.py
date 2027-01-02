"""Reaching other parties: reading one engine's or standards repository's files from its git repository, asking a repository for its current
commit, and fetching a published catalog.

Each function is one effect. Nothing read here is run: an engine's files are read from git objects as text, and a
catalog is parsed as data by `catalog.parse_catalog`. An engine is read from its remote repository by URL with git
alone, so a steward finds and reads engines it has never cloned: `git ls-remote` names the head, and a partial clone in
the machine's cache (`repositories/`, kept between runs) fetches that commit's trees and then only the files the
manifest is built from, in one batch. A local repository is read in place, the fast path.
"""

import re
import subprocess
import urllib.request
from collections.abc import Callable, Sequence
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.discovery.cache import default_cache_path
from convergence_engine_kernel.discovery.catalog import ListedEngine
from convergence_engine_kernel.discovery.manifest import (
    EngineManifest,
    StandardsRepository,
    engine_manifest,
    is_standard_module_manifest,
    is_standard_path,
    standards_repository_manifest,
)
from convergence_engine_kernel.document_kinds import ENGINE_IDENTITY_FILE
from convergence_engine_kernel.errors import (
    InvalidArgument,
    MalformedDocument,
    ModuleResolutionFailed,
    ModuleSourceUnavailable,
    SourceUnreachable,
)
from convergence_engine_kernel.modules.git_source import GitSource

CATALOG_SIZE_LIMIT = 10_000_000  # bytes; a list of a thousand engines is well under this
NETWORK_TIMEOUT_SECONDS = 60
_REMOTE = re.compile(r"^(https://|ssh://|git@[A-Za-z0-9.-]+:)")


def is_remote(repository: str) -> bool:
    return bool(_REMOTE.match(repository))


def require_repository(repository: str) -> None:
    """An https or ssh git URL, or an existing local directory; any other transport is refused."""
    if not is_remote(repository) and not Path(repository).expanduser().is_dir():
        raise InvalidArgument(f"`{repository}` is neither an https or ssh git URL nor a local directory")


def _git(*arguments: str, cwd: Path | None = None) -> str:
    completed = subprocess.run(["git", *arguments], cwd=cwd, capture_output=True, text=True, check=False, timeout=600)
    if completed.returncode != 0:
        raise SourceUnreachable(
            f"git {arguments[0]} failed: {completed.stderr.strip().splitlines()[-1] if completed.stderr.strip() else 'no message'}"
        )
    return completed.stdout


def _module_directories(paths: Sequence[str]) -> list[PurePosixPath]:
    return [PurePosixPath(path).parent for path in paths if is_standard_module_manifest(path)]


def _needed_paths(paths: Sequence[str]) -> tuple[str, ...]:
    """The files a manifest is built from. An engine's: its identity, its guidelines and patterns, and its pyproject
    files. A standards repository's: each standard module's manifest and the guidelines and patterns beside it."""
    if ENGINE_IDENTITY_FILE in paths:
        standards = [path for path in paths if is_standard_path(path)]
        pyprojects = [path for path in paths if PurePosixPath(path).name == "pyproject.toml" and path.count("/") <= 1]
        return (ENGINE_IDENTITY_FILE, *standards, *pyprojects)
    directories = _module_directories(paths)
    manifests = [path for path in paths if is_standard_module_manifest(path)]
    standards = [path for path in paths if any(is_standard_path(path, directory) for directory in directories)]
    return (*manifests, *standards)


Provided = EngineManifest | StandardsRepository


def _manifest_from(repository: str, commit: str, paths: Sequence[str], show: Callable[[str], str]) -> Provided:
    needed = _needed_paths(paths)
    if not needed:
        raise SourceUnreachable(
            f"{repository} has neither {ENGINE_IDENTITY_FILE} nor standard modules at {commit[:12]}; it is not an engine "
            "or a standards repository"
        )
    texts = {path: show(path) for path in needed}
    try:
        if ENGINE_IDENTITY_FILE in texts:
            identity = texts.pop(ENGINE_IDENTITY_FILE)
            pyprojects = {path: text for path, text in texts.items() if PurePosixPath(path).name == "pyproject.toml"}
            standards = {path: text for path, text in texts.items() if path not in pyprojects}
            return engine_manifest(repository, commit, identity, standards, pyprojects)
        manifests = {path: text for path, text in texts.items() if is_standard_module_manifest(path)}
        standards = {path: text for path, text in texts.items() if path not in manifests}
        return standards_repository_manifest(repository, commit, manifests, standards)
    except MalformedDocument as error:
        raise SourceUnreachable(str(error)) from error


def _read_local(listed: ListedEngine) -> Provided:
    checkout = Path(listed.repository).expanduser().resolve()
    commit = _git("rev-parse", "--verify", f"{listed.ref or 'HEAD'}^{{commit}}", cwd=checkout).strip()
    paths = _git("ls-tree", "-r", "--name-only", commit, cwd=checkout).splitlines()
    return _manifest_from(listed.repository, commit, paths, lambda path: _git("show", f"{commit}:{path}", cwd=checkout))


def _read_remote(listed: ListedEngine, cache_root: Path) -> Provided:
    commit = current_commit(listed)
    try:
        source = GitSource(cache_root, listed.repository)
        source.fetch([commit])
        paths = source.file_paths(commit)
        needed = list(_needed_paths(paths))
        if needed:
            source.prefetch_files(commit, needed)
        return _manifest_from(listed.repository, commit, paths, lambda path: source.read(commit, path).decode("utf-8"))
    except (ModuleSourceUnavailable, ModuleResolutionFailed, UnicodeDecodeError) as error:
        raise SourceUnreachable(f"{listed.repository}: {error}") from error


def read_repository(listed: ListedEngine, cache_root: Path | None = None) -> Provided:
    """The engine's or standards repository's manifest at the head of `ref` (or its default branch): read in place from
    a local repository, or from a remote one by URL through a partial clone under `cache_root` (default: beside the catalog cache), fetching
    only the commit's trees and the files the manifest needs."""
    require_repository(listed.repository)
    if not is_remote(listed.repository):
        return _read_local(listed)
    return _read_remote(listed, cache_root or default_cache_path().parent)


def read_engine(listed: ListedEngine, cache_root: Path | None = None) -> EngineManifest:
    """An engine's manifest, as `read_repository` reads it; a standards repository is refused."""
    found = read_repository(listed, cache_root)
    if not isinstance(found, EngineManifest):
        raise SourceUnreachable(f"{listed.repository} has no {ENGINE_IDENTITY_FILE} at {found.commit[:12]}; it is not an engine")
    return found


def current_commit(listed: ListedEngine) -> str:
    """The commit the repository's `ref` (or default branch) points at now: one `git ls-remote`, nothing cloned."""
    require_repository(listed.repository)
    if not is_remote(listed.repository):
        return _git("rev-parse", "--verify", f"{listed.ref or 'HEAD'}^{{commit}}", cwd=Path(listed.repository).expanduser()).strip()
    lines = _git("ls-remote", "--", listed.repository, listed.ref or "HEAD").splitlines()
    if not lines:
        raise SourceUnreachable(f"{listed.repository} has no {listed.ref or 'HEAD'}")
    return lines[0].split()[0]


def fetch_catalog_text(source: str) -> str:
    """A catalog's text from an https URL or a local file; anything larger than the limit is refused."""
    if source.startswith("https://"):
        try:
            with urllib.request.urlopen(source, timeout=NETWORK_TIMEOUT_SECONDS) as response:
                raw = bytes(response.read(CATALOG_SIZE_LIMIT + 1))
        except OSError as error:
            raise SourceUnreachable(f"{source}: {error}") from error
    elif "://" in source:
        raise InvalidArgument(f"`{source}`: a catalog is fetched over https or read from a local file")
    else:
        path = Path(source).expanduser()
        if not path.is_file():
            raise SourceUnreachable(f"{source} is not a file")
        raw = path.read_bytes()[: CATALOG_SIZE_LIMIT + 1]
    if len(raw) > CATALOG_SIZE_LIMIT:
        raise SourceUnreachable(f"{source} is larger than {CATALOG_SIZE_LIMIT:,} bytes; not read")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise SourceUnreachable(f"{source} is not UTF-8 text") from error
