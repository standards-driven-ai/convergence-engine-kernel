"""Questions the version index answers. Each reads the rows it has and never rebuilds because of the question.

A record's number is for display only: how many states of the record reached the default branch's first-parent line up
to a commit, each a first-parent commit that changed its text, so a pull request merged by merge commit raises it at most
once. Each version lists the Changes whose commits made it. A citation is out of date only when a later version holds a
Change that altered the record; a version made only by corrections or migrations never makes it out of date.
"""

import datetime
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.backlog_only import is_backlog_item_path
from convergence_engine_kernel.versions import history, store
from convergence_engine_kernel.versions.change_records import ALTERING_EFFECT, misplaced_change_record
from convergence_engine_kernel.versions.citations import Citation
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import VersionIndex, backlog_items_among
from convergence_engine_kernel.versions.version_form import SHORTEST_TAG, VERSION_FORM, PendingVersion, changes_named, parsed_version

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
    # untouched-declaration | undeclared-touch | misplaced-record | unrecorded-change | unnamed-change | edited-record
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


def _listed(row: store.ChangeSinceRow) -> bool:
    """Whether a Change is listed among the record's Changes: any Change's of a backlog item is not."""
    return row.counted


def _altering(row: store.ChangeSinceRow) -> bool:
    return row.counted and row.effect == ALTERING_EFFECT


@dataclass(frozen=True)
class VersionState:
    """One version of a record: its number, where it began on the line, and the Changes whose commits made its text,
    each with the effect it declares; none for a state before Changes."""

    number: int
    seq: int
    commit_id: str
    committed_on: datetime.date
    changes: tuple[tuple[str, str], ...]

    @property
    def altered(self) -> bool:
        """Whether a Change that altered the record made it: the one kind of version that puts earlier citations out of date."""
        return any(effect == ALTERING_EFFECT for _, effect in self.changes)

    @property
    def meaning(self) -> str:
        """How the version stands to the one before: `first`, `altered`, or `same-meaning` (corrections and migrations)."""
        return "first" if self.number == 1 else "altered" if self.altered else "same-meaning"


@dataclass(frozen=True)
class RecordHistory:
    """One record's versions and the Changes listed against it on the line, oldest first: what each version question about
    the record is answered from, read for many records at once (`record_histories`)."""

    record_uuid: str
    rows: tuple[store.ChangeSinceRow, ...]
    tip_seq: int
    landings: tuple[int, ...] = ()  # where on the line each version began, oldest first

    def number_at(self, at_seq: int | None = None) -> int:
        """How many versions it had by a position on the line (default: the tip); 1 before its first."""
        up_to = self.tip_seq if at_seq is None else at_seq
        return max(1, sum(1 for seq in self.landings if seq <= up_to))

    def versions(self) -> list[Version]:
        """Every Change listed against it, each with the record's number once that Change reached the line; a backlog
        item has none."""
        versions = []
        for row in self.rows:
            if not _listed(row):
                continue
            committed_on = datetime.datetime.fromtimestamp(row.committed_at, tz=datetime.UTC).date()
            versions.append(Version(self.number_at(row.seq), row.change_uuid, row.effect, row.commit_id, committed_on))
        return versions

    def states(self, commits: Mapping[int, tuple[str, int]]) -> list[VersionState]:
        """Every version, oldest first, each with the Changes that made it; `commits` gives each position's commit."""
        found = []
        for number, seq in enumerate(self.landings, start=1):
            commit, committed_at = commits[seq]
            changes = tuple((row.change_uuid, row.effect) for row in self.rows if row.seq == seq and _listed(row))
            found.append(VersionState(number, seq, commit, datetime.datetime.fromtimestamp(committed_at, tz=datetime.UTC).date(), changes))
        return found

    def version_seq(self, number: int) -> int | None:
        """Where on the line the n-th version began; None for a number the record never had. A record with no version on
        the line yet has `v1` at the tip."""
        if not self.landings:
            return self.tip_seq if number == 1 else None
        return self.landings[number - 1] if 1 <= number <= len(self.landings) else None

    def changes_named(self, tag: str) -> list[store.ChangeSinceRow]:
        """The Changes listed against it whose UUID ends with the tag, each at the last version it made."""
        rows = {row.change_uuid: row for row in self.rows}
        return [rows[change_uuid] for change_uuid in changes_named(tag, rows)]

    def changes_after(self, after_seq: int) -> list[store.ChangeSinceRow]:
        """The Changes listed against it after a position, oldest first."""
        return [row for row in self.rows if row.seq > after_seq and _listed(row)]

    def altering_after(self, after_seq: int) -> list[store.ChangeSinceRow]:
        """The altering Changes after a position: what makes a citation out of date, which a migration or a correction
        never does."""
        return [row for row in self.rows if row.seq > after_seq and _altering(row)]


