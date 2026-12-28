"""KNOWN_MODELS: every model the pins in force, an agent definition's `model` or its `harness_models` name is a known model,
and every model the kernel pins is tested in the kernel's own list (`guideline:model-pinning` § Known Models)."""

from collections.abc import Iterable

from convergence_engine_kernel.harness.definitions import AgentDefinition
from convergence_engine_kernel.harness.known_models import KNOWN_MODELS_FILE, KnownModels, normalised_model
from convergence_engine_kernel.lint.findings import Finding

PINS_SOURCE = "model pins (model-grades.yaml, .engine-harness.yaml)"


def check_known_models(
    known: KnownModels,
    pinned: Iterable[str],
    definitions: Iterable[tuple[str, AgentDefinition]],
    kernel_pinned: Iterable[str] | None,
) -> list[Finding]:
    """`definitions` pairs each definition with its path; `kernel_pinned` is what the kernel's own `model-grades.yaml` pins,
    given only when linting the kernel, whose list must hold each with `tested_since`. Pure."""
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
    for model in sorted(set(kernel_pinned or ()) - frozenset(known.tested)):
        findings.append(Finding("KNOWN_MODELS", KNOWN_MODELS_FILE, f"the kernel pins `{model}`, so it lists it with tested_since"))
    return findings
