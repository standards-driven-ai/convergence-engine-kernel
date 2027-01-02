"""Tables merged by git's union driver: pure checks of their order and keys, and the re-sort that repairs them.

Union merging keeps both sides' lines and never conflicts, which is right for a table that only gains rows and silently
wrong for an edited or deleted row: an edit merged against another edit leaves its key twice, and a deleted row comes
back. So every table merged that way is checked after the merge (`TABLE_ORDER`): no key twice, and rows in order.
A row's order key is the date its first cell's slug begins with, else the whole first cell; rows of one date keep the
order they were added in.
"""

import itertools
import re
from dataclasses import dataclass

from convergence_engine_kernel.markdown import numbered_lines_outside_fences

_DATED_SLUG = re.compile(r"^`?(?:[a-z][a-z0-9-]*:)?(?P<date>\d{4}-\d{2}-\d{2})")
_SEPARATOR_ROW = re.compile(r"^\|\s*:?-{3,}")


@dataclass(frozen=True)
class TableRows:
    """The first table's body rows: their line numbers (0-based) in the file, and each row's text."""

    line_numbers: tuple[int, ...]
    rows: tuple[str, ...]


def first_table_rows(text: str) -> TableRows:
    lines = text.splitlines()
    numbered = [(number - 1, line) for number, line in numbered_lines_outside_fences(text)]
    body: list[tuple[int, str]] = []
    for position, (_, line) in enumerate(numbered):
        if _SEPARATOR_ROW.match(line) and position > 0 and numbered[position - 1][1].startswith("|"):
            for follow_number, follow in numbered[position + 1 :]:
                if not follow.startswith("|"):
                    break
                body.append((follow_number, lines[follow_number]))
            break
    return TableRows(line_numbers=tuple(number for number, _ in body), rows=tuple(row for _, row in body))


def row_key(row: str) -> str:
    return row.strip().strip("|").split("|")[0].strip()


def order_key(row: str) -> str:
    key = row_key(row)
    match = _DATED_SLUG.match(key)
    return match.group("date") if match else key


def table_order_problems(text: str) -> list[str]:
    rows = first_table_rows(text).rows
    problems = []
    seen: set[str] = set()
    for row in rows:
        key = row_key(row)
        if key in seen:
            problems.append(f"{key} is listed more than once; a union merge of two edits keeps both, so keep the right one")
        seen.add(key)
    for earlier, later in itertools.pairwise(rows):
        if order_key(later) < order_key(earlier):
            problems.append(f"{row_key(later)} is out of order after {row_key(earlier)}; `engine-document sort-tables` re-sorts")
    return problems


def sorted_table_text(text: str) -> str:
    """The text with its first table's rows in order (stable within a key) and exact duplicate rows dropped."""
    table = first_table_rows(text)
    if not table.rows:
        return text
    ordered = sorted(dict.fromkeys(table.rows), key=order_key)
    lines = text.splitlines(keepends=True)
    ending = "\n" if lines[table.line_numbers[0]].endswith("\n") else ""
    replacement = [row + ending for row in ordered]
    return "".join(lines[: table.line_numbers[0]] + replacement + lines[table.line_numbers[-1] + 1 :])
