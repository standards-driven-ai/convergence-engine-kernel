"""Rendering harness-neutral definitions into each harness's own files. Pure.

- Claude Code: an agent is `agents/{name}.md` with `name`, `description`, `tools` (an allowlist), `model` and
  `omitClaudeMd` (starts it without the person's, the project's and the local CLAUDE.md files); a skill is
  `skills/{name}/SKILL.md` with `name` and `description` (code.claude.com/docs/en/sub-agents § Frontmatter reference,
  code.claude.com/docs/en/skills § Frontmatter reference and § Choose where skills load; read 2026-12-05;
  `omitClaudeMd` read 2026-12-18).
- OpenCode: an agent is `agents/{name}.md`, its ID the path, with `description`, `mode: subagent`, `model` as
  `provider/model` and `permissions`, ordered rules of which the last match wins; a skill is `skills/{name}/SKILL.md`
  with `name` and `description` (OpenCode v2.4.4 docs `services/site/src/docs/content/agents.mdx`, `skills.mdx` and
  `permissions.mdx`, source `packages/core/src/config/plugin/agent.ts`, `packages/schema/src/config/agent.ts`; read
  2026-12-05).

The main session's definition (`engine-lead`, `MAIN_SESSION_DEFINITION`) is the session itself, never a subagent, so it is
never rendered as a subagent file:

- OpenCode: it is rendered as a primary agent, `mode: primary`, which "Runs as the main agent for a session", where a
  subagent "Runs only in a child session through the `subagent` tool" (opencode.ai/docs/agents § Modes, read 2026-12-23).
  It is rendered with an empty body. A non-empty body replaces the provider's base prompt (opencode.ai/docs/agents
  § Options, System, read 2026-12-28); the docs do not say what an empty one does, and OpenCode's source keeps the base
  prompt for an empty one (`packages/core/src/session/model-request.ts`, `agent.system ? agent.system :
  SessionSystemPrompt.make(…)`, at commit aaf4475, read 2026-12-28). The project's instructions (`AGENTS.md`, or
  `CLAUDE.md` where a directory has none) are added either way (same docs page; opencode.ai/docs/rules § Scope; read
  2026-12-28), so the session keeps OpenCode's own prompt and takes the repository's instructions.
- Claude Code: it is rendered nowhere, and returned as a gap. Claude Code reads an agent file in `agents/` both as a
  subagent and, with `--agent` or the `agent` setting, as the main session (code.claude.com/docs/en/sub-agents § Run the
  whole session as a subagent, read 2026-12-23), so no file there is the main session's alone; and every subagent loads
  the project's instructions, `CLAUDE.md` and `.claude/rules/` among them (sub-agents § What loads at startup;
  code.claude.com/docs/en/memory § Organize rules with `.claude/rules/`, read 2026-12-23), so rendering it there would
  hand the lead's instructions to every subagent. The repository's own `CLAUDE.md` carries the session's instructions.

Any other identity (`identity: true`, such as `engine-delegate`) names a kind of agent a harness starts from its own
general agent with a brief, never from a file, so it is rendered nowhere in either harness; it is no gap, since nothing it
holds is meant for the harness.

A field a harness cannot carry is never dropped silently: the renderer returns it as a gap, and the rendered file names
it in a comment. Each path is relative to the harness's directory (`.claude`, `.opencode`, or the person's own).
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import yaml_quoted
from convergence_engine_kernel.harness.definitions import (
    AGENT_DEFINITIONS,
    EDIT,
    GLOB,
    GREP,
    MAIN_SESSION_DEFINITION,
    READ,
    SHELL,
    SKILL_DEFINITIONS,
    WEB_FETCH,
    WEB_SEARCH,
    AgentDefinition,
    SkillDefinition,
)
from convergence_engine_kernel.harness.installations import CLAUDE_CODE, OPENCODE
from convergence_engine_kernel.harness.model_grades import DEFAULT_DISCIPLINE, GradeModels, ResolvedGrade

RENDERED_MARKER = "# Rendered by `engine-harness install`"
AGENTS = PurePosixPath("agents")
SKILLS = PurePosixPath("skills")
SKILL_FILE = "SKILL.md"
_CLAUDE_CODE_TOOLS = {
    READ: ("Read",),
    GLOB: ("Glob",),
    GREP: ("Grep",),
    SHELL: ("Bash",),
    EDIT: ("Edit", "Write"),
    WEB_FETCH: ("WebFetch",),
    WEB_SEARCH: ("WebSearch",),
}
_OPENCODE_ACTIONS = {
    READ: "read",
    GLOB: "glob",
    GREP: "grep",
    SHELL: "shell",
    EDIT: "edit",
    WEB_FETCH: "webfetch",
    WEB_SEARCH: "websearch",
}
# Claude Code's subagent `model` takes an alias or a full model ID (sub-agents § Choose a model, read 2026-12-05).
_CLAUDE_CODE_ALIASES = ("sonnet", "opus", "haiku", "fable", "inherit")
_CLAUDE_MODEL_PREFIX = "claude-"
_OPENCODE_ANTHROPIC_PROVIDER = "anthropic"
OPENCODE_PRIMARY_MODE, OPENCODE_SUBAGENT_MODE = "primary", "subagent"
MAIN_SESSION_GAP_FIELD = "the main session's definition"
_CLAUDE_CODE_MAIN_SESSION_NOTE = (
    "Claude Code reads every agent file as a subagent, and every subagent loads the project's instructions, so it is "
    "rendered nowhere; the repository's CLAUDE.md carries the session's instructions (code.claude.com/docs/en/sub-agents "
    "§ Run the whole session as a subagent and § What loads at startup, read 2026-12-23)."
)


@dataclass(frozen=True)
class Gap:
    harness: str
    definition: str  # its path under the repository, such as `.agent-definitions/agents/guard-x.md`
    field: str
    note: str  # what the harness does instead


@dataclass(frozen=True)
class Rendered:
    path: PurePosixPath  # relative to the harness's directory
    text: str
    gaps: tuple[Gap, ...]
    resolved_grade: ResolvedGrade | None = None  # set when the agent names a capability grade


def harness_model(harness: str, model: str, model_map: Mapping[str, Mapping[str, str]]) -> str:
    """The name `harness` knows `model` by: the repository's map first, else the harness's rule for Claude model IDs."""
    mapped = model_map.get(harness, {}).get(model)
    if mapped is not None:
        return mapped
    if harness == CLAUDE_CODE and (model.startswith(_CLAUDE_MODEL_PREFIX) or model in _CLAUDE_CODE_ALIASES):
        return model
    if harness == OPENCODE and model.startswith(_CLAUDE_MODEL_PREFIX):
        return f"{_OPENCODE_ANTHROPIC_PROVIDER}/{model}"
    raise MalformedDocument(f"{harness} has no name for the model `{model}`; map it under models.{harness} in .engine-harness.yaml")


def _front_matter(source: PurePosixPath, gaps: tuple[Gap, ...], fields: list[str], resolved: ResolvedGrade | None = None) -> str:
    comments = [f"{RENDERED_MARKER} from {source}; change that and install again, never this file."]
    comments += [f"# Not carried by {gap.harness}: {gap.field}. {gap.note}" for gap in gaps]
    comments += [f"# Capability grade {resolved.describe()}"] if resolved is not None else []
    return "\n".join(["---", *comments, *fields, "---", ""])


def _resolved_grade(harness: str, definition: AgentDefinition, grade_models: GradeModels | None) -> ResolvedGrade | None:
    if definition.model_grade is None or dict(definition.harness_models).get(harness) is not None:
        return None
    if grade_models is None:
        raise MalformedDocument(f"{AGENT_DEFINITIONS}/{definition.name}.md names a capability grade, and no grades are pinned")
    return grade_models.resolve(harness, definition.model_grade, definition.discipline or DEFAULT_DISCIPLINE)


def _model_line(harness: str, definition: AgentDefinition, model_map: Mapping[str, Mapping[str, str]], chosen: str | None) -> list[str]:
    """The harness's own name wins; then the model chosen from a grade; then the definition's model, mapped."""
    own = dict(definition.harness_models).get(harness)
    if own is not None:
        return [f"model: {own}"]
    if chosen is not None:
        return [f"model: {chosen}"]
    if definition.model is not None:
        return [f"model: {harness_model(harness, definition.model, model_map)}"]
    return []


def _claude_code_agent(definition: AgentDefinition, name: str, model_lines: list[str], resolved: ResolvedGrade | None) -> Rendered:
    source = AGENT_DEFINITIONS / f"{definition.name}.md"
    fields = [f"name: {name}", f"description: {yaml_quoted(definition.description)}"]
    if definition.tools is not None:
        fields.append("tools: " + ", ".join(tool for each in definition.tools for tool in _CLAUDE_CODE_TOOLS[each]))
    fields += model_lines
    if definition.omits_instruction_files:
        fields.append("omitClaudeMd: true")
    gaps: tuple[Gap, ...] = ()
    if definition.shell_commands is not None:
        note = (
            "An agent's tools name whole tools, so Bash is given whole; only its instructions limit the commands "
            "(code.claude.com/docs/en/sub-agents § Restrict which tools a subagent can use, read 2026-12-05)."
        )
        gaps = (Gap(CLAUDE_CODE, str(source), "shell_commands", note),)
    text = _front_matter(source, gaps, fields, resolved) + "\n" + definition.instructions
    return Rendered(AGENTS / f"{name}.md", text, gaps, resolved)


def _permission(action: str, resource: str, effect: str) -> str:
    return f"  - {{action: {yaml_quoted(action)}, resource: {yaml_quoted(resource)}, effect: {effect}}}"


def _opencode_agent(definition: AgentDefinition, name: str, model_lines: list[str], resolved: ResolvedGrade | None) -> Rendered:
    source = AGENT_DEFINITIONS / f"{definition.name}.md"
    mode = OPENCODE_PRIMARY_MODE if is_main_session(definition) else OPENCODE_SUBAGENT_MODE
    fields = [f"description: {yaml_quoted(definition.description)}", f"mode: {mode}", *model_lines]
    if definition.tools is not None:
        rules = [_permission("*", "*", "deny")]
        for tool in definition.tools:
            commands = definition.shell_commands if tool == SHELL and definition.shell_commands is not None else ("*",)
            rules += [_permission(_OPENCODE_ACTIONS[tool], command, "allow") for command in commands]
        fields += ["permissions:", *rules]
    gaps: tuple[Gap, ...] = ()
    if definition.omits_instruction_files:
        note = (
            "OpenCode adds project instructions to every agent's system prompt and documents no field to leave them "
            "out (opencode.ai/docs/agents § System, read 2026-12-18)."
        )
        gaps = (Gap(OPENCODE, str(source), "omits_instruction_files", note),)
    front_matter = _front_matter(source, gaps, fields, resolved)
    # An empty body keeps OpenCode's base prompt for the main session; any body would replace it.
    text = front_matter if mode == OPENCODE_PRIMARY_MODE else front_matter + "\n" + definition.instructions
    return Rendered(AGENTS / f"{name}.md", text, gaps, resolved)


def model_slug(model: str) -> str:
    """A model's name as words joined by hyphens, for the name of the copy that runs on it."""
    return re.sub(r"[^a-z0-9]+", "-", model.lower()).strip("-")


