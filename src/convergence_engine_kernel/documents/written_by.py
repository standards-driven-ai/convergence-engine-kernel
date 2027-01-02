"""What made a document: `written_by`, written by every creator of an Assumption, a Change, an objection and a backlog item
(`artifact-types/registry.md` § What Made a Document; decision:2026-12-22-a-document-names-what-made-it, as revised by
decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model).

Three forms, exactly one, each with `engine_uuid` where an engine wrote it:

- made by an agent: `{engine_uuid, agent_definition, model, harness, effort}`, and `brief` for a delegate where the
  repository records it, or `attested_in` where a member's attestation, not the harness, supplied the values (a
  backfill). The agent's name and model come from `ENGINE_AGENT_NAME` and `ENGINE_AGENT_MODEL`, the harness from its own
  marker (`CLAUDECODE`, `OPENCODE`), the effort from Claude Code's `CLAUDE_EFFORT` or OpenCode's `#variant`.
- made by a member: `{engine_uuid, member_uuid}`, from `--member-uuid`, only where no harness marker is set.
- not known: `{engine_uuid, not_known_because}`, written only by migration, for a document nobody can say what made.
"""

import hashlib
import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.document_kinds import ENGINE_IDENTITY_FILE
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter, yaml_quoted
from convergence_engine_kernel.harness.definitions import (
    AGENT_DEFINITION_KIND,
    AGENT_DEFINITIONS,
    DELEGATE_DEFINITION,
    SHIPPED_DEFINITIONS,
)
from convergence_engine_kernel.harness.installations import CLAUDE_CODE, HARNESSES, OPENCODE, detected_harnesses
from convergence_engine_kernel.harness.known_models import KnownModels, normalised_model
from convergence_engine_kernel.harness.renderers import model_slug
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.versions.version_form import parsed_version
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

WRITTEN_BY_FIELD = "written_by"
ENGINE_UUID_KEY, AGENT_DEFINITION_KEY, MODEL_KEY, MEMBER_UUID_KEY = "engine_uuid", "agent_definition", "model", "member_uuid"
HARNESS_KEY, EFFORT_KEY, BRIEF_KEY, ATTESTED_IN_KEY = "harness", "effort", "brief", "attested_in"
NOT_KNOWN_KEY = "not_known_because"
PURPOSE_KEY, SHA256_KEY = "purpose", "sha256"
AGENT_FORM_KEYS = frozenset({AGENT_DEFINITION_KEY, MODEL_KEY, HARNESS_KEY, EFFORT_KEY})
AGENT_FORM_OPTIONAL_KEYS = frozenset({BRIEF_KEY, ATTESTED_IN_KEY})
MEMBER_FORM_KEYS = frozenset({MEMBER_UUID_KEY})
NOT_KNOWN_FORM_KEYS = frozenset({NOT_KNOWN_KEY})
# Why nothing can say what made a document; both name a past period, so no new document fits them.
PREDATES_FIELD = "predates-field"  # made before the kind had `written_by`
PREDATES_NAMED_AGENTS = "predates-named-agents"  # made while an empty agent name stood for the main session
NOT_KNOWN_REASONS = (PREDATES_FIELD, PREDATES_NAMED_AGENTS)
# The effort a harness reported, or one of two explicit values, never an absence (decision:2026-12-19).
EFFORT_NOT_REPORTED = "not-reported"  # the harness reported none: Claude Code sets CLAUDE_EFFORT only for a model with effort
EFFORT_NOT_KNOWN = "not-known"  # a backfill: nobody knows the effort it ran at
_EFFORT = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
ATTESTATION_KIND = "attestation"
# An attestation states one or more groups: each the agent form the documents it applies to take, and either the documents'
# UUIDs or `remaining`, every document of the four kinds no other group lists (artifact-types/registry.md § What Made a Document).
STATES_WRITTEN_BY_FIELD = "states_written_by"
APPLIES_TO_KEY = "applies_to"
REMAINING_DOCUMENTS = "remaining"
# Set by the person or agent running the command (guideline:harness-support § What Made a Document).
AGENT_NAME_VARIABLE = "ENGINE_AGENT_NAME"
AGENT_MODEL_VARIABLE = "ENGINE_AGENT_MODEL"
# Set by Claude Code in each Bash command to the effort level setting (code.claude.com, "Environment variables" § Variables,
# `CLAUDE_EFFORT`, https://code.claude.com/docs/en/env-vars, read 2026-12-28).
CLAUDE_CODE_EFFORT_VARIABLE = "CLAUDE_EFFORT"
ENGINE_UUID_VERSION = 4
# Where a delegate's full brief is stored, once per digest, as `{sha256}.yaml` holding `brief: |`.
BRIEFS_DIRECTORY = "briefs"
BRIEF_FILE_KEY = "brief"
# What the repository records of a delegate's brief (registry:configuration-keys, `advanced.recording.delegate_brief`).
BRIEF_OFF, BRIEF_PURPOSE, BRIEF_FULL = "off", "purpose-summary", "full-brief"
BRIEF_RECORDINGS = (BRIEF_OFF, BRIEF_PURPOSE, BRIEF_FULL)


