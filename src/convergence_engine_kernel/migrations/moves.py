"""The kernel's migration moves: a file whose home or name changed, so it moves and every reference follows it.

`decision-month-folders`: a Decision moves from `decisions/{slug}.md` into `decisions/{YYYY}/{MM}/{slug}.md`, the year and
month of its date (`decided_on`, else the date its slug starts with), in every scope's `decisions/` folder: the
repository's and each standard module's. Every repository path naming a moved file, and every relative Markdown link to or from
one, is rewritten.

`kind-declarations-named-document-kinds`: a kinds declaration, `record-kinds.yaml` wherever it sits (the repository's
root, a project's, a standard module's), becomes `document-kinds.yaml` beside it, and every mention of the old file name
becomes the new one (decision:2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time).

Pure functions: the command reads the files, and moves and writes them.
"""

import posixpath
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter

DECISION_MONTH_FOLDERS = "decision-month-folders"
KIND_DECLARATIONS_NAMED_DOCUMENT_KINDS = "kind-declarations-named-document-kinds"
OLD_KIND_DECLARATION_FILE = "record-kinds.yaml"
KIND_DECLARATION_FILE = "document-kinds.yaml"
_OLD_KIND_DECLARATION_NAME = re.compile(rf"(?<![\w.-]){re.escape(OLD_KIND_DECLARATION_FILE)}")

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


def kind_declaration_moves(paths: list[str]) -> list[Move]:
    """Each kinds declaration under its old name, and its new name beside it."""
    return [
        Move(path, posixpath.join(posixpath.dirname(path), KIND_DECLARATION_FILE))
        for path in sorted(paths)
        if posixpath.basename(path) == OLD_KIND_DECLARATION_FILE
    ]


# The folders of records, each an account written at the time: a mention of the old kinds declaration's name there is
# what was true then, and is left as written.
_RECORD_FOLDERS = frozenset(
    {
        "changes",
        "decisions",
        "assumptions",
        "objections",
        "waivers",
        "asks",
        "attestations",
        "grants",
        "statements",
        "guard-log",
        "procedure-runs",
    }
)


def _is_a_record(path: str) -> bool:
    return any(part in _RECORD_FOLDERS for part in posixpath.dirname(path).split("/"))


def _with_moved_paths(path: str, text: str, moves: list[Move]) -> str:
    """Every repository path naming a moved file, written whole or as its scope-relative tail (`decisions/{slug}.md`); the
    old kinds declaration's name only outside the records, which keep what was true when they were written."""
    if not _is_a_record(path) and any(posixpath.basename(move.old_path) == OLD_KIND_DECLARATION_FILE for move in moves):
        text = _OLD_KIND_DECLARATION_NAME.sub(KIND_DECLARATION_FILE, text)
    for move in moves:
        if posixpath.basename(move.old_path) == OLD_KIND_DECLARATION_FILE:
            continue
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
    return new_path, _with_moved_paths(path, text, moves)
