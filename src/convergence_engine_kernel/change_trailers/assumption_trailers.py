"""The Assumptions a commit's files rest on, named in `Relies-On-Assumption-UUID` trailers: which exist, and adding one
to a commit not yet pushed (guideline:changes-and-commits § Assumption Trailers).

The trailer, read from the trailer block alone, links an Assumption to the files committed under it: the paths of the
commits naming it, and, where squash merging is on, the paths a relying Change stores for it (`assumption_paths`),
read by the context tool's index
(decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap).
"""

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.repair import IN_PROGRESS, remade_commit
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.versions.change_records import front_matter_fields, is_change_record_path
from convergence_engine_kernel.versions.history import ASSUMPTION_TRAILER

ASSUMPTIONS_DIRECTORY = "assumptions"  # the Assumption kind's home (document-kinds.yaml)
ASKS_DIRECTORY = "asks"  # the ask kind's home
ASSUMPTION_UUID_FIELD = "assumption_uuid"


def never_rests(path: str) -> bool:
    """A Change or Assumption record never rests on an Assumption. Pure."""
    return is_change_record_path(path) or path.startswith(f"{ASSUMPTIONS_DIRECTORY}/")


def assumption_uuids_at(root: Path, revisions: Iterable[str]) -> frozenset[str]:
    """The UUID of every Assumption record in each revision's tree (`:` for the index)."""
    names = [
        f"{revision}:{path}" if revision != ":" else f":{path}"
        for revision in revisions
        for path in git.tree_paths(root, revision, ASSUMPTIONS_DIRECTORY)
        if path.endswith(".md")
    ]
    found = set()
    for text in git.read_objects(root, names).values():
        value = (front_matter_fields(text) or {}).get(ASSUMPTION_UUID_FIELD)
        if isinstance(value, str):
            found.add(value)
    return frozenset(found)


def document_fields_at(root: Path, revision: str, directory: str) -> dict[str, dict[str, Any]]:
    """Each Markdown document's header fields under a directory of a revision's tree, by path."""
    paths = [path for path in git.tree_paths(root, revision, directory) if path.endswith(".md")]
    texts = git.read_objects(root, [f"{revision}:{path}" for path in paths])
    return {path: fields for path in paths if (fields := front_matter_fields(texts.get(f"{revision}:{path}", "")) or {})}


def unknown_assumptions(root: Path, assumption_uuids: Iterable[str], revisions: Iterable[str]) -> list[str]:
    """The UUIDs no Assumption record in the revisions holds, in the order given."""
    wanted = list(dict.fromkeys(assumption_uuids))
    if not wanted:
        return []
    held = assumption_uuids_at(root, revisions)
    return [assumption_uuid for assumption_uuid in wanted if assumption_uuid not in held]


def _expanded(root: Path, assignments: Mapping[str, Iterable[str]]) -> dict[str, tuple[str, ...]]:
    expanded: dict[str, tuple[str, ...]] = {}
    for revision, assumption_uuids in assignments.items():
        commit = git.resolve(root, revision)
        if commit is None:
            raise InvalidArgument(f"{revision} names no commit here")
        for assumption_uuid in assumption_uuids:
            if uuid_version(assumption_uuid) != 4:
                raise InvalidArgument(f"{revision}={assumption_uuid}: an Assumption's UUID is a version 4 UUID")
        expanded[commit] = tuple(dict.fromkeys([*expanded.get(commit, ()), *assumption_uuids]))
    return expanded


def add_assumption_trailers(root: Path, assignments: Mapping[str, Iterable[str]], dry_run: bool) -> dict[str, str]:
    """Add a `Relies-On-Assumption-UUID` trailer for each Assumption named to each commit, making the branch's unpushed
    commits again from the first one changed; returns each old commit and its new one (none on a dry run). A pushed commit,
    an Assumption no record at HEAD holds, a detached HEAD or an operation in progress is refused, and nothing is written."""
    for name in IN_PROGRESS:
        if git.git_path(root, name).exists():
            raise InvalidArgument(f"a merge, rebase, cherry-pick or revert is in progress ({name}): finish or abort it first")
    branch = git.current_branch(root)
    if branch is None:
        raise InvalidArgument("HEAD is detached: check out the branch to add trailers to")
    added = _expanded(root, assignments)
    unpushed = git.unpushed_commits(root, "HEAD")
    pushed = sorted(commit for commit in added if commit not in unpushed)
    if pushed:
        raise InvalidArgument(f"{', '.join(pushed)} is pushed, or not on this branch, and a pushed commit is never rewritten")
    unknown = unknown_assumptions(root, (u for uuids in added.values() for u in uuids), ["HEAD"])
    if unknown:
        raise InvalidArgument(f"no Assumption record at HEAD holds {', '.join(unknown)}")
    if dry_run or not added:
        return {}
    old_head = git.run(root, "rev-parse", "HEAD").strip()
    rewritten: dict[str, str] = {}
    for commit in git.commits_of(root, "HEAD", "--not", "--remotes"):
        parents = tuple(rewritten.get(parent, parent) for parent in commit.parents)
        if commit.commit not in added and parents == commit.parents:
            continue
        identity = git.commit_identity(root, commit.commit)
        message = git.with_trailers(identity.message, added.get(commit.commit, ()), key=ASSUMPTION_TRAILER)
        rewritten[commit.commit] = remade_commit(root, commit, parents, identity, message)
    git.update_ref(root, branch, rewritten.get(old_head, old_head), old_head, "engine-document add-assumption-trailers")
    return rewritten
