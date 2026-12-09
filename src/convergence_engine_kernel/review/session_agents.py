"""Work the review tools hand to the session's own subagents; nothing here runs a model headless.

A tool writes each agent's whole task to a file and prints one launch line per agent: the agent to launch, the prompt
to launch it with, and the file the session saves the agent's answer to. The prompt names only the task file, so an
agent is given nothing the tool did not put there: a blind reader's task holds only the reviewed diff.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.review.reviewers import AGENTS_DIRECTORY
from convergence_engine_kernel.tool_commands import runnable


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
        raise MalformedRecord(f"no agent definition for {', '.join(missing)}; run `{runnable('engine-review write-reviewers')}`")
