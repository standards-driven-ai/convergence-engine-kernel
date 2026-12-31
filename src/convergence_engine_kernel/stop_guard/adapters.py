"""Each harness's shapes, translated to and from the guard's. Pure.

- The harness-neutral verdict (`verdict_document`) is what `engine-stop-guard decide --json` prints; the OpenCode
  plugin reads it.
- Claude Code's Stop hook (code.claude.com/docs/en/hooks § Stop, read 2026-12-02): the input carries `session_id` and
  `stop_hook_active` ("true when Claude Code is already continuing as a result of a stop hook"); a hook blocks with
  `{"decision": "block", "reason": …}` on exit 0, and `systemMessage` is a warning shown to the person.
- Claude Code's subagent hooks (code.claude.com/docs/en/hooks § SubagentStart and § SubagentStop, read 2026-12-05;
  `agent_type` read 2026-12-18): both inputs carry the session's `session_id`, the subagent's `agent_id` and its
  `agent_type`, the `name` of its agent definition (an empty string for Claude Code's internal agents); SubagentStop
  adds `stop_hook_active` and blocks as Stop does, the subagent receiving the reason; SubagentStart cannot block but
  adds `hookSpecificOutput.additionalContext` to the subagent's context before its first prompt. A subagent's shell
  commands are given no variable naming it, so SubagentStart tells it its identity.
"""

import json
import shlex
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.harness.definitions import EXPERIMENT_SUBJECT_AGENT
from convergence_engine_kernel.stop_guard.loop_guard import BLOCK, StopVerdict
from convergence_engine_kernel.stop_guard.obligations import ConditionOutcome


def outcomes_document(outcomes: list[ConditionOutcome]) -> dict[str, Any]:
    return {
        "conditions": [
            {
                "condition_slug": outcome.condition_slug,
                "error": outcome.error,
                "obligations": [
                    {
                        "obligation_key": obligation.obligation_key,
                        "summary": obligation.summary,
                        "next_action": obligation.next_action,
                        "actionable": obligation.actionable,
                        "owed_by_every_session": obligation.owed_by_every_session,
                    }
                    for obligation in outcome.obligations
                ],
            }
            for outcome in outcomes
        ]
    }


def verdict_document(verdict: StopVerdict) -> dict[str, Any]:
    return {
        "decision": verdict.decision,
        "reason": verdict.reason,
        "notice": verdict.notice,
        "obligations": [
            {"condition_slug": slug, "obligation_key": obligation.obligation_key, "summary": obligation.summary}
            for slug, obligation in verdict.obligations
        ],
        "errors": [{"condition_slug": slug, "error": error} for slug, error in verdict.errors],
    }


SUBAGENT_MARK = "/agent/"  # joins a session's ID and its subagent's in the subagent's identity


def _hook_payload(payload_text: str, hook_name: str) -> dict[str, Any]:
    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError as error:
        raise InvalidArgument(f"the {hook_name} hook input is not JSON: {error}") from error
    if not isinstance(payload, dict):
        raise InvalidArgument(f"the {hook_name} hook input is a JSON object")
    return payload


def _named(payload: dict[str, Any], field_name: str, hook_name: str) -> str:
    value = payload.get(field_name)
    if not isinstance(value, str) or not value.strip() or "\n" in value:
        raise InvalidArgument(f"the {hook_name} hook input names no {field_name}")
    return value


def _continuing(payload: dict[str, Any], hook_name: str) -> bool:
    continuing = payload.get("stop_hook_active", False)
    if not isinstance(continuing, bool):
        raise InvalidArgument(f"the {hook_name} hook input's stop_hook_active is true or false")
    return continuing


def _agent_type(payload: dict[str, Any], hook_name: str) -> str:
    agent_type = payload.get("agent_type", "")
    if not isinstance(agent_type, str):
        raise InvalidArgument(f"the {hook_name} hook input's agent_type is a string")
    return agent_type


@dataclass(frozen=True)
class ClaudeCodeSubagent:
    identity: str  # what its own procedure runs carry (`subagent_identity`)
    agent_type: str  # the name of its agent definition; empty when the input names none

    @property
    def is_experiment_subject(self) -> bool:
        """A subject of an experiment, which the guard neither instructs nor holds (`guideline:stop-guard` § Subagents)."""
        return self.agent_type == EXPERIMENT_SUBJECT_AGENT


def _subagent(payload: dict[str, Any], hook_name: str) -> ClaudeCodeSubagent:
    identity = subagent_identity(_named(payload, "session_id", hook_name), _named(payload, "agent_id", hook_name))
    return ClaudeCodeSubagent(identity, _agent_type(payload, hook_name))


def subagent_identity(session_id: str, agent_id: str) -> str:
    """The identity a subagent records its procedure runs under, so the guard holds it, not its session, to them."""
    return f"{session_id}{SUBAGENT_MARK}{agent_id}"


def claude_code_stop_input(payload_text: str) -> tuple[str, bool]:
    """The session and whether it is already continuing because of a block, from a Stop hook's input."""
    payload = _hook_payload(payload_text, "Stop")
    return _named(payload, "session_id", "Stop"), _continuing(payload, "Stop")


def claude_code_subagent_stop_input(payload_text: str) -> tuple[ClaudeCodeSubagent, bool]:
    """The subagent and whether it is already continuing because of a block, from a SubagentStop hook's input."""
    payload = _hook_payload(payload_text, "SubagentStop")
    return _subagent(payload, "SubagentStop"), _continuing(payload, "SubagentStop")


def claude_code_subagent_start_input(payload_text: str) -> ClaudeCodeSubagent:
    """The subagent, from a SubagentStart hook's input."""
    return _subagent(_hook_payload(payload_text, "SubagentStart"), "SubagentStart")


def claude_code_subagent_start_output(identity: str) -> str:
    """What a subagent is told as it starts: the identity its own procedure runs carry."""
    context = (
        f"engine-stop-guard: you are a subagent, and your identity for procedure runs is {identity}. Start each procedure "
        f"run you carry out with `uv run --frozen engine-procedure start PROCEDURE --session-id {shlex.quote(identity)}` "
        "(not $CLAUDE_CODE_SESSION_ID, which names the session that started you); the stop guard then holds you, and only "
        "you, to its steps until each is recorded."
    )
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": context}})


def claude_code_stop_output(verdict: StopVerdict) -> str | None:
    """The hook's stdout: a block with its reason, a warning for the person, or nothing to let the session stop."""
    if verdict.decision == BLOCK:
        return json.dumps({"decision": "block", "reason": verdict.reason})
    if verdict.notice is not None:
        return json.dumps({"systemMessage": verdict.notice})
    return None
