"""The Changes open on a branch, and the records a commit touches, read from git.

A Change is open when its record is in the tree being committed (the index, or a commit's tree) and not on the default
branch: once its record reaches the default branch it is merged, sealed, and no later commit names it.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.assignment import OpenChange
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.versions.change_records import (
    CHANGE_RECORDS_DIRECTORY,
    CHANGE_UUID_FIELD,
    CHANGE_UUID_VERSION,
    COVERS_FIELD,
    MIGRATING_EFFECT,
    front_matter_fields,
    is_change_record_path,
    record_uuid_of,
)
from convergence_engine_kernel.versions.index import default_branch_ref

INDEX = ":"  # the tree git is about to commit
CHANGED_PATHS_FIELD = "changed_paths"
BRANCH_COMMITS_FIELD = "branch_commits"
ASSUMPTION_PATHS_FIELD = "assumption_paths"
CHANGED_SECTIONS_FIELD = "changed_sections"


@dataclass(frozen=True)
class ChangeRecord:
    change_uuid: str
    path: str
    fields: dict[str, object]


def change_records(root: Path, revision: str) -> list[ChangeRecord]:
    """Every Change record in a revision's tree (INDEX for the index), with its fields."""
    blobs = {path: blob for path, blob in git.tree_paths(root, revision, CHANGE_RECORDS_DIRECTORY).items() if is_change_record_path(path)}
    texts = git.read_objects(root, blobs.values())
    found = []
    for path, blob in sorted(blobs.items()):
        fields = front_matter_fields(texts.get(blob, "")) or {}
        change_uuid = fields.get(CHANGE_UUID_FIELD)
        if isinstance(change_uuid, str) and uuid_version(change_uuid) == CHANGE_UUID_VERSION:
            found.append(ChangeRecord(change_uuid, path, fields))
    return found


def merged_change_uuids(root: Path) -> frozenset[str]:
    """The Changes whose records are on the default branch: the remote's as fetched, else the local one unless it is the
    branch being committed to, where nothing has merged yet; none when neither is here."""
    branch = default_branch_ref(root, None)
    if git.resolve(root, branch) is None or git.current_branch(root) == branch:
        return frozenset()
    return frozenset(record.change_uuid for record in change_records(root, branch))


def _string_set(value: object) -> frozenset[str]:
    return frozenset(item for item in value if isinstance(item, str)) if isinstance(value, list) else frozenset()


def as_open_change(record: ChangeRecord) -> OpenChange:
    covered = record.fields.get(COVERS_FIELD)
    covered_uuids = frozenset(
        entry["record_uuid"] for entry in covered or [] if isinstance(entry, dict) and isinstance(entry.get("record_uuid"), str)
    ) if isinstance(covered, list) else frozenset()  # fmt: skip
    migrates = isinstance(covered, list) and any(isinstance(entry, dict) and entry.get("effect") == MIGRATING_EFFECT for entry in covered)
    return OpenChange(record.change_uuid, record.path, covered_uuids, _string_set(record.fields.get(CHANGED_PATHS_FIELD)), migrates)


def open_changes(root: Path, revision: str, merged: frozenset[str]) -> list[OpenChange]:
    return [as_open_change(record) for record in change_records(root, revision) if record.change_uuid not in merged]


def record_uuids_at(root: Path, revisions: Iterable[str], paths: Iterable[str]) -> dict[str, str]:
    """The UUID of the record at each Markdown path, read from the first revision that holds it (INDEX, then HEAD for a removal)."""
    candidates = [path for path in paths if path.endswith(".md") and not is_change_record_path(path)]
    names = [f"{revision}:{path}" if revision != INDEX else f":{path}" for revision in revisions for path in candidates]
    texts = git.read_objects(root, names)
    found: dict[str, str] = {}
    for revision in revisions:
        for path in candidates:
            name = f":{path}" if revision == INDEX else f"{revision}:{path}"
            record_uuid = record_uuid_of(texts.get(name, ""))
            if path not in found and record_uuid is not None:
                found[path] = record_uuid
    return found
