"""`engine-lint commits --base REF`: the checks that read a range of commits, for pre-push, CI and the steward.

Each check reads the commits `head` reaches and `base` does not (guideline:changes-and-commits § The Checks):

- CHANGE_RANGE_UNRESOLVED: the range cannot be read whole (an unknown revision, a shallow boundary inside it, git failing).
  It fails closed: nothing else is judged on a partial answer.
- CHANGE_COMMIT_TRAILED: every commit names exactly one Change, but one changing only backlog items and run logs may name
  none; a clean merge names none; a merge that resolved conflicts
  names the Changes it resolves. A commit changing another open Change's own record changes it only by a reshape, under a
  Change that declares a document `migrated`: as the migration chain writes it, with citations of what the commit renames
  rewritten to their new names (`record_reshaping`).
- CHANGE_TRAILER_RESOLVES: each trailer names a Change record at `head`; a commit other than a merge names one opened in
  the range, never one already merged.
- CHANGE_HAS_COMMITS: each Change opened in the range has a commit that changes more than Change records.
- CHANGE_DOCUMENTS_IN_COMMITS: what each Change declares in `covers_documents` agrees with what its commits touched.
- CHANGE_PATHS_POLICY: where squash merging is allowed, each Change opened in the range stores `changed_paths`, and
  `changed_sections` where its commits alter Markdown sections.
- CHANGE_PATHS_MATCH_SQUASH: where squash merging is allowed, a Change's `changed_paths` are the paths its commits
  changed, and a squash commit's changed paths are the union of its Changes' `changed_paths`.
- CHANGE_SQUASH_ALLOWED (with `--default-branch`): a commit that landed carrying several Changes is a squash, refused
  where squash merging is off.
- CHANGE_LANDED_BY_MERGE (with `--default-branch`): every commit that landed on the first-parent line is a merge commit
  or the root; where squash merging is on, a squash commit too: one that adds the record of a Change opened in the range.
  A rebase merge, a fast-forward and a direct push are refused.
- CHANGE_REVIEWED: each Change opened in the range carries a member's mark, or, where none of its paths requires one, a
  guardrail's pass shown by a run log added in the range; the requirement is read from the tree that merges it.
- CHANGED_PART_BACKED: each part of a standard the range adds or changes is named, in `backs_section`, by a Decision the
  range adds, where the standard's header names one (`part_backing`).
- ASSUMPTION_TRAILER_RESOLVES: each `Relies-On-Assumption-UUID` trailer names an Assumption record at `head`.
- ASSUMPTION_TRAILER_RELIED_ON: the Change of a commit carrying one lists that Assumption in `relies_on_assumptions`.
- ASSUMPTION_TRAILER_REPAIR: each repair or release trailer names an Assumption record at `head`, and a release names a
  file an earlier commit holds under that Assumption (by its trailer or a repair).
- ASSUMPTION_LIVE_KEPT, ASSUMPTION_OVERTURN_ASKED, ASSUMPTION_FILL and ASSUMPTION_STANDARDS_GAP: the Assumptions lock,
  an Assumption at `base` being live (`records.assumption_lock`).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from yaml import YAMLError

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.assignment import needs_no_change
from convergence_engine_kernel.change_trailers.assumption_trailers import (
    ASKS_DIRECTORY,
    ASSUMPTION_UUID_FIELD,
    ASSUMPTIONS_DIRECTORY,
    assumption_uuids_at,
    document_fields_at,
)
from convergence_engine_kernel.change_trailers.branch_changes import (
    ASSUMPTION_PATHS_FIELD,
    BRANCH_COMMITS_FIELD,
    CHANGED_PATHS_FIELD,
    CHANGED_SECTIONS_FIELD,
    ChangeRecord,
    change_records,
)
from convergence_engine_kernel.change_trailers.changed_paths import assumption_paths_of, sections_by_change
from convergence_engine_kernel.change_trailers.commit_renames import read_commit_renames
from convergence_engine_kernel.change_trailers.merges import merge_outcome
from convergence_engine_kernel.change_trailers.part_backing import changed_part_findings
from convergence_engine_kernel.change_trailers.record_reshaping import is_migration_reshape
from convergence_engine_kernel.documents.assumption_lock import AssumptionState, RangeAssumptions, range_findings
from convergence_engine_kernel.errors import KernelError, MalformedDocument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.change_checks import REVIEW_CONFIG_FILE, ReadConfiguration
from convergence_engine_kernel.lint.config import MergePolicy
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.review.sign_off import sign_off_line, sign_off_requirement
from convergence_engine_kernel.statements.gate import RUN_LOG_DIRECTORY, shown_by_run_log
from convergence_engine_kernel.versions import history, queries
from convergence_engine_kernel.versions.change_records import (
    ALTERING_EFFECT,
    CHANGE_UUID_VERSION,
    COVERS_FIELD,
    MIGRATING_EFFECT,
    front_matter_fields,
)
from convergence_engine_kernel.versions.index import pull_request_index, range_index
from convergence_engine_kernel.yaml_loading import load_yaml

DOCUMENT_PROBLEM_KINDS = frozenset({"untouched-declaration", "undeclared-touch", "misplaced-record", "edited-record"})


@dataclass(frozen=True)
class CommitRange:
    base: str
    head: str
    on_default_branch: bool  # the range landed on the default branch: a push to it, read after the fact


@dataclass(frozen=True)
class _RangeState:
    label: str
    head_changes: dict[str, ChangeRecord]
    base_changes: frozenset[str]
    change_paths_at_head: dict[str, str]  # a Change record's path, to its Change

    @property
    def opened(self) -> list[str]:
        return [uuid for uuid in self.head_changes if uuid not in self.base_changes]


def _unresolved(label: str, why: str) -> list[Finding]:
    return [Finding("CHANGE_RANGE_UNRESOLVED", label, f"{why}; nothing in the range was judged (fetch the range whole and its base)")]


def _range_state(root: Path, base: str, head: str, label: str) -> _RangeState:
    at_head = {document.change_uuid: document for document in change_records(root, head)}
    at_base = frozenset(document.change_uuid for document in change_records(root, base))
    return _RangeState(label, at_head, at_base, {document.path: document.change_uuid for document in at_head.values()})


def _squash_owners(commit: git.CommitFacts, state: _RangeState) -> tuple[str, ...]:
    """The Changes a commit that landed carries: its trailers, or, with none, the Changes whose records it adds."""
    if commit.change_uuids:
        return commit.change_uuids
    return tuple(
        state.change_paths_at_head[path]
        for path in commit.paths
        if path in state.change_paths_at_head and state.change_paths_at_head[path] in state.opened
    )


def _landing_findings(commit: git.CommitFacts, state: _RangeState, policy: MergePolicy) -> list[Finding]:
    """A commit that landed on the default branch's first-parent line came by merge commit, or is the root; where squash
    merging is on, a squash, which adds the record of a Change opened in the range, is accepted too."""
    if commit.is_merge or not commit.parents:
        return []
    adds_a_change = any(state.change_paths_at_head.get(path) in state.opened for path in commit.paths)
    if policy.squash_merge_allowed and adds_a_change:
        return []
    how = "merge commit or, as squash merging is on here, squash" if policy.squash_merge_allowed else "merge commit"
    message = f"landed as a commit of its own (a rebase merge, a fast-forward or a direct push): a pull request lands by {how}"
    return [Finding("CHANGE_LANDED_BY_MERGE", commit.commit, message)]


def _trailer_findings(commit: git.CommitFacts, state: _RangeState) -> list[Finding]:
    findings = []
    for change_uuid in commit.change_uuids:
        if uuid_version(change_uuid) != CHANGE_UUID_VERSION:
            findings.append(Finding("CHANGE_TRAILER_RESOLVES", commit.commit, f"`{change_uuid}` is not a Change's version 7 UUID"))
        elif change_uuid not in state.head_changes:
            findings.append(
                Finding("CHANGE_TRAILER_RESOLVES", commit.commit, f"names Change {change_uuid}, whose record is not in the range's tip")
            )
        elif change_uuid in state.base_changes and not commit.is_merge:
            findings.append(
                Finding(
                    "CHANGE_TRAILER_RESOLVES", commit.commit, f"names Change {change_uuid}, already merged: a new commit needs a new Change"
                )
            )
    return findings


def _commit_findings(
    root: Path, commit: git.CommitFacts, state: _RangeState, policy: MergePolicy, landed: bool
) -> tuple[list[Finding], tuple[str, ...]]:
    """The findings on one commit, and the Changes it belongs to."""
    findings = _trailer_findings(commit, state)
    if commit.is_merge:
        outcome = merge_outcome(root, commit.parents, commit.tree)
        if outcome.clean and commit.change_uuids:
            findings.append(Finding("CHANGE_COMMIT_TRAILED", commit.commit, "a clean merge carries no Change-UUID trailer"))
        elif not outcome.clean and not commit.change_uuids and policy.changes_required:
            resolved = ", ".join(sorted(outcome.resolved_paths)[:5])
            findings.append(
                Finding(
                    "CHANGE_COMMIT_TRAILED", commit.commit, f"resolves {resolved} and names no Change: it carries the Changes it resolves"
                )
            )
        return findings, ()
    owners = _squash_owners(commit, state) if landed else commit.change_uuids
    if landed and len(owners) > 1:
        if not policy.squash_merge_allowed:
            findings.append(
                Finding(
                    "CHANGE_SQUASH_ALLOWED",
                    commit.commit,
                    f"landed carrying {len(owners)} Changes, a squash, and squash merging is off here: merge by merge commit",
                )
            )
        return findings, owners
    if len(commit.change_uuids) > 1:
        findings.append(Finding("CHANGE_COMMIT_TRAILED", commit.commit, f"names {len(commit.change_uuids)} Changes: split this commit"))
    elif not owners and policy.changes_required and not needs_no_change(commit.paths):
        findings.append(Finding("CHANGE_COMMIT_TRAILED", commit.commit, "names no Change: add its trailer (add-missing-change-trailers)"))
    elif len(owners) == 1 and commit.parents:
        findings += _other_record_findings(root, commit, owners[0], state)
    return findings, owners


def _migrates(document: ChangeRecord | None) -> bool:
    covered = document.fields.get(COVERS_FIELD) if document is not None else None
    return isinstance(covered, list) and any(isinstance(entry, dict) and entry.get("effect") == MIGRATING_EFFECT for entry in covered)


def _other_record_findings(root: Path, commit: git.CommitFacts, owner: str, state: _RangeState) -> list[Finding]:
    """A commit changes another open Change's own record only by a reshape (`record_reshaping`), under a migrating Change."""
    others = sorted(
        path
        for path in commit.paths
        if state.change_paths_at_head.get(path, owner) != owner and state.change_paths_at_head[path] in state.opened
    )
    if not others:
        return []
    names = [name for path in others for name in (f"{commit.parents[0]}:{path}", f"{commit.commit}:{path}")]
    texts = git.read_objects(root, names)
    migrates = _migrates(state.head_changes.get(owner))
    renames = read_commit_renames(root, commit.parents[0], commit.commit, commit.paths) if migrates else None
    findings = []
    for path in others:
        before, after = texts.get(f"{commit.parents[0]}:{path}"), texts.get(f"{commit.commit}:{path}")
        if before is None:
            continue  # the record is added here: the commit adding another Change's record is judged by its trailer alone
        if after is None or not migrates or not is_migration_reshape(path, before, after, renames):
            why = (
                "beyond what the migration chain and the commit's renames write"
                if migrates
                else "though its Change declares no document `migrated`"
            )
            message = f"changes {path}, Change {state.change_paths_at_head[path]}'s own record, {why}: split this commit"
            findings.append(Finding("CHANGE_COMMIT_TRAILED", commit.commit, message))
    return findings


