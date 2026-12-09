"""USE_CASE_FLOW_LINKS: each flow branches from an existing point, then rejoins at an existing step or ends."""

import re

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Entry, Finding, UseCase
from use_case_checks.domain.vocabulary import BRANCHES_FROM, ENDS, ENDS_VALUES, REJOINS_AT

TRIGGER_POINT = re.compile(r"^trigger (T[1-9]\d*)$")
STEP_POINT = re.compile(r"^(?:(?P<flow>[AE][1-9]\d*) )?step [1-9]\d*$")


def check_flow_links(use_case: UseCase) -> list[Finding]:
    identifiers = use_case.citeable_identifiers()
    return [finding for flow in use_case.flows for finding in _flow_problems(flow, identifiers)]


def _flow_problems(flow: Entry, identifiers: frozenset[str]) -> list[Finding]:
    problems: list[str] = []
    branches = flow.values_of(BRANCHES_FROM)
    rejoins = flow.values_of(REJOINS_AT)
    ends = flow.values_of(ENDS)
    if not branches:
        problems.append("states no Branches from")
    for point in branches:
        problems.extend(_branch_point_problems(point, flow, identifiers))
    exits = len(rejoins) + len(ends)
    if exits == 0:
        problems.append("states neither Rejoins at nor Ends")
    elif exits > 1:
        problems.append("states more than one of Rejoins at and Ends")
    problems.extend(
        f"rejoins at `{point}`, which is no existing step" for point in rejoins if not STEP_POINT.match(point) or point not in identifiers
    )
    problems.extend(f"ends with `{value}`, not `goal met` or `goal not met`" for value in ends if value not in ENDS_VALUES)
    if not flow.steps:
        problems.append("has no steps")
    return [Finding(CheckCode.FLOW_LINKS, flow.name, problem) for problem in problems]


def _branch_point_problems(point: str, flow: Entry, identifiers: frozenset[str]) -> list[str]:
    trigger = TRIGGER_POINT.match(point)
    step = STEP_POINT.match(point)
    if trigger and trigger.group(1) in identifiers:
        return []
    if step and step.group("flow") is not None and step.group("flow") == flow.identifier:
        return [f"branches from `{point}`, one of its own steps"]
    if step and point in identifiers:
        return []
    return [f"branches from `{point}`, which is no existing trigger or step"]