@dataclass(frozen=True)
class DefinitionCitation:
    document_uuid: str
    document_title: str
    version: str


@dataclass(frozen=True)
class AttestationCitation:
    document_uuid: str
    document_title: str


@dataclass(frozen=True)
class BriefRecorded:
    purpose: str | None = None  # under purpose-summary
    sha256: str | None = None  # under full-brief: the digest of the stored brief


@dataclass(frozen=True)
class MadeByAgent:
    engine_uuid: str | None
    agent_definition: DefinitionCitation
    model: str
    harness: str
    effort: str
    brief: BriefRecorded | None = None
    attested_in: AttestationCitation | None = None


@dataclass(frozen=True)
class MadeByMember:
    engine_uuid: str | None
    member_uuid: str


@dataclass(frozen=True)
class MakerNotKnown:
    engine_uuid: str | None
    reason: str


type WrittenBy = MadeByAgent | MadeByMember | MakerNotKnown


def reference_flow(kind: str, document_uuid: str, title: str, version: str | None = None) -> str:
    tail = f", version: {version}" if version is not None else ""
    return f"{{document_kind: {kind}, document_uuid: {document_uuid}, document_title: {yaml_quoted(title)}{tail}}}"


def written_by_value(written_by: WrittenBy) -> str:
    """The field's value, a one-line flow mapping with the engine first. Pure."""
    pairs = [f"{ENGINE_UUID_KEY}: {written_by.engine_uuid}"] if written_by.engine_uuid is not None else []
    if isinstance(written_by, MadeByMember):
        pairs.append(f"{MEMBER_UUID_KEY}: {written_by.member_uuid}")
    elif isinstance(written_by, MakerNotKnown):
        pairs.append(f"{NOT_KNOWN_KEY}: {written_by.reason}")
    else:
        cited = written_by.agent_definition
        pairs.append(
            f"{AGENT_DEFINITION_KEY}: {reference_flow(AGENT_DEFINITION_KIND, cited.document_uuid, cited.document_title, cited.version)}"
        )
        pairs += [f"{MODEL_KEY}: {written_by.model}", f"{HARNESS_KEY}: {written_by.harness}", f"{EFFORT_KEY}: {written_by.effort}"]
        brief = written_by.brief
        if brief is not None:
            inner = f"{PURPOSE_KEY}: {yaml_quoted(brief.purpose)}" if brief.purpose is not None else f"{SHA256_KEY}: {brief.sha256}"
            pairs.append(f"{BRIEF_KEY}: {{{inner}}}")
        if written_by.attested_in is not None:
            attested = written_by.attested_in
            pairs.append(f"{ATTESTED_IN_KEY}: {reference_flow(ATTESTATION_KIND, attested.document_uuid, attested.document_title)}")
    return f"{{{', '.join(pairs)}}}"