def _paths_of(document: ChangeRecord) -> frozenset[str] | None:
    value = document.fields.get(CHANGED_PATHS_FIELD)
    if not isinstance(value, list):
        return None
    return frozenset(path for path in value if isinstance(path, str))


def _assumption_paths_of(document: ChangeRecord) -> dict[str, frozenset[str]] | None:
    value = document.fields.get(ASSUMPTION_PATHS_FIELD)
    if not isinstance(value, dict):
        return None
    return {str(key): frozenset(str(path) for path in paths) for key, paths in value.items() if isinstance(paths, list)}


def _assumption_paths_findings(document: ChangeRecord, commits: list[git.CommitFacts]) -> list[Finding]:
    """Where squash merging is allowed, a Change stores for each Assumption its commits name the paths those commits
    change, Change and Assumption records left out, checked while its commits are present."""
    wanted = assumption_paths_of(commits)
    stored = _assumption_paths_of(document)
    if stored is None:
        if not wanted:
            return []
        message = f"its commits name {', '.join(sorted(wanted))}, so it stores {ASSUMPTION_PATHS_FIELD} (write-changed-paths)"
        return [Finding("CHANGE_PATHS_POLICY", document.path, message)]
    if stored == wanted:
        return []
    differing = sorted(set(stored) ^ set(wanted) | {key for key in set(stored) & set(wanted) if stored[key] != wanted[key]})
    message = f"{ASSUMPTION_PATHS_FIELD} differ from what its commits naming each Assumption changed: {', '.join(differing)}"
    return [Finding("CHANGE_PATHS_MATCH_SQUASH", document.path, message)]


