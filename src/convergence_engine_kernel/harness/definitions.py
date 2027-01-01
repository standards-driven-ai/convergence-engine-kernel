"""Harness-neutral agent and skill definitions: plain data in YAML front matter, instructions in the Markdown body. Pure.

A repository keeps them in `.agent-definitions/agents/{slug}.md` and `.agent-definitions/skills/{name}.md`;
`engine-harness install` renders each into every harness it installs for (`harness/renderers.py`). The fields, and what
each harness makes of them, are in `guideline:harness-support` § Agent and Skill Definitions.

An agent definition is a document of the `agent_definition` kind (`document-kinds.yaml`): its header starts with its
identity, its slug is its file's name and the agent's name, and its body opens with its title as the H1, which the
instructions follow (decision:2026-12-22-agent-definitions-are-living-documents). A skill is not a governed document.
"""

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.harness.installations import HARNESSES
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.migrations.steps import OLDER_SHAPE_HINT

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
# The definition a session runs under when the harness names no agent: the session itself, never a subagent
# (guideline:harness-support § Agent and Skill Definitions).
MAIN_SESSION_DEFINITION = "engine-lead"
# The definition a subagent started with a one-off brief runs under: an identity, like the main session's.
DELEGATE_DEFINITION = "engine-delegate"
AGENT_DEFINITION_KIND = "agent_definition"
UUID_FIELD, SLUG_FIELD, TITLE_FIELD = "agent_definition_uuid", "agent_definition_slug", "title"
SCHEMA_VERSION_FIELD = "document_schema_version"
APPLIES_GUARDRAIL_FIELD = "applies_guardrail"
_AGENT_FIELDS = (
    UUID_FIELD,
    SLUG_FIELD,
    TITLE_FIELD,
    SCHEMA_VERSION_FIELD,
    "description",
    "model",
    "harness_models",
    "model_grade",
    "discipline",
    "lead_chooses_model",
    "identity",
    "tools",
    "shell_commands",
    APPLIES_GUARDRAIL_FIELD,
    "omits_instruction_files",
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
    identity: bool = False  # names a kind of agent, whose conduct is the repository's instructions and any brief it is given
    omits_instruction_files: bool = False  # starts without the repository's and the person's instruction files


@dataclass(frozen=True)
class SkillDefinition:
    name: str
    description: str
    instructions: str


def _front_matter_fields(text: str, allowed: tuple[str, ...], where: str) -> tuple[dict[str, Any], str]:
    split = split_front_matter(text)
    if split.front_matter_text is None:
        raise MalformedDocument(f"{where} has no front matter")
    parsed = parse_front_matter(split.front_matter_text)
    if parsed.fields is None:
        raise MalformedDocument(f"{where}: {parsed.error}")
    unknown = sorted(set(parsed.fields) - set(allowed))
    if unknown:
        hint = OLDER_SHAPE_HINT if "name" in unknown and allowed is _AGENT_FIELDS else ""
        raise MalformedDocument(f"{where}: unknown field(s) {', '.join(unknown)}; a definition holds {', '.join(allowed)};{hint}")
    if not isinstance(parsed.fields.get("description"), str) or not parsed.fields["description"].strip():
        raise MalformedDocument(f"{where}: description is a non-empty string")
    return parsed.fields, split.body


def _instructions(body: str, where: str) -> str:
    if not body.strip():
        raise MalformedDocument(f"{where} has no instructions")
    return body.strip() + "\n"


def _document_header(name: str, fields: dict[str, Any], body: str, where: str) -> str:
    """The instructions after the document's H1, once its identity is checked: UUID, slug (the file's name) and title."""
    if fields.get(SLUG_FIELD) != name or not _NAME.match(name):
        raise MalformedDocument(f"{where}: {SLUG_FIELD} is the file's name, lowercase words joined by hyphens")
    if uuid_version(fields.get(UUID_FIELD)) != 4:
        raise MalformedDocument(f"{where}: {UUID_FIELD} is a version 4 UUID minted by engine-document")
    title = fields.get(TITLE_FIELD)
    if not isinstance(title, str) or not title.strip() or "\n" in title:
        raise MalformedDocument(f"{where}: {TITLE_FIELD} is one line of text")
    if SCHEMA_VERSION_FIELD in fields and (
        not isinstance(fields[SCHEMA_VERSION_FIELD], int) or isinstance(fields[SCHEMA_VERSION_FIELD], bool)
    ):
        raise MalformedDocument(f"{where}: {SCHEMA_VERSION_FIELD} is a whole number")
    applies = fields.get(APPLIES_GUARDRAIL_FIELD)
    if APPLIES_GUARDRAIL_FIELD in fields and not isinstance(applies, dict):
        raise MalformedDocument(f"{where}: {APPLIES_GUARDRAIL_FIELD} is a reference object naming a guardrail at a version")
    lines = body.lstrip("\n").split("\n", 1)
    if lines[0].rstrip() != f"# {title}":
        raise MalformedDocument(f"{where}: the body opens with the title as its H1, `# {title}`, then the instructions")
    return lines[1] if len(lines) > 1 else ""


def _strings(value: Any, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value or not all(isinstance(item, str) and item.strip() for item in value):
        raise MalformedDocument(f"{where} is a non-empty list of strings")
    return tuple(value)


def parse_agent_definition(name: str, text: str) -> AgentDefinition:
    where = f"{AGENT_DEFINITIONS}/{name}.md"
    fields, body = _front_matter_fields(text, _AGENT_FIELDS, where)
    instructions = _instructions(_document_header(name, fields, body, where), where)
    model = fields.get("model")
    if model is not None and (not isinstance(model, str) or not model.strip()):
        raise MalformedDocument(f"{where}: model is a model ID")
    model_grade = fields.get("model_grade")
    if model_grade is not None and (not isinstance(model_grade, str) or not _NAME.match(model_grade)):
        raise MalformedDocument(f"{where}: model_grade is a capability grade (registry:capability-grades) or standard")
    if model is not None and model_grade is not None:
        raise MalformedDocument(f"{where}: an agent names a model or a capability grade, never both")
    discipline = fields.get("discipline")
    if discipline is not None and (model_grade is None or not isinstance(discipline, str) or not _NAME.match(discipline)):
        raise MalformedDocument(f"{where}: discipline is a discipline's slug, beside model_grade")
    lead_chooses = fields.get("lead_chooses_model", False)
    if not isinstance(lead_chooses, bool) or (lead_chooses and model_grade is None):
        raise MalformedDocument(f"{where}: lead_chooses_model is true or false, and true only beside model_grade")
    harness_models_raw = fields.get("harness_models", {})
    if not isinstance(harness_models_raw, dict) or not all(
        isinstance(harness, str) and isinstance(name, str) and name.strip() for harness, name in harness_models_raw.items()
    ):
        raise MalformedDocument(f"{where}: harness_models maps a harness to its own name for the model it runs this agent on")
    if set(harness_models_raw) - set(HARNESSES):
        raise MalformedDocument(f"{where}: harness_models names harnesses from {', '.join(HARNESSES)}")
    identity = fields.get("identity", False)
    if not isinstance(identity, bool) or (identity and ("tools" in fields or "shell_commands" in fields)):
        raise MalformedDocument(f"{where}: identity is true or false; an identity limits no tools or shell commands of its own")
    tools = _strings(fields["tools"], f"{where}: tools") if "tools" in fields else None
    if tools is not None and set(tools) - set(TOOLS):
        raise MalformedDocument(f"{where}: tools are some of {', '.join(TOOLS)}")
    shell_commands = _strings(fields["shell_commands"], f"{where}: shell_commands") if "shell_commands" in fields else None
    if shell_commands is not None and (tools is None or SHELL not in tools):
        raise MalformedDocument(f"{where}: shell_commands limits the shell, so tools must list {SHELL}")
    omits_instruction_files = fields.get("omits_instruction_files", False)
    if not isinstance(omits_instruction_files, bool):
        raise MalformedDocument(f"{where}: omits_instruction_files is true or false")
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
        identity,
        omits_instruction_files,
    )


def parse_skill_definition(name: str, text: str) -> SkillDefinition:
    where = f"{SKILL_DEFINITIONS}/{name}.md"
    fields, body = _front_matter_fields(text, _SKILL_FIELDS, where)
    if fields.get("name") != name or not _NAME.match(name):
        raise MalformedDocument(f"{where}: name is the file's name, lowercase words joined by hyphens")
    return SkillDefinition(name, fields["description"], _instructions(body, where))
