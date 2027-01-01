"""Validating the review section's settings (`registry:configuration-keys` § review), as the settings' layers resolve them.

The typed reader takes the section as one mapping in the shape its keys have always had, with the repository's signing
trial and its permission to send workspace content beside them, and the git-ignored local forbidden strings apart."""

import datetime
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.ratification_marks import RatificationMark, mark_problems, ratification_mark
from convergence_engine_kernel.record_kinds import SLUG_PATTERN

if TYPE_CHECKING:
    from convergence_engine_kernel.configuration import Configuration

REVIEW_SETTINGS = "review"  # how messages name the section
LOCAL_REVIEW_SETTINGS = "local review"
EVERY_PATH_SURFACE = "all"
_KEYS = (
    "base",
    "generated_files",
    "surfaces",
    "guardrails",
    "agent_models",
    "forbidden_strings",
    "default_mode",
    "change_signer",
    "signing_trial",
    "closed_questions",
    "engine_guardrails",
)
ENGINE_CHECKS_KEYS = ("python_path", "entry_point")
# `package.module:function`, the standard module a file under python_path.
_ENTRY_POINT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*:[A-Za-z_][A-Za-z0-9_]*$")
# The capability a workspace owner exercises in permitting its content to be sent for closed questions.
PERMIT_WORKSPACE_CONTENT = "permit-workspace-content"
_LOCAL_KEYS = ("forbidden_strings",)
# A full model ID ends in a version number; an alias (`opus`, `inherit`) resolves to whatever model is current.
# OpenCode names a model `provider/model` (opencode.ai/docs/models, read 2026-12-05).
_OPENCODE_MODEL = re.compile(r"^[a-z0-9][a-z0-9._-]*/\S+$")
FULL_MODEL_ID = re.compile(r"^claude-[a-z0-9]+(?:-[a-z0-9]+)*-\d+(?:-\d+)*$")


@dataclass(frozen=True)
class ForbiddenString:
    text: str
    paths: tuple[str, ...]  # globs the string is forbidden in; empty means every path
    from_local_file: bool


@dataclass(frozen=True)
class AgentModels:
    default: str
    by_agent: dict[str, str]
    by_harness: dict[str, str] = field(default_factory=dict)  # harness -> its own model name, for every reviewer there
    by_agent_in_harness: dict[str, dict[str, str]] = field(default_factory=dict)  # harness -> reviewer -> its model there

    def model_of(self, agent_name: str) -> str:
        return self.by_agent.get(agent_name, self.default)

    def harness_model_of(self, harness: str, agent_name: str) -> str | None:
        """The harness's own name for the reviewer's model there: the reviewer's own, else every reviewer's; None when
        the harness runs the kernel's model."""
        return self.by_agent_in_harness.get(harness, {}).get(agent_name, self.by_harness.get(harness))

    def harnesses(self) -> tuple[str, ...]:
        """Every harness with a model of its own for some reviewer."""
        return tuple(sorted(set(self.by_harness) | set(self.by_agent_in_harness)))


@dataclass(frozen=True)
class ClosedQuestionSettings:
    """Closed questions for hybrid guardrails: the service's model, its price, and the gates on what may be sent."""

    model: str
    input_price_per_million_tokens: Decimal
    confidence_threshold: float
    maximum_questions_per_request: int
    maximum_parallel_requests: int
    thresholds: dict[str, float] = field(default_factory=dict)
    reask_with_options_reversed: bool = False
    workspace_content_permitted_by: RatificationMark | None = None  # only a workspace needs it; see review/disclosure.py

    def threshold(self, guardrail_slug: str) -> float:
        return self.thresholds.get(guardrail_slug, self.confidence_threshold)


@dataclass(frozen=True)
class SigningTrial:
    """A span in which a guardrail marked `unsigned_changes_only` also runs beside each signed Change, recorded, never blocking."""

    started_on: datetime.date
    ends_on: datetime.date  # the last day of the trial; moved earlier when the members opt out

    def is_active_on(self, day: datetime.date) -> bool:
        return self.started_on <= day <= self.ends_on