def _changed_sections_findings(document: ChangeRecord, wanted: Mapping[str, tuple[str, ...]]) -> list[Finding]:
    """Where squash merging is allowed, a Change stores the sections its commits altered in each Markdown file, so which
    Change made which part of a version survives the squash; checked while its commits are present."""
    value = document.fields.get(CHANGED_SECTIONS_FIELD)
    stored = {str(path): tuple(str(label) for label in labels) for path, labels in value.items()} if isinstance(value, dict) else None
    if stored is None:
        if not wanted:
            return []
        message = f"its commits alter sections of {', '.join(sorted(wanted))}, so it stores {CHANGED_SECTIONS_FIELD} (write-changed-paths)"
        return [Finding("CHANGE_PATHS_POLICY", document.path, message)]
    if {path: set(labels) for path, labels in stored.items()} == {path: set(labels) for path, labels in wanted.items()}:
        return []
    differing = sorted(path for path in set(stored) | set(wanted) if set(stored.get(path, ())) != set(wanted.get(path, ())))
    return [
        Finding(
            "CHANGE_PATHS_MATCH_SQUASH",
            document.path,
            f"{CHANGED_SECTIONS_FIELD} differ from what its commits altered: {', '.join(differing)}",
        )
    ]


def _commits_listed(document: ChangeRecord) -> tuple[str, ...] | None:
    value = document.fields.get(BRANCH_COMMITS_FIELD)
    if not isinstance(value, list):
        return None
    return tuple(str(commit) for commit in value)


