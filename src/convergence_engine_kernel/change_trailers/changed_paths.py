"""`engine-record write-changed-paths`: where squash merging is allowed, store each open Change's paths before it merges.

A squash commit loses the commits that name each Change, so where squash merging is allowed each Change stores
`changed_paths`: every path the commits naming it change in the range, its own record included. Elsewhere git gives
the paths, and the field is not stored (CHANGE_PATHS_POLICY).
"""

import re
from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.branch_changes import CHANGED_PATHS_FIELD, change_records, merged_change_uuids
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import split_front_matter, yaml_quoted
from convergence_engine_kernel.lint.config import MergePolicy

_BARE_PATH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")
_FIELD_LINE = re.compile(rf"^{CHANGED_PATHS_FIELD}:[^\n]*\n(?:[ \t]+-[^\n]*\n)*", re.MULTILINE)


def paths_by_change(root: Path, base: str, head: str) -> dict[str, frozenset[str]]:
    """Each Change named in the range, with every path its commits change."""
    found: dict[str, set[str]] = {}
    for commit in git.commits_in_range(root, base, head):
        if len(commit.change_uuids) == 1 and not commit.is_merge:
            found.setdefault(commit.change_uuids[0], set()).update(commit.paths)
    return {change_uuid: frozenset(paths) for change_uuid, paths in found.items()}


def with_changed_paths(text: str, paths: frozenset[str]) -> str:
    """A Change record's text with `changed_paths` set to `paths`, replacing the field or adding it after `concerns`."""
    split = split_front_matter(text)
    header = split.front_matter_text or ""
    rendered = ", ".join(path if _BARE_PATH.match(path) else yaml_quoted(path) for path in sorted(paths))
    line = f"{CHANGED_PATHS_FIELD}: [{rendered}]\n"
    if _FIELD_LINE.search(header):
        header = _FIELD_LINE.sub(line.replace("\\", "\\\\"), header, count=1)
    else:
        header = re.sub(r"^(concerns:[^\n]*\n)", lambda match: match.group(1) + line, header, count=1, flags=re.MULTILINE)
    return f"---\n{header}---\n{split.body}"


def write_changed_paths(root: Path, base: str, policy: MergePolicy) -> list[str]:
    """Write `changed_paths` on every open Change named in `base..HEAD`; the paths of the records it rewrote."""
    if not policy.squash_merge_allowed:
        raise InvalidArgument("squash merging is off here (squash_merge_allowed), so a Change stores no changed_paths: git gives them")
    if git.resolve(root, base) is None:
        raise InvalidArgument(f"--base {base} names no commit here")
    by_change = paths_by_change(root, base, "HEAD")
    merged = merged_change_uuids(root)
    written = []
    for record in change_records(root, "HEAD"):
        if record.change_uuid in merged or record.change_uuid not in by_change:
            continue
        path = root / record.path
        text = path.read_text(encoding="utf-8")
        updated = with_changed_paths(text, by_change[record.change_uuid] | {record.path})
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            written.append(record.path)
    return written
