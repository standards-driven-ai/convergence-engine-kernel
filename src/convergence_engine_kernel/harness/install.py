"""Installing each harness's files: reading what is there, writing only what differs."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.atomic_files import exclusive_lock, replace_atomically
from convergence_engine_kernel.errors import KernelError, MalformedRecord
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.group_configuration.reading import read_group_settings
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
    CONFIG_FILE,
    LOCAL_CONFIG_FILE,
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
    KERNEL_PINS_FILE,
    MODEL_GRADES_KEY,
    STANDARD_GRADE_KEY,
    UNAVAILABLE_MODELS_KEY,
    GradeModels,
    GradePins,
    ResolvedGrade,
    grade_pins_from,
    merged_pins,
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
    main_session_gaps,
    render_agent_files,
    render_skill,
)
from convergence_engine_kernel.kernel_data import kernel_data_root, read_kernel_file
from convergence_engine_kernel.markdown import table_values
from convergence_engine_kernel.review.git import main_checkout
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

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


def _read_yaml(path: Path, name: str) -> Any:
    try:
        return load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else None
    except YAMLError as error:
        raise MalformedRecord(f"{name} does not parse: {str(error).splitlines()[0]}") from error


def read_harness_config(root: Path) -> HarnessConfig:
    return harness_config_from(_read_yaml(root / CONFIG_FILE, CONFIG_FILE))


def _local_config_paths(root: Path) -> list[Path]:
    """The person's local files: the main checkout's, then a worktree's own, which adds to it."""
    try:
        checkout = main_checkout(root)
    except KernelError:  # not a git repository: only its own file
        checkout = root
    directories = dict.fromkeys(directory.resolve() for directory in (checkout, root))
    return [directory / LOCAL_CONFIG_FILE for directory in directories]


def capability_grades() -> tuple[str, ...]:
    """registry:capability-grades, most capable first."""
    return tuple(table_values(split_front_matter(read_kernel_file("registries/capability-grades.md")).body))


def read_grade_models(root: Path) -> GradeModels:
    """The kernel's grade pins and standard grades with the repository's replacements, the models its person lists
    unavailable, and the direction the group has a grade with nothing available fall (`advanced.grade_fallback_order`)."""
    grades = capability_grades()
    pins, standards = _pins_and_standard_grades(root, grades)
    unavailable: dict[str, frozenset[str]] = {}
    for path in _local_config_paths(root):
        local = _read_yaml(path, LOCAL_CONFIG_FILE)
        if local is None:
            continue
        if not isinstance(local, dict) or set(local) - {UNAVAILABLE_MODELS_KEY}:
            raise MalformedRecord(f"{path} holds {UNAVAILABLE_MODELS_KEY} only")
        for harness, models in unavailable_models_from(
            local.get(UNAVAILABLE_MODELS_KEY), f"{LOCAL_CONFIG_FILE}: {UNAVAILABLE_MODELS_KEY}"
        ).items():
            unavailable[harness] = unavailable.get(harness, frozenset()) | models
    fallback_order = read_group_settings(root).configuration.setting(GRADE_FALLBACK_ORDER_KEY).value
    return GradeModels(pins, standards, unavailable, grades, str(fallback_order))


def _pins_and_standard_grades(root: Path, grades: tuple[str, ...]) -> tuple[GradePins, dict[str, str]]:
    """The kernel's grade pins and standard grades, with the repository's replacements from its `.engine-harness.yaml`."""
    kernel_raw = load_yaml(read_kernel_file(KERNEL_PINS_FILE))
    if not isinstance(kernel_raw, dict) or set(kernel_raw) != {STANDARD_GRADE_KEY, MODEL_GRADES_KEY}:
        raise MalformedRecord(f"the kernel's {KERNEL_PINS_FILE} holds {STANDARD_GRADE_KEY} and {MODEL_GRADES_KEY} only")
    kernel = grade_pins_from(kernel_raw[MODEL_GRADES_KEY], f"{KERNEL_PINS_FILE}: {MODEL_GRADES_KEY}", grades)
    standards = standard_grades_from(kernel_raw[STANDARD_GRADE_KEY], f"{KERNEL_PINS_FILE}: {STANDARD_GRADE_KEY}", grades)
    repository_raw = _read_yaml(root / CONFIG_FILE, CONFIG_FILE)
    repository_raw = repository_raw if isinstance(repository_raw, dict) else {}
    repository = grade_pins_from(repository_raw.get(MODEL_GRADES_KEY), f"{CONFIG_FILE}: {MODEL_GRADES_KEY}", grades)
    standards |= standard_grades_from(repository_raw.get(STANDARD_GRADE_KEY), f"{CONFIG_FILE}: {STANDARD_GRADE_KEY}", grades)
    return merged_pins(kernel, repository), standards


def pinned_model_ids(root: Path) -> frozenset[str]:
    """Every model ID the pins in force list, for any discipline, harness and grade: the kernel's `model-grades.yaml` with
    the repository's replacements (guideline:model-pinning). A record names the model that made it from these."""
    pins, _ = _pins_and_standard_grades(root, capability_grades())
    return frozenset(
        model for by_harness in pins.values() for by_grade in by_harness.values() for models in by_grade.values() for model in models
    )


def kernel_pinned_model_ids() -> frozenset[str]:
    """Every model the kernel's own `model-grades.yaml` pins: the models it has tested (guideline:model-pinning § Known
    Models)."""
    raw = load_yaml(read_kernel_file(KERNEL_PINS_FILE))
    pins = grade_pins_from(
        raw[MODEL_GRADES_KEY] if isinstance(raw, dict) else None, f"{KERNEL_PINS_FILE}: {MODEL_GRADES_KEY}", capability_grades()
    )
    return frozenset(
        model for by_harness in pins.values() for by_grade in by_harness.values() for models in by_grade.values() for model in models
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
        gaps += [gap for agent in definitions.agents for gap in main_session_gaps(harness, agent)]
        fallbacks += list(dict.fromkeys(file.resolved_grade for file in rendered if file.resolved_grade and file.resolved_grade.fell_back))
        installed += install_definitions(harness, harness_directory(harness, root), rendered)
    return Installation(installed, gaps, fallbacks)