def _branch_commits_findings(document: ChangeRecord, own_commits: list[git.CommitFacts]) -> list[Finding]:
    """`branch_commits` lists the commits naming the Change; one that changes only its record, as the commit writing the
    list does, may be left out, since a commit cannot name itself."""
    listed = _commits_listed(document)
    if listed is None:
        message = "squash merging is allowed here, so it stores branch_commits (write-changed-paths)"
        return [Finding("CHANGE_PATHS_POLICY", document.path, message)]
    actual = {commit.commit for commit in own_commits}
    extra = [commit for commit in listed if commit not in actual]
    left_out = [commit.commit for commit in own_commits if commit.commit not in listed and set(commit.paths) != {document.path}]
    findings = []
    if extra:
        message = f"branch_commits lists {', '.join(extra)}, which no commit of it is"
        findings.append(Finding("CHANGE_PATHS_MATCH_SQUASH", document.path, message))
    if left_out:
        findings.append(Finding("CHANGE_PATHS_MATCH_SQUASH", document.path, f"branch_commits leaves out {', '.join(left_out)}"))
    return findings


def _present_in(root: Path, revisions: list[str], paths: frozenset[str]) -> frozenset[str]:
    texts = git.read_objects(root, [f"{revision}:{path}" for revision in revisions for path in paths])
    return frozenset(path for path in paths if any(f"{revision}:{path}" in texts for revision in revisions))


