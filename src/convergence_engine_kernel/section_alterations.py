"""Which sections of a Markdown document a diff altered: the hunks of a zero-context patch mapped to the headings of the
file on each side (decision:2026-12-28-a-change-shows-the-sections-it-altered-and-a-new-decision-names-them).

A changed line belongs to the innermost heading above it, read outside code fences; the title (`#`) is the document's own,
so a line under it before the first `##` belongs to its opening. Lines in the front matter are its header, never a
section. Blank lines are left out, so a hunk git slides across a section boundary names only the sections whose text
changed. Pure: the caller reads the texts and the patch from git.
"""

import bisect
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from convergence_engine_kernel.markdown import FENCE, heading_level

ADDED = "added"
ALTERED = "altered"
REMOVED = "removed"
MOVED = "moved"  # its heading line left one place and arrived at another under the same headings
RETITLED = "retitled"  # its heading line was replaced, in the same hunk, by one of the same level under the same parent
SECTION_EFFECTS = (ADDED, ALTERED, REMOVED, MOVED, RETITLED)
FRONT_MATTER_DELIMITER = "---"
TITLE_LEVEL = 1
_HEADING_OR_FENCE_STARTS = ("#", "`", "~")  # the first character, past any indent, of a heading or a fence line
_HUNK_HEADER = re.compile(r"^(@@+) (.*?) @@+")


@dataclass(frozen=True)
class Hunk:
    """The 1-based line numbers one hunk deletes from the old text and adds to the new one."""

    deleted: tuple[int, ...]
    added: tuple[int, ...]


@dataclass(frozen=True, order=True)
class SectionAlteration:
    """One section a diff altered. `trail` names its headings below the title, outermost first; `()` is the opening.
    A retitled section names the trail it had in `former_trail`."""

    trail: tuple[str, ...]
    effect: str
    former_trail: tuple[str, ...] | None = None


@dataclass(frozen=True)
class FileAlteration:
    """What a diff did to one file: added or removed it whole (`whole`), or altered its header and these sections."""

    whole: str | None
    header: bool
    sections: tuple[SectionAlteration, ...]


@dataclass(frozen=True)
class LineSections:
    """Where a text's sections begin, so any line's section is found without walking every line: its header's length,
    and each heading line outside fences, in order, as (index, level, trail). Index 0 is line 1."""

    header_length: int
    headings: tuple[tuple[int, int, tuple[str, ...]], ...]
    heading_starts: tuple[int, ...]  # each heading's index, for bisecting

    def in_header(self, index: int) -> bool:
        return index < self.header_length

    def heading_level(self, index: int) -> int:
        """The line's heading level when it is a heading line outside fences; 0 otherwise."""
        position = bisect.bisect_left(self.heading_starts, index)
        found = position < len(self.headings) and self.heading_starts[position] == index
        return self.headings[position][1] if found else 0

    def trail(self, index: int) -> tuple[str, ...]:
        """The line's section: the headings below the title that are open at it, outermost first."""
        position = bisect.bisect_right(self.heading_starts, index) - 1
        return self.headings[position][2] if position >= 0 else ()


def _header_length(lines: Sequence[str]) -> int:
    if not lines or lines[0].rstrip() != FRONT_MATTER_DELIMITER:
        return 0
    closing = next((number for number in range(1, len(lines)) if lines[number].rstrip() == FRONT_MATTER_DELIMITER), None)
    return 0 if closing is None else closing + 1


def line_sections(text: str) -> LineSections:
    return _sections_of_lines(text.splitlines())


