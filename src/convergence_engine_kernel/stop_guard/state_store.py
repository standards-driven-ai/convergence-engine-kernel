"""Where the guard remembers each session between stops: `.engine-stop-guard/sessions/`, which ignores itself in git.
Each file is written whole and put in place in one step (`atomic_files`), so two hooks racing on one session leave
one's state or the other's, never a mix."""

import hashlib
import json
from pathlib import Path

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.stop_guard.loop_guard import GuardState

STATE_DIRECTORY = ".engine-stop-guard"
_SESSIONS = "sessions"
_SELF_IGNORE = "# Written by engine-stop-guard; session-local, never committed.\n*\n"


def state_path(root: Path, session_id: str) -> Path:
    # A session ID is the harness's to choose; hashing it keeps any character out of the file name.
    return root / STATE_DIRECTORY / _SESSIONS / f"{hashlib.sha256(session_id.encode('utf-8')).hexdigest()[:32]}.json"


def read_state(root: Path, session_id: str) -> GuardState:
    """The session's remembered state; a fresh one when there is none or it cannot be read (at worst one more block)."""
    path = state_path(root, session_id)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return GuardState(
            last_fingerprint=raw["last_fingerprint"] if isinstance(raw["last_fingerprint"], str) else None,
            consecutive_blocks=int(raw["consecutive_blocks"]),
            unchanged_blocks=int(raw["unchanged_blocks"]),
            reported_errors=frozenset(str(slug) for slug in raw["reported_errors"]),
        )
    except OSError, ValueError, KeyError, TypeError:
        return GuardState()


def write_state(root: Path, session_id: str, state: GuardState) -> None:
    ignore = root / STATE_DIRECTORY / ".gitignore"
    if not ignore.exists():
        replace_atomically(ignore, _SELF_IGNORE)
    document = {
        "last_fingerprint": state.last_fingerprint,
        "consecutive_blocks": state.consecutive_blocks,
        "unchanged_blocks": state.unchanged_blocks,
        "reported_errors": sorted(state.reported_errors),
    }
    replace_atomically(state_path(root, session_id), json.dumps(document, indent=2) + "\n")
