"""Which Change made which part of each version of a document (guideline:versioning § A Document's Number).

A version lists the Changes whose commits made its text. The part each made is read from those commits: the sections
each commit altered, from its first parent's text to its own. Where squash merging is on, the commits are gone from the
default branch, so the part is read from what each Change stored before it merged (`changed_sections`, written by
`engine-document write-changed-paths`): the structure that keeps per-Change attribution after a squash. A Change a
merge that resolved conflicts names is given, in the version that merge made, the sections the merge left differing from
both of its sides.
"""

import difflib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.section_alterations import Hunk, section_label, sections_altered
from convergence_engine_kernel.versions import history, queries, store
from convergence_engine_kernel.versions.change_records import front_matter_fields
from convergence_engine_kernel.versions.index import VersionIndex

CHANGED_SECTIONS_FIELD = "changed_sections"
HEADER = "the header"


@dataclass(frozen=True)
class ChangePart:
    """The parts of the document one Change made in one version, and where they were read from (`commits` or `stored`)."""

    change_uuid: str
    effect: str
    sections: tuple[str, ...]
    read_from: str


@dataclass(frozen=True)
class VersionParts:
    number: int
    commit_id: str
    meaning: str  # first | altered | same-meaning
    parts: tuple[ChangePart, ...]


def hunks_between(old: str, new: str) -> list[Hunk]:
    """The lines each run of differences deletes from `old` and adds to `new`, numbered from 1."""
    matcher = difflib.SequenceMatcher(a=old.splitlines(), b=new.splitlines(), autojunk=False)
    return [
        Hunk(tuple(range(i1 + 1, i2 + 1)), tuple(range(j1 + 1, j2 + 1))) for tag, i1, i2, j1, j2 in matcher.get_opcodes() if tag != "equal"
    ]


def section_labels(old: str | None, new: str | None) -> tuple[str, ...]:
    """The parts a change from `old` to `new` made, each named as a reader sees it (None for an absent side)."""
    altered = sections_altered(old, new, hunks_between(old or "", new or ""))
    if altered.whole is not None:
        return (f"the whole file ({altered.whole})",)
    return ((HEADER,) if altered.header else ()) + tuple(section_label(section) for section in altered.sections)


def stored_sections(change_text: str, path: str) -> tuple[str, ...] | None:
    """What a Change stored for a path before a squash merged it; None where it stored nothing."""
    stored = (front_matter_fields(change_text) or {}).get(CHANGED_SECTIONS_FIELD)
    if not isinstance(stored, dict) or path not in stored:
        return None
    return tuple(str(label) for label in stored[path] or [])


def _merged(labels: Sequence[tuple[str, ...]]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(label for found in labels for label in found))


def version_parts(index: VersionIndex, root: Path, document_uuid: str) -> list[VersionParts]:
    """Every version of the document, each with the parts each of its Changes made: two reads of history however many."""
    document_history = queries.document_history(index, document_uuid)
    states = document_history.states(store.line_commits_at(index.conn, document_history.landings))
    touches = store.document_touches(index.conn, document_uuid)
    resolutions = store.document_resolutions(index.conn, document_uuid)
    change_paths = {row.change_uuid: row.path for row in document_history.rows if row.path}
    landing_paths = store.landing_paths(index.conn, document_uuid)
    specs = {f"{touch.commit_id}^:{touch.path}" for touch in touches} | {f"{touch.commit_id}:{touch.path}" for touch in touches}
    specs |= {f"{row.commit_id}{side}:{row.path}" for _, row in resolutions for side in ("^1", "^2", "")}
    specs |= {f"{state.commit_id}:{change_paths[change]}" for state in states for change, _ in state.changes if change in change_paths}
    texts = history.read_blobs(root, specs)
    first_listed: dict[str, int] = {}
    for state in states:
        for change_uuid, _ in state.changes:
            first_listed.setdefault(change_uuid, state.seq)
    return [_parts_of(state, touches, resolutions, first_listed, change_paths, landing_paths.get(state.seq, ""), texts) for state in states]


def _resolved_sections(row: store.TouchRow, texts: Mapping[str, str]) -> tuple[str, ...]:
    """The sections a resolving merge left differing from both of its sides."""
    resolved = texts.get(f"{row.commit_id}:{row.path}")
    from_second = set(section_labels(texts.get(f"{row.commit_id}^2:{row.path}"), resolved))
    return tuple(label for label in section_labels(texts.get(f"{row.commit_id}^1:{row.path}"), resolved) if label in from_second)


def _parts_of(
    state: queries.VersionState,
    touches: Sequence[store.TouchRow],
    resolutions: Sequence[tuple[int, store.TouchRow]],
    first_listed: Mapping[str, int],
    change_paths: Mapping[str, str],
    path: str,
    texts: Mapping[str, str],
) -> VersionParts:
    """A Change's own commits give its part in the first version that lists it; a resolving merge, in the version it made."""
    parts = []
    for change_uuid, effect in state.changes:
        stored = stored_sections(texts.get(f"{state.commit_id}:{change_paths.get(change_uuid, '')}", ""), path)
        if stored is not None:
            parts.append(ChangePart(change_uuid, effect, stored, "stored"))
            continue
        own = [touch for touch in touches if touch.change_uuid == change_uuid] if first_listed.get(change_uuid) == state.seq else []
        labels = [section_labels(texts.get(f"{t.commit_id}^:{t.path}"), texts.get(f"{t.commit_id}:{t.path}")) for t in own]
        labels += [_resolved_sections(row, texts) for seq, row in resolutions if seq == state.seq and row.change_uuid == change_uuid]
        parts.append(ChangePart(change_uuid, effect, _merged(labels), "commits"))
    return VersionParts(state.number, state.commit_id, state.meaning, tuple(parts))
