"""`engine-document add-missing-change-trailers`: trailer the commits made without the hook, never rewriting pushed history.

Only commits no remote-tracking branch holds are rewritten. Each one missing its trailer is assigned by the hook's rule
(`assignment`), with `--assign COMMIT=CHANGE` as the explicit choice, the Changes open at HEAD, and this worktree's
selection. A clean merge stays without one; a merge that resolved conflicts gets the trailers of the Changes it
resolves. The commits are made again with `git commit-tree` over the same trees, authors, committers and times, so the
working tree and the index never change; the branch moves only when every commit could be assigned. A signed commit is
signed again with the key git is configured to sign with (`user.signingkey`, `gpg.format`); where git cannot sign, the
repair is refused and nothing is rewritten, so a signature is never dropped.
A pushed commit missing its trailer is reported and left as it is.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.assignment import Refused, assign_change, claims
from convergence_engine_kernel.change_trailers.branch_changes import document_uuids_at, merged_change_uuids, open_changes
from convergence_engine_kernel.change_trailers.merges import merge_outcome
from convergence_engine_kernel.change_trailers.selection import selected_change
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.lint.config import MergePolicy
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import default_branch_ref

IN_PROGRESS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")


@dataclass(frozen=True)
class RepairPlan:
    trailers: dict[str, tuple[str, ...]] = field(default_factory=dict)  # each commit to trailer, with the Changes it gets
    refusals: dict[str, str] = field(default_factory=dict)  # each commit that could not be assigned, with why
    pushed_untrailered: tuple[str, ...] = ()  # commits already pushed that lack a trailer, left as they are


@dataclass(frozen=True)
class RepairResult:
    plan: RepairPlan
    rewritten: dict[str, str]  # each old commit to its new one
    new_head: str | None  # the branch's new tip; None when nothing was rewritten


def _expanded_assignments(root: Path, assignments: Mapping[str, str]) -> dict[str, str]:
    expanded = {}
    for revision, change_uuid in assignments.items():
        commit = git.resolve(root, revision)
        if commit is None:
            raise InvalidArgument(f"--assign {revision}={change_uuid}: {revision} names no commit here")
        expanded[commit] = change_uuid
    return expanded


def plan_repair(root: Path, policy: MergePolicy, assignments: Mapping[str, str]) -> RepairPlan:
    """Which commits get which trailers, and which cannot; nothing is written."""
    explicit_by_commit = _expanded_assignments(root, assignments)
    unpushed = git.unpushed_commits(root, "HEAD")
    merged = merged_change_uuids(root)
    changes = open_changes(root, "HEAD", merged)
    open_uuids = frozenset(change.change_uuid for change in changes)
    selected = selected_change(root)
    branch = default_branch_ref(root, None)
    exclusions = [f"^{branch}"] if git.resolve(root, branch) else []
    plan = RepairPlan()
    pushed: list[str] = []
    for commit in git.commits_of(root, "HEAD", *exclusions):
        if commit.change_uuids:
            continue
        paths: frozenset[str] = frozenset(commit.paths)
        if commit.is_merge:
            outcome = merge_outcome(root, commit.parents, commit.tree)
            if outcome.clean:
                continue
            if outcome.resolved_change_uuids:
                if commit.commit in unpushed:
                    plan.trailers[commit.commit] = outcome.resolved_change_uuids
                else:
                    pushed.append(commit.commit)
                continue
            paths = outcome.resolved_paths
        explicit = (explicit_by_commit[commit.commit],) if commit.commit in explicit_by_commit else ()
        revisions = [commit.commit, *commit.parents[:1]]
        found = assign_change(
            explicit, paths, claims(changes, document_uuids_at(root, revisions, paths)), selected, open_uuids, policy.changes_required
        )
        if isinstance(found, Refused):
            if commit.commit in unpushed:
                plan.refusals[commit.commit] = found.message
            else:
                pushed.append(commit.commit)
        elif found.change_uuids:
            if commit.commit in unpushed:
                plan.trailers[commit.commit] = found.change_uuids
            else:
                pushed.append(commit.commit)
    return RepairPlan(plan.trailers, plan.refusals, tuple(pushed))


def _refuse_in_progress(root: Path) -> None:
    for name in IN_PROGRESS:
        if git.git_path(root, name).exists():
            raise InvalidArgument(f"a merge, rebase, cherry-pick or revert is in progress ({name}): finish or abort it first")


def remade_commit(root: Path, commit: git.CommitFacts, parents: tuple[str, ...], identity: git.CommitIdentity, message: str) -> str:
    """The commit made again over its tree with new parents and message, its author, committer and times kept; a signed
    commit is signed again, and where git cannot sign it, InvalidArgument, so a signature is never dropped."""
    signed = git.is_signed(root, commit.commit)
    try:
        return git.commit_tree(root, commit.tree, parents, replace(identity, message=message), sign=signed)
    except HistoryUnavailable as error:
        if not signed:
            raise
        raise InvalidArgument(
            f"{commit.commit} is signed, and git could not sign it again, so nothing was rewritten: set the key git signs"
            " with (`git config user.signingkey …`, and `gpg.format ssh` or `x509` for those keys), then run this again"
            f" ({error})"
        ) from error


def add_missing_change_trailers(root: Path, policy: MergePolicy, assignments: Mapping[str, str], dry_run: bool) -> RepairResult:
    """Trailer every unpushed commit the plan assigns, rewriting the branch once; nothing when any commit is refused."""
    _refuse_in_progress(root)
    branch = git.current_branch(root)
    if branch is None:
        raise InvalidArgument("HEAD is detached: check out the branch to repair")
    plan = plan_repair(root, policy, assignments)
    if dry_run or plan.refusals or not plan.trailers:
        return RepairResult(plan, {}, None)
    old_head = git.run(root, "rev-parse", "HEAD").strip()
    unpushed = git.unpushed_commits(root, "HEAD")
    rewritten: dict[str, str] = {}
    for commit in git.commits_of(root, "HEAD", "--not", "--remotes"):
        if commit.commit not in unpushed:
            continue
        parents = tuple(rewritten.get(parent, parent) for parent in commit.parents)
        added = plan.trailers.get(commit.commit, ())
        if not added and parents == commit.parents:
            continue
        identity = git.commit_identity(root, commit.commit)
        message = git.with_trailers(identity.message, added) if added else identity.message
        rewritten[commit.commit] = remade_commit(root, commit, parents, identity, message)
    new_head = rewritten.get(old_head, old_head)
    git.update_ref(root, branch, new_head, old_head, "engine-document add-missing-change-trailers")
    return RepairResult(plan, rewritten, new_head)
