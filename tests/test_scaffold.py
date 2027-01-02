"""engine-scaffold: what a created engine repository holds, and what the scaffold refuses."""

import datetime
import json
import os
import re
import subprocess
import tomllib
from pathlib import Path, PurePosixPath

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument, KernelError, MalformedDocument, TargetCollision
from convergence_engine_kernel.harness.install import UNCHANGED, install
from convergence_engine_kernel.harness.installations import CLAUDE_CODE, OPENCODE, merged_claude_code_settings
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.text_checks import check_own_files_cited_by_path
from convergence_engine_kernel.review.battery import ReviewerFileDrift, read_review_config, reviewer_file_drift
from convergence_engine_kernel.scaffold.cli import main as scaffold_main
from convergence_engine_kernel.scaffold.create import (
    Locker,
    create_engine_repository,
    lock_environment,
    use_repository_hooks,
    workspace_only_templates,
)
from convergence_engine_kernel.scaffold.plan import EngineIdentity, exclude_newer_for, output_path, plan_engine_files
from tests.conftest import KERNEL_REV

KERNEL_ROOT = Path(__file__).resolve().parents[1]
REVIEWER_FILES = [
    ".agent-definitions/agents/guard-decision-retrospective.md",
    ".agent-definitions/agents/guard-explain-back-reader-a.md",
    ".agent-definitions/agents/guard-explain-back-reader-b.md",
    ".agent-definitions/agents/guard-external-claims.md",
    ".agent-definitions/agents/guard-hidden-choice.md",
    ".agent-definitions/agents/guard-intake-completeness.md",
    ".agent-definitions/agents/guard-privacy-and-forbidden-names.md",
    ".agent-definitions/agents/guard-ratification-backing.md",
    ".agent-definitions/agents/guard-reference-integrity.md",
    ".agent-definitions/agents/guard-reference-semantics.md",
    ".agent-definitions/agents/guard-ruling-conformance.md",
    ".agent-definitions/agents/guard-standard-form.md",
    ".agent-definitions/agents/guard-standards-conformance.md",
    ".agent-definitions/agents/guard-token-efficiency.md",
    ".agent-definitions/agents/guard-versioning-semantics.md",
    ".agent-definitions/skills/review-battery.md",
]
EXPECTED_FILES = sorted(
    [
        *REVIEWER_FILES,
        ".claude/settings.json",
        ".engine-lint.yaml",
        ".engine-review.yaml",
        ".gitattributes",
        ".githooks/commit-msg",
        ".githooks/pre-commit",
        ".githooks/pre-push",
        ".github/workflows/commits.yml",
        ".github/workflows/pre-commit.yml",
        ".gitignore",
        ".opencode/plugins/engine-stop-guard.js",
        ".python-version",
        "CLAUDE.md",
        "README.md",
        "Taskfile.yml",
        "backlog/README.md",
        "guardrails/bookkeeping_guardrails/__init__.py",
        "guardrails/bookkeeping_guardrails/hybrid.py",
        "guardrails/registry.md",
        "decisions/registry.md",
        "engine.yaml",
        "guidelines/registry.md",
        "pyproject.toml",
        "registries/registry.md",
        "templates/documents/agent-definition.template.md",
        "templates/documents/ask.template.md",
        "templates/documents/assumption.template.md",
        "templates/documents/attestation.template.md",
        "templates/documents/backlog.template.md",
        "templates/documents/change.template.md",
        "templates/documents/checklist.template.md",
        "templates/documents/decision.template.md",
        "templates/documents/fact.template.md",
        "templates/documents/guardrail.template.md",
        "templates/documents/guideline.template.md",
        "templates/documents/index-registry.template.md",
        "templates/documents/objection.template.md",
        "templates/documents/pattern.template.md",
        "templates/documents/principle.template.md",
        "templates/documents/registry.template.md",
        "templates/documents/source.template.md",
        "templates/documents/source-forms/compilation.template.md",
        "templates/documents/source-forms/conversation-record.template.md",
        "templates/documents/source-forms/outbound-text.template.md",
        "templates/documents/source-forms/received-document.template.md",
        "templates/documents/source-forms/research-report.template.md",
        "templates/documents/source-forms/statement.template.md",
        "templates/documents/source-forms/surface-capture.template.md",
        "templates/documents/source-forms/test-result.template.md",
        "templates/documents/source-forms/working-document.template.md",
        "templates/documents/tension.template.md",
        "templates/documents/waiver.template.md",
    ]
)


