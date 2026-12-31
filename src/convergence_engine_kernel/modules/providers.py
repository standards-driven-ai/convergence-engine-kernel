"""Running a standard module's check provider: Python inside the standard module, imported from the cache.

Provider API version 1. The entry point the manifest names, `package.module:function` imported from the provider's
`python_path`, is

    def check_documents(root: str, module_root: str, document_paths: list[str]) -> list[tuple[str, str, str]]

under any name. `root` is the repository being linted, `module_root` the standard module's own files, and `document_paths` the
repository's documents of the kinds the standard module declares, relative to `root`. It returns `(check_id, path, message)` for
each finding, each check ID one its manifest declares. It runs in the kernel's environment, so it imports only the
standard library, the kernel's own dependencies and what sits under its `python_path`.

A provider runs only when `.engine-lint.yaml` lists it under `extensions:`. One rule holds for every provider: its code
is a folder in a standard module, pinned by commit, never an installed distribution. A selected standard module's provider runs from the
cache, bound to the locked commit and digest; a standard module the repository holds itself (an engine's own checks) runs from
the commit being linted (`artifact-types/registry.md` § Standard Module Manifest).
"""

import importlib
import sys
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import CheckProviderFailed
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.modules.manifest import CheckProviderDeclaration


@contextmanager
def _importable_from(directory: Path, top_level: str, provider_slug: str) -> Generator[None]:
    """`directory` first on the import path while the provider loads and runs, and its Python modules forgotten afterwards; a
    package of the same name already imported from elsewhere is refused rather than shadowed."""
    already = sys.modules.get(top_level)
    if already is not None and not str(getattr(already, "__file__", "") or "").startswith(str(directory)):
        raise CheckProviderFailed(f"the check provider {provider_slug} imports {top_level}, which is already imported from elsewhere")
    sys.path.insert(0, str(directory))
    try:
        yield
    finally:
        sys.path.remove(str(directory))
        for name in [name for name, loaded in sys.modules.items() if str(getattr(loaded, "__file__", "") or "").startswith(str(directory))]:
            del sys.modules[name]


def findings_reported(provider_slug: str, check_ids: tuple[str, ...], reported: Any) -> list[Finding]:
    """A provider's `(check_id, path, message)` findings, each under a check ID it declares; anything else fails loudly."""
    if isinstance(reported, str | bytes) or not isinstance(reported, Iterable):
        raise CheckProviderFailed(f"the check provider {provider_slug} returned {type(reported).__name__}, not a list of findings")
    findings = []
    for entry in reported:
        if not (isinstance(entry, tuple) and len(entry) == 3 and all(isinstance(part, str) for part in entry)):
            raise CheckProviderFailed(f"the check provider {provider_slug} reported {entry!r}, not (check_id, path, message)")
        check_id, path, message = entry
        if check_id not in check_ids:
            raise CheckProviderFailed(f"the check provider {provider_slug} reported {check_id}, which its manifest does not declare")
        findings.append(Finding(check_id, path, message))
    return findings


def call_entry_point(module_directory: Path, python_path: str, entry_point: str, provider_slug: str, **arguments: Any) -> Any:
    """Import `package.module:function` from the standard module's `python_path` and call it with `arguments`; a failure to load
    or a raise is CheckProviderFailed, naming the provider."""
    directory = (module_directory / python_path).resolve()
    import_name, _, function_name = entry_point.partition(":")
    with _importable_from(directory, import_name.split(".")[0], provider_slug):
        try:
            loaded = importlib.import_module(import_name)
        except Exception as error:
            raise CheckProviderFailed(f"the check provider {provider_slug} failed to load: {error!r}") from error
        function = getattr(loaded, function_name, None)
        if not callable(function):
            raise CheckProviderFailed(f"the check provider {provider_slug} has no function {entry_point}")
        try:
            return function(**arguments)
        except Exception as error:
            raise CheckProviderFailed(f"the check provider {provider_slug} raised {error!r}") from error


def run_provider(module_directory: Path, provider: CheckProviderDeclaration, root: Path, document_paths: tuple[str, ...]) -> list[Finding]:
    """Run one provider from the standard module whose files are in `module_directory`."""
    reported = call_entry_point(
        module_directory,
        provider.python_path,
        provider.entry_point,
        provider.provider_slug,
        root=str(root),
        module_root=str(module_directory),
        document_paths=list(document_paths),
    )
    return findings_reported(provider.provider_slug, provider.check_ids, reported)
