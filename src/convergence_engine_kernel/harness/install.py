"""Installing each harness's files: reading what is there, writing only what differs."""

import json
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.atomic_files import exclusive_lock, replace_atomically
from convergence_engine_kernel.configuration import read_configuration
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.harness.definitions import (
    AGENT_DEFINITIONS,
    DEFINITIONS_DIRECTORY,
    SHIPPED_DEFINITIONS,
    SKILL_DEFINITIONS,
    AgentDefinition,
    SkillDefinition,
    parse_agent_definition,
    parse_skill_definition,
)
from convergence_engine_kernel.harness.installations import (
    CLAUDE_CODE,
    OPENCODE_PLUGIN_TEMPLATE,
    HarnessConfig,
    claude_code_settings_path,
    harness_config_from,
    harness_directory,
    merged_claude_code_settings,
    opencode_plugin_path,
    settings_text,
)
from convergence_engine_kernel.harness.model_grades import (
    GRADE_FALLBACK_ORDER_KEY,
    MODEL_GRADES_KEY,
    STANDARD_GRADE_KEY,
    UNAVAILABLE_MODELS_KEY,
    GradeModels,
    ResolvedGrade,
    grade_pins_from,
    standard_grades_from,
    unavailable_models_from,
)
from convergence_engine_kernel.harness.renderers import (
    AGENTS,
    SKILL_FILE,
    SKILLS,
    Gap,
    Rendered,
    is_rendered,
    render_agent_files,
    render_skill,
)
from convergence_engine_kernel.kernel_data import kernel_data_root, read_kernel_file
from convergence_engine_kernel.markdown import table_values

CREATED = "created"
UPDATED = "updated"
UNCHANGED = "unchanged"
REMOVED = "removed"
# What `engine-review write-reviewers` wrote straight into `.claude/` before definitions were harness-neutral.
_EARLIER_GENERATED_MARKER = "<!-- Written by `engine-review write-reviewers`"


@dataclass(frozen=True)
class Installed:
    harness: str
    path: Path
    outcome: str  # CREATED, UPDATED, UNCHANGED or REMOVED


@dataclass(frozen=True)
class Installation:
    installed: list[Installed]
    gaps: list[Gap]  # definition fields a harness cannot carry; each rendered file names its own too
    fallbacks: list[ResolvedGrade]  # grades rendered on a less preferred model or grade; each rendered file names its own


def read_harness_config(root: Path) -> HarnessConfig:
    """The harness section's model names, through the settings' layers."""
    harness = read_configuration(root).section("harness")
    return harness_config_from({key: value for key, value in harness.items() if key == "models"})


def capability_grades() -> tuple[str, ...]:
    """registry:capability-grades, most capable first."""
    return tuple(table_values(split_front_matter(read_kernel_file("registries/capability-grades.md")).body))


def read_grade_models(root: Path) -> GradeModels:
    """The kernel's grade pins and standard grades with the repository's changes over them, the models the person's local
    files list unavailable, and the direction the group has a grade with nothing available fall (`harness.grade_fallback_order`)."""
    grades = capability_grades()
    settings = read_configuration(root)
    pins = settings.get(f"harness.{MODEL_GRADES_KEY}")
    standards = settings.get(f"harness.{STANDARD_GRADE_KEY}")
    unavailable: dict[str, frozenset[str]] = {}
    for source in settings.get(f"harness.{UNAVAILABLE_MODELS_KEY}").sources:
        if source.layer != "local":
            continue
        for harness, models in unavailable_models_from(source.value, f"{source.file}: {UNAVAILABLE_MODELS_KEY}").items():
            unavailable[harness] = unavailable.get(harness, frozenset()) | models
    return GradeModels(
        grade_pins_from(pins.value, f"harness.{MODEL_GRADES_KEY} ({pins.defined_in})", grades),
        standard_grades_from(standards.value, f"harness.{STANDARD_GRADE_KEY} ({standards.defined_in})", grades),
        unavailable,
        grades,
        str(settings.get(GRADE_FALLBACK_ORDER_KEY).value),
    )


@dataclass(frozen=True)
class Definitions:
    agents: list[AgentDefinition]
    skills: list[SkillDefinition]


def _definitions_in(directory: Path) -> Definitions:
    agents_directory, skills_directory = directory / AGENT_DEFINITIONS.name, directory / SKILL_DEFINITIONS.name
    agents = [parse_agent_definition(path.stem, path.read_text(encoding="utf-8")) for path in sorted(agents_directory.glob("*.md"))]
    skills = [parse_skill_definition(path.stem, path.read_text(encoding="utf-8")) for path in sorted(skills_directory.glob("*.md"))]
    return Definitions(agents, skills)