DEFAULT_INPUTS = {
    "engine_slug": "bookkeeping",
    "engine_name": "Bookkeeping",
    "engine_purpose": "Ledgers kept in balance.",
    "kernel_rev": KERNEL_REV,
}


def create(
    into: Path, *, lock: Locker | None = None, replace: frozenset[PurePosixPath] = frozenset(), input_changes: dict[str, str] | None = None
) -> list[PurePosixPath]:
    inputs = DEFAULT_INPUTS | (input_changes or {})
    return create_engine_repository(
        into=into,
        engine_slug=inputs["engine_slug"],
        engine_name=inputs["engine_name"],
        engine_purpose=inputs["engine_purpose"],
        kernel_rev=inputs["kernel_rev"],
        replace=set(replace),
        today=datetime.date(2026, 11, 25),
        lock=lock,
    )


class TestGeneratedRepository:
    def test_writes_exactly_the_templates(self, tmp_path: Path) -> None:
        assert [str(path) for path in create(tmp_path)] == EXPECTED_FILES
        written = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file())
        assert written == EXPECTED_FILES

    def test_engine_identity_is_minted_and_carries_the_inputs(self, tmp_path: Path) -> None:
        create(tmp_path)
        identity = yaml.safe_load((tmp_path / "engine.yaml").read_text())
        assert uuid_version(identity["engine_uuid"]) == 4
        assert identity["engine_slug"] == "bookkeeping"
        assert identity["engine_name"] == "Bookkeeping"
        assert identity["engine_purpose"] == "Ledgers kept in balance."
        assert identity["produced_result_kinds"] == []

    def test_each_creation_mints_new_uuids(self, tmp_path: Path) -> None:
        for name in "ab":
            (tmp_path / name).mkdir()
            create(tmp_path / name)
        first, second = (yaml.safe_load((tmp_path / name / "engine.yaml").read_text())["engine_uuid"] for name in "ab")
        assert first != second
        registry_a, registry_b = ((tmp_path / name / "decisions" / "registry.md").read_text() for name in "ab")
        assert registry_a.splitlines()[1] != registry_b.splitlines()[1]

    def test_inputs_reach_every_file_that_names_them(self, tmp_path: Path) -> None:
        create(tmp_path)
        assert (
            (tmp_path / "README.md")
            .read_text()
            .startswith("# bookkeeping-convergence-engine\n\nThe Bookkeeping convergence engine. Ledgers kept in balance")
        )
        assert (tmp_path / "CLAUDE.md").read_text().startswith("# bookkeeping-convergence-engine\n")
        pyproject = (tmp_path / "pyproject.toml").read_text()
        assert f'rev = "{KERNEL_REV}"' in pyproject
        assert 'exclude-newer = "2026-11-11T00:00:00Z"' in pyproject
        assert 'requires-python = ">=3.14"' in pyproject
        assert "`convergence-engine-kernel`" in (tmp_path / "README.md").read_text()

    def test_the_readme_and_the_agent_guide_take_the_repository_name_as_their_heading(self, tmp_path: Path) -> None:
        create(tmp_path)
        headings = [(tmp_path / name).read_text().splitlines()[0] for name in ("README.md", "CLAUDE.md")]
        assert headings == ["# bookkeeping-convergence-engine", "# bookkeeping-convergence-engine"]

    def test_the_agent_guide_carries_the_routing_guidance_at_the_pinned_commit(self, tmp_path: Path) -> None:
        create(tmp_path)
        guide = (tmp_path / "CLAUDE.md").read_text()
        assert "## Where a Change Belongs" in guide
        assert "`convergence-engine-kernel` `guidelines/repository-routing.md`, at the pinned commit" in guide
        assert "`bookkeeping-convergence-engine`" in guide and "`convergence-engine-standards` |" in guide
        assert (Path(__file__).resolve().parents[1] / "guidelines" / "repository-routing.md").is_file()

    def test_no_generated_file_cites_one_of_our_own_files_by_web_url(self, tmp_path: Path) -> None:
        """decision:2026-12-28-our-own-files-are-cited-by-repository-and-path: the templates name the kernel's files by
        repository and path, so no engine starts with a web citation the check would refuse."""
        create(tmp_path)
        generated = [path for path in tmp_path.rglob("*") if path.is_file() and ".git" not in path.parts]
        found = [
            finding
            for path in generated
            for finding in check_own_files_cited_by_path(str(path.relative_to(tmp_path)), path.read_text(encoding="utf-8"))
        ]
        assert found == []
        assert "`convergence-engine-kernel` `artifact-types/registry.md`" in (tmp_path / "README.md").read_text()

    def test_every_kernel_file_the_guides_name_ships_in_the_installed_kernel(self, tmp_path: Path) -> None:
        """A cited kernel file is read through the tooling, so each one the guides name is in the installed package."""
        create(tmp_path)
        guides = "".join((tmp_path / name).read_text() for name in ("README.md", "CLAUDE.md"))
        cited = set(re.findall(r"`convergence-engine-kernel` `([^`]+)`", guides))
        cited |= set(
            re.findall(r"`convergence-engine-kernel` at the pinned commit: ((?:`[^`]+`(?:, )?)+)", guides)[0].replace("`", "").split(", ")
        )
        shipped = tomllib.loads((KERNEL_ROOT / "pyproject.toml").read_text())["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
        assert {"artifact-types/registry.md", "document-kinds.yaml", "registries/terms.md", "guidelines/repository-routing.md"} <= cited
        assert sorted(path for path in cited if path.split("/")[0] not in shipped and path not in shipped) == []
        assert "benchmarks" not in shipped  # the comparison above can fail: not every kernel directory ships

    def test_the_guides_say_how_to_read_a_kernel_file_locally(self, tmp_path: Path) -> None:
        create(tmp_path)
        guide, readme = ((tmp_path / name).read_text() for name in ("CLAUDE.md", "README.md"))
        installed = "`.venv/lib/python3.14/site-packages/convergence_engine_kernel/kernel_data/`"
        assert "through the tooling" in guide and "`task context -- read KIND:SLUG [--section …]`" in guide and installed in guide
        assert "`task context -- read KIND:SLUG`" in readme and installed in readme
        tasks = yaml.safe_load((tmp_path / "Taskfile.yml").read_text())["tasks"]
        assert tasks["context"]["cmds"] == ["uv run --frozen engine-context-retrieval {{.CLI_ARGS}}"]
        assert (tmp_path / ".python-version").read_text().strip() == "3.14"

    def test_a_template_naming_the_retired_web_url_placeholder_is_refused(self) -> None:
        templates = {PurePosixPath("README.md.tmpl"): "See ${kernel_web_url}/blob/${kernel_rev}/registries/terms.md\n"}
        with pytest.raises(MalformedDocument, match="unknown placeholder"):
            plan_engine_files(EngineIdentity("0" * 32, "x", "X", "X."), KERNEL_REV, "2026-11-11T00:00:00Z", templates, {}, lambda: "0" * 32)

    def test_the_python_version_and_the_uv_cache_are_pinned_inside_the_repository(self, tmp_path: Path) -> None:
        create(tmp_path)
        assert (tmp_path / ".python-version").read_text() == "3.14\n"
        assert 'cache-dir = ".uv-cache"' in (tmp_path / "pyproject.toml").read_text()
        assert ".uv-cache/" in (tmp_path / ".gitignore").read_text().splitlines()
        assert 'UV_CACHE_DIR: "{{.ROOT_DIR}}/.uv-cache"' in (tmp_path / "Taskfile.yml").read_text()
        hook = (tmp_path / ".githooks" / "pre-commit").read_text()
        assert 'UV_CACHE_DIR="$PWD/.uv-cache"' in hook
        assert "run uv run --frozen ruff check ." in hook and "run uv run --frozen ty check" in hook

    def test_the_engines_tool_pins_are_the_kernels(self, tmp_path: Path) -> None:
        create(tmp_path)
        kernel_root = Path(__file__).resolve().parents[1]
        kernel_dev = tomllib.loads((kernel_root / "pyproject.toml").read_text())["dependency-groups"]["dev"]
        engine = tomllib.loads((tmp_path / "pyproject.toml").read_text())
        assert set(engine["dependency-groups"]["dev"]) <= set(kernel_dev)
        assert (
            engine["project"]["requires-python"]
            == tomllib.loads((kernel_root / "pyproject.toml").read_text())["project"]["requires-python"]
        )
        assert (kernel_root / ".python-version").read_text() == (tmp_path / ".python-version").read_text()

    def test_no_placeholder_or_template_name_survives(self, tmp_path: Path) -> None:
        create(tmp_path)
        for path in tmp_path.rglob("*"):
            if path.is_file():
                # `${{ … }}` is a GitHub Actions expression, not a placeholder left unfilled.
                assert re.search(r"\$\{(?!\{)", path.read_text()) is None, path
                assert not path.name.endswith(".tmpl") and not path.name.startswith("dot-")

    def test_patterns_are_documents_and_standard_form_reviews_patterns_and_guidelines(self, tmp_path: Path) -> None:
        create(tmp_path)
        raw = yaml.safe_load((tmp_path / ".engine-review.yaml").read_text(encoding="utf-8"))
        assert "patterns/**" in raw["surfaces"]["documents"] and "guidelines/**" in raw["surfaces"]["guidance"]
        assert raw["guardrails"]["standard-form"] == ["documents", "guidance"]

    def test_guardrails_are_governed_and_indexed_like_every_document_home(self, tmp_path: Path) -> None:
        create(tmp_path)
        config = yaml.safe_load((tmp_path / ".engine-lint.yaml").read_text(encoding="utf-8"))
        assert "guardrails" in config["governed_dirs"]
        assert "index_registries" not in config
        index = (tmp_path / "guardrails" / "registry.md").read_text(encoding="utf-8")
        assert "registry_slug: guardrails\n" in index and index.rstrip().endswith("| --- | --- |")

    def test_the_review_battery_is_configured_and_its_reviewer_files_current(self, tmp_path: Path) -> None:
        create(tmp_path)
        git = ["git", "-C", str(tmp_path)]
        subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
        assert reviewer_file_drift(tmp_path) == ReviewerFileDrift([], [])
        config = read_review_config(tmp_path)
        assert config.base == "main" and "headless" not in yaml.safe_load((tmp_path / ".engine-review.yaml").read_text())
        assert yaml.safe_load((tmp_path / ".engine-review.yaml").read_text())["change_signer"] == "person"
        assert config.agent_models.model_of("guard-explain-back-reader-b") != config.agent_models.model_of("guard-explain-back-reader-a")
        assert "run uv run --frozen engine-review write-reviewers --check" in (tmp_path / ".githooks" / "pre-commit").read_text()
        assert "engine-review {{.CLI_ARGS}}" in (tmp_path / "Taskfile.yml").read_text()
        ignored = (tmp_path / ".gitignore").read_text().splitlines()
        assert ".engine-review.local.yaml" in ignored and ".claude/guard-reports/" in ignored

    def test_the_workflow_is_the_kernels_with_the_same_pinned_actions(self, tmp_path: Path) -> None:
        create(tmp_path)
        kernel = yaml.safe_load((Path(__file__).resolve().parents[1] / ".github" / "workflows" / "pre-commit.yml").read_text())
        engine = yaml.safe_load((tmp_path / ".github" / "workflows" / "pre-commit.yml").read_text())
        assert [step.get("uses") for step in engine["jobs"]["pre-commit"]["steps"]] == [
            step.get("uses") for step in kernel["jobs"]["pre-commit"]["steps"]
        ]
        assert engine["jobs"]["pre-commit"]["steps"][-1]["run"] == "task pre-commit"

    def test_the_commits_workflow_is_the_kernels_own(self, tmp_path: Path) -> None:
        create(tmp_path)
        kernel = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "commits.yml"
        assert (tmp_path / ".github" / "workflows" / "commits.yml").read_text() == kernel.read_text()

    def test_the_hook_is_executable_and_other_files_are_not(self, tmp_path: Path) -> None:
        create(tmp_path)
        assert os.access(tmp_path / ".githooks" / "pre-commit", os.X_OK)
        assert os.access(tmp_path / ".githooks" / "commit-msg", os.X_OK)
        assert os.access(tmp_path / ".githooks" / "pre-push", os.X_OK)
        assert not os.access(tmp_path / "README.md", os.X_OK)

    def test_the_commit_msg_hook_runs_the_trailer_command_on_the_message(self, tmp_path: Path) -> None:
        create(tmp_path)
        hook = (tmp_path / ".githooks" / "commit-msg").read_text()
        assert 'exec uv run --frozen engine-document add-change-trailer "$message"' in hook and 'message="$PWD/$1"' in hook

    def test_the_pre_push_hook_checks_what_a_push_sends_and_equals_the_kernels(self, tmp_path: Path) -> None:
        create(tmp_path)
        hook = (tmp_path / ".githooks" / "pre-push").read_text()
        assert "exec uv run --frozen engine-lint commits --pre-push" in hook
        assert hook == (Path(__file__).resolve().parents[1] / ".githooks" / "pre-push").read_text()

    def test_in_a_git_repository_the_scaffold_points_git_at_its_hooks(self, tmp_path: Path) -> None:
        subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
        create(tmp_path)
        configured = subprocess.run(["git", "-C", str(tmp_path), "config", "core.hooksPath"], capture_output=True, text=True, check=True)
        assert configured.stdout.strip() == ".githooks"

    def test_outside_git_the_scaffold_sets_no_hooks_path(self, tmp_path: Path) -> None:
        create(tmp_path)
        assert not use_repository_hooks(tmp_path / "backlog")

    def test_a_new_engine_requires_changes_and_keeps_squash_merging_off(self, tmp_path: Path) -> None:
        create(tmp_path)
        lint = yaml.safe_load((tmp_path / ".engine-lint.yaml").read_text())
        assert lint["changes_required"] is True and lint["squash_merge_allowed"] is False

    def test_templates_are_the_kernels_own(self, tmp_path: Path) -> None:
        create(tmp_path)
        kernel_templates = Path(__file__).resolve().parents[1] / "templates" / "documents"
        for template in (path for path in kernel_templates.rglob("*") if path.is_file()):
            relative = template.relative_to(kernel_templates)
            copied = tmp_path / "templates" / "documents" / relative
            if relative.parts[0] in workspace_only_templates():
                assert not copied.exists()
            else:
                assert copied.read_text() == template.read_text()

    def test_every_harness_hook_is_written_and_committed_so_a_clone_needs_no_install(self, tmp_path: Path) -> None:
        create(tmp_path)
        settings = json.loads((tmp_path / ".claude" / "settings.json").read_text())
        assert (
            list(settings) == ["hooks", "env"]
            and settings["env"] == {"TZ": "UTC"}
            and list(settings["hooks"]) == ["SessionStart", "Stop", "SubagentStart", "SubagentStop"]
        )
        assert settings == merged_claude_code_settings({})  # exactly what engine-harness install writes
        plugin = KERNEL_ROOT / "templates" / "engine-repository" / "dot-opencode" / "plugins" / "engine-stop-guard.js.tmpl"
        assert (tmp_path / ".opencode" / "plugins" / "engine-stop-guard.js").read_text() == plugin.read_text()
        subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)
        ignored = subprocess.run(
            ["git", "check-ignore", ".claude/settings.json", ".opencode/plugins/engine-stop-guard.js"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert ignored.stdout == ""  # neither is ignored, so the first commit carries both

    @pytest.mark.usefixtures("without_shipped_definitions")
    def test_installing_after_the_scaffold_changes_no_hook(self, tmp_path: Path) -> None:
        create(tmp_path)
        outcomes = {
            each.path.relative_to(tmp_path).as_posix(): each.outcome for each in install(tmp_path, [CLAUDE_CODE, OPENCODE]).installed
        }
        assert outcomes[".claude/settings.json"] == UNCHANGED and outcomes[".opencode/plugins/engine-stop-guard.js"] == UNCHANGED

    def test_the_files_the_installer_renders_from_the_kernels_definitions_are_ignored(self, tmp_path: Path) -> None:
        create(tmp_path)
        subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)
        rendered = [f".{harness}/agents/{agent}.md" for harness in ("claude", "opencode") for agent in ("guard-x", "consideration-x")]
        ignored = subprocess.run(["git", "check-ignore", *rendered], cwd=tmp_path, capture_output=True, text=True, check=False)
        assert ignored.stdout.split() == rendered

    def test_the_lock_step_runs_in_the_new_repository(self, tmp_path: Path) -> None:
        locked: list[Path] = []
        create(tmp_path, lock=locked.append)
        assert locked == [tmp_path]


class TestRefusals:
    @pytest.mark.parametrize(
        "changes",
        [
            {"engine_slug": "Software Design"},
            {"engine_slug": "software_design"},
            {"engine_name": ""},
            {"engine_name": " Bookkeeping"},
            {"engine_name": 'Say "hi"'},
            {"engine_purpose": "No full stop"},
            {"engine_purpose": "Two\nlines."},
            {"engine_purpose": "Costs $5."},
            {"kernel_rev": "main"},
            {"kernel_rev": KERNEL_REV[:12]},
        ],
    )
    def test_invalid_inputs_are_refused_and_nothing_is_written(self, tmp_path: Path, changes: dict[str, str]) -> None:
        with pytest.raises(InvalidArgument):
            create(tmp_path, input_changes=changes)
        assert list(tmp_path.iterdir()) == []

    def test_a_missing_target_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidArgument):
            create(tmp_path / "absent")

    def test_existing_files_are_never_overwritten_unless_named(self, tmp_path: Path) -> None:
        (tmp_path / "README.md").write_text("# Existing\n")
        with pytest.raises(TargetCollision, match=r"README\.md"):
            create(tmp_path)
        assert (tmp_path / "README.md").read_text() == "# Existing\n"
        assert sorted(path.name for path in tmp_path.iterdir()) == ["README.md"]

    def test_a_named_file_is_replaced(self, tmp_path: Path) -> None:
        (tmp_path / "README.md").write_text("# Existing\n")
        create(tmp_path, replace=frozenset({PurePosixPath("README.md")}))
        assert (tmp_path / "README.md").read_text().startswith("# bookkeeping-convergence-engine")

    def test_naming_a_file_the_scaffold_does_not_write_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidArgument, match=r"docs/plan\.md"):
            create(tmp_path, replace=frozenset({PurePosixPath("docs/plan.md")}))