def _squash_paths_findings(root: Path, commit: git.CommitFacts, owners: tuple[str, ...], state: _RangeState) -> list[Finding]:
    """A squash commit's changed paths are the union of its Changes' `changed_paths`; a path listed but changed by nothing is
    allowed only when it exists on neither side, as a file a Change added and removed again."""
    listed: set[str] = set()
    for change_uuid in owners:
        document = state.head_changes.get(change_uuid)
        listed |= (_paths_of(document) or frozenset()) if document else frozenset()
    changed = frozenset(commit.paths)
    findings = []
    missing = sorted(changed - listed)
    if missing:
        findings.append(
            Finding("CHANGE_PATHS_MATCH_SQUASH", commit.commit, f"changes {', '.join(missing)}, which none of its Changes lists")
        )
    extra = _present_in(root, [commit.tree, *commit.parents[:1]], frozenset(listed - changed))
    if extra:
        findings.append(
            Finding("CHANGE_PATHS_MATCH_SQUASH", commit.commit, f"its Changes list {', '.join(sorted(extra))}, which it does not change")
        )
    return findings


def _paths_policy_findings(
    state: _RangeState,
    commit_paths: Mapping[str, set[str]],
    own_commits: Mapping[str, list[git.CommitFacts]],
    sections: Mapping[str, Mapping[str, tuple[str, ...]]],
) -> list[Finding]:
    findings = []
    for change_uuid in state.opened:
        document = state.head_changes[change_uuid]
        findings += _branch_commits_findings(document, own_commits.get(change_uuid, []))
        findings += _assumption_paths_findings(document, own_commits.get(change_uuid, []))
        findings += _changed_sections_findings(document, sections.get(change_uuid, {}))
        stored = _paths_of(document)
        if stored is None:
            findings.append(
                Finding(
                    "CHANGE_PATHS_POLICY", document.path, "squash merging is allowed here, so it stores changed_paths (write-changed-paths)"
                )
            )
        elif change_uuid in commit_paths and stored != commit_paths[change_uuid]:
            missing, extra = sorted(commit_paths[change_uuid] - stored), sorted(stored - commit_paths[change_uuid])
            detail = "; ".join(
                part for part in (f"missing {', '.join(missing)}" if missing else "", f"extra {', '.join(extra)}" if extra else "") if part
            )
            findings.append(
                Finding("CHANGE_PATHS_MATCH_SQUASH", document.path, f"changed_paths differ from what its commits changed: {detail}")
            )
    return findings


def _reader_at(root: Path, revision: str) -> ReadConfiguration:
    def read(path: str) -> Mapping[str, Any] | None:
        text = git.read_objects(root, [f"{revision}:{path}"]).get(f"{revision}:{path}")
        return None if text is None else (load_yaml(text) or {})

    return read