def is_main_session(definition: AgentDefinition) -> bool:
    return definition.name == MAIN_SESSION_DEFINITION


def main_session_gaps(harness: str, definition: AgentDefinition) -> tuple[Gap, ...]:
    """The main session's definition where `harness` renders it nowhere: Claude Code."""
    if not is_main_session(definition) or harness != CLAUDE_CODE:
        return ()
    return (Gap(CLAUDE_CODE, str(AGENT_DEFINITIONS / f"{definition.name}.md"), MAIN_SESSION_GAP_FIELD, _CLAUDE_CODE_MAIN_SESSION_NOTE),)


def render_agent_files(
    harness: str, definition: AgentDefinition, model_map: Mapping[str, Mapping[str, str]], grade_models: GradeModels | None = None
) -> list[Rendered]:
    """`definition` as `harness` reads it. A capability grade resolves through `grade_models` to its first available
    model, and the rendered file names the grade, its models and any fallback. When the lead chooses the model, one
    more copy, `{name}-{model}`, is rendered for each further model the grade offers. The main session's definition is
    never a subagent: OpenCode's primary agent, and nothing for Claude Code (`main_session_gaps`)."""
    if harness == CLAUDE_CODE:
        render = _claude_code_agent
    elif harness == OPENCODE:
        render = _opencode_agent
    else:
        raise MalformedDocument(f"no renderer for the harness `{harness}`")
    if is_main_session(definition) and harness == CLAUDE_CODE:
        return []
    if definition.identity and not is_main_session(definition):
        return []
    resolved = _resolved_grade(harness, definition, grade_models)
    chosen = resolved.model if resolved is not None else None
    files = [render(definition, definition.name, _model_line(harness, definition, model_map, chosen), resolved)]
    if resolved is not None and definition.lead_chooses_model and not is_main_session(definition):
        files += [
            render(definition, f"{definition.name}-{model_slug(model)}", [f"model: {model}"], resolved) for model in resolved.models[1:]
        ]
    return files