@dataclass(frozen=True)
class EngineGuardrails:
    """Where an engine's own hybrid guardrails are: a function imported from a directory of the repository, never installed."""

    python_path: str  # a directory relative to the repository root
    entry_point: str  # `package.module:function`, returning the hybrid guardrails by slug

    @property
    def import_name(self) -> str:
        return self.entry_point.split(":")[0]

    @property
    def function_name(self) -> str:
        return self.entry_point.split(":")[1]


@dataclass(frozen=True)
class ReviewConfig:
    base: str
    generated_files: tuple[str, ...]
    surfaces: dict[str, tuple[str, ...]]
    selected_guardrails: dict[str, tuple[str, ...]]  # guardrail slug -> the surfaces it applies to
    agent_models: AgentModels
    forbidden_strings: tuple[ForbiddenString, ...]
    default_mode: str = "agentic"
    signing_trial: SigningTrial | None = None
    closed_questions: ClosedQuestionSettings | None = None
    engine_guardrails: EngineGuardrails | None = None


def _string_list(value: Any, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise MalformedRecord(f"{where} must be a list of non-empty strings")
    return tuple(value)


def _mapping(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise MalformedRecord(f"{where} must be a mapping")
    return value


def _surfaces(raw: Any) -> dict[str, tuple[str, ...]]:
    surfaces: dict[str, tuple[str, ...]] = {}
    for name, globs in _mapping(raw, f"{REVIEW_SETTINGS}: surfaces").items():
        if name == EVERY_PATH_SURFACE or not SLUG_PATTERN.match(name):
            raise MalformedRecord(
                f"{REVIEW_SETTINGS}: surface `{name}` must be a slug other than `{EVERY_PATH_SURFACE}`, which is built in"
            )
        surfaces[name] = _string_list(globs, f"{REVIEW_SETTINGS}: surfaces.{name}")
        if not surfaces[name]:
            raise MalformedRecord(f"{REVIEW_SETTINGS}: surfaces.{name} lists no globs")
    return surfaces


def _selected_guardrails(raw: Any, surfaces: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    selected: dict[str, tuple[str, ...]] = {}
    for slug, applies_to in _mapping(raw, f"{REVIEW_SETTINGS}: guardrails").items():
        names = _string_list(applies_to, f"{REVIEW_SETTINGS}: guardrails.{slug}")
        unknown = [name for name in names if name != EVERY_PATH_SURFACE and name not in surfaces]
        if unknown:
            raise MalformedRecord(f"{REVIEW_SETTINGS}: guardrails.{slug} names undefined surfaces: {', '.join(unknown)}")
        selected[slug] = names
    if not selected:
        raise MalformedRecord(f"{REVIEW_SETTINGS}: guardrails selects no guardrail")
    return selected


def _model_id(value: Any, where: str) -> str:
    if not isinstance(value, str) or not FULL_MODEL_ID.match(value):
        raise MalformedRecord(f"{where} must be a full model ID ending in its version, never an alias")
    return value


def _agent_models(raw: Any) -> AgentModels:
    models = _mapping(raw, f"{REVIEW_SETTINGS}: agent_models")
    if set(models) - {"default", "by_agent", "by_harness", "by_agent_in_harness"} or "default" not in models:
        raise MalformedRecord(
            f"{REVIEW_SETTINGS}: agent_models holds default and, optionally, by_agent, by_harness and by_agent_in_harness"
        )
    by_agent = _mapping(models.get("by_agent", {}), f"{REVIEW_SETTINGS}: agent_models.by_agent")
    by_harness = _mapping(models.get("by_harness", {}), f"{REVIEW_SETTINGS}: agent_models.by_harness")
    for harness, name in by_harness.items():
        if harness != "opencode" or not isinstance(name, str) or not _OPENCODE_MODEL.match(name):
            raise MalformedRecord(f"{REVIEW_SETTINGS}: agent_models.by_harness maps opencode to a provider/model name")
    by_agent_in_harness: dict[str, dict[str, str]] = {}
    for harness, by_reviewer in _mapping(
        models.get("by_agent_in_harness", {}), f"{REVIEW_SETTINGS}: agent_models.by_agent_in_harness"
    ).items():
        where = f"{REVIEW_SETTINGS}: agent_models.by_agent_in_harness.{harness}"
        reviewers = _mapping(by_reviewer, where)
        if harness != "opencode" or not all(isinstance(name, str) and _OPENCODE_MODEL.match(name) for name in reviewers.values()):
            raise MalformedRecord(f"{where}: only opencode is mapped, each reviewer to a provider/model name")
        by_agent_in_harness[harness] = dict(reviewers)
    return AgentModels(
        default=_model_id(models["default"], f"{REVIEW_SETTINGS}: agent_models.default"),
        by_agent={name: _model_id(model, f"{REVIEW_SETTINGS}: agent_models.by_agent.{name}") for name, model in by_agent.items()},
        by_harness=dict(by_harness),
        by_agent_in_harness=by_agent_in_harness,
    )


def forbidden_strings_from(raw: Any, file_name: str, from_local_file: bool) -> tuple[ForbiddenString, ...]:
    """Each entry is a string, forbidden everywhere, or `{text, paths}`, forbidden only in paths matching those globs."""
    if not isinstance(raw, list):
        raise MalformedRecord(f"{file_name}: forbidden_strings must be a list")
    found: list[ForbiddenString] = []
    for position, entry in enumerate(raw, start=1):
        if isinstance(entry, str) and entry.strip():
            found.append(ForbiddenString(entry, (), from_local_file))
        elif isinstance(entry, dict) and set(entry) == {"text", "paths"} and isinstance(entry["text"], str) and entry["text"].strip():
            paths = _string_list(entry["paths"], f"{file_name}: forbidden_strings entry {position} paths")
            found.append(ForbiddenString(entry["text"], paths, from_local_file))
        else:
            raise MalformedRecord(f"{file_name}: forbidden_strings entry {position} must be a non-empty string or exactly {{text, paths}}")
    return tuple(found)


def _positive_int(value: Any, where: str, minimum: int = 1) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise MalformedRecord(f"{where} must be an integer of at least {minimum}")
    return value


def _probability(value: Any, where: str) -> float:
    if not isinstance(value, int | float) or isinstance(value, bool) or not 0.5 <= value <= 1:
        raise MalformedRecord(f"{where} must be a number from 0.5 to 1")
    return float(value)


def permission_mark(raw: Any, where: str) -> RatificationMark:
    """A permission is approved with the member's mark, the one every signed record carries."""
    problems = mark_problems(raw, PERMIT_WORKSPACE_CONTENT)
    if problems:
        raise MalformedRecord(f"{where}: " + "; ".join(problems))
    return ratification_mark(raw)


_CLOSED_QUESTION_KEYS = (
    "model",
    "input_price_per_million_tokens",
    "confidence",
    "maximum_questions_per_request",
    "maximum_parallel_requests",
    "reask_with_options_reversed",
    "workspace_content_permitted_by",
)


@dataclass(frozen=True)
class CommittedDisclosureSettings:
    """The committed settings the disclosure gates read, parsed without the rest."""

    workspace_content_permitted_by: RatificationMark | None
    forbidden_strings: tuple[ForbiddenString, ...]


def committed_disclosure_settings(raw: Any) -> CommittedDisclosureSettings:
    """None (no file) holds no permission and no strings; anything else must parse as these keys do in the full configuration."""
    if raw is None:
        return CommittedDisclosureSettings(None, ())
    config = _mapping(raw, REVIEW_SETTINGS)
    closed_questions = _mapping(config.get("closed_questions") or {}, f"{REVIEW_SETTINGS}: closed_questions")
    permitted = closed_questions.get("workspace_content_permitted_by")
    return CommittedDisclosureSettings(
        None if permitted is None else permission_mark(permitted, f"{REVIEW_SETTINGS}: closed_questions.workspace_content_permitted_by"),
        forbidden_strings_from(config.get("forbidden_strings", []), REVIEW_SETTINGS, False),
    )


def _closed_questions(raw: Any) -> ClosedQuestionSettings | None:
    if raw is None:
        return None
    where = f"{REVIEW_SETTINGS}: closed_questions"
    settings = _mapping(raw, where)
    unknown = sorted(set(settings) - set(_CLOSED_QUESTION_KEYS))
    if unknown or "model" not in settings or "input_price_per_million_tokens" not in settings:
        raise MalformedRecord(f"{where} needs model and input_price_per_million_tokens; unknown keys {unknown or 'none'}")
    if not isinstance(settings["model"], str) or not settings["model"].strip():
        raise MalformedRecord(f"{where}.model must name the closed-question service's model")
    try:
        price = Decimal(str(settings["input_price_per_million_tokens"]))
    except InvalidOperation as error:
        raise MalformedRecord(f"{where}.input_price_per_million_tokens must be a decimal, quoted") from error
    if not isinstance(settings["input_price_per_million_tokens"], str) or price < 0:
        raise MalformedRecord(f"{where}.input_price_per_million_tokens must be a non-negative decimal, quoted")
    confidence = _mapping(settings.get("confidence", {}), f"{where}.confidence")
    if set(confidence) - {"default", "by_guardrail"}:
        raise MalformedRecord(f"{where}.confidence holds default and by_guardrail")
    by_guardrail = _mapping(confidence.get("by_guardrail", {}), f"{where}.confidence.by_guardrail")
    reask = settings.get("reask_with_options_reversed", False)
    if not isinstance(reask, bool):
        raise MalformedRecord(f"{where}.reask_with_options_reversed must be true or false")
    permitted = settings.get("workspace_content_permitted_by")
    return ClosedQuestionSettings(
        model=settings["model"],
        input_price_per_million_tokens=price,
        confidence_threshold=_probability(confidence.get("default", 0.8), f"{where}.confidence.default"),
        maximum_questions_per_request=_positive_int(
            settings.get("maximum_questions_per_request", 48), f"{where}.maximum_questions_per_request"
        ),
        maximum_parallel_requests=_positive_int(settings.get("maximum_parallel_requests", 8), f"{where}.maximum_parallel_requests"),
        thresholds={slug: _probability(value, f"{where}.confidence.by_guardrail.{slug}") for slug, value in by_guardrail.items()},
        reask_with_options_reversed=reask,
        workspace_content_permitted_by=None if permitted is None else permission_mark(permitted, f"{where}.workspace_content_permitted_by"),
    )


def _signing_trial(raw: Any) -> SigningTrial | None:
    if raw is None:
        return None
    where = f"{REVIEW_SETTINGS}: signing_trial"
    trial = _mapping(raw, where)
    if set(trial) != {"started_on", "ends_on"}:
        raise MalformedRecord(f"{where} holds exactly started_on and ends_on")
    started_on, ends_on = trial["started_on"], trial["ends_on"]
    if not all(isinstance(day, datetime.date) and not isinstance(day, datetime.datetime) for day in (started_on, ends_on)):
        raise MalformedRecord(f"{where}: started_on and ends_on are dates (2026-12-04), unquoted")
    if ends_on < started_on:
        raise MalformedRecord(f"{where}: ends_on comes before started_on")
    return SigningTrial(started_on, ends_on)


def _choice(value: Any, allowed: tuple[str, ...] | frozenset[str], where: str) -> str:
    if value not in allowed:
        raise MalformedRecord(f"{where} must be one of {', '.join(sorted(allowed))}")
    return str(value)


def _base(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise MalformedRecord(f"{REVIEW_SETTINGS}: base must name the branch pull requests merge into")
    return value


def committed_base(raw: Any) -> str:
    """`review.base` alone from committed review settings: the branch every change in the repository is reviewed against."""
    config = _mapping(raw, REVIEW_SETTINGS)
    if "base" not in config:
        raise MalformedRecord(f"{REVIEW_SETTINGS}: base must name the branch pull requests merge into")
    return _base(config["base"])


def _engine_guardrails(raw: Any) -> EngineGuardrails | None:
    if raw is None:
        return None
    settings = _mapping(raw, f"{REVIEW_SETTINGS}: engine_guardrails")
    if set(settings) != set(ENGINE_CHECKS_KEYS):
        raise MalformedRecord(f"{REVIEW_SETTINGS}: engine_guardrails holds exactly {', '.join(ENGINE_CHECKS_KEYS)}")
    python_path, entry_point = settings["python_path"], settings["entry_point"]
    if not isinstance(python_path, str) or not python_path or python_path.startswith("/") or ".." in python_path.split("/"):
        raise MalformedRecord(f"{REVIEW_SETTINGS}: engine_guardrails.python_path is a directory inside the repository")
    if not isinstance(entry_point, str) or not _ENTRY_POINT.match(entry_point):
        raise MalformedRecord(f"{REVIEW_SETTINGS}: engine_guardrails.entry_point is `package.module:function`")
    return EngineGuardrails(python_path, entry_point)


def config_from_mappings(raw: Any, local_raws: tuple[Any, ...], battery_modes: frozenset[str] = frozenset({"agentic"})) -> ReviewConfig:
    """`local_raws` are the parsed local files (the main checkout's, then a linked worktree's), each adding its strings."""
    config = _mapping(raw, REVIEW_SETTINGS)
    unknown = sorted(set(config) - set(_KEYS))
    missing = [key for key in ("base", "surfaces", "guardrails", "agent_models") if key not in config]
    if unknown or missing:
        raise MalformedRecord(f"{REVIEW_SETTINGS}: unknown keys {unknown or 'none'}; missing keys {missing or 'none'}")
    local_files = [_mapping(local_raw, LOCAL_REVIEW_SETTINGS) for local_raw in local_raws]
    if any(set(local) - set(_LOCAL_KEYS) for local in local_files):
        raise MalformedRecord(f"{LOCAL_REVIEW_SETTINGS} holds only {', '.join(_LOCAL_KEYS)}")
    local_strings = tuple(
        string
        for local in local_files
        for string in forbidden_strings_from(local.get("forbidden_strings", []), LOCAL_REVIEW_SETTINGS, True)
    )
    surfaces = _surfaces(config["surfaces"])
    return ReviewConfig(
        base=_base(config["base"]),
        generated_files=_string_list(config.get("generated_files", []), f"{REVIEW_SETTINGS}: generated_files"),
        surfaces=surfaces,
        selected_guardrails=_selected_guardrails(config["guardrails"], surfaces),
        agent_models=_agent_models(config["agent_models"]),
        forbidden_strings=tuple(
            dict.fromkeys(forbidden_strings_from(config.get("forbidden_strings", []), REVIEW_SETTINGS, False) + local_strings)
        ),
        default_mode=_choice(
            config.get("default_mode", "agentic"), battery_modes, f"{REVIEW_SETTINGS}: default_mode (registry:battery-modes)"
        ),
        signing_trial=_signing_trial(config.get("signing_trial")),
        closed_questions=_closed_questions(config.get("closed_questions")),
        engine_guardrails=_engine_guardrails(config.get("engine_guardrails")),
    )


def review_mappings(settings: Configuration) -> tuple[dict[str, Any], tuple[dict[str, Any], ...]]:
    """The review section, as resolved through the settings' layers, in the shape `config_from_mappings` reads: the
    repository's own values (the permission and the signing trial from the repository section among them), and the
    git-ignored local files' forbidden strings apart, so a private string is never shown as a committed one."""
    review = settings.section("review")
    strings = settings.get("review.forbidden_strings")
    local_entries = [entry for source in strings.sources if source.layer == "local" for entry in source.value or []]
    review["forbidden_strings"] = [entry for entry in strings.value or [] if entry not in local_entries]
    trial = settings.get("repository.signing_trial").value
    if trial is not None:
        review["signing_trial"] = trial
    permission = settings.get("repository.workspace_content_permitted")
    if permission.value is True and "closed_questions" in review:
        review["closed_questions"] = {**review["closed_questions"], "workspace_content_permitted_by": permission.enabled_by}
    return review, ({"forbidden_strings": local_entries},) if local_entries else ()


def config_from_settings(settings: Configuration, battery_modes: frozenset[str] = frozenset({"agentic"})) -> ReviewConfig:
    """The review battery's configuration, read through the settings' layers (`guideline:configuration` § Layers)."""
    raw, local_raws = review_mappings(settings)
    return config_from_mappings(raw, local_raws, battery_modes)