def _sections_of_lines(lines: Sequence[str]) -> LineSections:
    header_length = _header_length(lines)
    open_headings: list[tuple[int, str]] = []
    headings: list[tuple[int, int, tuple[str, ...]]] = []
    in_fence = False
    # Only a line starting, past any indent, as a heading or a fence can open a section, so the rest are passed over at once.
    candidates = [number for number, line in enumerate(lines) if line.lstrip().startswith(_HEADING_OR_FENCE_STARTS)]
    for number in candidates:
        if number < header_length:
            continue
        line = lines[number]
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        level = 0 if in_fence else heading_level(line)
        if level:
            open_headings = [(lv, text) for lv, text in open_headings if lv < level] + [(level, line[level + 1 :].strip())]
            headings.append((number, level, tuple(text for lv, text in open_headings if lv > TITLE_LEVEL)))
    return LineSections(header_length, tuple(headings), tuple(number for number, _, _ in headings))


@dataclass
class _Side:
    """What one side of the diff shows: the trails whose text changed, and the heading lines it took away or brought."""

    altered: set[tuple[str, ...]]
    headings: list[tuple[int, tuple[str, ...], int]]  # (hunk, trail, level)
    header: bool = False


def _read_side(sections: LineSections, lines: Sequence[str], hunks: Sequence[tuple[int, ...]]) -> _Side:
    side = _Side(set(), [])
    for hunk_number, numbers in enumerate(hunks):
        for number in numbers:
            index = number - 1
            if index < 0 or index >= len(lines) or not lines[index].strip():
                continue
            level = sections.heading_level(index)
            if sections.in_header(index):
                side.header = True
            elif level > TITLE_LEVEL:
                side.headings.append((hunk_number, sections.trail(index), level))
            else:
                side.altered.add(sections.trail(index))
    return side


def _retitles(
    removed: list[tuple[int, tuple[str, ...], int]], added: list[tuple[int, tuple[str, ...], int]]
) -> list[tuple[tuple[str, ...], tuple[str, ...]]]:
    """Heading lines one hunk replaces one for one, in order, at the same level under the same parent: (old, new)."""
    pairs = []
    taken: set[int] = set()
    added_trails = {trail for _, trail, _ in added}
    for hunk, old_trail, level in removed:
        if old_trail in added_trails:
            continue  # the same heading arrives elsewhere: a move
        match = next(
            (
                position
                for position, (other_hunk, new_trail, other_level) in enumerate(added)
                if position not in taken
                and other_hunk == hunk
                and other_level == level
                and new_trail[:-1] == old_trail[:-1]
                and new_trail not in {trail for _, trail, _ in removed}
            ),
            None,
        )
        if match is not None:
            taken.add(match)
            pairs.append((old_trail, added[match][1]))
    return pairs


def _within(trail: tuple[str, ...], ancestors: Iterable[tuple[str, ...]]) -> bool:
    return any(trail[: len(ancestor)] == ancestor for ancestor in ancestors)


def sections_altered(old_text: str | None, new_text: str | None, hunks: Sequence[Hunk]) -> FileAlteration:
    """The sections a diff from `old_text` to `new_text` altered (None for a side where the file is absent)."""
    if old_text is None:
        return FileAlteration(ADDED, False, ())
    if new_text is None:
        return FileAlteration(REMOVED, False, ())
    old_lines, new_lines = old_text.splitlines(), new_text.splitlines()
    old = _read_side(_sections_of_lines(old_lines), old_lines, [hunk.deleted for hunk in hunks])
    new = _read_side(_sections_of_lines(new_lines), new_lines, [hunk.added for hunk in hunks])
    retitled = _retitles(old.headings, new.headings)
    old_heads = {trail for _, trail, _ in old.headings} - {old_trail for old_trail, _ in retitled}
    new_heads = {trail for _, trail, _ in new.headings} - {new_trail for _, new_trail in retitled}
    moved = old_heads & new_heads
    added = {trail for trail in new_heads - moved if not _within(trail, (new_heads - moved) - {trail})}
    removed = {trail for trail in old_heads - moved if not _within(trail, (old_heads - moved) - {trail})}
    found = {SectionAlteration(new_trail, RETITLED, old_trail) for old_trail, new_trail in retitled}
    found |= {SectionAlteration(trail, MOVED) for trail in moved}
    found |= {SectionAlteration(trail, ADDED) for trail in added}
    found |= {SectionAlteration(trail, REMOVED) for trail in removed}
    accounted = {alteration.trail for alteration in found} | {old_trail for old_trail, _ in retitled}
    whole = added | removed
    found |= {
        SectionAlteration(trail, ALTERED)
        for trail in old.altered | new.altered
        if trail not in accounted and not (trail and _within(trail, whole))
    }
    return FileAlteration(None, old.header or new.header, tuple(sorted(found)))


