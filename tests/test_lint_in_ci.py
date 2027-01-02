"""Lint in CI covers the records a pull request changes: CI passes the merge's first parent, the base, to the hook
(`task pre-commit -- --lint-since HEAD^1`), and the hook passes it to `engine-lint --since`."""

import subprocess
from pathlib import Path

import pytest
import yaml

from convergence_engine_kernel.lint.runner import lint_every_scope

KERNEL_ROOT = Path(__file__).resolve().parents[1]
ITEM = "---\nbacklog_item_uuid: 00000000-0000-4000-8000-00000000000{n}\n---\n\n# Item\n\nAs seen in pull request {n}.\n"


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.invalid", *arguments],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


@pytest.fixture
def merged_request(engine_repository: Path) -> Path:
    """A clean checkout of a merge commit, as CI checks out a pull request: one item on the base, one from the request."""
    root = engine_repository
    (root / "backlog" / "on-the-base.md").write_text(ITEM.format(n=1))
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "checkout", "-q", "-b", "request")
    (root / "backlog" / "in-the-request.md").write_text(ITEM.format(n=2))
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "request")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "Merge request into main", "request")
    return root


def citation_paths(root: Path, since: str) -> list[str]:
    return [finding.path for finding, _ in lint_every_scope(root, since, all_titles=False) if finding.check_id == "PULL_REQUEST_CITATION"]


class TestLintSinceTheBase:
    def test_since_the_merges_first_parent_lint_sees_the_requests_records(self, merged_request: Path) -> None:
        assert citation_paths(merged_request, "HEAD^1") == ["backlog/in-the-request.md"]

    def test_since_head_a_clean_checkout_sees_none(self, merged_request: Path) -> None:
        assert citation_paths(merged_request, "HEAD") == []


@pytest.mark.parametrize("arguments", [["--lint-since"], ["--since", "HEAD^1"], ["--lint-since", "HEAD^1", "extra"]])
class TestTheHooksArguments:
    def test_the_kernels_hook_refuses_anything_else(self, arguments: list[str]) -> None:
        result = subprocess.run(["sh", str(KERNEL_ROOT / ".githooks" / "pre-commit"), *arguments], capture_output=True, text=True)
        assert result.returncode == 2 and "--lint-since REV" in result.stderr

    def test_an_engines_hook_refuses_anything_else(self, engine_repository: Path, arguments: list[str]) -> None:
        git(engine_repository, "init", "-q", "-b", "main")
        result = subprocess.run(["sh", str(engine_repository / ".githooks" / "pre-commit"), *arguments], capture_output=True, text=True)
        assert result.returncode == 2 and "--lint-since REV" in result.stderr


def test_ci_passes_the_base_from_a_checkout_two_commits_deep() -> None:
    workflow = yaml.safe_load((KERNEL_ROOT / ".github" / "workflows" / "pre-commit.yml").read_text())
    steps = workflow["jobs"]["pre-commit"]["steps"]
    checkout = next(step for step in steps if str(step.get("uses", "")).startswith("actions/checkout@"))
    assert checkout["with"]["fetch-depth"] == 2
    assert steps[-1]["run"] == "task pre-commit -- --lint-since HEAD^1"
    assert '"$lint_since"' in (KERNEL_ROOT / ".githooks" / "pre-commit").read_text()


TRIPWIRE = "The merge's second parent is the pull request's head"


def tripwire_step(workflow_path: Path) -> dict[str, object]:
    steps = yaml.safe_load(workflow_path.read_text())["jobs"]["pre-commit"]["steps"]
    names = [step.get("name") for step in steps]
    assert names.index(TRIPWIRE) < len(steps) - 1  # before lint
    return dict(steps[names.index(TRIPWIRE)])


class TestTheParentOrderTripwire:
    @pytest.mark.parametrize("which", ["kernel", "engine"])
    def test_it_passes_when_the_second_parent_is_the_head_and_fails_otherwise(
        self, merged_request: Path, engine_repository: Path, which: str
    ) -> None:
        workflow = (KERNEL_ROOT if which == "kernel" else engine_repository) / ".github" / "workflows" / "pre-commit.yml"
        step = tripwire_step(workflow)
        assert step["if"] == "github.event_name == 'pull_request'"
        assert step["env"] == {"PULL_REQUEST_HEAD": "${{ github.event.pull_request.head.sha }}"}
        head, base = git(merged_request, "rev-parse", "HEAD^2").strip(), git(merged_request, "rev-parse", "HEAD^1").strip()
        for given, expected in ((head, 0), (base, 1)):
            result = subprocess.run(
                ["sh", "-c", str(step["run"])],
                cwd=merged_request,
                env={"PATH": "/usr/bin:/bin", "PULL_REQUEST_HEAD": given},
                capture_output=True,
            )
            assert result.returncode == expected