# ---------- checking a value (lint) ----------


@dataclass(frozen=True)
class WrittenByContext:
    """What a check of `written_by` reads beyond the value: the known models (None where the list cannot be read, which
    its own check reports); whether only tested models count (an official repository); the shape check for reference
    objects; the title of an agent definition and of an attestation by UUID (None where none is known); and whether a
    brief with a digest is stored where it should be (always true in an official repository, whose briefs a member keeps
    in their own workspace)."""

    known: KnownModels | None
    tested_required: bool
    reference_problem: Callable[[Any], str | None]
    definition_title: Callable[[str], str | None]
    attestation_title: Callable[[str], str | None]
    brief_stored: Callable[[str], bool]


def written_by_problems(value: Any, context: WrittenByContext) -> list[str]:
    """What is wrong with a `written_by` value, each as a phrase; empty when it is one of the three forms, well formed.
    Pure, but for what `context` reads."""
    if not isinstance(value, Mapping):
        return ["written_by is a mapping: an agent's form, a member's, or why what made it is not known"]
    keys = set(value) - {ENGINE_UUID_KEY}
    is_agent = AGENT_FORM_KEYS <= keys <= AGENT_FORM_KEYS | AGENT_FORM_OPTIONAL_KEYS
    if not is_agent and keys not in (MEMBER_FORM_KEYS, NOT_KNOWN_FORM_KEYS):
        return [
            f"written_by holds {ENGINE_UUID_KEY} (where an engine wrote it) and one of: {AGENT_DEFINITION_KEY}, {MODEL_KEY}, "
            f"{HARNESS_KEY} and {EFFORT_KEY}, with {BRIEF_KEY} or {ATTESTED_IN_KEY} where they apply (made by an agent); "
            f"{MEMBER_UUID_KEY} (made by a member); or {NOT_KNOWN_KEY} (not known); "
            f"it holds {', '.join(sorted(map(str, value))) or 'nothing'}"
        ]
    problems = []
    if ENGINE_UUID_KEY in value and uuid_version(value[ENGINE_UUID_KEY]) != ENGINE_UUID_VERSION:
        problems.append(f"written_by.{ENGINE_UUID_KEY} is the writing engine's version 4 UUID")
    if keys == MEMBER_FORM_KEYS:
        if uuid_version(value[MEMBER_UUID_KEY]) != 4:
            problems.append(f"written_by.{MEMBER_UUID_KEY} is the member's version 4 UUID")
        return problems
    if keys == NOT_KNOWN_FORM_KEYS:
        if value[NOT_KNOWN_KEY] not in NOT_KNOWN_REASONS:
            problems.append(f"written_by.{NOT_KNOWN_KEY} is one of {', '.join(NOT_KNOWN_REASONS)}")
        return problems
    return problems + _agent_form_problems(value, context)


def _definition_problem(cited: Any, context: WrittenByContext) -> str | None:
    problem = context.reference_problem(cited)
    if problem is not None:
        return f"written_by.{AGENT_DEFINITION_KEY}, a reference object, {problem}"
    if cited["document_kind"] != AGENT_DEFINITION_KIND:
        return f"written_by.{AGENT_DEFINITION_KEY} names an {AGENT_DEFINITION_KIND}"
    if parsed_version(cited.get("version")) is None:
        return f"written_by.{AGENT_DEFINITION_KEY} names the definition's version the agent ran under (v{{n}} or v{{n}}+{{tag}})"
    title = context.definition_title(cited["document_uuid"])
    if title is None:
        return f"written_by.{AGENT_DEFINITION_KEY} names no agent definition here or in the pinned kernel"
    if title != cited["document_title"]:
        return f"written_by.{AGENT_DEFINITION_KEY}'s document_title is the definition's title, `{title}`"
    return None