def section_label(alteration: SectionAlteration) -> str:
    """How a section is named to a reader: `§ Part § Heading`, `the opening`, and what was done to it."""
    named = " ".join(f"§ {heading}" for heading in alteration.trail) or "the opening"
    if alteration.effect == RETITLED and alteration.former_trail is not None:
        return f"{named} (retitled from {' '.join(f'§ {heading}' for heading in alteration.former_trail)})"
    return named if alteration.effect == ALTERED else f"{named} ({alteration.effect})"


# ---------- reading a zero-context patch ----------


@dataclass(frozen=True)
class FilePatch:
    """One file's part of a patch made with `-U0 --full-index`: its blobs on each side (None where absent) and hunks."""

    path: str
    old_blob: str | None
    new_blob: str | None
    hunks: tuple[Hunk, ...]


_NULL_BLOB = re.compile(r"^0+$")


def _blob(value: str) -> str | None:
    return None if _NULL_BLOB.match(value) else value


def _hunk_lines(header: str, body: Sequence[str]) -> Hunk:
    """The lines a hunk deletes and adds. A combined hunk (a merge, `@@@`) is read for the merge's own lines: those its
    result adds against every parent, numbered in the result; it deletes none of its own."""
    match = _HUNK_HEADER.match(header)
    if match is None:
        return Hunk((), ())
    parents = len(match.group(1)) - 1
    ranges = match.group(2).split()
    old_start = int(ranges[0][1:].split(",")[0])
    new_start = int(ranges[-1][1:].split(",")[0])
    deleted: list[int] = []
    added: list[int] = []
    old_number, new_number = old_start, new_start
    for line in body:
        if line.startswith("\\"):
            continue
        marks = line[:parents]
        if parents > 1:
            if "-" not in marks:
                if set(marks) == {"+"}:
                    added.append(new_number)
                new_number += 1
            continue
        if marks == "-":
            deleted.append(old_number)
            old_number += 1
        elif marks == "+":
            added.append(new_number)
            new_number += 1
        else:
            old_number += 1
            new_number += 1
    return Hunk(tuple(deleted), tuple(added))


def parse_patch(patch: str) -> list[FilePatch]:
    """Each file of a `git diff`/`git log -p` patch made with `-U0 --full-index --no-renames` (combined for merges)."""
    files: list[FilePatch] = []
    path: str | None = None
    old_blob: str | None = None
    new_blob: str | None = None
    hunks: list[Hunk] = []
    header: str | None = None
    body: list[str] = []

    def close_hunk() -> None:
        nonlocal header, body
        if header is not None:
            hunks.append(_hunk_lines(header, body))
        header, body = None, []

    def close_file() -> None:
        nonlocal path, old_blob, new_blob, hunks
        close_hunk()
        if path is not None:
            files.append(FilePatch(path, old_blob, new_blob, tuple(hunks)))
        path, old_blob, new_blob, hunks = None, None, None, []

    for line in patch.splitlines():
        if line.startswith("diff --git ") or line.startswith("diff --cc ") or line.startswith("diff --combined "):
            close_file()
            path = line.split(" b/", 1)[1] if line.startswith("diff --git ") else line.split(" ", 2)[2]
        elif path is None:
            continue
        elif header is None and line.startswith("index "):
            sides = line.split()[1]
            olds, _, new = sides.partition("..")
            first_old = olds.split(",")[0]
            old_blob, new_blob = _blob(first_old), _blob(new)
        elif line.startswith("@@"):
            close_hunk()
            header = line
        elif header is not None:
            body.append(line)
    close_file()
    return files
