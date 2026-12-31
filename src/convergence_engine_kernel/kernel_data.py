"""Locating the kernel's own files: its vocabularies, document templates and engine repository templates."""

import json
import re
from importlib.metadata import PackageNotFoundError, distribution
from importlib.resources import files
from pathlib import Path

from convergence_engine_kernel.errors import KernelDataMissing, MalformedDocument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.markdown import table_cells, table_values

_PACKAGED_DIRECTORY = "kernel_data"
# Relative to the kernel data root; an engine repository keeps its copies of the document templates at the same path.
DOCUMENT_TEMPLATES = "templates/documents"
ENGINE_REPOSITORY_TEMPLATES = "templates/engine-repository"
REVIEWER_TEMPLATES = "templates/review-agents"
REVIEW_BATTERY_CONTRACT = "guidelines/review-battery.md"
REVIEW_FINDINGS_PATTERN = "patterns/data-shape/review-findings.md"


def packaged_kernel_data() -> Path | None:
    """The kernel's data as an installed package carries it; None for an editable install."""
    packaged = Path(str(files("convergence_engine_kernel") / _PACKAGED_DIRECTORY))
    return packaged if (packaged / "registries").is_dir() else None


def pinned_kernel_commit() -> str | None:
    """The kernel commit this installation was built from, as the installer recorded it (PEP 610's `direct_url.json`);
    None for an editable install or one not made from git."""
    try:
        recorded = distribution("convergence-engine-kernel").read_text("direct_url.json")
    except PackageNotFoundError:
        return None
    try:
        found = json.loads(recorded or "null")
    except json.JSONDecodeError:
        return None
    vcs = found.get("vcs_info") if isinstance(found, dict) else None
    commit = vcs.get("commit_id") if isinstance(vcs, dict) else None
    return commit if isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit) else None


def kernel_data_root() -> Path:
    """The directory holding the kernel's data: `registries/`, `templates/`, `document-kinds.yaml`, its own documents
    (guardrails and guidelines among them).

    An installed kernel carries them inside the package; an editable install reads the repository root.
    """
    packaged = packaged_kernel_data()
    if packaged is not None:
        return packaged
    repository_root = Path(__file__).resolve().parents[2]
    if (repository_root / "registries").is_dir() and (repository_root / ENGINE_REPOSITORY_TEMPLATES).is_dir():
        return repository_root
    raise KernelDataMissing("the kernel's registries, document templates and engine repository templates were not found")


def read_vocabulary(registry_slug: str) -> frozenset[str]:
    path = kernel_data_root() / "registries" / f"{registry_slug}.md"
    if not path.is_file():
        raise KernelDataMissing(f"the kernel vocabulary registry:{registry_slug} is missing ({path})")
    values = table_values(split_front_matter(path.read_text(encoding="utf-8")).body)
    if not values:
        raise MalformedDocument(f"registry:{registry_slug} lists no values")
    return frozenset(values)


def read_role_capabilities() -> dict[str, tuple[str, ...]]:
    """Each role in `registry:roles`, with the capabilities it bundles."""
    path = kernel_data_root() / "registries" / "roles.md"
    if not path.is_file():
        raise KernelDataMissing(f"the kernel vocabulary registry:roles is missing ({path})")
    cells = table_cells(split_front_matter(path.read_text(encoding="utf-8")).body)
    return {role: tuple(re.findall(r"`([^`]+)`", capabilities)) for role, capabilities in cells.items()}


def read_template(template_name: str) -> str:
    path = kernel_data_root() / DOCUMENT_TEMPLATES / template_name
    if not path.is_file():
        raise KernelDataMissing(f"the kernel template {template_name} is missing ({path})")
    return path.read_text(encoding="utf-8")


def read_kernel_file(relative_path: str) -> str:
    """Any file in the kernel data root: a reviewer template, the review battery contract."""
    path = kernel_data_root() / relative_path
    if not path.is_file():
        raise KernelDataMissing(f"the kernel file {relative_path} is missing ({path})")
    return path.read_text(encoding="utf-8")
