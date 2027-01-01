"""Shared fixtures: deterministic UUIDs built by code, and a minimal valid engine repository."""

import datetime
import uuid
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.configuration.keys import kernel_configuration_keys
from convergence_engine_kernel.configuration.merging import merged
from convergence_engine_kernel.configuration.old_layout import new_layout
from convergence_engine_kernel.configuration.sources import kernel_defaults_by_section
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.runner import lint_repository
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.scaffold.create import create_engine_repository
from convergence_engine_kernel.vocabularies import kernel_vocabularies

KERNEL_REV = "0123456789abcdef0123456789abcdef01234567"

# Standard module fixtures are copies of another repository's standard modules, with their own code; their tests stay there.
collect_ignore_glob = ["fixtures/standard-modules/*"]


@pytest.fixture(autouse=True)
def isolated_machine_configuration(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Every test runs in a home of its own, so `local.workspace_directory`'s default names an empty machine configuration
    directory, never the machine's real settings. Returns that directory."""
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    directory = home / ".config" / "convergence-engine"
    directory.mkdir(parents=True)
    return directory


@pytest.fixture
def workspace_directory(isolated_machine_configuration: Path) -> Path:
    """The workspace directory file `local.workspace_directory` names by default in a test."""
    return isolated_machine_configuration / "workspaces.yaml"


def configuration_path(root: Path, section: str, directory: str = "engine-managed", under: str = "") -> Path:
    """`{under}/.engine-configuration/{directory}/{section}.yaml` in `root`."""
    return (root / under if under else root) / ".engine-configuration" / directory / f"{section}.yaml"


def write_configuration(root: Path, section: str, values: Mapping[str, Any], directory: str = "engine-managed", under: str = "") -> Path:
    """Write one configuration file whole, replacing any there."""
    path = configuration_path(root, section, directory, under)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(dict(values), sort_keys=False), encoding="utf-8")
    return path


def add_configuration(root: Path, section: str, values: Mapping[str, Any], directory: str = "engine-managed", under: str = "") -> Path:
    """Merge `values` into one configuration file, keeping what it already sets; a null removes a key."""
    path = configuration_path(root, section, directory, under)
    current = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else None
    combined = dict(current or {})
    for key, value in values.items():
        if value is None:
            combined.pop(key, None)
        else:
            combined[key] = value
    return write_configuration(root, section, combined, directory, under)


def write_as_old_file(root: Path, old_file: str, mapping: Mapping[str, Any] | None) -> list[Path]:
    """Write what an old-layout file (`.engine-review.yaml`, `.engine-lint.yaml`, `group-configuration.yaml`, …, a path
    relative to `root`) held, as the configuration directory holds it, so the settings resolve to exactly `mapping`: the move
    `engine-migrate` makes. Each file it writes replaces any there; the paths written."""
    files = new_layout({old_file: dict(mapping or {})}, kernel_configuration_keys(), kernel_defaults_by_section())
    written = []
    for relative, values in files.items():
        path = root / relative
        current = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() and "/group-managed/" in relative else None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(merged(current or {}, values) if current else values, sort_keys=False), encoding="utf-8")
        written.append(path)
    return written


def fixed_uuid(number: int, version: int) -> str:
    return str(uuid.UUID(int=number, version=version))


@pytest.fixture
def record_minter() -> Callable[[], str]:
    counter: Iterator[int] = iter(range(1, 10_000))
    return lambda: fixed_uuid(next(counter), 4)


@pytest.fixture
def engine_repository(tmp_path: Path, record_minter: Callable[[], str]) -> Path:
    create_engine_repository(
        into=tmp_path,
        engine_slug="software-design",
        engine_name="Software Design",
        engine_purpose="Designs software systems.",
        kernel_rev=KERNEL_REV,
        replace=set(),
        today=datetime.date(2026, 11, 25),
        lock=None,
        mint_engine_uuid=lambda: fixed_uuid(99, 4),
        mint_registry_uuid=record_minter,
    )
    return tmp_path


def lint(root: Path, changed: frozenset[str] | None = None, notices: bool = False) -> list[Finding]:
    """Every finding lint reports on a repository, with the kernel's own kinds and vocabularies; notices, which never
    fail, only when asked."""
    kinds = kernel_kinds()
    config = read_config(root, kinds)
    findings = lint_repository(root, config, kernel_vocabularies(kinds), changed, kinds)
    return [finding for finding in findings if notices or config.severities[finding.check_id] != "notice"]


def check_ids(findings: list[Finding]) -> list[str]:
    return [finding.check_id for finding in findings]


@pytest.fixture
def without_shipped_definitions(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Install only the repository's own agent definitions, not the kernel's shipped ones, for tests that count files."""
    monkeypatch.setattr("convergence_engine_kernel.harness.install.SHIPPED_DEFINITIONS", tmp_path / "no-shipped-definitions")
