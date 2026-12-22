"""What a record is covered as, for a grant: computed from the record's own fields when it is signed.

Pure. A record inside a standards package is covered as that package's UUID; until package scopes are resolved, such a
record cannot be covered, and signing it fails closed.
"""

from collections.abc import Mapping
from typing import Any

from convergence_engine_kernel.grants.model import Coverage
from convergence_engine_kernel.record_kinds import REPOSITORY_SCOPE
from convergence_engine_kernel.records.recorded_by import ENGINE_UUID_KEY, RECORDED_BY_FIELD

RATIFY_RESULT = "ratify-result"


def record_coverage(
    kind_name: str, fields: Mapping[str, Any], engine_uuid: str | None, capability: str, module_slug: str | None
) -> Coverage | str:
    """The record's coverage, or why it cannot be computed. `module_slug` is the selected standard module that declares the
    record's kind, None for a kind the kernel or the repository declares."""
    scope = fields.get("scope", REPOSITORY_SCOPE)
    if scope != REPOSITORY_SCOPE:
        return f"scope `{scope}` names a package the kernel cannot resolve to its UUID, so no grant can be checked for it"
    concerns = fields.get("concerns", [])
    if not isinstance(concerns, list) or not all(isinstance(concern, str) for concern in concerns):
        return "concerns must be a list for a grant to be checked against it"
    return Coverage(
        engine_uuid=engine_uuid,
        package_uuid=None,
        concerns=tuple(concerns),
        result_kind=kind_name if capability == RATIFY_RESULT else None,
        module_slug=module_slug,
        recorded_by_engine_uuid=_recording_engine(fields.get(RECORDED_BY_FIELD)),
    )


def _recording_engine(recorded_by: Any) -> str | None:
    """The engine a Change's `recorded_by` names, which a grant's `recorded_by_engine_uuids` matches; None where none."""
    engine_uuid = recorded_by.get(ENGINE_UUID_KEY) if isinstance(recorded_by, Mapping) else None
    return engine_uuid if isinstance(engine_uuid, str) else None
