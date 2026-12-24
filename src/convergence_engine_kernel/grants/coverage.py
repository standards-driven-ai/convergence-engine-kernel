"""What a record is covered as, for a grant: computed from the record's own fields when it is signed.

Pure. A record whose scope names a standard module is covered as that module's UUID, which the scope states; a record
with no scope field is covered as repository-wide. A scope that cannot be read fails closed: no grant is checked for it.
"""

from collections.abc import Mapping
from typing import Any

from convergence_engine_kernel.grants.model import Coverage
from convergence_engine_kernel.record_scopes import REPOSITORY_WIDE_SCOPE, SCOPE_FIELD, parsed_scope
from convergence_engine_kernel.records.recorded_by import ENGINE_UUID_KEY, RECORDED_BY_FIELD

RATIFY_RESULT = "ratify-result"


def record_coverage(
    kind_name: str, fields: Mapping[str, Any], engine_uuid: str | None, capability: str, module_slug: str | None
) -> Coverage | str:
    """The record's coverage, or why it cannot be computed. `module_slug` is the selected standard module that declares the
    record's kind, None for a kind the kernel or the repository declares."""
    scope = parsed_scope(fields[SCOPE_FIELD]) if SCOPE_FIELD in fields else REPOSITORY_WIDE_SCOPE
    if scope is None:
        return f"scope `{fields[SCOPE_FIELD]}` is not a well-formed scope, so no grant can be checked for it"
    concerns = fields.get("concerns", [])
    if not isinstance(concerns, list) or not all(isinstance(concern, str) for concern in concerns):
        return "concerns must be a list for a grant to be checked against it"
    return Coverage(
        engine_uuid=engine_uuid,
        standard_module_uuid=None if scope.standard_module is None else scope.standard_module.standard_module_uuid,
        concerns=tuple(concerns),
        result_kind=kind_name if capability == RATIFY_RESULT else None,
        module_slug=module_slug,
        recorded_by_engine_uuid=_recording_engine(fields.get(RECORDED_BY_FIELD)),
    )


def _recording_engine(recorded_by: Any) -> str | None:
    """The engine a Change's `recorded_by` names, which a grant's `recorded_by_engine_uuids` matches; None where none."""
    engine_uuid = recorded_by.get(ENGINE_UUID_KEY) if isinstance(recorded_by, Mapping) else None
    return engine_uuid if isinstance(engine_uuid, str) else None