def render_agent(
    harness: str, definition: AgentDefinition, model_map: Mapping[str, Mapping[str, str]], grade_models: GradeModels | None = None
) -> Rendered:
    """The agent's own file, on its grade's default model when it names one; refused where the harness renders it nowhere."""
    files = render_agent_files(harness, definition, model_map, grade_models)
    if not files:
        reason = (
            "an identity a harness starts from its own general agent"
            if definition.identity and not is_main_session(definition)
            else MAIN_SESSION_GAP_FIELD
        )
        raise MalformedDocument(f"{harness} renders {AGENT_DEFINITIONS}/{definition.name}.md nowhere: {reason}")
    return files[0]


def render_skill(harness: str, definition: SkillDefinition) -> Rendered:
    """Both harnesses read the same skill file, each from its own directory."""
    if harness not in (CLAUDE_CODE, OPENCODE):
        raise MalformedDocument(f"no renderer for the harness `{harness}`")
    source = SKILL_DEFINITIONS / f"{definition.name}.md"
    fields = [f"name: {definition.name}", f"description: {yaml_quoted(definition.description)}"]
    return Rendered(SKILLS / definition.name / SKILL_FILE, _front_matter(source, (), fields) + "\n" + definition.instructions, ())


def is_rendered(text: str) -> bool:
    return text.startswith(f"---\n{RENDERED_MARKER}")