def _review_findings(
    root: Path, change_uuid: str, state: _RangeState, paths: frozenset[str], tree_of: str, added_in_range: frozenset[str]
) -> list[Finding]:
    document = state.head_changes[change_uuid]
    fields = document.fields
    if "ratified" in fields:
        return []  # the mark itself, its capability and its grant, is checked as every mark is (engine-lint)
    try:
        requirement = sign_off_requirement(REVIEW_CONFIG_FILE, sorted(paths) or [REVIEW_CONFIG_FILE], _reader_at(root, tree_of))
    except (MalformedDocument, YAMLError) as error:
        return [Finding("CHANGE_REVIEWED", document.path, f"its sign-off cannot be resolved: {str(error).splitlines()[0]}")]
    passed = fields.get("guardrail_passed")
    if isinstance(passed, Mapping) and not requirement.required:
        source = passed.get("source")
        if isinstance(source, str) and source.startswith(f"{RUN_LOG_DIRECTORY}/") and source in added_in_range:
            data = git.read_objects(root, [f"{tree_of}:{source}"]).get(f"{tree_of}:{source}")
            if shown_by_run_log(None if data is None else data.encode(), set(passed.get("guardrails") or []), passed.get("passed_at")):
                return []
        return [Finding("CHANGE_REVIEWED", document.path, "its guardrail_passed names no run log added in this range that shows the pass")]
    needs = "a member's signature" if requirement.required else "a member's signature or a guardrail's pass"
    return [Finding("CHANGE_REVIEWED", document.path, f"is not reviewed: it needs {needs}. {sign_off_line(requirement)}")]


def _document_findings(root: Path, commit_range: CommitRange, index_registries: frozenset[str], state: _RangeState) -> list[Finding]:
    reading = range_index if commit_range.on_default_branch else pull_request_index
    pull_request = reading(root, commit_range.base, commit_range.head)
    problems = queries.agreement_problems(pull_request, index_registries)
    paths = {document.change_uuid: document.path for document in state.head_changes.values()}
    return [
        Finding("CHANGE_DOCUMENTS_IN_COMMITS", paths.get(problem.change_uuid or "", state.label), problem.message)
        for problem in problems
        if problem.problem_kind in DOCUMENT_PROBLEM_KINDS
    ]


def check_commits(root: Path, commit_range: CommitRange, policy: MergePolicy, index_registries: frozenset[str]) -> list[Finding]:
    """Every commit check over the range; only CHANGE_RANGE_UNRESOLVED when it cannot be read whole."""
    label = f"{commit_range.base}..{commit_range.head}"
    base, head = git.resolve(root, commit_range.base), git.resolve(root, commit_range.head)
    if base is None or head is None:
        return _unresolved(label, f"the range {label} is not in this clone")
    try:
        if history.shallow_commits_in_range(root, head, base):
            return _unresolved(label, f"the range {label} crosses this clone's shallow boundary")
        return _check_resolved(root, CommitRange(base, head, commit_range.on_default_branch), policy, index_registries, label)
    except KernelError as error:
        return _unresolved(label, str(error))


def _relied_on(document: ChangeRecord | None) -> frozenset[str]:
    entries = document.fields.get("relies_on_assumptions") if document is not None else None
    return frozenset(
        str(entry["document_uuid"]) for entry in entries or [] if isinstance(entry, dict) and "document_uuid" in entry
    ) if isinstance(entries, list) else frozenset()  # fmt: skip


def _held_before(root: Path, parents: tuple[str, ...], assumption_uuid: str, path: str, squash_merge_allowed: bool) -> bool:
    """Whether a commit `parents` reach holds `path` under the Assumption: names it and changes the path, or repairs it;
    or, where squash merging is allowed, a Change record in a parent's tree stores the path for it in `assumption_paths`,
    as an earlier squash-merged Change does, its squash commit carrying no trailer."""
    earlier_commits = git.commits_of(root, *parents, "--fixed-strings", f"--grep={assumption_uuid}") if parents else []
    if any(
        (assumption_uuid in earlier.assumption_uuids and path in earlier.paths) or (assumption_uuid, path) in earlier.repairs
        for earlier in earlier_commits
    ):
        return True
    return squash_merge_allowed and any(
        path in (_assumption_paths_of(document) or {}).get(assumption_uuid, frozenset())
        for parent in parents
        for document in change_records(root, parent)
    )