def _model_problem(model: Any, context: WrittenByContext) -> str | None:
    known = context.known
    if known is None:
        return None
    if model not in known.all:
        listed = ", ".join(sorted(known.all))
        return f"written_by.{MODEL_KEY} `{model}` is not a known model (guideline:model-pinning § Known Models): {listed}"
    if context.tested_required and model not in known.tested:
        return (
            f"written_by.{MODEL_KEY} `{model}` is known but untested, and an official repository's documents name tested models "
            "only, or a model the same branch gives tested_since"
        )
    return None


def _brief_problem(brief: Any, context: WrittenByContext) -> str | None:
    if not isinstance(brief, Mapping) or set(brief) not in ({PURPOSE_KEY}, {SHA256_KEY}):
        return f"written_by.{BRIEF_KEY} holds {PURPOSE_KEY}, a line of text, or {SHA256_KEY}, the stored brief's digest"
    if PURPOSE_KEY in brief:
        purpose = brief[PURPOSE_KEY]
        return (
            None
            if isinstance(purpose, str) and purpose.strip() and "\n" not in purpose
            else f"written_by.{BRIEF_KEY}.{PURPOSE_KEY} is one line of text"
        )
    digest = brief[SHA256_KEY]
    if not isinstance(digest, str) or _SHA256.match(digest) is None:
        return f"written_by.{BRIEF_KEY}.{SHA256_KEY} is 64 lowercase hex digits"
    if not context.brief_stored(digest):
        return f"written_by.{BRIEF_KEY}.{SHA256_KEY} names no brief stored in {BRIEFS_DIRECTORY}/{digest}.yaml"
    return None


def _attestation_problem(attested: Any, context: WrittenByContext) -> str | None:
    problem = context.reference_problem(attested)
    if problem is not None:
        return f"written_by.{ATTESTED_IN_KEY}, a reference object, {problem}"
    if attested["document_kind"] != ATTESTATION_KIND:
        return f"written_by.{ATTESTED_IN_KEY} names an {ATTESTATION_KIND}"
    title = context.attestation_title(attested["document_uuid"])
    if title is None:
        return f"written_by.{ATTESTED_IN_KEY} names no attestation in this repository"
    if title != attested["document_title"]:
        return f"written_by.{ATTESTED_IN_KEY}'s document_title is the attestation's title, `{title}`"
    return None


def _agent_form_problems(value: Mapping[str, Any], context: WrittenByContext) -> list[str]:
    problems = [
        _definition_problem(value[AGENT_DEFINITION_KEY], context),
        _model_problem(value[MODEL_KEY], context),
        None if value[HARNESS_KEY] in HARNESSES else f"written_by.{HARNESS_KEY} is one of {', '.join(HARNESSES)}",
    ]
    effort = value[EFFORT_KEY]
    if not isinstance(effort, str) or _EFFORT.match(effort) is None:
        problems.append(
            f"written_by.{EFFORT_KEY} is the effort the harness reported, `{EFFORT_NOT_REPORTED}`, or `{EFFORT_NOT_KNOWN}` on a backfill"
        )
    elif effort == EFFORT_NOT_KNOWN and ATTESTED_IN_KEY not in value:
        problems.append(f"written_by.{EFFORT_KEY} is `{EFFORT_NOT_KNOWN}` only on a backfill, which names {ATTESTED_IN_KEY}")
    if BRIEF_KEY in value:
        problems.append(_brief_problem(value[BRIEF_KEY], context))
    if ATTESTED_IN_KEY in value:
        problems.append(_attestation_problem(value[ATTESTED_IN_KEY], context))
    return [problem for problem in problems if problem is not None]


# ---------- an attestation's groups ----------


@dataclass(frozen=True)
class AttestedGroup:
    document_uuids: tuple[str, ...] | None  # None: every document no other group lists (`remaining`)
    written_by: Mapping[str, Any]


