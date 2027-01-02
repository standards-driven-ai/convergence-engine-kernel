"""KNOWN_MODELS: every model the pins in force, an agent definition's `model` or its `harness_models` name is a known model,
and every model the kernel's own list gives `tested_since` has made a document in the kernel: a recorded run has used it,
unless its basis is a member's statement (`guideline:model-pinning` § Known Models)."""

from collections.abc import Iterable

from convergence_engine_kernel.harness.definitions import AgentDefinition
from convergence_engine_kernel.harness.known_models import KNOWN_MODELS_FILE, KnownModels, normalised_model
from convergence_engine_kernel.lint.findings import Finding

PINS_SOURCE = "model pins (model-grades.yaml, .engine-harness.yaml)"


def check_known_models(
    known: KnownModels,
    pinned: Iterable[str],
    definitions: Iterable[tuple[str, AgentDefinition]],
    kernel_run_models: Iterable[str] | None,
) -> list[Finding]:
    """`definitions` pairs each definition with its path; `kernel_run_models` are the models the kernel's documents name in a
    `written_by` the harness wrote (an agent form without `attested_in`), given only when linting the kernel, where each
    model listed with `tested_since` must be among them, unless a member's statement is its basis. Pure."""
    findings = [
        Finding("KNOWN_MODELS", PINS_SOURCE, f"pins `{model}`, which is not a known model; list it first")
        for model in sorted(set(pinned) - known.all)
    ]
    for path, definition in definitions:
        if definition.model is not None and definition.model not in known.all:
            findings.append(Finding("KNOWN_MODELS", path, f"model `{definition.model}` is not a known model"))
        for harness, name in definition.harness_models:
            model = normalised_model(harness, name).model
            if model not in known.all:
                findings.append(Finding("KNOWN_MODELS", path, f"harness_models.{harness} `{name}` is not a known model (as `{model}`)"))
    if kernel_run_models is not None:
        for model in sorted(frozenset(known.tested) - known.stated - set(kernel_run_models)):
            findings.append(
                Finding("KNOWN_MODELS", KNOWN_MODELS_FILE, f"`{model}` has tested_since, and no document here was made by a run on it")
            )
    return findings
