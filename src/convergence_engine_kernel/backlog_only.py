"""Whether a change is backlog-only (guideline:changes-and-commits § Backlog-Only Changes).

A backlog-only change records work found, not a change to what the repository does: it needs no Change and raises no
backlog item's version. A range is backlog-only when every path it changes, run logs aside, is a backlog item at its
home, or the record of a Change that covers only backlog items the range changes, and at least one backlog item changed.
The review battery reads the same answer for a pull request.
"""

import re
from collections.abc import Callable, Iterable
from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.document_kinds import RUN_LOG_DIRECTORY, SLUG_WORD, kernel_declared_kind
from convergence_engine_kernel.versions.change_records import ChangeDeclaration, change_declaration, document_uuid_of, is_change_record_path

_BACKLOG_ITEM_HOME = re.compile(re.escape(kernel_declared_kind("backlog_item").homes[0]).replace(re.escape("{slug}"), SLUG_WORD))


def is_backlog_item_path(path: str) -> bool:
    """A backlog item at its home, `backlog/{slug}.md`; the backlog's README is not one."""
    return bool(_BACKLOG_ITEM_HOME.fullmatch(path))


def is_run_log_path(path: str) -> bool:
    return path.startswith(RUN_LOG_DIRECTORY + "/")


def is_backlog_only_change(declaration: ChangeDeclaration, backlog_item_uuids: Iterable[str]) -> bool:
    """Whether a Change covers something, and only backlog items among `backlog_item_uuids`."""
    known = frozenset(backlog_item_uuids)
    return bool(declaration.covered) and all(item.document_uuid in known for item in declaration.covered)


def is_backlog_only(paths: Iterable[str], text_of: Callable[[str], str | None]) -> bool:
    """Whether changing `paths` is backlog-only. `text_of` gives a path's text where the change leaves it, or where it
    stood before for a deleted one; None where it has none."""
    changed = [path for path in paths if not is_run_log_path(path)]
    backlog_items = [path for path in changed if is_backlog_item_path(path)]
    if not backlog_items:
        return False
    backlog_item_uuids = {uuid for uuid in (document_uuid_of(text_of(path) or "") for path in backlog_items) if uuid is not None}
    for path in changed:
        if is_backlog_item_path(path):
            continue
        declaration = change_declaration(text_of(path) or "") if is_change_record_path(path) else None
        if declaration is None or not is_backlog_only_change(declaration, backlog_item_uuids):
            return False
    return True


def range_is_backlog_only(root: Path, base: str, head: str) -> bool:
    """Whether what `head` changes against its merge base with `base` is backlog-only; the whole range, never a part."""
    start = git.merge_base(root, base, head) or base
    paths = sorted(git.tree_differences(root, start, head))
    at_head = git.read_objects(root, [f"{head}:{path}" for path in paths])
    at_start = git.read_objects(root, [f"{start}:{path}" for path in paths if f"{head}:{path}" not in at_head])
    return is_backlog_only(paths, lambda path: at_head.get(f"{head}:{path}") or at_start.get(f"{start}:{path}"))
