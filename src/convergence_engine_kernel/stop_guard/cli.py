"""engine-stop-guard: what a session still owes, whether it may stop, and each harness's hook."""

import argparse
import json
import sys
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.record_fields import is_text
from convergence_engine_kernel.stop_guard.adapters import (
    claude_code_stop_input,
    claude_code_stop_output,
    claude_code_subagent_start_input,
    claude_code_subagent_start_output,
    claude_code_subagent_stop_input,
    outcomes_document,
    verdict_document,
)
from convergence_engine_kernel.stop_guard.guard import owed, stop_verdict
from convergence_engine_kernel.stop_guard.loop_guard import BLOCK
from convergence_engine_kernel.stop_guard.obligations import in_order

CLAUDE_CODE = "claude-code"  # the Stop hook
CLAUDE_CODE_SUBAGENT_START = "claude-code-subagent-start"
CLAUDE_CODE_SUBAGENT_STOP = "claude-code-subagent-stop"
HOOKS = (CLAUDE_CODE, CLAUDE_CODE_SUBAGENT_START, CLAUDE_CODE_SUBAGENT_STOP)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="engine-stop-guard",
        description="Keep a session from ending while it still owes work, and name that work.",
    )
    parser.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="list what a session still owes; exits 1 when anything is owed or a condition failed")
    check.add_argument("--session-id", required=True, help="the session to check")
    check.add_argument("--json", action="store_true", help="print each condition's answer as JSON")

    decide = commands.add_parser("decide", help="decide whether a session may stop now, as any harness's adapter asks")
    decide.add_argument("--session-id", required=True, help="the session that is stopping")
    decide.add_argument("--continuing", action="store_true", help="the session is already continuing because of a block")
    decide.add_argument("--subagent", action="store_true", help="the session is a subagent: hold it only to the work it started")
    decide.add_argument("--json", action="store_true", help="print the verdict as JSON and exit 0; otherwise exit 1 on a block")

    hook = commands.add_parser("hook", help="run as a harness's hook, reading and writing its own shapes")
    hook.add_argument(
        "harness",
        choices=HOOKS,
        help="the hook: claude-code (Stop), claude-code-subagent-start (SubagentStart), claude-code-subagent-stop (SubagentStop)",
    )
    return parser


def _require_session(session_id: str) -> None:
    if not is_text(session_id):
        raise InvalidArgument("--session-id names the session, on one line")


def _check(root: Path, session_id: str, as_json: bool) -> int:
    _require_session(session_id)
    outcomes = owed(root, session_id)
    if as_json:
        print(json.dumps(outcomes_document(outcomes), indent=2))
    else:
        for slug, obligation in in_order(outcomes):
            print(f"[{slug}] {obligation.summary}\n    close it: {obligation.next_action}")
        for outcome in outcomes:
            if outcome.error is not None:
                print(f"[{outcome.condition_slug}] failed: {outcome.error}")
    return 1 if any(outcome.obligations or outcome.error for outcome in outcomes) else 0


def _decide(root: Path, session_id: str, continuing: bool, subagent: bool, as_json: bool) -> int:
    _require_session(session_id)
    verdict = stop_verdict(root, session_id, continuing, subagent)
    if as_json:
        print(json.dumps(verdict_document(verdict), indent=2))
        return 0
    if verdict.reason is not None:
        print(verdict.reason)
    if verdict.notice is not None:
        print(verdict.notice, file=sys.stderr)
    return 1 if verdict.decision == BLOCK else 0


def _claude_code_output(root: Path, hook: str, payload_text: str) -> str | None:
    # An experiment's subject is neither told of procedure runs nor held to any (`guideline:stop-guard` § Subagents).
    if hook == CLAUDE_CODE_SUBAGENT_START:
        started = claude_code_subagent_start_input(payload_text)
        return None if started.is_experiment_subject else claude_code_subagent_start_output(started.identity)
    if hook == CLAUDE_CODE_SUBAGENT_STOP:
        stopping, continuing = claude_code_subagent_stop_input(payload_text)
        if stopping.is_experiment_subject:
            return None
        return claude_code_stop_output(stop_verdict(root, stopping.identity, continuing, subagent=True))
    session_id, continuing = claude_code_stop_input(payload_text)
    return claude_code_stop_output(stop_verdict(root, session_id, continuing))


def _claude_code_hook(root: Path, hook: str) -> int:
    # Exit code 2 would block the stop with stderr as its reason (code.claude.com/docs/en/hooks § Stop decision control,
    # read 2026-12-02), so every failure here exits 1: a non-blocking error the person sees, never a trap.
    try:
        output = _claude_code_output(root, hook, sys.stdin.read())
    except Exception as error:  # the hook must never trap a session; report and let it stop
        print(f"engine-stop-guard: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    if output is not None:
        print(output)
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    root = Path(arguments.root).resolve()
    if arguments.command == "hook":
        return _claude_code_hook(root, arguments.harness)
    try:
        if not root.is_dir():
            raise InvalidArgument(f"--root {root} is not a directory")
        if arguments.command == "check":
            return _check(root, arguments.session_id, arguments.json)
        return _decide(root, arguments.session_id, arguments.continuing, arguments.subagent, arguments.json)
    except KernelError as error:
        print(f"engine-stop-guard: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