class TestPlanning:
    def test_exclude_newer_is_fourteen_days_back(self) -> None:
        assert exclude_newer_for(datetime.date(2026, 1, 5)) == "2025-12-22T00:00:00Z"

    @pytest.mark.parametrize(
        "template, output",
        [
            ("dot-gitignore.tmpl", ".gitignore"),
            ("dot-githooks/pre-commit.tmpl", ".githooks/pre-commit"),
            ("decisions/registry.md.tmpl", "decisions/registry.md"),
        ],
    )
    def test_output_paths(self, template: str, output: str) -> None:
        assert output_path(PurePosixPath(template)) == PurePosixPath(output)

    def test_a_template_without_the_suffix_is_refused(self) -> None:
        with pytest.raises(MalformedDocument):
            output_path(PurePosixPath("README.md"))

    def test_a_failed_lock_is_raised(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text("not toml [")
        with pytest.raises(KernelError, match="uv lock failed"):
            lock_environment(tmp_path)


class TestCli:
    def test_create_lists_what_it_wrote(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        code = scaffold_main(
            [
                "create",
                "--into",
                str(tmp_path),
                "--engine-slug",
                "bookkeeping",
                "--engine-name",
                "Bookkeeping",
                "--engine-purpose",
                "Words for readers.",
                "--kernel-rev",
                KERNEL_REV,
                "--no-lock",
            ]
        )
        assert code == 0
        assert capsys.readouterr().out.splitlines() == EXPECTED_FILES

    def test_a_refusal_exits_2(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        code = scaffold_main(
            [
                "create",
                "--into",
                str(tmp_path),
                "--engine-slug",
                "x",
                "--engine-name",
                "X",
                "--engine-purpose",
                "X.",
                "--kernel-rev",
                "abc",
                "--no-lock",
            ]
        )
        assert code == 2
        assert "--kernel-rev" in capsys.readouterr().err

    def test_the_command_is_create(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit) as exit_info:
            scaffold_main(["generate", "--into", str(tmp_path)])
        assert exit_info.value.code == 2
        assert list(tmp_path.iterdir()) == []


class TestNoWorkspaceLink:
    """An official repository names no workspace and sets no grant cutoff, so its lint says nothing about grants."""

    LINK_KEYS = ("members_and_grants_workspace_uuid", "grants_required_from_on")

    def test_the_scaffold_names_no_workspace_and_no_grant_cutoff(self, tmp_path: Path) -> None:
        create(tmp_path)
        text = (tmp_path / ".engine-lint.yaml").read_text()
        assert not any(key in text for key in self.LINK_KEYS)
        assert "workspace" not in text.lower()

    def test_the_cli_takes_no_workspace(self, tmp_path: Path) -> None:
        args = ["create", "--into", str(tmp_path), "--engine-slug", "bookkeeping", "--engine-name", "Bookkeeping"]
        with pytest.raises(SystemExit):
            scaffold_main([*args, "--engine-purpose", "W.", "--kernel-rev", KERNEL_REV, "--members-and-grants-workspace-uuid", "x"])

    def test_the_kernels_own_configuration_names_no_workspace(self) -> None:
        raw = yaml.safe_load((Path(__file__).parent.parent / ".engine-lint.yaml").read_text())
        assert not any(key in raw for key in self.LINK_KEYS)

    def test_a_new_engine_lints_with_no_grant_notices(self, tmp_path: Path) -> None:
        from tests.conftest import lint

        create(tmp_path)
        assert [finding for finding in lint(tmp_path, notices=True) if finding.check_id.startswith("GRANT")] == []
