"""What made a record: `recorded_by`, written by every creator of an Assumption, a Change, an objection and a backlog item
(`artifact-types/registry.md` § What Made a Record; decision:2026-12-22-a-record-names-what-made-it).

Two forms, exactly one:

- made by an agent: `{engine_uuid, agent_definition: {record_kind: agent_definition, record_uuid, record_title, version},
  model}`. The agent's name and model come from the harness, through `ENGINE_AGENT_NAME` and `ENGINE_AGENT_MODEL`, never
  from the agent's own arguments; an empty name is a plain main session, which `agent-definition:engine-lead` describes.
  The definition is cited at the version citing it now gives, and the model must be one the repository's pins list
  (`guideline:model-pinning`).
- made by a member: `{engine_uuid, member_uuid}`, from `--member-uuid`, which is refused while the harness says an agent
  is running the command.

`engine_uuid` names the engine that recorded the record, and is left out where none did.
"""

import os
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter, yaml_quoted
from convergence_engine_kernel.harness.definitions import AGENT_DEFINITION_KIND, AGENT_DEFINITIONS, SHIPPED_DEFINITIONS
from convergence_engine_kernel.harness.renderers import model_slug
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.record_kinds import ENGINE_IDENTITY_FILE
from convergence_engine_kernel.versions.version_form import parsed_version
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

RECORDED_BY_FIELD = "recorded_by"
ENGINE_UUID_KEY, AGENT_DEFINITION_KEY, MODEL_KEY, MEMBER_UUID_KEY = "engine_uuid", "agent_definition", "model", "member_uuid"
AGENT_FORM_KEYS = frozenset({AGENT_DEFINITION_KEY, MODEL_KEY})
MEMBER_FORM_KEYS = frozenset({MEMBER_UUID_KEY})
# Set by the harness for each command an agent runs (guideline:harness-support § What Made a Record).
AGENT_NAME_VARIABLE = "ENGINE_AGENT_NAME"
AGENT_MODEL_VARIABLE = "ENGINE_AGENT_MODEL"
# The definition a plain main session runs under: the harness names no agent there.
MAIN_SESSION_DEFINITION = "engine-lead"
ENGINE_UUID_VERSION = 4
NOT_SUPPLIED = (
    f"an agent-made record takes its agent and model from the harness, which sets {AGENT_NAME_VARIABLE} (empty in a main "
    f"session) and {AGENT_MODEL_VARIABLE} for each command it runs (guideline:harness-support § What Made a Record); a "
    "member records with --member-uuid"
)


@dataclass(frozen=True)
class DefinitionCitation:
    record_uuid: str
    record_title: str
    version: str


@dataclass(frozen=True)
class MadeByAgent:
    engine_uuid: str | None
    agent_definition: DefinitionCitation
    model: str


@dataclass(frozen=True)
class MadeByMember:
    engine_uuid: str | None
    member_uuid: str


type RecordedBy = MadeByAgent | MadeByMember


def recorded_by_value(recorded_by: RecordedBy) -> str:
    """The field's value, a one-line flow mapping with the engine first. Pure."""
    pairs = [f"{ENGINE_UUID_KEY}: {recorded_by.engine_uuid}"] if recorded_by.engine_uuid is not None else []
    if isinstance(recorded_by, MadeByMember):
        pairs.append(f"{MEMBER_UUID_KEY}: {recorded_by.member_uuid}")
    else:
        cited = recorded_by.agent_definition
        pairs.append(
            f"{AGENT_DEFINITION_KEY}: {{record_kind: {AGENT_DEFINITION_KIND}, record_uuid: {cited.record_uuid}, "
            f"record_title: {yaml_quoted(cited.record_title)}, version: {cited.version}}}"
        )
        pairs.append(f"{MODEL_KEY}: {recorded_by.model}")
    return f"{{{', '.join(pairs)}}}"


