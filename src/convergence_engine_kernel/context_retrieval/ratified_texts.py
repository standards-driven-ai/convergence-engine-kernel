"""A living standard's part as last ratified, beside its latest text (`read --ratified`).

A part of a standard is in force once one of the Decisions backing it is ratified, but a later change to it, backed by a
Decision still draft, is not ratified with it (`artifact-types/registry.md` § Computed Standing). So the part's last
ratified text is its text in the newest state of the default branch's first-parent line where every Decision backing it
then was ratified: the Decisions its standard's header names in `backs_section` for it or for the nearest heading above
it that any entry names; failing those, the Decisions backing the standard whole; failing those too, every Decision it
names. The whole standard's last ratified text needs every Decision its header names ratified.

A ratification mark is never removed, so within the span of the line where a standard's file is unchanged, the newest
commit is the one to ask: one read of the file and one search for its Decisions per span, newest span first, stopping at
the first that is ratified. History is followed at the file's current path; a span before a rename holds no text here.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.context_retrieval import git_state
from convergence_engine_kernel.document_kinds import BACKS_SECTION_FIELD
from convergence_engine_kernel.section_alterations import line_sections
from convergence_engine_kernel.versions import history
from convergence_engine_kernel.versions.change_records import front_matter_fields
from convergence_engine_kernel.versions.index import default_branch_ref

DECISION_KIND = "decision"
DECISION_UUID_FIELD = "decision_uuid"
RATIFIED_FIELD = "ratified"


@dataclass(frozen=True)
class BackingEntry:
    """One Decision a standard's header names, with the part it backs (None: the standard whole)."""

    decision_uuid: str
    part: str | None


@dataclass(frozen=True)
class RatifiedText:
    """The part's text where it was last ratified, the commit it was read at, and the Decisions that backed it there."""

    text: str
    commit: str
    decision_uuids: tuple[str, ...]


@dataclass(frozen=True)
class NoRatifiedText:
    detail: str


def backing_entries(fields: Mapping[str, object]) -> list[BackingEntry]:
    """Every Decision the header names, in any field, with the part its `backs_section` names."""
    found = []
    for value in fields.values():
        for entry in value if isinstance(value, list) else [value]:
            if isinstance(entry, dict) and entry.get("document_kind") == DECISION_KIND and isinstance(entry.get("document_uuid"), str):
                part = entry.get(BACKS_SECTION_FIELD)
                found.append(BackingEntry(entry["document_uuid"], part if isinstance(part, str) else None))
    return found


def part_trail(text: str, part: str) -> tuple[str, ...] | None:
    """The headings from the top-level part down to the one named, outermost first; None when no heading is named so."""
    trails = [trail for _, _, trail in line_sections(text).headings if trail and trail[-1] == part]
    return trails[0] if trails else None


def governing_decisions(entries: Iterable[BackingEntry], trail: tuple[str, ...] | None) -> tuple[str, ...]:
    """The Decisions a part's ratification waits on (the module's rule); `trail` None asks for the standard whole."""
    listed = list(entries)
    every = tuple(dict.fromkeys(entry.decision_uuid for entry in listed))
    if trail is None:
        return every
    for heading in reversed(trail):
        named = tuple(dict.fromkeys(entry.decision_uuid for entry in listed if entry.part == heading))
        if named:
            return named
    whole = tuple(dict.fromkeys(entry.decision_uuid for entry in listed if entry.part is None))
    return whole or every


def part_text(text: str, part: str | None) -> str | None:
    """The part's text from its heading line up to the next heading at its level or above; the whole text for None."""
    if part is None:
        return text
    lines = text.splitlines(keepends=True)
    headings = line_sections(text).headings
    for position, (start, level, trail) in enumerate(headings):
        if trail and trail[-1] == part:
            end = next((number for number, deeper, _ in headings[position + 1 :] if deeper <= level), len(lines))
            return "".join(lines[start:end])
    return None


def _ratified_decisions(root: Path, commit: str, decision_uuids: tuple[str, ...]) -> set[str] | None:
    """The Decisions among those given that hold a ratification mark at the commit; None when git cannot say."""
    paths = git_state.markdown_files_naming(root, commit, list(decision_uuids))
    if paths is None:
        return None
    texts = history.read_blobs(root, [f"{commit}:{path}" for path in paths])
    found = set()
    for text in texts.values():
        fields = front_matter_fields(text) or {}
        if fields.get(DECISION_UUID_FIELD) in decision_uuids and RATIFIED_FIELD in fields:
            found.add(str(fields[DECISION_UUID_FIELD]))
    return found


def last_ratified(root: Path, path: str, part: str | None) -> RatifiedText | NoRatifiedText:
    """The part's text in the newest state of the default branch's line where every Decision backing it was ratified."""
    branch = default_branch_ref(root, None)
    tip = history.resolve_commit(root, branch)
    touches = None if tip is None else git_state.line_touches(root, tip, path)
    if tip is None or touches is None:
        return NoRatifiedText(f"git could not read the history of {path} on {branch}")
    named = f"§ {part}" if part else path
    end = tip
    for commit, parent in touches:
        text = history.read_blobs(root, [f"{commit}:{path}"]).get(f"{commit}:{path}")
        if text is None:
            break  # the file was removed, or before its rename
        trail = None if part is None else part_trail(text, part)
        if part is not None and trail is None:
            return NoRatifiedText(f"{named} was never ratified on {branch}: it is not in {path} at {commit} or before")
        governing = governing_decisions(backing_entries(front_matter_fields(text) or {}), trail)
        if not governing:
            return NoRatifiedText(f"{path} names no Decision backing it at {commit}")
        ratified = _ratified_decisions(root, end, governing)
        if ratified is None:
            return NoRatifiedText(f"git could not search {end} for the Decisions backing {named}")
        if ratified >= set(governing):
            return RatifiedText(str(part_text(text, part)), end, governing)
        if parent is None:
            break
        end = parent
    return NoRatifiedText(f"{named} was never ratified on {branch}")
