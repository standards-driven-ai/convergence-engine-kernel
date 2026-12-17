"""Questions the version index answers. Each reads the rows it has and never rebuilds because of the question.

A record's number is for display only: 1 plus the Changes that altered it up to a commit on the default branch's
first-parent line. A citation is out of date when an altering Change reached that line after its read point; a
correction never makes it out of date.
"""

import datetime
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.versions import history, store
from convergence_engine_kernel.versions.change_records import ALTERING_EFFECT, MIGRATING_EFFECT, misplaced_change_record
from convergence_engine_kernel.versions.citations import Citation
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import VersionIndex
from convergence_engine_kernel.versions.version_form import VERSION_FORM, PendingVersion, changes_named, parsed_version

UNDECLARED_EFFECTS = frozenset({"superseded"})  # a Change may declare these without its commits touching the record


class NotOnLine(HistoryUnavailable):
    """A commit is not on the default branch's first-parent line, so it names no merged state."""


@dataclass(frozen=True)
class Version:
    number: int
    change_uuid: str
    effect: str
    commit_id: str
    committed_on: datetime.date


@dataclass(frozen=True)
class CitationState:
    citation: Citation
    status: str  # current | out-of-date | pending | unchecked | invalid
    detail: str
    cited_number: int | None = None
    current_number: int | None = None


@dataclass(frozen=True)
class CitedCommit:
    """The merged commit a citation's version names, and where it sits on the line."""

    commit: str
    seq: int


@dataclass(frozen=True)
class NoVersionCited:
    """The citation, and the result holding it, name no version."""


@dataclass(frozen=True)
class VersionPending:
    """The citation names a version made by a Change that has not reached the default branch."""

    detail: str


@dataclass(frozen=True)
class VersionNotResolvable:
    """The citation names a version that names no merged state: a branch commit, or one this clone does not hold."""

    detail: str


ReadPoint = CitedCommit | NoVersionCited | VersionPending | VersionNotResolvable


@dataclass(frozen=True)
class AgreementProblem:
    change_uuid: str | None
    message: str
    # untouched-declaration | undeclared-touch | misplaced-record | unrecorded-change | unnamed-change | edited-record | altered-twice
    problem_kind: str = ""


def line_position(index: VersionIndex, root: Path, revision: str) -> int:
    """Where a commit sits on the line; NotOnLine for a branch commit, or one not merged."""
    commit = history.resolve_commit(root, revision)
    seq = None if commit is None else store.line_seq(index.conn, commit)
    if seq is None:
        raise NotOnLine(
            f"{revision} is not on the first-parent line of {index.branch_ref}: cite a commit already merged there, never a branch commit"
        )
    return seq


def record_number(index: VersionIndex, record_uuid: str, at_seq: int | None = None) -> int:
    return 1 + store.altering_count(index.conn, record_uuid, index.tip_seq if at_seq is None else at_seq, ALTERING_EFFECT)


def record_versions(index: VersionIndex, record_uuid: str) -> list[Version]:
    """Every Change that reached the line for the record, each with the record's number once it had; a migration's
    mechanical touch is no version of it."""
    versions = []
    number = 1
    for row in store.record_versions(index.conn, record_uuid):
        if row.effect == MIGRATING_EFFECT:
            continue
        number += row.effect == ALTERING_EFFECT
        committed_on = datetime.datetime.fromtimestamp(row.committed_at, tz=datetime.UTC).date()
        versions.append(Version(number, row.change_uuid, row.effect, row.commit_id, committed_on))
    return versions


def commit_at(index: VersionIndex, moment: datetime.datetime) -> str | None:
    """The default branch at a moment: the newest commit on its first-parent line committed by then."""
    seq = store.newest_seq_at_or_before(index.conn, int(moment.timestamp()))
    found = None if seq is None else store.line_commit_at(index.conn, seq)
    return None if found is None else found[0]


def read_at_commit(index: VersionIndex, root: Path, head: str = "HEAD") -> str:
    """The commit a session working at `head` reads at: the newest line commit `head` contains."""
    outside = history.count_line_commits_outside(root, index.tip, head)
    found = store.line_commit_at(index.conn, index.tip_seq - outside)
    if found is None:
        raise NotOnLine(f"{head} contains no commit of {index.branch_ref}'s first-parent line")
    return found[0]