def recorded_by_problems(
    value: Any,
    pinned_models: frozenset[str] | None,
    reference_problem: Callable[[Any], str | None],
    definition_title: Callable[[str], str | None],
) -> list[str]:
    """What is wrong with a `recorded_by` value, each as a phrase; empty when it is one of the two forms, well formed.
    `reference_problem` checks a reference object's shape; `definition_title` gives the title of the agent definition
    with a UUID, or None where none is known; `pinned_models` is None where the pins cannot be read, which their own check
    reports. Pure."""
    if not isinstance(value, Mapping):
        return ["recorded_by is a mapping: the engine, and an agent definition and its model, or a member"]
    keys = set(value) - {ENGINE_UUID_KEY}
    if keys not in (AGENT_FORM_KEYS, MEMBER_FORM_KEYS):
        return [
            f"recorded_by holds {ENGINE_UUID_KEY} (where an engine recorded it) and either {AGENT_DEFINITION_KEY} and "
            f"{MODEL_KEY} (made by an agent) or {MEMBER_UUID_KEY} (made by a member); "
            f"it holds {', '.join(sorted(map(str, value))) or 'nothing'}"
        ]
    problems = []
    if ENGINE_UUID_KEY in value and uuid_version(value[ENGINE_UUID_KEY]) != ENGINE_UUID_VERSION:
        problems.append(f"recorded_by.{ENGINE_UUID_KEY} is the recording engine's version 4 UUID")
    if keys == MEMBER_FORM_KEYS:
        if uuid_version(value[MEMBER_UUID_KEY]) != 4:
            problems.append(f"recorded_by.{MEMBER_UUID_KEY} is the member's version 4 UUID")
        return problems
    return problems + _agent_form_problems(value, pinned_models, reference_problem, definition_title)


def _agent_form_problems(
    value: Mapping[str, Any],
    pinned_models: frozenset[str] | None,
    reference_problem: Callable[[Any], str | None],
    definition_title: Callable[[str], str | None],
) -> list[str]:
    problems = []
    cited = value[AGENT_DEFINITION_KEY]
    problem = reference_problem(cited)
    if problem is not None:
        problems.append(f"recorded_by.{AGENT_DEFINITION_KEY}, a reference object, {problem}")
    elif cited["record_kind"] != AGENT_DEFINITION_KIND:
        problems.append(f"recorded_by.{AGENT_DEFINITION_KEY} names an {AGENT_DEFINITION_KIND}")
    elif parsed_version(cited.get("version")) is None:
        problems.append(f"recorded_by.{AGENT_DEFINITION_KEY} names the definition's version the agent ran under (v{{n}} or v{{n}}+{{tag}})")
    else:
        title = definition_title(cited["record_uuid"])
        if title is None:
            problems.append(f"recorded_by.{AGENT_DEFINITION_KEY} names no agent definition here or in the pinned kernel")
        elif title != cited["record_title"]:
            problems.append(f"recorded_by.{AGENT_DEFINITION_KEY}'s record_title is the definition's title, `{title}`")
    model = value[MODEL_KEY]
    if pinned_models is not None and model not in pinned_models:
        listed = ", ".join(sorted(pinned_models))
        problems.append(f"recorded_by.{MODEL_KEY} `{model}` is not a model ID the pins list (guideline:model-pinning): {listed}")
    return problems


# ---------- reading what the harness and the repository supply ----------


@dataclass(frozen=True)
class HarnessAgent:
    """What the harness says about the agent running a command: its name (empty in a main session) and its model."""

    name: str
    model: str


def harness_agent(environment: Mapping[str, str]) -> HarnessAgent | None:
    """The agent the harness names, or None where it names none: a person's own shell, or a harness that does not set
    the variables. Pure."""
    name, model = environment.get(AGENT_NAME_VARIABLE), environment.get(AGENT_MODEL_VARIABLE)
    if name is None or model is None or not model.strip():
        return None
    return HarnessAgent(name.strip(), model.strip())


def repository_engine_uuid(root: Path) -> str | None:
    """The engine whose repository this is, from its identity file; None outside an engine."""
    path = root / ENGINE_IDENTITY_FILE
    try:
        identity = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else None
    except YAMLError:
        return None
    engine_uuid = identity.get("engine_uuid") if isinstance(identity, dict) else None
    return engine_uuid if isinstance(engine_uuid, str) else None


@dataclass(frozen=True)
class DefinitionRecord:
    slug: str
    record_uuid: str
    title: str