def record_histories(index: VersionIndex, record_uuids: Iterable[str]) -> dict[str, RecordHistory]:
    """The history of each record, in one query however many records are asked about."""
    wanted = set(record_uuids)
    found = store.record_changes_many(index.conn, wanted)
    landings = store.landings_many(index.conn, wanted)
    return {
        record_uuid: RecordHistory(record_uuid, tuple(rows), index.tip_seq, tuple(landings[record_uuid]))
        for record_uuid, rows in found.items()
    }


def record_states(index: VersionIndex, record_uuid: str) -> list[VersionState]:
    """Every version of the record, oldest first, each with the Changes that made it and whether one altered it."""
    history = record_history(index, record_uuid)
    return history.states(store.line_commits_at(index.conn, history.landings))


def record_history(index: VersionIndex, record_uuid: str) -> RecordHistory:
    return record_histories(index, [record_uuid])[record_uuid]


def record_number(index: VersionIndex, record_uuid: str, at_seq: int | None = None) -> int:
    return record_history(index, record_uuid).number_at(at_seq)


def record_versions(index: VersionIndex, record_uuid: str) -> list[Version]:
    """Every Change that reached the line for the record, each with the record's number once it had."""
    return record_history(index, record_uuid).versions()


@dataclass(frozen=True)
class ChangeTouches:
    """What one Change's commits did to a record: the effect it declares on it (None where it declares none), and each
    commit of it that touched the record, with the path, oldest first."""

    change_uuid: str
    effect: str | None
    touches: tuple[store.TouchRow, ...]


@dataclass(frozen=True)
class NoChangeTouches:
    """The Change named touched the record in no commit the index holds, or the name fits several that did."""

    detail: str


def change_touches(index: VersionIndex, record_uuid: str, change: str) -> ChangeTouches | NoChangeTouches:
    """The commits of the Change named, by its UUID or the end of it (six characters at least), that touched the record:
    a migration's included."""
    tag = change.replace("-", "").lower()
    touches = store.record_touches(index.conn, record_uuid)
    named = changes_named(tag, {row.change_uuid for row in touches if row.change_uuid}) if len(tag) >= SHORTEST_TAG else []
    if len(named) != 1:
        why = "fits several Changes" if named else "names no Change"
        return NoChangeTouches(f"{change} {why} whose commits touched record {record_uuid} on {index.branch_ref}")
    effects = [row.effect for row in store.covered_by_change(index.conn, named[0]) if row.record_uuid == record_uuid]
    return ChangeTouches(named[0], effects[0] if effects else None, tuple(row for row in touches if row.change_uuid == named[0]))


def commit_at(index: VersionIndex, moment: datetime.datetime) -> str | None:
    """The default branch at a moment: the newest commit on its first-parent line committed by then."""
    seq = store.newest_seq_at_or_before(index.conn, int(moment.timestamp()))
    found = None if seq is None else store.line_commit_at(index.conn, seq)
    return None if found is None else found[0]


def version_seq(index: VersionIndex, record_uuid: str, number: int) -> int | None:
    """Where on the line the n-th version of the record is read: each `v{n}` names exactly one state, the n-th first-parent
    commit that changed its text. `v1` is its first landing, whatever Changes took part, so a record made before Change
    records needs no special case. None for a number the record never had."""
    return record_history(index, record_uuid).version_seq(number)


def merged_changes_named(index: VersionIndex, record_uuid: str, tag: str) -> list[store.ChangeSinceRow]:
    """The Changes that reached the line covering the record whose UUID ends with the tag."""
    return record_history(index, record_uuid).changes_named(tag)


def _pending_number(history: RecordHistory, version: PendingVersion, branch_ref: str) -> int | CitationProblem:
    named = history.changes_named(version.tag)
    if len(named) > 1:
        return CitationProblem(f"tag {version.tag} names several Changes covering it; lengthen it", pending=False)
    if not named:
        return CitationProblem(f"no Change whose UUID ends {version.tag} and covers it has reached {branch_ref}", pending=True)
    return history.number_at(named[0].seq)


def pending_number(index: VersionIndex, record_uuid: str, version: PendingVersion) -> int | CitationProblem:
    """The number a pending version took once its Change merged, or why it has none yet."""
    return _pending_number(record_history(index, record_uuid), version, index.branch_ref)


@dataclass(frozen=True)
class CitationProblem:
    detail: str
    pending: bool  # the Change may yet merge; otherwise the version names nothing