def _correction_findings(root: Path, commits: list[git.CommitFacts], held: frozenset[str], squash_merge_allowed: bool) -> list[Finding]:
    findings = []
    for commit in commits:
        for kind, pairs in (("repair", commit.repairs), ("release", commit.releases)):
            for assumption_uuid, path in pairs:
                if assumption_uuid not in held:
                    message = f"its {kind} names Assumption {assumption_uuid}, whose record is not in the range's tip"
                    findings.append(Finding("ASSUMPTION_TRAILER_REPAIR", commit.commit, message))
                elif kind == "release" and not _held_before(root, commit.parents, assumption_uuid, path, squash_merge_allowed):
                    message = f"releases {path} from Assumption {assumption_uuid}, which no earlier commit holds under it"
                    findings.append(Finding("ASSUMPTION_TRAILER_REPAIR", commit.commit, message))
    return findings


def _assumption_trailer_findings(
    root: Path, commits: list[git.CommitFacts], state: _RangeState, head: str, squash_merge_allowed: bool
) -> list[Finding]:
    """Each Assumption trailer names an Assumption record at the tip, which the commit's Change relies on."""
    named = [commit for commit in commits if commit.assumption_uuids]
    correcting = [commit for commit in commits if commit.repairs or commit.releases]
    if not named and not correcting:
        return []
    held = assumption_uuids_at(root, [head])
    findings = _correction_findings(root, correcting, held, squash_merge_allowed)
    for commit in named:
        relied = frozenset().union(*(_relied_on(state.head_changes.get(owner)) for owner in commit.change_uuids))
        for assumption_uuid in commit.assumption_uuids:
            if assumption_uuid not in held:
                message = f"names Assumption {assumption_uuid}, whose record is not in the range's tip"
                findings.append(Finding("ASSUMPTION_TRAILER_RESOLVES", commit.commit, message))
            elif assumption_uuid not in relied:
                message = f"names Assumption {assumption_uuid}, which no Change of this commit lists in relies_on_assumptions"
                findings.append(Finding("ASSUMPTION_TRAILER_RELIED_ON", commit.commit, message))
    return findings


def _assumption_states(root: Path, revision: str) -> dict[str, AssumptionState]:
    paths = [path for path in git.tree_paths(root, revision, ASSUMPTIONS_DIRECTORY) if path.endswith(".md")]
    texts = git.read_objects(root, [f"{revision}:{path}" for path in paths])
    found = {}
    for path in paths:
        text = texts.get(f"{revision}:{path}", "")
        fields = front_matter_fields(text) or {}
        uuid = fields.get(ASSUMPTION_UUID_FIELD)
        if isinstance(uuid, str):
            found[uuid] = AssumptionState(uuid, path, fields, split_front_matter(text).body)
    return found


def _lock_findings(root: Path, commit_range: CommitRange, state: _RangeState) -> list[Finding]:
    """The Assumptions lock over the range, with the group's settings read only where an Assumption is added or changed."""
    from convergence_engine_kernel.context_retrieval.assumption_files import danger_setting_paths
    from convergence_engine_kernel.group_configuration.assumption_settings import group_assumption_settings

    base, head = _assumption_states(root, commit_range.base), _assumption_states(root, commit_range.head)
    if base == head:
        return []
    altered: dict[str, list[str]] = {}
    for change_uuid in state.opened:
        for document_uuid, effect in _change_effects(state)[change_uuid].items():
            if effect == ALTERING_EFFECT:
                altered.setdefault(document_uuid, []).append(change_uuid)
    relying: dict[str, list[str]] = {}
    for change_uuid, document in state.head_changes.items():
        for assumption_uuid in _relied_on(document):
            relying.setdefault(assumption_uuid, []).append(change_uuid)
    assumptions = RangeAssumptions(
        base,
        head,
        tuple(document_fields_at(root, commit_range.head, ASKS_DIRECTORY).values()),
        {uuid: tuple(changes) for uuid, changes in altered.items()},
    )
    return range_findings(
        assumptions,
        group_assumption_settings(root),
        lambda uuids: danger_setting_paths(root, {uuid: relying.get(uuid, []) for uuid in uuids}),
    )


