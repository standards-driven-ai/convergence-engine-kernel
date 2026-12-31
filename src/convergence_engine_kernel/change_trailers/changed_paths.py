"""`engine-document write-changed-paths`: where squash merging is allowed, store each open Change's paths and commits before
it merges.

A squash commit loses the commits that name each Change, so where squash merging is allowed each Change stores
`changed_paths`, every path the commits naming it change in the range, its own record included, and `branch_commits`,
those commits, `assumption_paths`, the paths its commits naming each Assumption change, Change and Assumption records
left out, since a squash keeps none of the branch's `Relies-On-Assumption-UUID` trailers (a repair trailer on one of its
commits adds its file, and a release trailer drops a file an earlier commit of it named), and `changed_sections`, for
each Markdown file its commits change other than a Change record, the sections they altered, so which Change made which
part of a version survives the squash. The commit that records the
list is left out of it, since a commit cannot name itself. After a squash
merge the listed commits stay reachable only through the host's pull-request ref, not the default branch. Elsewhere git
gives them, and none is stored (CHANGE_PATHS_POLICY).
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.assumption_trailers import never_rests
from convergence_engine_kernel.change_trailers.branch_changes import (
    ASSUMPTION_PATHS_FIELD,
    BRANCH_COMMITS_FIELD,
    CHANGED_PATHS_FIELD,
    CHANGED_SECTIONS_FIELD,
    change_records,
    merged_change_uuids,
)
from convergence_engine_kernel.context_retrieval.commit_sections import labels_by_path, section_rows
from convergence_engine_kernel.context_retrieval.store import SectionRow
from convergence_engine_kernel.empty_fields import header_without_empty_fields
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import split_front_matter, yaml_quoted
from convergence_engine_kernel.lint.config import MergePolicy

_BARE_PATH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")
_FIELD_LINE = re.compile(rf"^{CHANGED_PATHS_FIELD}:[^\n]*\n(?:[ \t]+-[^\n]*\n)*", re.MULTILINE)
_COMMITS_LINE = re.compile(rf"^{BRANCH_COMMITS_FIELD}:[^\n]*\n(?:[ \t]+-[^\n]*\n)*", re.MULTILINE)
_ASSUMPTIONS_LINE = re.compile(rf"^{ASSUMPTION_PATHS_FIELD}:[^\n]*\n(?:[ \t]+[^\n]*\n)*", re.MULTILINE)
_SECTIONS_LINE = re.compile(rf"^{CHANGED_SECTIONS_FIELD}:[^\n]*\n(?:[ \t]+[^\n]*\n)*", re.MULTILINE)


@dataclass(frozen=True)
class ChangeWork:
    paths: frozenset[str]
    commits: tuple[str, ...]  # oldest first
    assumption_paths: dict[str, frozenset[str]] = field(default_factory=dict)  # Assumption -> paths committed under it
    sections: dict[str, tuple[str, ...]] = field(default_factory=dict)  # Markdown path -> the sections its commits altered


SectionsByPath = dict[str, tuple[str, ...]]  # a Markdown path, to the labels of the sections altered in it


def sections_by_change(root: Path, base: str, head: str, owner_of: dict[str, str]) -> dict[str, SectionsByPath]:
    """For each Change, the sections its commits altered in each Markdown file other than a Change record, by path, in
    the order its commits altered them; `owner_of` maps each commit to its one Change."""
    rows = [row for row in section_rows(root, head, base) if row.commit_id in owner_of]
    by_change: dict[str, list[SectionRow]] = {}
    ordered = {commit: position for position, commit in enumerate(owner_of)}
    for row in sorted(rows, key=lambda row: ordered[row.commit_id]):
        by_change.setdefault(owner_of[row.commit_id], []).append(row)
    return {change: {path: tuple(labels) for path, labels in labels_by_path(found).items()} for change, found in by_change.items()}


def assumption_paths_of(commits: Iterable[git.CommitFacts]) -> dict[str, frozenset[str]]:
    """The paths one Change's commits, oldest first, hold under each Assumption: each commit naming it adds the paths it
    changes, a repair adds its file, a release drops its file; Change and Assumption records left out, merges skipped.
    Pure."""
    held: dict[str, set[str]] = {}
    for commit in commits:
        if commit.is_merge:
            continue
        for assumption_uuid in commit.assumption_uuids:
            held.setdefault(assumption_uuid, set()).update(path for path in commit.paths if not never_rests(path))
        for assumption_uuid, path in commit.repairs:
            if not never_rests(path):
                held.setdefault(assumption_uuid, set()).add(path)
        for assumption_uuid, path in commit.releases:
            held.get(assumption_uuid, set()).discard(path)
    return {assumption_uuid: frozenset(paths) for assumption_uuid, paths in held.items() if paths}


def work_by_change(root: Path, base: str, head: str) -> dict[str, ChangeWork]:
    """Each Change named in the range, with every path its commits change and those commits, oldest first."""
    paths: dict[str, set[str]] = {}
    commits: dict[str, list[str]] = {}
    own: dict[str, list[git.CommitFacts]] = {}
    for commit in git.commits_in_range(root, base, head):
        if len(commit.change_uuids) == 1 and not commit.is_merge:
            paths.setdefault(commit.change_uuids[0], set()).update(commit.paths)
            commits.setdefault(commit.change_uuids[0], []).append(commit.commit)
            own.setdefault(commit.change_uuids[0], []).append(commit)
    owner_of = {commit: change_uuid for change_uuid, listed in commits.items() for commit in listed}
    sections = sections_by_change(root, base, head, owner_of)
    return {
        change_uuid: ChangeWork(
            frozenset(paths[change_uuid]),
            tuple(commits[change_uuid]),
            assumption_paths_of(own[change_uuid]),
            sections.get(change_uuid, {}),
        )
        for change_uuid in paths
    }


def _quoted(path: str) -> str:
    return path if _BARE_PATH.match(path) else yaml_quoted(path)


def with_changed_paths(
    text: str,
    paths: frozenset[str],
    commits: tuple[str, ...],
    assumption_paths: dict[str, frozenset[str]] | None = None,
    sections: dict[str, tuple[str, ...]] | None = None,
) -> str:
    """A Change record's text with `changed_paths` set to `paths`, `branch_commits` to `commits`, and `assumption_paths`
    and `changed_sections` to theirs (each left out when empty), replacing each field or adding them after `concerns`."""
    split = split_front_matter(text)
    header = split.front_matter_text or ""
    rendered = ", ".join(_quoted(path) for path in sorted(paths))
    lines = f"{CHANGED_PATHS_FIELD}: [{rendered}]\n{BRANCH_COMMITS_FIELD}: [{', '.join(commits)}]\n"
    if assumption_paths:
        lines += f"{ASSUMPTION_PATHS_FIELD}:\n" + "".join(
            f"  {assumption_uuid}: [{', '.join(_quoted(path) for path in sorted(held))}]\n"
            for assumption_uuid, held in sorted(assumption_paths.items())
        )
    if sections:
        lines += f"{CHANGED_SECTIONS_FIELD}:\n" + "".join(
            f"  {_quoted(path)}: [{', '.join(yaml_quoted(label) for label in labels)}]\n" for path, labels in sorted(sections.items())
        )
    header = _COMMITS_LINE.sub("", header, count=1)
    header = _ASSUMPTIONS_LINE.sub("", header, count=1)
    header = _SECTIONS_LINE.sub("", header, count=1)
    if _FIELD_LINE.search(header):
        header = _FIELD_LINE.sub(lines.replace("\\", "\\\\"), header, count=1)
    else:
        header = re.sub(r"^(concerns:[^\n]*\n)", lambda match: match.group(1) + lines, header, count=1, flags=re.MULTILINE)
    return f"---\n{header}---\n{split.body}"


def write_changed_paths(root: Path, base: str, policy: MergePolicy) -> list[str]:
    """Write `changed_paths`, `branch_commits`, `assumption_paths` and `changed_sections` on every open Change named in
    `base..HEAD`; the paths of the
    records it rewrote."""
    if not policy.squash_merge_allowed:
        raise InvalidArgument("squash merging is off here (squash_merge_allowed), so a Change stores no changed_paths: git gives them")
    if git.resolve(root, base) is None:
        raise InvalidArgument(f"--base {base} names no commit here")
    by_change = work_by_change(root, base, "HEAD")
    merged = merged_change_uuids(root)
    written = []
    for document in change_records(root, "HEAD"):
        if document.change_uuid in merged or document.change_uuid not in by_change:
            continue
        path = root / document.path
        text = path.read_text(encoding="utf-8")
        work = by_change[document.change_uuid]
        updated = header_without_empty_fields(
            with_changed_paths(text, work.paths | {document.path}, work.commits, work.assumption_paths, work.sections)
        )
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            written.append(document.path)
    return written