def _cited_seq(history: RecordHistory, citation: Citation, branch_ref: str) -> int | ReadPoint:
    """Where on the line a citation's version is read, or why it names no merged state: the one place a citation's
    version form is read. `v{n}` is read where that version began (`version_seq`), and `v{base}+{tag}` as the number its
    Change gave the record once merged, by the tag alone."""
    if citation.version is None:
        return NoVersionCited()
    version = parsed_version(citation.version)
    if version is None:
        return VersionNotResolvable(f"{citation.version} is not {VERSION_FORM}")
    if isinstance(version, PendingVersion):
        number = _pending_number(history, version, branch_ref)
        if isinstance(number, CitationProblem):
            return VersionPending(number.detail) if number.pending else VersionNotResolvable(number.detail)
    else:
        number = version.number
    seq = history.version_seq(number)
    if seq is None:
        return VersionNotResolvable(f"it has no version {number}: v{history.number_at()} is its newest")
    return seq


def cited_commits(
    index: VersionIndex, citations: Sequence[Citation], histories: Mapping[str, RecordHistory] | None = None
) -> list[ReadPoint]:
    """The merged commit each citation's version names, in the order given: two queries however many citations (none
    for the histories when the caller already read them)."""
    if histories is None:
        histories = record_histories(index, {citation.record_uuid for citation in citations})
    seqs = [_cited_seq(histories[citation.record_uuid], citation, index.branch_ref) for citation in citations]
    commits = store.line_commits_at(index.conn, {seq for seq in seqs if isinstance(seq, int)})
    points: list[ReadPoint] = []
    for seq in seqs:
        if not isinstance(seq, int):
            points.append(seq)
        elif seq in commits:
            points.append(CitedCommit(commits[seq][0], seq))
        else:
            points.append(VersionNotResolvable(f"position {seq} is not on {index.branch_ref}'s line"))
    return points


def cited_commit(index: VersionIndex, root: Path, citation: Citation) -> ReadPoint:
    """The merged commit a citation's version names (`cited_commits` for many at once)."""
    return cited_commits(index, [citation])[0]


def _read_seq(index: VersionIndex, history: RecordHistory, citation: Citation) -> int | CitationState:
    match cited_commits(index, [citation], {citation.record_uuid: history})[0]:
        case CitedCommit(seq=seq):
            return seq
        case VersionPending(detail=detail):
            return CitationState(citation, "pending", detail)
        case NoVersionCited():
            return CitationState(citation, "invalid", "names no version: give the citation a version (`engine-versions cite`)")
        case VersionNotResolvable(detail=detail):
            return CitationState(citation, "invalid", detail)


def changes_since(index: VersionIndex, record_uuid: str, after_seq: int) -> list[store.ChangeSinceRow]:
    """The Changes covering a record that reached the line after a cited version, oldest first, a migration's included:
    it made a version, though it changed nothing a reader of the record would act on."""
    return record_history(index, record_uuid).changes_after(after_seq)


BACKLOG_ITEM_UNVERSIONED = "a backlog item takes no version: cite it without one"


def is_backlog_item(index: VersionIndex, record_uuid: str) -> bool:
    """Whether the line holds the record as a backlog item, which takes no version (guideline:versioning § A Record's Number)."""
    return record_uuid in backlog_items_among(index.conn, [record_uuid])


def citation_state(index: VersionIndex, root: Path, citation: Citation) -> CitationState:
    if citation.workspace_uuid or not store.record_is_known(index.conn, citation.record_uuid):
        return CitationState(citation, "unchecked", "the record is held by another repository, which answers for it")
    if is_backlog_item(index, citation.record_uuid):
        if citation.version is not None:
            return CitationState(citation, "invalid", BACKLOG_ITEM_UNVERSIONED)
        return CitationState(citation, "current", "a backlog item takes no version, so its citation is never out of date")
    history = record_history(index, citation.record_uuid)
    seq = _read_seq(index, history, citation)
    if isinstance(seq, CitationState):
        return seq
    cited, current = history.number_at(seq), history.number_at()
    later = history.altering_after(seq)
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


def agreement_problems(index: VersionIndex, excluded_paths: frozenset[str] = frozenset()) -> list[AgreementProblem]:
    """Where Changes and commits disagree: a declared record no commit of the Change touched, a touched record its
    Change does not declare, a commit touching a record other than a backlog item with no Change, a Change record edited
    after it first reached the line, and a Change record outside its day's folder. Several Changes may alter one record in
    one pull request: each version lists the Changes that made it. `excluded_paths` are index registries, whose rows
    follow the records they list."""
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
        if row.change_uuid is None and row.path not in excluded_paths and not is_backlog_item_path(row.path)
    ]
    problems += [
        AgreementProblem(
            change_uuid, f"its record ({path}) was edited after it first reached the line; the edit changes no count", "edited-record"
        )
        for change_uuid, _, path in store.all_change_edits(index.conn)
    ]
    return problems
