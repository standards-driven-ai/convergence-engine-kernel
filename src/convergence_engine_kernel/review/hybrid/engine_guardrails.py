"""An engine's own hybrid guardrails, picked up beside the kernel's.

`engine_guardrails` in `.engine-review.yaml` names a function, `package.module:function` imported from a directory of the
repository (the scaffold's `guardrails/`), that returns the engine's guardrails by guardrail slug. The code runs from the files
being reviewed, never from an installed distribution, in the kernel's environment, so it imports only the standard
library, the kernel and what sits under that directory. A guardrail whose slug the kernel already uses, or anything outside
this contract, stops the run, naming the engine's guardrails.
"""

import importlib
import sys
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from pathlib import Path

from convergence_engine_kernel.errors import CheckProviderFailed
from convergence_engine_kernel.review.config import EngineGuardrails
from convergence_engine_kernel.review.hybrid.guardrails import HybridGuardrail, kernel_hybrid_guardrails

LABEL = "the engine's hybrid guardrails (engine_guardrails in .engine-review.yaml)"


@contextmanager
def importable_from(directory: Path, top_level: str) -> Generator[None]:
    """`directory` first on the import path while the guardrails load, and its Python modules forgotten afterwards; a package of
    the same name already imported from elsewhere is refused rather than shadowed."""
    already = sys.modules.get(top_level)
    if already is not None and not str(getattr(already, "__file__", "") or "").startswith(str(directory)):
        raise CheckProviderFailed(f"{LABEL} import {top_level}, which is already imported from elsewhere")
    sys.path.insert(0, str(directory))
    try:
        yield
    finally:
        sys.path.remove(str(directory))
        for name in [name for name, loaded in sys.modules.items() if str(getattr(loaded, "__file__", "") or "").startswith(str(directory))]:
            del sys.modules[name]


def _is_guardrail(value: object) -> bool:
    return (
        isinstance(getattr(value, "slug", None), str)
        and callable(getattr(value, "plan", None))
        and callable(getattr(value, "conclude", None))
    )


def load_engine_guardrails(root: Path, declared: EngineGuardrails) -> dict[str, HybridGuardrail]:
    directory = (root / declared.python_path).resolve()
    if not directory.is_relative_to(root.resolve()) or not directory.is_dir():
        raise CheckProviderFailed(f"{LABEL}: {declared.python_path} is not a directory of this repository")
    with importable_from(directory, declared.import_name.split(".")[0]):
        try:
            function = getattr(importlib.import_module(declared.import_name), declared.function_name, None)
        except Exception as error:
            raise CheckProviderFailed(f"{LABEL} failed to load: {error!r}") from error
        if not callable(function):
            raise CheckProviderFailed(f"{LABEL}: {declared.entry_point} is not a function")
        try:
            returned = function()
        except Exception as error:
            raise CheckProviderFailed(f"{LABEL} raised {error!r}") from error
    if not isinstance(returned, Mapping):
        raise CheckProviderFailed(f"{LABEL} returned {type(returned).__name__}, not guardrails by guardrail slug")
    guardrails: dict[str, HybridGuardrail] = {}
    for slug, guardrail in returned.items():
        if not _is_guardrail(guardrail) or guardrail.slug != slug:
            raise CheckProviderFailed(f"{LABEL}: `{slug}` is not a hybrid guardrail whose slug is its key")
        guardrails[str(slug)] = guardrail
    return guardrails


def hybrid_guardrails_in_force(root: Path, declared: EngineGuardrails | None) -> dict[str, HybridGuardrail]:
    """The kernel's guardrails, then the engine's own; a slug claimed by both is an error, never an override."""
    kernel = kernel_hybrid_guardrails()
    if declared is None:
        return kernel
    own = load_engine_guardrails(root, declared)
    clashes = sorted(set(own) & set(kernel))
    if clashes:
        raise CheckProviderFailed(f"{LABEL} claim {', '.join(clashes)}, which the kernel's own guardrails hold")
    return kernel | own
