"""`engine-record write-changed-paths`: where squash merging is allowed, store each open Change's paths and commits before
it merges.

A squash commit loses the commits that name each Change, so where squash merging is allowed each Change stores
`changed_paths`, every path the commits naming it change in the range, its own record included, and `branch_commits`,
those commits. The commit that records the list is left out of it, since a commit cannot name itself. After a squash
merge the listed commits stay reachable only through the host's pull-request ref, not the default branch. Elsewhere git
gives both, and neither is stored (CHANGE_PATHS_POLICY).
"""

import re
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.branch_changes import (
    BRANCH_COMMITS_FIELD,
    CHANGED_PATHS_FIELD,
    change_records,
    merged_change_uuids,
)
from convergence_engine_kernel.empty_fields import header_without_empty_fields
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import split_front_matter, yaml_quoted
from convergence_engine_kernel.lint.config import MergePolicy

_BARE_PATH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")
_FIELD_LINE = re.compile(rf"^{CHANGED_PATHS_FIELD}:[^\n]*\n(?:[ \t]+-[^\n]*\n)*", re.MULTILINE)
_COMMITS_LINE = re.compile(rf"^{BRANCH_COMMITS_FIELD}:[^\n]*\n(?:[ \t]+-[^\n]*\n)*", re.MULTILINE)


@dataclass(frozen=True)
class ChangeWork:
    paths: frozenset[str]
    commits: tuple[str, ...]  # oldest first


def work_by_change(root: Path, base: str, head: str) -> dict[str, ChangeWork]:
    """Each Change named in the range, with every path its commits change and those commits, oldest first."""
    paths: dict[str, set[str]] = {}
    commits: dict[str, list[str]] = {}
    for commit in git.commits_in_range(root, base, head):
        if len(commit.change_uuids) == 1 and not commit.is_merge:
            paths.setdefault(commit.change_uuids[0], set()).update(commit.paths)
            commits.setdefault(commit.change_uuids[0], []).append(commit.commit)
    return {change_uuid: ChangeWork(frozenset(paths[change_uuid]), tuple(commits[change_uuid])) for change_uuid in paths}


def with_changed_paths(text: str, paths: frozenset[str], commits: tuple[str, ...]) -> str:
    """A Change record's text with `changed_paths` set to `paths` and `branch_commits` to `commits`, replacing each field or
    adding it after `concerns`."""
    split = split_front_matter(text)
    header = split.front_matter_text or ""
    rendered = ", ".join(path if _BARE_PATH.match(path) else yaml_quoted(path) for path in sorted(paths))
    lines = f"{CHANGED_PATHS_FIELD}: [{rendered}]\n{BRANCH_COMMITS_FIELD}: [{', '.join(commits)}]\n"
    header = _COMMITS_LINE.sub("", header, count=1)
    if _FIELD_LINE.search(header):
        header = _FIELD_LINE.sub(lines.replace("\\", "\\\\"), header, count=1)
    else:
        header = re.sub(r"^(concerns:[^\n]*\n)", lambda match: match.group(1) + lines, header, count=1, flags=re.MULTILINE)
    return f"---\n{header}---\n{split.body}"


def write_changed_paths(root: Path, base: str, policy: MergePolicy) -> list[str]:
    """Write `changed_paths` and `branch_commits` on every open Change named in `base..HEAD`; the paths of the records it
    rewrote."""
    if not policy.squash_merge_allowed:
        raise InvalidArgument("squash merging is off here (squash_merge_allowed), so a Change stores no changed_paths: git gives them")
    if git.resolve(root, base) is None:
        raise InvalidArgument(f"--base {base} names no commit here")
    by_change = work_by_change(root, base, "HEAD")
    merged = merged_change_uuids(root)
    written = []
    for record in change_records(root, "HEAD"):
        if record.change_uuid in merged or record.change_uuid not in by_change:
            continue
        path = root / record.path
        text = path.read_text(encoding="utf-8")
        work = by_change[record.change_uuid]
        updated = header_without_empty_fields(with_changed_paths(text, work.paths | {record.path}, work.commits))
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            written.append(record.path)
    return written