def attested_groups(value: Any) -> tuple[tuple[AttestedGroup, ...], list[str]]:
    """An attestation's `states_written_by` read as its groups, with what is wrong with its shape; the groups are empty
    when anything is. Each group is `{applies_to, written_by}`: `applies_to` a list of document UUIDs, or `remaining` in
    at most one group; `written_by` an agent form without `attested_in`, which the attestation supplies. No document is
    listed twice. Pure: whether each agent form is well formed is `written_by_problems`'s."""
    shape = (
        f"{STATES_WRITTEN_BY_FIELD} is a list of groups, each {{{APPLIES_TO_KEY}: [document UUIDs] or {REMAINING_DOCUMENTS}, "
        f"{WRITTEN_BY_FIELD}: an agent form}}"
    )
    if not isinstance(value, list) or not value:
        return (), [shape]
    groups: list[AttestedGroup] = []
    problems: list[str] = []
    listed: set[str] = set()
    for entry in value:
        if not isinstance(entry, Mapping) or set(entry) != {APPLIES_TO_KEY, WRITTEN_BY_FIELD}:
            return (), [shape]
        applies_to, stated = entry[APPLIES_TO_KEY], entry[WRITTEN_BY_FIELD]
        if not isinstance(stated, Mapping) or AGENT_DEFINITION_KEY not in stated or ATTESTED_IN_KEY in stated:
            problems.append(f"each group's {WRITTEN_BY_FIELD} is an agent form, without {ATTESTED_IN_KEY}")
            continue
        if applies_to == REMAINING_DOCUMENTS:
            groups.append(AttestedGroup(None, stated))
            continue
        if not isinstance(applies_to, list) or not applies_to or any(uuid_version(item) is None for item in applies_to):
            problems.append(f"{APPLIES_TO_KEY} is a non-empty list of document UUIDs, or {REMAINING_DOCUMENTS}")
            continue
        twice = sorted(listed & set(applies_to))
        if twice:
            problems.append(f"each document is in one group: {', '.join(twice)} in more than one")
        listed |= set(applies_to)
        groups.append(AttestedGroup(tuple(applies_to), stated))
    if sum(group.document_uuids is None for group in groups) > 1:
        problems.append(f"at most one group applies to the {REMAINING_DOCUMENTS} documents")
    return (tuple(groups), problems) if not problems else ((), problems)


# ---------- reading what the harness and the repository supply ----------


@dataclass(frozen=True)
class HarnessAgent:
    """What the environment says about the agent running a command: the harness whose marker is set, the agent's name, the
    model as the harness reports it, and the effort the harness reported."""

    harness: str
    name: str
    model: str
    effort: str


def _harness_of(environment: Mapping[str, str]) -> str | None:
    harnesses = detected_harnesses(environment)
    if len(harnesses) > 1:
        raise InvalidArgument(f"more than one harness marks this shell ({', '.join(harnesses)}): run the command from one harness")
    return harnesses[0] if harnesses else None


def harness_agent(environment: Mapping[str, str]) -> HarnessAgent | None:
    """The agent a harness's shell names, or None in a person's own shell (no marker set). Inside a harness the agent's
    name is required in full and the model must be set: an empty or unset name is refused, so no agent is recorded as
    the main session by default. Pure."""
    harness = _harness_of(environment)
    if harness is None:
        return None
    name, model = environment.get(AGENT_NAME_VARIABLE), environment.get(AGENT_MODEL_VARIABLE)
    if name is None:
        raise InvalidArgument(
            f"{harness} runs this command and {AGENT_NAME_VARIABLE} is unset: an agent's document names its agent definition "
            f"(the main session names engine-lead, a subagent given a brief engine-delegate)"
        )
    if not name.strip():
        raise InvalidArgument(
            f"{AGENT_NAME_VARIABLE} is empty: the main session names engine-lead in full, a subagent given a brief engine-delegate"
        )
    if model is None or not model.strip():
        raise InvalidArgument(f"{harness} runs this command and {AGENT_MODEL_VARIABLE} is unset: an agent's document names its model")
    normalised = normalised_model(harness, model)
    if harness == CLAUDE_CODE:
        effort = environment.get(CLAUDE_CODE_EFFORT_VARIABLE, "").strip() or EFFORT_NOT_REPORTED
    else:
        effort = normalised.effort or EFFORT_NOT_REPORTED
    return HarnessAgent(harness, name.strip(), normalised.model, effort)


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
class DefinitionDocument:
    slug: str
    document_uuid: str
    title: str