def version_seq(index: VersionIndex, record_uuid: str, number: int) -> int | None:
    """Where on the line a version of the record is read: where the Change that made it reached the line. A first version
    is read where the Change that added it reached the line, or, made before Change records existed, at its last state
    (just before the Change that made the second, or the tip), so it needs no Change to be cited. None for a number the
    record never had."""
    rows = [row for row in store.record_versions(index.conn, record_uuid) if row.effect != MIGRATING_EFFECT]
    altering = [row.seq for row in rows if row.effect == ALTERING_EFFECT]
    if not 1 <= number <= len(altering) + 1:
        return None
    if number > 1:
        return altering[number - 2]
    before_altering = [row.seq for row in rows if not altering or row.seq < altering[0]]
    if before_altering:
        return before_altering[0]
    return altering[0] - 1 if altering else index.tip_seq


def merged_changes_named(index: VersionIndex, record_uuid: str, tag: str) -> list[store.VersionRow]:
    """The Changes that reached the line covering the record whose UUID ends with the tag."""
    rows = {row.change_uuid: row for row in store.record_versions(index.conn, record_uuid)}
    return [rows[change_uuid] for change_uuid in changes_named(tag, rows)]


def pending_number(index: VersionIndex, record_uuid: str, version: PendingVersion) -> int | CitationProblem:
    """The number a pending version took once its Change merged, or why it has none yet."""
    named = merged_changes_named(index, record_uuid, version.tag)
    if len(named) > 1:
        return CitationProblem(f"tag {version.tag} names several Changes covering it; lengthen it", pending=False)
    if not named:
        return CitationProblem(f"no Change whose UUID ends {version.tag} and covers it has reached {index.branch_ref}", pending=True)
    return record_number(index, record_uuid, named[0].seq)


@dataclass(frozen=True)
class CitationProblem:
    detail: str
    pending: bool  # the Change may yet merge; otherwise the version names nothing


def cited_commit(index: VersionIndex, root: Path, citation: Citation) -> ReadPoint:
    """The merged commit a citation's version names: the one place a citation's version form is read.

    A citation names its version (`version_form`): `v{n}` is read where the Change that made it reached the line (`version_seq`),
    and `v{base}+{tag}` as the number its Change gave the record once merged, by the tag alone. A citation with no
    version is read at its own or the result's `read_at_commit`.
    """
    if citation.version is not None:
        version = parsed_version(citation.version)
        if version is None:
            return VersionNotResolvable(f"{citation.version} is not {VERSION_FORM}")
        if isinstance(version, PendingVersion):
            number = pending_number(index, citation.record_uuid, version)
            if isinstance(number, CitationProblem):
                return VersionPending(number.detail) if number.pending else VersionNotResolvable(number.detail)
        else:
            number = version.number
        found_seq = version_seq(index, citation.record_uuid, number)
        if found_seq is None:
            return VersionNotResolvable(f"it has no version {number}: v{record_number(index, citation.record_uuid)} is its newest")
        seq = found_seq
    elif not citation.read_at_commit:
        return NoVersionCited()
    else:
        try:
            seq = line_position(index, root, citation.read_at_commit)
        except NotOnLine as error:
            return VersionNotResolvable(str(error))
    found = store.line_commit_at(index.conn, seq)
    return CitedCommit(found[0], seq) if found else VersionNotResolvable(f"position {seq} is not on {index.branch_ref}'s line")


def _read_seq(index: VersionIndex, root: Path, citation: Citation) -> int | CitationState:
    match cited_commit(index, root, citation):
        case CitedCommit(seq=seq):
            return seq
        case VersionPending(detail=detail):
            return CitationState(citation, "pending", detail)
        case NoVersionCited():
            return CitationState(citation, "invalid", "names no version: give the citation a version, or the result a read_at_commit")
        case VersionNotResolvable(detail=detail):
            return CitationState(citation, "invalid", detail)


def changes_since(index: VersionIndex, record_uuid: str, after_seq: int) -> list[store.ChangeSinceRow]:
    """The Changes covering a record that reached the line after a cited version, oldest first; a migration's mechanical
    touch is left out, since it changed nothing a reader of the record would act on."""
    return [row for row in store.record_changes_after(index.conn, record_uuid, after_seq) if row.effect != MIGRATING_EFFECT]


