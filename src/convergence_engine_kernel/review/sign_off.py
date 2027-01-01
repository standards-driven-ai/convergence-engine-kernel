"""Whether a member must sign a Change before it merges, resolved for each path it touches.

`review.change_signer` cascades by folder (`guideline:configuration` § Layers): each changed path takes the setting the
resolver gives it, from its deepest folder that sets it, and no path's setting overrides another's. A Change needs a
member's signature for the paths whose own setting requires one, and for no others
(`decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned`).
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from convergence_engine_kernel.configuration.resolution import GROUP_MANAGED, KERNEL_DEFAULTS, ResolvedSetting, configuration_file

CHANGE_SIGNER = "review.change_signer"
# The owners' review settings, at the repository's root and in each folder (guideline:configuration § Layers).
OWNERS_REVIEW_SETTINGS = configuration_file(GROUP_MANAGED, "review")
DEFAULT_CHANGE_SIGNER = "person"  # `person` means a member signs, `none` that nobody must


@dataclass(frozen=True)
class SignOffRequirement:
    sign_off: str  # `person` when any of the Change's paths requires a member's signature, else `none`
    deciding_path: str  # a changed path that carries it; empty when the Change touches no path
    defined_in: str  # the configuration file that set it for that path; empty for the default
    # The changed paths whose own setting requires a member's signature, and those whose setting requires none.
    paths_to_sign: tuple[str, ...] = field(default=(), compare=False)
    paths_unsigned: tuple[str, ...] = field(default=(), compare=False)

    @property
    def required(self) -> bool:
        return self.sign_off == "person"


DEFAULT_SIGN_OFF_REQUIREMENT = SignOffRequirement(DEFAULT_CHANGE_SIGNER, "", "")


def sign_off_requirement(paths: Iterable[str], change_signer: Callable[[str], ResolvedSetting]) -> SignOffRequirement:
    """Each path's own `review.change_signer`, as `change_signer` resolves it for that path, and what that asks of the
    Change: a signature for the paths that require one."""
    unique_paths = sorted(set(paths))
    if not unique_paths:
        return DEFAULT_SIGN_OFF_REQUIREMENT
    by_path = {path: change_signer(path) for path in unique_paths}
    to_sign = tuple(path for path, setting in by_path.items() if setting.value == "person")
    unsigned = tuple(path for path, setting in by_path.items() if setting.value != "person")
    deciding_path = to_sign[0] if to_sign else unique_paths[0]
    deciding = by_path[deciding_path]
    defined_in = "" if deciding.defined_in == KERNEL_DEFAULTS else deciding.defined_in
    return SignOffRequirement(deciding.value, deciding_path, defined_in, to_sign, unsigned)


def sign_off_line(requirement: SignOffRequirement) -> str:
    """One line saying what the Change requires and which file decided it."""
    source = f"set by {requirement.defined_in}" if requirement.defined_in else "the default"
    where = f" for {requirement.deciding_path}" if requirement.deciding_path else ""
    counted = len(requirement.paths_to_sign) + len(requirement.paths_unsigned)
    if requirement.paths_to_sign and requirement.paths_unsigned:
        share = f"; {len(requirement.paths_to_sign)} of {counted} paths need a signature, each by its own setting"
    else:
        share = ", each path by its own setting" if counted else ""
    return f"Sign-off: {requirement.sign_off} ({source}{where}{share})"