def definition_documents(root: Path) -> dict[str, DefinitionDocument]:
    """Every agent definition the repository runs, by slug: the kernel's shipped ones, then the repository's own, which
    replace a kernel one of the same slug (as `engine-harness install` reads them)."""
    found: dict[str, DefinitionDocument] = {}
    for directory in (kernel_data_root() / SHIPPED_DEFINITIONS / AGENT_DEFINITIONS.name, root / AGENT_DEFINITIONS):
        for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
            front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
            fields = parse_front_matter(front_matter).fields if front_matter is not None else None
            uuid, title = (fields or {}).get("agent_definition_uuid"), (fields or {}).get("title")
            if isinstance(uuid, str) and isinstance(title, str):
                found[path.stem] = DefinitionDocument(path.stem, uuid, title)
    return found


def definition_for(agent_name: str, model: str, definitions: Mapping[str, DefinitionDocument]) -> DefinitionDocument:
    """The definition an agent runs under: its slug, or a copy rendered for a further model of a grade, `{slug}-{model}`.
    Pure."""
    if agent_name in definitions:
        return definitions[agent_name]
    suffix = f"-{model_slug(model)}"
    if agent_name.endswith(suffix) and agent_name.removesuffix(suffix) in definitions:
        return definitions[agent_name.removesuffix(suffix)]
    raise InvalidArgument(
        f"{AGENT_NAME_VARIABLE} names `{agent_name}`, and no agent definition here or in the pinned kernel has that slug: an "
        "agent that records runs as engine-lead, engine-delegate or a recorded definition (guideline:harness-support § What "
        "Made a Document)"
    )


@dataclass(frozen=True)
class BriefGiven:
    """What a delegate gave of its brief: a one-line purpose, the brief's full text, or neither."""

    purpose: str | None = None
    text: str | None = None


def brief_sha256(text: str) -> str:
    """The digest a brief is stored and cited by: SHA-256 of its text, normalised to end in one newline. Pure."""
    return hashlib.sha256(normalised_brief(text).encode("utf-8")).hexdigest()


def normalised_brief(text: str) -> str:
    return text.strip("\n") + "\n"


def brief_recorded(definition: DefinitionDocument, given: BriefGiven, recording: str) -> BriefRecorded | None:
    """What the document holds of a delegate's brief under the repository's setting, failing closed where the setting asks
    for what was not given, or something is given that the setting or the definition does not record. Pure."""
    if given.purpose is None and given.text is None:
        if definition.slug == DELEGATE_DEFINITION and recording != BRIEF_OFF:
            needed = "--purpose" if recording == BRIEF_PURPOSE else "--brief-file"
            raise InvalidArgument(f"this repository records a delegate's brief ({recording}): give {needed}")
        return None
    if definition.slug != DELEGATE_DEFINITION:
        raise InvalidArgument(
            f"--purpose and --brief-file are a delegate's: the agent runs under `{definition.slug}`, whose text is its brief"
        )
    if recording == BRIEF_OFF:
        raise InvalidArgument("this repository records no delegate's brief: leave out --purpose and --brief-file")
    if recording == BRIEF_PURPOSE:
        if given.purpose is None or not given.purpose.strip() or "\n" in given.purpose:
            raise InvalidArgument(f"this repository records a delegate's purpose ({BRIEF_PURPOSE}): give --purpose, one line")
        return BriefRecorded(purpose=given.purpose.strip())
    if given.text is None or not given.text.strip():
        raise InvalidArgument(f"this repository records a delegate's full brief ({BRIEF_FULL}): give --brief-file")
    return BriefRecorded(sha256=brief_sha256(given.text))


