"""The standard module cache: each locked standard module's files at `{root}/.engine-modules/modules/{module_uuid}/{commit}/`.

Effect: one class of interaction, the cache directory. The cache sits inside the repository that selects the standard modules,
git-ignored, as uv's does (`pyproject.toml`, `[tool.uv] cache-dir`), so git applies that repository's configuration to
the source clones. A standard module's files are written once, from a tar stream, and checked against the lock's digest.
"""

import hashlib
import io
import shutil
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.errors import ModuleResolutionFailed

CACHE_DIRECTORY = ".engine-modules"
MODULES_DIRECTORY = "modules"


def cache_root(root: Path) -> Path:
    return root / CACHE_DIRECTORY


def module_directory(root: Path, module_uuid: str, commit: str) -> Path:
    return cache_root(root) / MODULES_DIRECTORY / module_uuid / commit


def content_digest(files: dict[str, bytes]) -> str:
    """One SHA-256 over every file's path and contents, in path order; directories and file modes do not count."""
    digest = hashlib.sha256()
    for path in sorted(files):
        contents = files[path]
        digest.update(f"{path}\0{len(contents)}\0".encode())
        digest.update(contents)
    return digest.hexdigest()


def files_in_archive(archive: bytes) -> dict[str, bytes]:
    """The regular files of a tar stream by relative path. A link, a device or a path leaving the standard module is refused."""
    files: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as stream:
        for member in stream.getmembers():
            if member.isdir() or member.type == tarfile.XGLTYPE or member.type == tarfile.XHDTYPE:
                continue
            path = PurePosixPath(member.name)
            if not member.isfile() or path.is_absolute() or ".." in path.parts:
                raise ModuleResolutionFailed(f"the standard module holds {member.name}, which is not a plain file inside it")
            extracted = stream.extractfile(member)
            files[path.as_posix()] = extracted.read() if extracted is not None else b""
    return files


def files_in_directory(directory: Path) -> dict[str, bytes]:
    return {path.relative_to(directory).as_posix(): path.read_bytes() for path in sorted(directory.rglob("*")) if path.is_file()}


def write_module(target: Path, files: dict[str, bytes]) -> None:
    """Write the files into a fresh directory beside the target, then move it into place, so a reader never sees half."""
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".incoming-", dir=target.parent))
    try:
        for relative, contents in files.items():
            destination = staging / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(contents)
        if target.exists():
            shutil.rmtree(target)
        staging.rename(target)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def cached_digest(root: Path, module_uuid: str, commit: str) -> str | None:
    """The digest of a cached standard module's files; None when it is not cached."""
    directory = module_directory(root, module_uuid, commit)
    return content_digest(files_in_directory(directory)) if directory.is_dir() else None
