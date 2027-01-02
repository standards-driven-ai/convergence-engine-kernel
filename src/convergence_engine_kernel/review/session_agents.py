"""Work the review tools hand to the session's own subagents; nothing here runs a model headless.

A tool writes each agent's whole task to a file and prints one launch line per agent: the agent to launch, the prompt
to launch it with, and the file the session saves the agent's answer to. The prompt names only the task file, so an
agent is given nothing the tool did not put there: a blind reader's task holds only the reviewed diff. Where a blind reader
is rendered for OpenCode, a `headless` line also gives the shell command that runs it there on its pinned model.
"""

import shlex
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.harness.installations import OPENCODE, harness_directory
from convergence_engine_kernel.harness.renderers import AGENTS
from convergence_engine_kernel.review.reviewers import AGENTS_DIRECTORY
from convergence_engine_kernel.tool_commands import runnable
from convergence_engine_kernel.versions.change_records import front_matter_fields

# Project config off drops the project's AGENTS.md; the config directory brings back only the rendered agents; Claude Code
# compatibility off drops every CLAUDE.md (guideline:harness-support note 13, verified with OpenCode v2.4.4).
_OPENCODE_BLIND_ENVIRONMENT = ("OPENCODE_DISABLE_PROJECT_CONFIG=1", "OPENCODE_DISABLE_CLAUDE_CODE=1")


@dataclass(frozen=True)
class AgentTask:
    agent_name: str
    task_path: Path
    answer_path: Path


def launch_prompt(task_path: Path) -> str:
    """The whole prompt an agent is launched with: its task file, and nothing about the change beyond it."""
    return f"Read {task_path}: it holds your whole task. Read no other file in that directory."


def launch_line(task: AgentTask) -> str:
    return "\t".join(("launch", task.agent_name, launch_prompt(task.task_path), str(task.answer_path)))


def require_agent_definitions(root: Path, agent_names: Iterable[str]) -> None:
    """Every named agent has a generated definition, so the session can launch it."""
    missing = [name for name in agent_names if not (root / AGENTS_DIRECTORY / f"{name}.md").is_file()]
    if missing:
        raise MalformedDocument(f"no agent definition for {', '.join(missing)}; run `{runnable('engine-review write-reviewers')}`")


def opencode_reader_model(root: Path, agent_name: str) -> str | None:
    """The model the agent's rendered OpenCode definition pins, or None when it is not rendered for OpenCode."""
    path = harness_directory(OPENCODE, root) / AGENTS / f"{agent_name}.md"
    if not path.is_file():
        return None
    model = (front_matter_fields(path.read_text(encoding="utf-8")) or {}).get("model")
    return model if isinstance(model, str) and model.strip() else None


def opencode_headless_command(root: Path, task: AgentTask, model: str) -> str:
    """Runs a blind reader headless on OpenCode: the model named explicitly, since OpenCode falls back to another model
    when an agent's own is unavailable but refuses an unavailable `--model`; a private server, so it starts with this
    environment; the answer on stdout, saved where the launch line says."""
    environment = (*_OPENCODE_BLIND_ENVIRONMENT, f"OPENCODE_CONFIG_DIR={shlex.quote(str(harness_directory(OPENCODE, root)))}")
    run = ("opencode", "run", "--standalone", "--archived", "--agent", task.agent_name, "--model", model, launch_prompt(task.task_path))
    return f"cd {shlex.quote(str(root))} && {' '.join(environment)} {shlex.join(run)} > {shlex.quote(str(task.answer_path))}"


def opencode_headless_line(root: Path, task: AgentTask) -> str | None:
    model = opencode_reader_model(root, task.agent_name)
    if model is None:
        return None
    return "\t".join(("headless", task.agent_name, OPENCODE, opencode_headless_command(root, task, model)))
