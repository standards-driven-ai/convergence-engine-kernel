"""The kernel's migration moves: a record kind whose home changed, so its files move and every reference follows them.

`decision-month-folders`: a Decision moves from `decisions/{slug}.md` into `decisions/{YYYY}/{MM}/{slug}.md`, the year and
month of its date (`decided_on`, else the date its slug starts with), in every scope's `decisions/` folder: the
repository's and each standard module's. Every repository path naming a moved file, and every relative Markdown link to or from
one, is rewritten. Pure functions: the command reads the files, and moves and writes them.
"""

import posixpath
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter

DECISION_MONTH_FOLDERS = "decision-month-folders"

_DECISION_BEFORE_MONTH_FOLDERS = re.compile(
    r"^(?P<scope>(?:[^/]+/)*)decisions/(?P<slug>(?P<year>\d{4})-(?P<month>\d{2})-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*)\.md$"
)
_DECIDED_ON = re.compile(r"^(?P<year>\d{4})-(?P<month>\d{2})-\d{2}$")
_MARKDOWN_LINK = re.compile(r"(?P<open>\]\()(?P<target>[^)\s#]+)(?P<anchor>#[^)\s]*)?(?P<close>\))")
_EXTERNAL_TARGET = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|/)", re.IGNORECASE)


@dataclass(frozen=True)
class Move:
    old_path: str
    new_path: str


def _year_and_month(text: str, slug_year: str, slug_month: str) -> tuple[str, str]:
    front_matter = split_front_matter(text).front_matter_text
    fields = parse_front_matter(front_matter).fields if front_matter is not None else None
    decided_on = str(fields.get("decided_on", "")) if fields else ""
    match = _DECIDED_ON.match(decided_on)
    return (match["year"], match["month"]) if match else (slug_year, slug_month)


def decision_moves(paths: list[str], read: Callable[[str], str]) -> list[Move]:
    """Each Decision still directly in a `decisions/` folder, and where its year and month put it."""
    moves = []
    for path in sorted(paths):
        match = _DECISION_BEFORE_MONTH_FOLDERS.match(path)
        if match:
            year, month = _year_and_month(read(path), match["year"], match["month"])
            moves.append(Move(path, f"{match['scope']}decisions/{year}/{month}/{match['slug']}.md"))
    return moves


def _with_moved_paths(text: str, moves: list[Move]) -> str:
    """Every repository path naming a moved file, written whole or as its scope-relative tail (`decisions/{slug}.md`)."""
    for move in moves:
        old_tail = "decisions/" + posixpath.basename(move.old_path)
        new_tail = move.new_path[len(move.new_path) - len(old_tail) - len("YYYY/MM/") :]
        text = re.sub(rf"(?<![\w.-]){re.escape(old_tail)}", new_tail, text)
    return text


def _with_moved_links(text: str, old_path: str, new_path: str, moved_to: Mapping[str, str]) -> str:
    """Every relative Markdown link in a file, still reaching its target once the file, the target, or both have moved."""
    old_directory, new_directory = posixpath.dirname(old_path), posixpath.dirname(new_path)

    def relinked(match: re.Match[str]) -> str:
        target = match["target"]
        if _EXTERNAL_TARGET.match(target):
            return match.group(0)
        resolved = posixpath.normpath(posixpath.join(old_directory, target))
        if resolved.startswith("../"):
            return match.group(0)
        destination = moved_to.get(resolved, resolved)
        if destination == resolved and new_directory == old_directory:
            return match.group(0)
        relative = posixpath.relpath(destination, new_directory or ".")
        return f"{match['open']}{relative}{match['anchor'] or ''}{match['close']}"

    return _MARKDOWN_LINK.sub(relinked, text)


def text_after_moves(path: str, text: str, moves: list[Move]) -> tuple[str, str]:
    """A file's path and text once the moves are made: its own new path, if it moved, and its references updated."""
    moved_to = {move.old_path: move.new_path for move in moves}
    new_path = moved_to.get(path, path)
    if path.endswith(".md"):
        text = _with_moved_links(text, path, new_path, moved_to)
    return new_path, _with_moved_paths(text, moves)
