"""Shared fixtures: deterministic UUIDs built by code, and a minimal valid engine repository."""

import datetime
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.runner import kernel_vocabularies, lint_repository
from convergence_engine_kernel.scaffold.create import create_engine_repository

KERNEL_REV = "0123456789abcdef0123456789abcdef01234567"

# Standard module fixtures are copies of another repository's standard modules, with their own code; their tests stay there.
collect_ignore_glob = ["fixtures/standard-modules/*"]


@pytest.fixture(autouse=True)
def isolated_machine_configuration(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Every test reads an empty machine configuration directory of its own, never the machine's real settings."""
    directory = tmp_path_factory.mktemp("machine-configuration")
    monkeypatch.setenv("ENGINE_WORKSPACE_DIRECTORY", str(directory / "workspaces.yaml"))
    return directory


@pytest.fixture(autouse=True)
def harness_names_the_main_session(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test runs as the main session on a tested model in Claude Code's shell, whatever shell runs the tests
    (artifact-types/registry.md § What Made a Document); a test of another case sets or removes the variables itself."""
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.delenv("OPENCODE", raising=False)
    monkeypatch.setenv("CLAUDE_EFFORT", "high")
    monkeypatch.setenv("ENGINE_AGENT_NAME", "engine-lead")
    monkeypatch.setenv("ENGINE_AGENT_MODEL", "claude-opus-5-5")


def outside_a_harness(monkeypatch: pytest.MonkeyPatch) -> None:
    """A person's own terminal: no harness marker and no agent variables."""
    for variable in ("CLAUDECODE", "OPENCODE", "CLAUDE_EFFORT", "ENGINE_AGENT_NAME", "ENGINE_AGENT_MODEL"):
        monkeypatch.delenv(variable, raising=False)


def fixed_uuid(number: int, version: int) -> str:
    return str(uuid.UUID(int=number, version=version))


@pytest.fixture
def document_minter() -> Callable[[], str]:
    counter: Iterator[int] = iter(range(1, 10_000))
    return lambda: fixed_uuid(next(counter), 4)


@pytest.fixture
def engine_repository(tmp_path: Path, document_minter: Callable[[], str]) -> Path:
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
        mint_registry_uuid=document_minter,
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
