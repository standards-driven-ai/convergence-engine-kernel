"""Which files the index reads, and reading them. Every text file git lists is indexed unless a stated reason skips it."""

from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.lint.text_checks import check_secrets

INDEX_DIRECTORY = ".engine-context-retrieval"
INDEX_FILE = "index.sqlite"
PINNED_KERNEL_INDEX_FILE = "pinned-kernel.sqlite"
CALL_LOG_FILE = "calls.jsonl"
ANSWERS_DIRECTORY = "answers"
SIZE_LIMIT = 2_000_000  # bytes; a larger file is named as too large, never indexed silently
SKIPPED_NAMES = frozenset({"uv.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "poetry.lock", "Cargo.lock"})
SKIPPED_SUFFIXES = frozenset(
    {".pyc", ".pyo", ".sqlite", ".db", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".gz", ".ico", ".woff", ".woff2"}
)
TOO_LARGE = "too large to index"
NOT_TEXT = "binary or not UTF-8"
LOCK_OR_BINARY = "a lock file or binary by name"
HOLDS_SECRET = "holds a secret pattern"


@dataclass(frozen=True)
class FileText:
    text: str | None
    skipped_because: str | None
    mtime_ns: int
    size: int


def skipped_by_name(relative: str) -> str | None:
    name = PurePosixPath(relative)
    if name.parts and name.parts[0] == INDEX_DIRECTORY:
        return LOCK_OR_BINARY
    if name.name in SKIPPED_NAMES or name.suffix.lower() in SKIPPED_SUFFIXES:
        return LOCK_OR_BINARY
    return None


def read_file(root: Path, relative: str) -> FileText | None:
    """The file's text, or the reason it is not indexed; None when it no longer exists."""
    path = root / relative
    try:
        stat = path.stat()
        if not path.is_file():
            return None
        reason = skipped_by_name(relative) or (TOO_LARGE if stat.st_size > SIZE_LIMIT else None)
        if reason:
            return FileText(None, reason, stat.st_mtime_ns, stat.st_size)
        raw = path.read_bytes()
    except FileNotFoundError, NotADirectoryError:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return FileText(None, NOT_TEXT, stat.st_mtime_ns, stat.st_size)
    if "\x00" in text:
        return FileText(None, NOT_TEXT, stat.st_mtime_ns, stat.st_size)
    if check_secrets(relative, text):
        return FileText(None, HOLDS_SECRET, stat.st_mtime_ns, stat.st_size)
    return FileText(text, None, stat.st_mtime_ns, stat.st_size)


def stamp(root: Path, relative: str) -> tuple[int, int] | None:
    try:
        stat = (root / relative).stat()
    except FileNotFoundError, NotADirectoryError:
        return None
    return stat.st_mtime_ns, stat.st_size


def index_directory(root: Path) -> Path:
    """The repository's index directory, which ignores itself so nothing in it is ever committed."""
    directory = root / INDEX_DIRECTORY
    directory.mkdir(exist_ok=True)
    ignore = directory / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    return directory