@dataclass(frozen=True)
class RecordingContext:
    """What the repository supplies to a creator: its engine, its definitions, the known models, whether only tested
    models count, what it records of a delegate's brief, and the version a citation of a definition gives now."""

    engine_uuid: str | None
    definitions: Mapping[str, DefinitionDocument]
    known: KnownModels
    tested_required: bool
    brief_recording: str
    version_of: Callable[[str], str]


def resolve_written_by(
    environment: Mapping[str, str],
    member_uuid: str | None,
    given: BriefGiven,
    context: Callable[[], RecordingContext],
    engine_uuid: str | None,
) -> WrittenBy:
    """What made the document being created. A member's form only where no harness marks the shell; an agent's form only
    where one does, with the agent named in full and a known model (tested in an official repository). Pure but for
    `context`, read only for an agent."""
    if engine_uuid is not None and uuid_version(engine_uuid) != ENGINE_UUID_VERSION:
        raise InvalidArgument("--engine-uuid is the writing engine's version 4 UUID")
    if member_uuid is not None:
        harness = _harness_of(environment)
        if harness is not None:
            raise InvalidArgument(
                f"--member-uuid records a member's own document, and {harness} runs this command: an agent's document names the "
                "agent; a member records from their own terminal, outside a harness"
            )
        if uuid_version(member_uuid) != 4:
            raise InvalidArgument(f"--member-uuid {member_uuid} is not a member's version 4 UUID")
        if given != BriefGiven():
            raise InvalidArgument("--purpose and --brief-file are a delegate's, never a member's")
        return MadeByMember(engine_uuid, member_uuid)
    agent = harness_agent(environment)
    if agent is None:
        if environment.get(AGENT_NAME_VARIABLE) is not None or environment.get(AGENT_MODEL_VARIABLE) is not None:
            raise InvalidArgument(
                f"{AGENT_NAME_VARIABLE} or {AGENT_MODEL_VARIABLE} is set and no harness marks this shell "
                f"({', '.join(sorted({CLAUDE_CODE: 'CLAUDECODE', OPENCODE: 'OPENCODE'}.values()))}): an agent's document is made "
                "from a harness's shell; a member gives --member-uuid"
            )
        raise InvalidArgument(
            "what made the document is not given: an agent runs the command from its harness with "
            f"{AGENT_NAME_VARIABLE} and {AGENT_MODEL_VARIABLE} set; a member gives --member-uuid from their own terminal"
        )
    supplied = context()
    if agent.model not in supplied.known.all:
        raise InvalidArgument(
            f"{AGENT_MODEL_VARIABLE} names `{agent.model}`, not a known model (guideline:model-pinning § Known Models): "
            f"{', '.join(sorted(supplied.known.all))}"
        )
    if supplied.tested_required and agent.model not in supplied.known.tested:
        raise InvalidArgument(
            f"`{agent.model}` is known but untested, and an official repository's documents name tested models only; to run it "
            "for evaluation, give it tested_since in the kernel's known-models.yaml on the same branch as the run's documents "
            "(guideline:model-pinning § Known Models)"
        )
    definition = definition_for(agent.name, agent.model, supplied.definitions)
    return MadeByAgent(
        engine_uuid if engine_uuid is not None else supplied.engine_uuid,
        DefinitionCitation(definition.document_uuid, definition.title, supplied.version_of(definition.document_uuid)),
        agent.model,
        agent.harness,
        agent.effort,
        brief_recorded(definition, given, supplied.brief_recording),
    )


# ---------- storing a brief ----------

