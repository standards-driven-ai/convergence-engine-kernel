"""The group's settings that govern Assumptions, as the lock's checks read them
(decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked).

- `advanced.assumptions.gap_filling`: whether a gap is asked or recorded; the group's value.
- `advanced.assumptions.unasked_overturns` and `…_of_accepted`, the danger settings: read on the files committed under the
  Assumption that are present or moved, else on the paths of the work relying on it, the stricter value applying, and on
  only where every one of those paths resolves to `true` under a member's mark whose grant entitles it. The group's value
  applies, never a member's own.
- `advanced.assumptions.gaps_proposed_as_standard_changes`: the owner's value, else the group's.
- `advanced.assumptions.settled_overturns_told`: the group's value.

The reading is pure over a `GroupConfiguration` and a check of a mark's grant; `group_assumption_settings` builds one for a
repository, its effects being those of the reader and of reading the grants.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.group_configuration.settings import GroupConfiguration

GAP_FILLING_KEY = "advanced.assumptions.gap_filling"
RECORD_FILLS = "record"
UNASKED_OVERTURNS_KEY = "advanced.assumptions.unasked_overturns"
UNASKED_OVERTURNS_OF_ACCEPTED_KEY = "advanced.assumptions.unasked_overturns_of_accepted"
GAPS_PROPOSED_KEY = "advanced.assumptions.gaps_proposed_as_standard_changes"
SETTLED_OVERTURNS_TOLD_KEY = "advanced.assumptions.settled_overturns_told"

MarkProblems = Callable[[Mapping[str, Any]], list[str]]  # what keeps a setting's mark from entitling it; empty when it does


@dataclass(frozen=True)
class AssumptionSettings:
    """The Assumption settings in force; None for `configuration` means every setting takes its default."""

    configuration: GroupConfiguration | None
    mark_problems: MarkProblems

    def _value(self, key: str, member_uuid: str | None = None, path: str | None = None) -> object:
        if self.configuration is None:
            return None
        return self.configuration.setting(key, member_uuid, path).value

    def records_fills(self) -> bool:
        return self._value(GAP_FILLING_KEY) == RECORD_FILLS

    def proposes_standards_gaps(self, owner_member_uuid: str | None) -> bool:
        return self._value(GAPS_PROPOSED_KEY, owner_member_uuid) is True

    def tells_settled_overturns(self) -> bool:
        return self._value(SETTLED_OVERTURNS_TOLD_KEY) is True

    def overturns_unasked(self, accepted: bool, paths: Iterable[str]) -> bool:
        """Whether the danger setting for an Assumption accepted or not is on for every path; with no path, the group's
        value at the root. A value without a mark that entitles it counts as off."""
        if self.configuration is None:
            return False
        key = UNASKED_OVERTURNS_OF_ACCEPTED_KEY if accepted else UNASKED_OVERTURNS_KEY
        wanted: list[str | None] = list(dict.fromkeys(paths)) or [None]
        for path in wanted:
            resolved = self.configuration.setting(key, None, path)
            if resolved.value is not True or resolved.enabled_by is None or self.mark_problems(resolved.enabled_by):
                return False
        return True


def group_assumption_settings(root: Path) -> AssumptionSettings:
    """The Assumption settings of the group whose configuration governs `root`; where it cannot be read, the defaults,
    which ask, record nothing and turn no danger setting on."""
    from convergence_engine_kernel.group_configuration.reading import locate_group_workspace, read_group_settings
    from convergence_engine_kernel.group_configuration.setting_marks import setting_mark_problems

    try:
        settings = read_group_settings(root)
        located = locate_group_workspace(root)
    except KernelError:
        return AssumptionSettings(None, lambda _mark: ["the group's settings cannot be read"])
    if settings.unresolved is not None or located.root is None or located.branch is None:
        return AssumptionSettings(None, lambda _mark: ["the group's settings cannot be read"])
    workspace_root, branch = located.root, located.branch
    return AssumptionSettings(settings.configuration, lambda mark: setting_mark_problems(workspace_root, branch, mark))
