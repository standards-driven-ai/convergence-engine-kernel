"""Harness-neutral agent and skill definitions: plain data in YAML front matter, instructions in the Markdown body. Pure.

A repository keeps them in `.agent-definitions/agents/{name}.md` and `.agent-definitions/skills/{name}.md`;
`engine-harness install` renders each into every harness it installs for (`harness/renderers.py`). The fields, and what
each harness makes of them, are in `guideline:harness-support` § Agent and Skill Definitions.
"""

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.harness.installations import HARNESSES

DEFINITIONS_DIRECTORY = PurePosixPath(".agent-definitions")
# The kernel's own definitions, shipped to every repository that pins it (the consideration's agents among them).
SHIPPED_DEFINITIONS = PurePosixPath(".kernel-agent-definitions")
# The shipped definition an experiment starts its subjects by; the stop guard's hooks leave such a subagent alone.
EXPERIMENT_SUBJECT_AGENT = "experiment-subject"
AGENT_DEFINITIONS = DEFINITIONS_DIRECTORY / "agents"
SKILL_DEFINITIONS = DEFINITIONS_DIRECTORY / "skills"
# What an agent may be given, in the kernel's own words; each harness maps them to its own tools.
READ, GLOB, GREP, SHELL, EDIT, WEB_FETCH, WEB_SEARCH = "read", "glob", "grep", "shell", "edit", "web-fetch", "web-search"
TOOLS = (READ, GLOB, GREP, SHELL, EDIT, WEB_FETCH, WEB_SEARCH)
# A name both harnesses accept as an ID and as a file or directory name.
_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_AGENT_FIELDS = (
    "name",
    "description",
    "model",
    "harness_models",
    "model_grade",
    "discipline",
    "lead_chooses_model",
    "tools",
    "shell_commands",
    "omits_project_instructions",
)
_SKILL_FIELDS = ("name", "description")


@dataclass(frozen=True)
class AgentDefinition:
    name: str
    description: str
    model: str | None  # the kernel's model ID; None leaves the choice to the harness, or to model_grade
    tools: tuple[str, ...] | None  # None gives the agent whatever the harness gives by default
    shell_commands: tuple[str, ...] | None  # the only shell commands it may run; None, any; `*` ends a prefix
    instructions: str
    model_grade: str | None = None  # a capability grade or `standard`, resolved per harness at install; never with model
    discipline: str | None = None  # whose grade pins and standard grade apply; None, the `default` discipline's
    lead_chooses_model: bool = False  # also render one copy per further model the grade offers, for the lead to choose
    harness_models: tuple[tuple[str, str], ...] = ()  # (harness, the harness's own model name): overrides model there
    omits_project_instructions: bool = False  # starts without the repository's and the person's instruction files


@dataclass(frozen=True)
class SkillDefinition:
    name: str
    description: str
    instructions: str


def _fields(name: str, text: str, allowed: tuple[str, ...], where: str) -> tuple[dict[str, Any], str]:
    split = split_front_matter(text)
    if split.front_matter_text is None:
        raise MalformedRecord(f"{where} has no front matter")
    parsed = parse_front_matter(split.front_matter_text)
    if parsed.fields is None:
        raise MalformedRecord(f"{where}: {parsed.error}")
    unknown = sorted(set(parsed.fields) - set(allowed))
    if unknown:
        raise MalformedRecord(f"{where}: unknown field(s) {', '.join(unknown)}; a definition holds {', '.join(allowed)}")
    if parsed.fields.get("name") != name or not _NAME.match(name):
        raise MalformedRecord(f"{where}: name is the file's name, lowercase words joined by hyphens")
    if not isinstance(parsed.fields.get("description"), str) or not parsed.fields["description"].strip():
        raise MalformedRecord(f"{where}: description is a non-empty string")
    if not split.body.strip():
        raise MalformedRecord(f"{where} has no instructions")
    return parsed.fields, split.body.strip() + "\n"


def _strings(value: Any, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value or not all(isinstance(item, str) and item.strip() for item in value):
        raise MalformedRecord(f"{where} is a non-empty list of strings")
    return tuple(value)


def parse_agent_definition(name: str, text: str) -> AgentDefinition:
    where = f"{AGENT_DEFINITIONS}/{name}.md"
    fields, instructions = _fields(name, text, _AGENT_FIELDS, where)
    model = fields.get("model")
    if model is not None and (not isinstance(model, str) or not model.strip()):
        raise MalformedRecord(f"{where}: model is a model ID")
    model_grade = fields.get("model_grade")
    if model_grade is not None and (not isinstance(model_grade, str) or not _NAME.match(model_grade)):
        raise MalformedRecord(f"{where}: model_grade is a capability grade (registry:capability-grades) or standard")
    if model is not None and model_grade is not None:
        raise MalformedRecord(f"{where}: an agent names a model or a capability grade, never both")
    discipline = fields.get("discipline")
    if discipline is not None and (model_grade is None or not isinstance(discipline, str) or not _NAME.match(discipline)):
        raise MalformedRecord(f"{where}: discipline is a discipline's slug, beside model_grade")
    lead_chooses = fields.get("lead_chooses_model", False)
    if not isinstance(lead_chooses, bool) or (lead_chooses and model_grade is None):
        raise MalformedRecord(f"{where}: lead_chooses_model is true or false, and true only beside model_grade")
    harness_models_raw = fields.get("harness_models", {})
    if not isinstance(harness_models_raw, dict) or not all(
        isinstance(harness, str) and isinstance(name, str) and name.strip() for harness, name in harness_models_raw.items()
    ):
        raise MalformedRecord(f"{where}: harness_models maps a harness to its own name for the model it runs this agent on")
    if set(harness_models_raw) - set(HARNESSES):
        raise MalformedRecord(f"{where}: harness_models names harnesses from {', '.join(HARNESSES)}")
    tools = _strings(fields["tools"], f"{where}: tools") if "tools" in fields else None
    if tools is not None and set(tools) - set(TOOLS):
        raise MalformedRecord(f"{where}: tools are some of {', '.join(TOOLS)}")
    shell_commands = _strings(fields["shell_commands"], f"{where}: shell_commands") if "shell_commands" in fields else None
    if shell_commands is not None and (tools is None or SHELL not in tools):
        raise MalformedRecord(f"{where}: shell_commands limits the shell, so tools must list {SHELL}")
    omits_project_instructions = fields.get("omits_project_instructions", False)
    if not isinstance(omits_project_instructions, bool):
        raise MalformedRecord(f"{where}: omits_project_instructions is true or false")
    return AgentDefinition(
        name,
        fields["description"],
        model,
        tools,
        shell_commands,
        instructions,
        model_grade,
        discipline,
        lead_chooses,
        tuple(sorted(harness_models_raw.items())),
        omits_project_instructions,
    )


def parse_skill_definition(name: str, text: str) -> SkillDefinition:
    fields, instructions = _fields(name, text, _SKILL_FIELDS, f"{SKILL_DEFINITIONS}/{name}.md")
    return SkillDefinition(name, fields["description"], instructions)
