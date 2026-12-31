"""The models a document, a pin or an agent definition may name: the kernel's `known-models.yaml` and a repository's
additions in `.engine-harness.yaml` (`known_models`), a list that only grows (`guideline:model-pinning` § Known Models).

A model the kernel lists with `tested_since` is tested: a recorded run has used it, and the date is the day of the first
document in the kernel whose `written_by` the harness wrote naming it; or, with `tested_basis: member-statement`, a member
stated that sessions have used it, and the date is the day of that statement. A pin tests nothing. A repository's own additions
are never tested. Neither list loses an entry, nor a tested model its date, so a document valid when made stays valid.

Each harness reports models in its own form; `normalised_model` turns one into the kernel's ID and the effort it carries.
"""

import datetime
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.harness.installations import CLAUDE_CODE, CONFIG_FILE, OPENCODE
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

KNOWN_MODELS_FILE = "known-models.yaml"
KNOWN_MODELS_KEY = "known_models"
TESTED_SINCE_KEY = "tested_since"
TESTED_BASIS_KEY = "tested_basis"
# Why a model counts as tested where no recorded run in the kernel shows it; left out, a recorded run is the basis.
MEMBER_STATEMENT = "member-statement"
# OpenCode names Anthropic's models through this provider (renderers.model_for).
_ANTHROPIC_PROVIDER_PREFIX = "anthropic/"
_CLAUDE_MODEL_PREFIX = "claude-"


@dataclass(frozen=True)
class KnownModels:
    tested: Mapping[str, datetime.date]  # model -> the day a recorded run first used it, or a member stated it was used
    untested: frozenset[str]
    stated: frozenset[str] = frozenset()  # the tested models whose basis is a member's statement, not a recorded run

    @property
    def all(self) -> frozenset[str]:
        return frozenset(self.tested) | self.untested


def kernel_known_models_from(raw: Any, where: str = KNOWN_MODELS_FILE) -> KnownModels:
    """The kernel's list, validated: `known_models` maps each model ID to `{tested_since: DATE}`, `{tested_since: DATE,
    tested_basis: member-statement}` or `{}`. Pure."""
    if not isinstance(raw, dict) or set(raw) != {KNOWN_MODELS_KEY} or not isinstance(raw[KNOWN_MODELS_KEY], dict):
        raise MalformedDocument(f"{where} holds {KNOWN_MODELS_KEY}, a mapping of model IDs")
    tested: dict[str, datetime.date] = {}
    untested: set[str] = set()
    stated: set[str] = set()
    for model, entry in raw[KNOWN_MODELS_KEY].items():
        if (
            not isinstance(model, str)
            or not model.strip()
            or not isinstance(entry, dict)
            or set(entry) - {TESTED_SINCE_KEY, TESTED_BASIS_KEY}
        ):
            raise MalformedDocument(
                f"{where}: {model} maps to {{{TESTED_SINCE_KEY}: YYYY-MM-DD}}, with {TESTED_BASIS_KEY}: {MEMBER_STATEMENT} "
                "where a member's statement is the basis, or {}"
            )
        since, basis = entry.get(TESTED_SINCE_KEY), entry.get(TESTED_BASIS_KEY)
        if basis is not None and (basis != MEMBER_STATEMENT or since is None):
            raise MalformedDocument(f"{where}: {model}.{TESTED_BASIS_KEY} is {MEMBER_STATEMENT}, beside {TESTED_SINCE_KEY}")
        if since is None:
            untested.add(model)
        elif isinstance(since, datetime.date) and not isinstance(since, datetime.datetime):
            tested[model] = since
            if basis is not None:
                stated.add(model)
        else:
            raise MalformedDocument(f"{where}: {model}.{TESTED_SINCE_KEY} is a date, YYYY-MM-DD")
    return KnownModels(tested, frozenset(untested), frozenset(stated))


def repository_additions_from(raw: Any) -> frozenset[str]:
    """A repository's own `known_models` in `.engine-harness.yaml`: a list of model IDs. Pure."""
    value = raw.get(KNOWN_MODELS_KEY, []) if isinstance(raw, dict) else []
    if not isinstance(value, list) or not all(isinstance(model, str) and model.strip() for model in value):
        raise MalformedDocument(f"{CONFIG_FILE}: {KNOWN_MODELS_KEY} is a list of model IDs")
    return frozenset(value)


def _read(path: Path, name: str) -> Any:
    try:
        return load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else None
    except YAMLError as error:
        raise MalformedDocument(f"{name} does not parse: {str(error).splitlines()[0]}") from error


def known_models(root: Path) -> KnownModels:
    """The kernel's list with the repository's additions, which are untested whatever they name."""
    kernel = kernel_known_models_from(_read(kernel_data_root() / KNOWN_MODELS_FILE, KNOWN_MODELS_FILE))
    additions = repository_additions_from(_read(root / CONFIG_FILE, CONFIG_FILE)) - frozenset(kernel.tested)
    return KnownModels(kernel.tested, kernel.untested | additions, kernel.stated)


@dataclass(frozen=True)
class NormalisedModel:
    model: str
    effort: str | None  # the effort the model string itself carries (OpenCode's `#variant`); None where it carries none


def normalised_model(harness: str, reported: str) -> NormalisedModel:
    """The kernel's ID for a model as `harness` reports it. Claude Code adds a context-window suffix in brackets
    (`claude-opus-4-6[1m]`); OpenCode names `provider/model` with an optional `#variant`, its effort, and an Anthropic
    model through the `anthropic` provider (opencode.ai, "Models" § References and § Variants,
    https://opencode.ai/docs/models/, read 2026-12-28). Pure."""
    text = reported.strip()
    if harness == CLAUDE_CODE:
        return NormalisedModel(text.split("[", 1)[0], None)
    if harness == OPENCODE:
        model, _, variant = text.partition("#")
        if model.startswith(_ANTHROPIC_PROVIDER_PREFIX + _CLAUDE_MODEL_PREFIX):
            model = model.removeprefix(_ANTHROPIC_PROVIDER_PREFIX)
        return NormalisedModel(model, variant or None)
    return NormalisedModel(text, None)