def definition_records(root: Path) -> dict[str, DefinitionRecord]:
    """Every agent definition the repository runs, by slug: the kernel's shipped ones, then the repository's own, which
    replace a kernel one of the same slug (as `engine-harness install` reads them)."""
    found: dict[str, DefinitionRecord] = {}
    for directory in (kernel_data_root() / SHIPPED_DEFINITIONS / AGENT_DEFINITIONS.name, root / AGENT_DEFINITIONS):
        for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
            front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
            fields = parse_front_matter(front_matter).fields if front_matter is not None else None
            uuid, title = (fields or {}).get("agent_definition_uuid"), (fields or {}).get("title")
            if isinstance(uuid, str) and isinstance(title, str):
                found[path.stem] = DefinitionRecord(path.stem, uuid, title)
    return found


def definition_for(agent_name: str, model: str, definitions: Mapping[str, DefinitionRecord]) -> DefinitionRecord:
    """The definition an agent the harness names runs under: an empty name is the main session's; a copy rendered for a
    further model of a grade, `{slug}-{model}`, is its definition's. Pure."""
    name = agent_name or MAIN_SESSION_DEFINITION
    if name in definitions:
        return definitions[name]
    suffix = f"-{model_slug(model)}"
    if name.endswith(suffix) and name.removesuffix(suffix) in definitions:
        return definitions[name.removesuffix(suffix)]
    raise InvalidArgument(
        f"the harness names the agent `{name}`, and no agent definition here or in the pinned kernel has that slug: an agent "
        "that records is started by its agent definition (guideline:harness-support § What Made a Record)"
    )


def resolve_recorded_by(
    environment: Mapping[str, str],
    member_uuid: str | None,
    engine_uuid: str | None,
    definitions: Mapping[str, DefinitionRecord],
    pinned_models: Iterable[str],
    version_of: Callable[[str], str],
) -> RecordedBy:
    """What made the record being created: the member `--member-uuid` names, or the agent the harness names, failing
    closed when neither is given. Pure but for `version_of`."""
    agent = harness_agent(environment)
    if engine_uuid is not None and uuid_version(engine_uuid) != ENGINE_UUID_VERSION:
        raise InvalidArgument("--engine-uuid is the recording engine's version 4 UUID")
    if member_uuid is not None:
        if agent is not None:
            raise InvalidArgument(
                f"--member-uuid records a member's own record, and the harness says an agent is running this command "
                f"({AGENT_MODEL_VARIABLE} is set): an agent's record names the agent"
            )
        if uuid_version(member_uuid) != 4:
            raise InvalidArgument(f"--member-uuid {member_uuid} is not a member's version 4 UUID")
        return MadeByMember(engine_uuid, member_uuid)
    if agent is None:
        raise InvalidArgument(NOT_SUPPLIED)
    pinned = frozenset(pinned_models)
    if agent.model not in pinned:
        raise InvalidArgument(
            f"{AGENT_MODEL_VARIABLE} is `{agent.model}`, not a model ID the pins list (guideline:model-pinning): "
            f"{', '.join(sorted(pinned))}"
        )
    definition = definition_for(agent.name, agent.model, definitions)
    return MadeByAgent(
        engine_uuid, DefinitionCitation(definition.record_uuid, definition.title, version_of(definition.record_uuid)), agent.model
    )


def recorded_by_from_harness(root: Path, member_uuid: str | None, engine_uuid: str | None) -> RecordedBy:
    """`resolve_recorded_by` with what this process and repository supply: the environment, the definitions, the pins and
    the version index; the engine defaults to the repository's own."""
    from convergence_engine_kernel.harness.install import pinned_model_ids  # the harness reads the record kinds
    from convergence_engine_kernel.versions.numbering import versions_to_cite

    environment = dict(os.environ)
    needs_agent = member_uuid is None and harness_agent(environment) is not None
    return resolve_recorded_by(
        environment,
        member_uuid,
        engine_uuid if engine_uuid is not None else repository_engine_uuid(root),
        definition_records(root) if needs_agent else {},
        pinned_model_ids(root) if needs_agent else (),
        versions_to_cite(root) if needs_agent else (lambda record_uuid: ""),
    )
