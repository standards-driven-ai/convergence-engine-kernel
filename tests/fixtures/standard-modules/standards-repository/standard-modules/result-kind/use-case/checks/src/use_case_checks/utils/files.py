"""Reading use-case files: the one effect the tool has."""

from pathlib import Path

from use_case_checks.domain.errors import UseCaseUnreadableError

MARKDOWN_SUFFIX = ".md"


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise UseCaseUnreadableError(f"{path} cannot be read: {error}") from error


def read_markdown_beside(path: Path) -> tuple[tuple[Path, str], ...]:
    """Every other Markdown file in the same directory, with its text; a file that cannot be read is left out."""
    texts = []
    for candidate in sorted(path.parent.glob(f"*{MARKDOWN_SUFFIX}")):
        if candidate.resolve() == path.resolve():
            continue
        try:
            texts.append((candidate, candidate.read_text(encoding="utf-8")))
        except OSError, UnicodeDecodeError:
            continue
    return tuple(texts)