def citation_state(index: VersionIndex, root: Path, citation: Citation) -> CitationState:
    if citation.workspace_uuid or not store.record_is_known(index.conn, citation.record_uuid):
        return CitationState(citation, "unchecked", "the record is held by another repository, which answers for it")
    seq = _read_seq(index, root, citation)
    if isinstance(seq, CitationState):
        return seq
    cited, current = record_number(index, citation.record_uuid, seq), record_number(index, citation.record_uuid)
    later = store.altering_after(index.conn, citation.record_uuid, seq, ALTERING_EFFECT)
    if later:
        names = ", ".join(row.change_uuid for row in later)
        return CitationState(citation, "out-of-date", f"altered since it was read, by {names}", cited, current)
    return CitationState(citation, "current", "no altering Change since it was read", cited, current)


def _touched_by_change(touches: Iterable[store.TouchRow], excluded_paths: frozenset[str]) -> dict[str | None, set[str]]:
    touched: dict[str | None, set[str]] = {}
    for row in touches:
        if row.path not in excluded_paths:
            touched.setdefault(row.change_uuid, set()).add(row.record_uuid)
    return touched


def _altered_twice(index: VersionIndex) -> list[AgreementProblem]:
    altering: dict[str, list[str]] = {}
    for change_uuid, _, _ in store.all_changes(index.conn):
        for row in store.covered_by_change(index.conn, change_uuid):
            if row.effect == ALTERING_EFFECT:
                altering.setdefault(row.record_uuid, []).append(change_uuid)
    return [
        AgreementProblem(
            changes[1],
            f"alters record {record_uuid}, which {changes[0]} in the same pull request alters too; fold them into one Change",
            "altered-twice",
        )
        for record_uuid, changes in sorted(altering.items())
        if len(changes) > 1
    ]


def agreement_problems(
    index: VersionIndex, excluded_paths: frozenset[str] = frozenset(), one_pull_request: bool = False
) -> list[AgreementProblem]:
    """Where Changes and commits disagree: a declared record no commit of the Change touched, a touched record its
    Change does not declare, a commit touching a record with no Change, a Change record edited after it first reached
    the line, and a Change record outside its day's folder; for one pull request's range, also two Changes altering one
    record. `excluded_paths` are index registries, whose rows follow the records they list."""
    touches = store.all_touches(index.conn)
    touched = _touched_by_change(touches, excluded_paths)
    problems = []
    for change_uuid, _, path in store.all_changes(index.conn):
        declared = store.covered_by_change(index.conn, change_uuid)
        problems += [
            AgreementProblem(
                change_uuid, f"declares record {row.record_uuid} ({row.effect}), which no commit of it touched", "untouched-declaration"
            )
            for row in declared
            if row.effect not in UNDECLARED_EFFECTS and row.record_uuid not in touched.get(change_uuid, set())
        ]
        declared_uuids = {row.record_uuid for row in declared}
        problems += [
            AgreementProblem(change_uuid, f"its commits touch record {record_uuid}, which it does not declare", "undeclared-touch")
            for record_uuid in sorted(touched.get(change_uuid, set()) - declared_uuids)
        ]
        misplaced = misplaced_change_record(path, change_uuid)
        if misplaced:
            problems.append(AgreementProblem(change_uuid, f"its record {misplaced}", "misplaced-record"))
    recorded = {change_uuid for change_uuid, _, _ in store.all_changes(index.conn)}
    problems += [
        AgreementProblem(change_uuid, "commits name it, but no record of it reached the line", "unrecorded-change")
        for change_uuid in sorted(uuid for uuid in touched if uuid is not None and uuid not in recorded)
    ]
    problems += [
        AgreementProblem(
            None, f"commit {row.commit_id} touches record {row.record_uuid} ({row.path}) and names no Change", "unnamed-change"
        )
        for row in touches
        if row.change_uuid is None and row.path not in excluded_paths
    ]
    problems += [
        AgreementProblem(
            change_uuid, f"its record ({path}) was edited after it first reached the line; the edit changes no count", "edited-record"
        )
        for change_uuid, _, path in store.all_change_edits(index.conn)
    ]
    return problems + (_altered_twice(index) if one_pull_request else [])