def _change_effects(state: _RangeState) -> dict[str, dict[str, str]]:
    """Each Change at the head, to the effect it records on each document it covers."""
    effects: dict[str, dict[str, str]] = {}
    for change_uuid, document in state.head_changes.items():
        covered = document.fields.get("covers_documents")
        entries = covered if isinstance(covered, list) else []
        effects[change_uuid] = {
            str(entry["document_uuid"]): str(entry["effect"])
            for entry in entries
            if isinstance(entry, dict) and "document_uuid" in entry and "effect" in entry
        }
    return effects


def _check_resolved(
    root: Path, commit_range: CommitRange, policy: MergePolicy, index_registries: frozenset[str], label: str
) -> list[Finding]:
    state = _range_state(root, commit_range.base, commit_range.head, label)
    commits = git.commits_in_range(root, commit_range.base, commit_range.head)
    landed = (
        frozenset(git.first_parent_commits(root, commit_range.base, commit_range.head)) if commit_range.on_default_branch else frozenset()
    )
    findings: list[Finding] = []
    commit_paths: dict[str, set[str]] = {}
    own_commits: dict[str, list[git.CommitFacts]] = {}
    landing_tree: dict[str, str] = {}
    for commit in commits:
        commit_findings, owners = _commit_findings(root, commit, state, policy, commit.commit in landed)
        findings += commit_findings
        if commit.commit in landed:
            findings += _landing_findings(commit, state, policy)
        if len(owners) > 1 and policy.squash_merge_allowed:
            findings += _squash_paths_findings(root, commit, owners, state)
        for owner in owners:
            if len(owners) == 1:
                commit_paths.setdefault(owner, set()).update(commit.paths)
                if not commit.is_merge:
                    own_commits.setdefault(owner, []).append(commit)
            else:
                commit_paths.setdefault(owner, set())
        if commit.commit in landed:
            for path in commit.paths:
                if path in state.change_paths_at_head:
                    landing_tree.setdefault(state.change_paths_at_head[path], commit.commit)
    change_record_paths = set(state.change_paths_at_head)
    for change_uuid in state.opened:
        document = state.head_changes[change_uuid]
        own = commit_paths.get(change_uuid, set())
        # A landed squash leaves only the stored paths; before it lands, the commits themselves must do the work.
        stored = (_paths_of(document) or frozenset()) if commit_range.on_default_branch else frozenset()
        if not own - change_record_paths and not stored - change_record_paths:
            findings.append(
                Finding(
                    "CHANGE_HAS_COMMITS",
                    document.path,
                    "no commit of it changes anything but Change records: name it in the commits that do the work",
                )
            )
    if policy.squash_merge_allowed and not commit_range.on_default_branch:
        owner_of = {commit.commit: change_uuid for change_uuid, listed in own_commits.items() for commit in listed}
        sections = sections_by_change(root, commit_range.base, commit_range.head, owner_of)
        findings += _paths_policy_findings(state, commit_paths, own_commits, sections)
    findings += _document_findings(root, commit_range, index_registries, state)
    findings += _assumption_trailer_findings(root, commits, state, commit_range.head, policy.squash_merge_allowed)
    findings += _lock_findings(root, commit_range, state)
    findings += changed_part_findings(root, commit_range.base, commit_range.head, index_registries, _change_effects(state))
    added_in_range = git.tree_differences(root, commit_range.base, commit_range.head, added_only=True)
    for change_uuid in state.opened:
        document = state.head_changes[change_uuid]
        paths = _paths_of(document) or frozenset(commit_paths.get(change_uuid, set()))
        findings += _review_findings(root, change_uuid, state, paths, landing_tree.get(change_uuid, commit_range.head), added_in_range)
    return sorted(findings, key=lambda finding: (finding.check_id, finding.path, finding.message))
