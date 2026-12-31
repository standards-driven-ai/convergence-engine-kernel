"""The losses a wrong fill could expose someone to, judged on every Assumption and every ask
(`registry:loss-kinds`; decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked).

`losses_if_wrong` is written both ways: the losses the agent found, or `none` alone when it considered all six and found
none, so review and tracking can see a wrong "none". Pure.
"""

from collections.abc import Sequence
from typing import Any

LOSSES_FIELD = "losses_if_wrong"
NO_LOSS = "none"


def losses_problem(value: Any) -> str | None:
    """What is wrong with a `losses_if_wrong` value beyond its vocabulary, which the field's type checks; None when well formed."""
    if not isinstance(value, list) or not value:
        return f"{LOSSES_FIELD} lists the losses found, or `{NO_LOSS}` alone when none was found"
    if NO_LOSS in value and len(value) > 1:
        return f"{LOSSES_FIELD} holds `{NO_LOSS}` alone, never beside a loss found"
    return None


def losses_value(losses: Sequence[str]) -> str:
    """The field's value, a flow list in a fixed order, so one judgement is always written one way."""
    return "[" + ", ".join(sorted(losses)) + "]"
