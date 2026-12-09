"""Whether a session may stop, given what it owes and how often it has already been sent back. Pure.

The guard never traps a session:

- A stop the session reaches on its own (not `continuing`) is blocked whenever anything is owed.
- A stop it reaches while continuing because of a block is blocked again only while the blocks keep doing something:
  at most `UNCHANGED_BLOCK_LIMIT` blocks in a row over the same obligations, and at most `CONSECUTIVE_BLOCK_LIMIT` in
  a row in all. Past either bound it may stop, and the person is told what is still owed. Nothing is exempt from the
  bounds, not even a run file that cannot be read; the notice names such an obligation first, with how to close it.
- A condition that fails blocks once per session, naming the error; after that it is passed over.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from convergence_engine_kernel.stop_guard.obligations import (
    ConditionOutcome,
    Obligation,
    block_message,
    fingerprint,
    in_order,
    released_notice,
)

ALLOW = "allow"
BLOCK = "block"
UNCHANGED_BLOCK_LIMIT = 2
# Below Claude Code's cap of eight consecutive continuations (code.claude.com/docs/en/hooks § Stop input, read
# 2026-12-02), so the guard, not the harness, says why the session was let go.
CONSECUTIVE_BLOCK_LIMIT = 6


@dataclass(frozen=True)
class GuardState:
    """What the guard remembers about one session between its stops."""

    last_fingerprint: str | None = None
    consecutive_blocks: int = 0
    unchanged_blocks: int = 0
    reported_errors: frozenset[str] = field(default_factory=frozenset)  # condition slugs whose failure was reported


@dataclass(frozen=True)
class StopVerdict:
    decision: str  # ALLOW or BLOCK
    reason: str | None  # for the session, when blocked
    notice: str | None  # for the person, when the session may stop although it still owes work
    obligations: tuple[tuple[str, Obligation], ...]
    errors: tuple[tuple[str, str], ...]


def decide(outcomes: Sequence[ConditionOutcome], session_id: str, continuing: bool, state: GuardState) -> tuple[StopVerdict, GuardState]:
    """The verdict on one stop, and what to remember for the next."""
    listed = tuple(in_order(outcomes))
    errors = tuple((outcome.condition_slug, outcome.error) for outcome in outcomes if outcome.error is not None)
    unreported = tuple((slug, error) for slug, error in errors if slug not in state.reported_errors)
    reported = state.reported_errors | {slug for slug, _ in errors}

    if not listed and not unreported:
        return StopVerdict(ALLOW, None, None, listed, errors), GuardState(reported_errors=reported)

    current = fingerprint(listed, [slug for slug, _ in unreported])
    consecutive = state.consecutive_blocks if continuing else 0
    unchanged = state.unchanged_blocks if continuing and current == state.last_fingerprint else 0

    release_reason = None
    if consecutive >= CONSECUTIVE_BLOCK_LIMIT:
        release_reason = f"after {consecutive} blocks in a row"
    elif unchanged >= UNCHANGED_BLOCK_LIMIT:
        release_reason = f"after it was shown the same obligations {unchanged} times in a row with nothing closed"
    if release_reason is not None:
        notice = released_notice(listed, release_reason) if listed else None
        return StopVerdict(ALLOW, None, notice, listed, errors), GuardState(current, consecutive, unchanged, reported)

    reason = block_message(listed, unreported, session_id)
    return StopVerdict(BLOCK, reason, None, listed, errors), GuardState(current, consecutive + 1, unchanged + 1, reported)
