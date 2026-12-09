"""Writing a file so that no reader ever sees part of it, and serializing the writers of one directory.

A writer that reads a file, changes it and writes it back holds `exclusive_lock` on the file's directory for the
whole read-modify-write. Each write goes to a temporary file in the same directory, is flushed to disk, and then
takes the target's name in one step, so a reader sees the old file or the new one, never a mix. POSIX only (macOS and
Linux): `fcntl.flock` on the directory, which `os.replace` never swaps out from under a waiting writer.
"""

import fcntl
import os
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

TEMPORARY_SUFFIX = ".partial"  # never a name a reader of the directory globs for


@contextmanager
def exclusive_lock(directory: Path) -> Generator[None]:
    """Hold the directory's exclusive lock until the block ends; waits for any other holder, in any process."""
    directory.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)  # closing releases the lock


def _sync_directory(directory: Path) -> None:
    descriptor = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _written_beside(path: Path, text: str) -> Path:
    """A temporary file in `path`'s directory holding `text`, flushed to disk."""
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=TEMPORARY_SUFFIX)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return Path(temporary)


def replace_atomically(path: Path, text: str) -> None:
    """Write `text` to `path`, replacing whatever is there in one step."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = _written_beside(path, text)
    try:
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    _sync_directory(path.parent)


def create_atomically(path: Path, text: str) -> None:
    """Write `text` to a new file at `path` in one step; raises FileExistsError, writing nothing, if `path` exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = _written_beside(path, text)
    try:
        os.link(temporary, path)  # unlike os.replace, refuses an existing name
    finally:
        temporary.unlink(missing_ok=True)
    _sync_directory(path.parent)
