"""Reading the structure of a Markdown body: headings outside code fences, and registry tables."""

import re
from functools import lru_cache

_FENCE = re.compile(r"^\s*(```|~~~)")
_BACKTICKED_REFERENCE = re.compile(r"^`([a-z][a-z0-9-]*):([a-z0-9][a-z0-9.-]*)`$")


@lru_cache(maxsize=4)
def numbered_lines_outside_fences(text: str) -> tuple[tuple[int, str], ...]:
    """Each line outside fenced code blocks, with its 1-based line number in `text`.

    Several checks read the same body in turn, so the last few answers are kept.
    """
    outside: list[tuple[int, str]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            outside.append((number, line))
    return tuple(outside)


def lines_outside_fences(body: str) -> list[str]:
    return [line for _, line in numbered_lines_outside_fences(body)]


def headings(body: str, level: int) -> list[str]:
    prefix = "#" * level + " "
    return [line[len(prefix) :].strip() for line in lines_outside_fences(body) if line.startswith(prefix)]


def all_headings(text: str) -> frozenset[str]:
    """The text of every heading, at any level, outside fences."""
    return frozenset(line.lstrip("#").strip() for line in lines_outside_fences(text) if _heading_level(line))


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def table_rows(body: str) -> list[dict[str, str]]:
    """The rows of the first table in `body`, each mapping its column heading to its cell's text."""
    rows: list[dict[str, str]] = []
    header: list[str] | None = None
    for line in lines_outside_fences(body):
        if not line.startswith("|"):
            if header is not None:
                break
            continue
        cells = _cells(line)
        if header is None:
            header = cells
        elif not all(set(cell) <= set("-: ") for cell in cells):
            rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)), strict=False)))
    return rows


def table_references(body: str) -> list[tuple[str, str]]:
    """The `kind:slug` references in the first column of every table row, in order."""
    references: list[tuple[str, str]] = []
    for line in lines_outside_fences(body):
        if not line.startswith("|"):
            continue
        first_cell = line.strip("|").split("|")[0].strip()
        match = _BACKTICKED_REFERENCE.match(first_cell)
        if match:
            references.append((match.group(1), match.group(2)))
    return references


def table_values(body: str) -> list[str]:
    """The backticked values in the first column of every table row (a vocabulary registry's values)."""
    values: list[str] = []
    for line in lines_outside_fences(body):
        if not line.startswith("|"):
            continue
        first_cell = line.strip("|").split("|")[0].strip()
        if len(first_cell) > 2 and first_cell.startswith("`") and first_cell.endswith("`"):
            values.append(first_cell[1:-1])
    return values


def table_cells(body: str) -> dict[str, str]:
    """Each backticked first-column value, with the text of the cell beside it."""
    cells: dict[str, str] = {}
    for line in lines_outside_fences(body):
        parts = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(parts) >= 2 and len(parts[0]) > 2 and parts[0].startswith("`") and parts[0].endswith("`"):
            cells[parts[0][1:-1]] = parts[1]
    return cells


def backticked_rows(body: str) -> list[list[str]]:
    """The cells of every table row whose first cell is backticked, each cell stripped, in order (header and divider rows skipped)."""
    rows: list[list[str]] = []
    for line in lines_outside_fences(body):
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells[0]) > 2 and cells[0].startswith("`") and cells[0].endswith("`"):
            rows.append(cells)
    return rows


def _heading_level(line: str) -> int:
    marks = len(line) - len(line.lstrip("#"))
    return marks if 0 < marks <= 6 and line[marks : marks + 1] == " " else 0


def section_text(body: str, heading: str, level: int) -> str | None:
    """The text under one heading, up to the next heading of the same or a higher level; None when it is absent."""
    collected: list[str] | None = None
    in_fence = False
    for line in body.splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
        marks = 0 if in_fence else _heading_level(line)
        if collected is None:
            if marks == level and line[level + 1 :].strip() == heading:
                collected = []
            continue
        if marks and marks <= level:
            break
        collected.append(line)
    return "\n".join(collected).strip() if collected is not None else None


def text_after_title(body: str) -> str:
    """A record's body after its H1 line."""
    lines = body.splitlines()
    for index, line in enumerate(lines):
        if _heading_level(line) == 1:
            return "\n".join(lines[index + 1 :]).strip()
    return body.strip()


def demote_headings(text: str, by: int) -> str:
    """Every heading outside code fences moved `by` levels deeper, so the text nests under another heading."""
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
        out.append("#" * by + line if not in_fence and _heading_level(line) else line)
    return "\n".join(out)
