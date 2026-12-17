"""Forbidden strings in the lines a change adds. A match is reported by the string's number, never by its text."""

from collections.abc import Sequence
from dataclasses import dataclass

from convergence_engine_kernel.review.config import ForbiddenString
from convergence_engine_kernel.review.diff import FileChange
from convergence_engine_kernel.review.surfaces import matches_any


@dataclass(frozen=True)
class ForbiddenStringMatch:
    string_number: int  # 1-based position in the combined list: the committed configuration first, then the local file
    from_local_file: bool
    path: str
    line: int | None  # None when the match is in the path itself


def applies_to_path(forbidden: ForbiddenString, path: str) -> bool:
    return not forbidden.paths or matches_any(forbidden.paths, path)


def forbidden_string_matches(changes: Sequence[FileChange], forbidden_strings: tuple[ForbiddenString, ...]) -> list[ForbiddenStringMatch]:
    """Case-insensitive matches in every added line and in every changed path."""
    matches: list[ForbiddenStringMatch] = []
    for number, forbidden in enumerate(forbidden_strings, start=1):
        needle = forbidden.text.casefold()
        for change in changes:
            if not applies_to_path(forbidden, change.path):
                continue
            if needle in change.path.casefold():
                matches.append(ForbiddenStringMatch(number, forbidden.from_local_file, change.path, None))
            matches.extend(
                ForbiddenStringMatch(number, forbidden.from_local_file, change.path, line)
                for line, text in change.added
                if needle in text.casefold()
            )
    return matches
