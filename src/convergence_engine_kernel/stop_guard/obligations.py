"""What a session owes, as conditions report it, and the message that names it. Pure.

A condition answers one question about one session: what does it still owe? Each answer is a list of obligations,
each with a stable key (so the guard can tell whether anything changed), what is owed, how to close it, and whether it
can be done now. A condition that raises reports an error instead; the guard then cannot say what it owes.
"""

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass

from convergence_engine_kernel.tool_commands import runnable

# Claude Code caps a hook's reason at 10,000 characters (code.claude.com/docs/en/hooks § JSON output, read 2026-12-02);
# the message stays under it with room for the truncation note.
MESSAGE_CHARACTER_LIMIT = 9_000


@dataclass(frozen=True)
class Obligation:
    obligation_key: str  # stable while the obligation stands: the same work keeps the same key
    summary: str  # what is owed, on one line
    next_action: str  # how to close it, on one line
    actionable: bool  # False while it waits on another obligation, which its summary names
    # True when no one session owns it, such as a damaged record whose owner cannot be read: the notice that lets a
    # session stop then names it first, with how to close it, so it is never let go unexplained
    owed_by_every_session: bool = False


@dataclass(frozen=True)
class ConditionOutcome:
    condition_slug: str
    obligations: tuple[Obligation, ...]
    error: str | None = None  # the condition raised; what it owes is unknown


def own_work(outcomes: Sequence[ConditionOutcome]) -> list[ConditionOutcome]:
    """Only the work the asking identity started: what a subagent is held to. An obligation owed by every session and a
    failed condition are left to the session that started the subagent, so a subagent is never held on work it did not
    start."""
    return [
        ConditionOutcome(
            outcome.condition_slug, tuple(obligation for obligation in outcome.obligations if not obligation.owed_by_every_session)
        )
        for outcome in outcomes
    ]


def in_order(outcomes: Sequence[ConditionOutcome]) -> list[tuple[str, Obligation]]:
    """Every obligation with its condition, the actionable ones first; otherwise in the conditions' own order."""
    listed = [(outcome.condition_slug, obligation) for outcome in outcomes for obligation in outcome.obligations]
    return sorted(listed, key=lambda entry: not entry[1].actionable)


def fingerprint(obligations: Sequence[tuple[str, Obligation]], error_slugs: Sequence[str]) -> str:
    """One value that changes whenever the set of open obligations or reported errors changes."""
    keys = sorted(f"{slug}\x1f{obligation.obligation_key}" for slug, obligation in obligations)
    keys += sorted(f"error\x1f{slug}" for slug in error_slugs)
    return hashlib.sha256("\x1e".join(keys).encode("utf-8")).hexdigest()


def _obligation_lines(position: int, condition_slug: str, obligation: Obligation) -> str:
    return f"{position}. [{condition_slug}] {obligation.summary}\n   Close it: {obligation.next_action}"


def block_message(obligations: Sequence[tuple[str, Obligation]], errors: Sequence[tuple[str, str]], session_id: str) -> str:
    """What the session reads when its stop is blocked: every obligation, next actionable first, then any errors."""
    parts = []
    if obligations:
        parts.append(
            "engine-stop-guard: this session still owes work. Close each item below, then stop. Carry it out and record "
            "its state, or record it skipped with one of its own skip reasons; context, budget or a wish to stop is never "
            "a reason."
        )
    for slug, error in errors:
        parts.append(
            f"engine-stop-guard: the condition `{slug}` failed, so what it would hold this session to is unknown: {error}. "
            "This is reported once per session; fix the condition or tell the maintainer."
        )
    listed = [_obligation_lines(position, slug, obligation) for position, (slug, obligation) in enumerate(obligations, start=1)]
    message = "\n\n".join(parts)
    for shown, lines in enumerate(listed):
        if len(message) + len(lines) + 1 > MESSAGE_CHARACTER_LIMIT:
            return message + (
                f"\n…and {len(listed) - shown} more; list them all with `{runnable(f'engine-stop-guard check --session-id {session_id}')}`."
            )
        message += "\n" + lines
    return message


def released_notice(obligations: Sequence[tuple[str, Obligation]], why: str) -> str:
    """What the person reads when the guard lets a session stop that still owes work: what every session owes first,
    each with how to close it, so a cut to the limit never drops it; then the rest."""
    shared = [(slug, obligation) for slug, obligation in obligations if obligation.owed_by_every_session]
    own = [(slug, obligation) for slug, obligation in obligations if not obligation.owed_by_every_session]
    notice = f"engine-stop-guard let the session stop {why}."
    if shared:
        named = "; ".join(f"[{slug}] {obligation.summary} (close it: {obligation.next_action})" for slug, obligation in shared)
        notice += f" Owed by every session until closed: {named}."
    if own:
        notice += " Still owed: " + "; ".join(f"[{slug}] {obligation.summary}" for slug, obligation in own)
    return notice if len(notice) <= MESSAGE_CHARACTER_LIMIT else notice[: MESSAGE_CHARACTER_LIMIT - 1] + "…"