# A path on one machine names a person's home or a workspace; it never enters a repository that holds no personal data.
_LOCAL_PATH = re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\Users\\|/private/tmp/|/private/var/)")
_EMAIL_ADDRESS = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def brief_content_problems(text: str, personal_data_permitted: bool, forbidden_terms: tuple[str, ...]) -> list[str]:
    """Why a brief may not be stored here: a forbidden term, and, where the repository holds no personal data, a local
    path or an email address. Pure."""
    problems = [
        f"the brief uses the forbidden term `{term}`" for term in forbidden_terms if re.search(rf"\b{re.escape(term)}", text, re.IGNORECASE)
    ]
    if not personal_data_permitted:
        if _LOCAL_PATH.search(text):
            problems.append(
                "the brief names a path on one machine, which this repository may not hold: write it relative to the repository"
            )
        if _EMAIL_ADDRESS.search(text):
            problems.append("the brief holds an email address, which this repository may not hold")
    return problems


def brief_file_text(text: str) -> str:
    """The stored file: the normalised brief under one key, as a YAML block scalar. Pure."""
    body = "".join(f"  {line}\n" if line else "\n" for line in normalised_brief(text).splitlines())
    return f"{BRIEF_FILE_KEY}: |\n{body}"


def stored_brief_text(file_text: str) -> str | None:
    """The brief a stored file holds, or None where it is not one. Pure."""
    try:
        raw = load_yaml(file_text)
    except YAMLError:
        return None
    if not isinstance(raw, dict) or set(raw) != {BRIEF_FILE_KEY} or not isinstance(raw[BRIEF_FILE_KEY], str):
        return None
    return str(raw[BRIEF_FILE_KEY])


def store_brief(root: Path, text: str) -> Path:
    """Writes the brief once, at `briefs/{sha256}.yaml`; a brief given again is the same file, unchanged."""
    path = root / BRIEFS_DIRECTORY / f"{brief_sha256(text)}.yaml"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(brief_file_text(text), encoding="utf-8")
    return path


# ---------- the creators' entry ----------


def _recording_context(root: Path, engine_uuid: str | None) -> RecordingContext:
    from convergence_engine_kernel.group_configuration.reading import brief_recording_for, is_workspace_repository
    from convergence_engine_kernel.harness.known_models import known_models
    from convergence_engine_kernel.versions.numbering import versions_to_cite

    workspace = is_workspace_repository(root)
    return RecordingContext(
        engine_uuid,
        definition_documents(root),
        known_models(root),
        not workspace,
        brief_recording_for(root),
        versions_to_cite(root),
    )


def written_by_from_harness(root: Path, member_uuid: str | None, engine_uuid: str | None, given: BriefGiven | None = None) -> WrittenBy:
    """`resolve_written_by` with what this process and repository supply; the engine defaults to the repository's own.
    A full brief is checked against the rules of the repository that keeps it, and stored there, before the document cites
    it: this repository, or for an official repository the person's own workspace (`brief_store_root`)."""
    from convergence_engine_kernel.group_configuration.reading import brief_store_root, forbidden_terms_of, personal_data_permitted

    given = given if given is not None else BriefGiven()
    environment = dict(os.environ)
    default_engine = repository_engine_uuid(root)
    recorded = resolve_written_by(environment, member_uuid, given, lambda: _recording_context(root, default_engine), engine_uuid)
    if member_uuid is not None and engine_uuid is None and isinstance(recorded, MadeByMember):
        recorded = MadeByMember(default_engine, recorded.member_uuid)
    if isinstance(recorded, MadeByAgent) and recorded.brief is not None and recorded.brief.sha256 is not None:
        assert given.text is not None  # brief_recorded gave a digest only for a given text
        store_root = brief_store_root(root)
        problems = brief_content_problems(given.text, personal_data_permitted(store_root), forbidden_terms_of(store_root))
        if problems:
            raise InvalidArgument("; ".join(problems))
        store_brief(store_root, given.text)
    return recorded
