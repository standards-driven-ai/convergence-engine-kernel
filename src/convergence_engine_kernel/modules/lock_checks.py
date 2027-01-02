"""The rules a closed lock keeps, checked in one pass when it is written: no ring of requirements, every cited statement
resolves inside the lock and is not retired, no principle slug twice,
no document kind with two declarers, and the type rule for the engines working there.

Pure. The slot rules and unmet requirements are checked beside these (`slots`, `requirements`).
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.modules.manifest import ModuleManifest
from convergence_engine_kernel.modules.requirements import requirement_rings
from convergence_engine_kernel.modules.statements import LockedStatements, citation_problems, read_statements
from convergence_engine_kernel.modules.types import type_check

PRINCIPLE_KIND = "principle"


@dataclass(frozen=True)
class InForce:
    """One standard module in a closed lock: its manifest, the state it is locked at, and its Markdown by module-relative path."""

    manifest: ModuleManifest
    state: str
    markdown: Mapping[str, str]  # as a session is handed it: the core, with the conditional parts that apply appended
    declaration: Any = None  # its parsed document-kinds declaration, None when it declares no kinds
    unapplied: Mapping[str, str] = field(default_factory=dict)  # statement words defined only in parts not applied -> facet instance


@dataclass(frozen=True)
class LockCheck:
    problems: tuple[str, ...]
    notices: tuple[str, ...]


def principle_slugs(paths: Iterable[str]) -> frozenset[str]:
    """The slugs of the principle documents among a standard module's files, found at the principle kind's home."""
    kinds = kernel_kinds()
    slugs = set()
    for path in paths:
        located = kinds.locate(PurePosixPath(path))
        if located is not None and located.kind.name == PRINCIPLE_KIND:
            slugs.add(located.expected_slug)
    return frozenset(slugs)


def principle_problems(modules: Iterable[tuple[str, Iterable[str]]]) -> list[str]:
    """A principle slug defined by two standard modules in one lock: a principle is defined once (`(module_slug, paths)` pairs)."""
    holders: dict[str, list[str]] = {}
    for module_slug, paths in modules:
        for slug in principle_slugs(paths):
            holders.setdefault(slug, []).append(module_slug)
    return [
        f"the principle {slug} is defined by {' and '.join(sorted(modules))}; a principle is defined once in one lock"
        for slug, modules in sorted(holders.items())
        if len(modules) > 1
    ]


def _declared(declaration: Any) -> list[tuple[str, str]]:
    """The (name, cited_as) of each kind a parsed declaration states; what is not a kind is left to the declaration check."""
    kinds = declaration.get("kinds") if isinstance(declaration, dict) else None
    if not isinstance(kinds, list):
        return []
    return [(str(kind.get("name")), str(kind.get("cited_as"))) for kind in kinds if isinstance(kind, dict) and kind.get("name")]


def kind_declarer_problems(modules: Iterable[tuple[str, Any]]) -> list[str]:
    """A kind name or citation prefix declared by two standard modules in one lock, or by a standard module and the kernel: a kind has one
    declarer, so the lock is refused naming both (`(module_slug, parsed declaration)` pairs)."""
    holders: dict[tuple[str, str], list[str]] = {}
    for kind in kernel_kinds().kinds:
        holders.setdefault(("kind", kind.name), []).append("the kernel")
        holders.setdefault(("citation prefix", kind.cited_as), []).append("the kernel")
    for module_slug, declaration in modules:
        for name, cited_as in _declared(declaration):
            holders.setdefault(("kind", name), []).append(f"standard module {module_slug}")
            holders.setdefault(("citation prefix", cited_as), []).append(f"standard module {module_slug}")
    return [
        f"the {what} {value} is declared by {' and '.join(declarers)}; a kind has one declarer in a lock"
        for (what, value), declarers in sorted(holders.items())
        if len(declarers) > 1
    ]


def closed_lock_check(modules: Sequence[InForce], working_engines: Iterable[str]) -> LockCheck:
    manifests = [module.manifest for module in modules]
    statements = [
        LockedStatements(
            read_statements(module.manifest.module_slug, module.markdown),
            frozenset(module.manifest.retired_statements),
            module.state,
            module.unapplied,
        )
        for module in modules
    ]
    types = type_check(manifests, working_engines)
    problems = (
        requirement_rings(manifests)
        + citation_problems(statements)
        + principle_problems((module.manifest.module_slug, module.markdown) for module in modules)
        + kind_declarer_problems((module.manifest.module_slug, module.declaration) for module in modules)
        + list(types.problems)
    )
    return LockCheck(tuple(problems), types.notices)