def read_definitions(root: Path) -> Definitions:
    """Every harness-neutral definition the repository runs, in name order: the kernel's shipped ones
    (`.kernel-agent-definitions/`, the consideration's among them), then the repository's own (`.agent-definitions/`), which
    replace a kernel definition of the same name."""
    kernel = _definitions_in(kernel_data_root() / SHIPPED_DEFINITIONS)
    own = _definitions_in(root / DEFINITIONS_DIRECTORY)
    agents = {agent.name: agent for agent in (*kernel.agents, *own.agents)}
    skills = {skill.name: skill for skill in (*kernel.skills, *own.skills)}
    return Definitions([agents[name] for name in sorted(agents)], [skills[name] for name in sorted(skills)])


def _write_if_different(path: Path, text: str) -> str:
    existing = path.read_text(encoding="utf-8") if path.is_file() else None
    if existing == text:
        return UNCHANGED
    replace_atomically(path, text)
    return CREATED if existing is None else UPDATED


def install_claude_code(path: Path) -> str:
    """Merge the kernel's hooks into Claude Code's settings at `path`; a file that is not a JSON object is left as it is."""
    with exclusive_lock(path.parent):
        current = {}
        if path.is_file():
            try:
                current = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as error:
                raise MalformedRecord(f"{path} is not JSON ({error}); fix it, then install again") from error
        return _write_if_different(path, settings_text(merged_claude_code_settings(current)))


def install_opencode(path: Path) -> str:
    """Copy the kernel's OpenCode plugin to `path`."""
    with exclusive_lock(path.parent):
        return _write_if_different(path, read_kernel_file(OPENCODE_PLUGIN_TEMPLATE.as_posix()))


def _rendered_files(directory: Path) -> list[Path]:
    candidates = [*sorted((directory / AGENTS).glob("*.md")), *sorted((directory / SKILLS).glob(f"*/{SKILL_FILE}"))]
    return [path for path in candidates if is_rendered(path.read_text(encoding="utf-8"))]


def _ours_to_replace(path: Path) -> bool:
    if not path.is_file():
        return True
    text = path.read_text(encoding="utf-8")
    return is_rendered(text) or _EARLIER_GENERATED_MARKER in text


def install_definitions(harness: str, directory: Path, rendered: list[Rendered]) -> list[Installed]:
    """Write each rendered definition under the harness's `directory`, and remove the files an earlier install rendered
    from definitions since deleted. A file it did not write is never touched; one in the way
    of a rendered file stops the install."""
    with exclusive_lock(directory):
        in_the_way = [str(directory / file.path) for file in rendered if not _ours_to_replace(directory / file.path)]
        if in_the_way:
            raise MalformedRecord(
                f"not written by engine-harness install, so left as they are: {', '.join(in_the_way)}; move them, then install again"
            )
        installed = [Installed(harness, directory / file.path, _write_if_different(directory / file.path, file.text)) for file in rendered]
        planned = {directory / file.path for file in rendered}
        for path in _rendered_files(directory):
            if path not in planned:
                path.unlink()
                if path.name == SKILL_FILE and not any(path.parent.iterdir()):
                    path.parent.rmdir()
                installed.append(Installed(harness, path, REMOVED))
        return installed


def rendered_definitions(
    harness: str, definitions: Definitions, config: HarnessConfig, grade_models: GradeModels | None = None
) -> list[Rendered]:
    agents = [file for agent in definitions.agents for file in render_agent_files(harness, agent, config.model_map, grade_models)]
    return agents + [render_skill(harness, skill) for skill in definitions.skills]


def install(root: Path, harnesses: list[str]) -> Installation:
    """Everything each harness needs in the repository at `root`, and nowhere else: its hooks or plugin, and every
    harness-neutral definition rendered for it."""
    config = read_harness_config(root)
    definitions = read_definitions(root)
    grade_models = read_grade_models(root) if any(agent.model_grade for agent in definitions.agents) else None
    installed: list[Installed] = []
    gaps: list[Gap] = []
    fallbacks: list[ResolvedGrade] = []
    for harness in harnesses:
        if harness == CLAUDE_CODE:
            path = claude_code_settings_path(root)
            installed.append(Installed(harness, path, install_claude_code(path)))
        else:
            path = opencode_plugin_path(root)
            installed.append(Installed(harness, path, install_opencode(path)))
        rendered = rendered_definitions(harness, definitions, config, grade_models)
        gaps += [gap for file in rendered for gap in file.gaps]
        fallbacks += list(dict.fromkeys(file.resolved_grade for file in rendered if file.resolved_grade and file.resolved_grade.fell_back))
        installed += install_definitions(harness, harness_directory(harness, root), rendered)
    return Installation(installed, gaps, fallbacks)
