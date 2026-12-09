"""The guard's two uses: what a session owes (read-only), and whether it may stop now (remembers the verdict)."""

from pathlib import Path

from convergence_engine_kernel.stop_guard.conditions import ask_every_condition
from convergence_engine_kernel.stop_guard.loop_guard import StopVerdict, decide
from convergence_engine_kernel.stop_guard.obligations import ConditionOutcome, own_work
from convergence_engine_kernel.stop_guard.state_store import read_state, write_state


def owed(root: Path, session_id: str) -> list[ConditionOutcome]:
    return ask_every_condition(root, session_id)


def stop_verdict(root: Path, session_id: str, continuing: bool, subagent: bool = False) -> StopVerdict:
    """Whether the session may stop: every condition asked, then the loop guard applied to what it remembers.

    A subagent (`subagent`) is held only to the work it started itself (`own_work`), under the same bounds."""
    state = read_state(root, session_id)
    outcomes = owed(root, session_id)
    verdict, next_state = decide(own_work(outcomes) if subagent else outcomes, session_id, continuing, state)
    if next_state != state:
        write_state(root, session_id, next_state)
    return verdict
