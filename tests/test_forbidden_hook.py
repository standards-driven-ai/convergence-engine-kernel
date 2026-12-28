"""The hooks' forbidden-string check, `engine-review check-forbidden-strings`: only what a commit or a push adds, against the
strings the battery holds in force, read from the main checkout's local file in every worktree; never printing a string."""

import io
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.forbidden_hook import AddedForbiddenString, PushedRef, check_pushed, check_staged, pushed_refs

KERNEL_ROOT = Path(__file__).resolve().parents[1]
LOCAL_STRING = "Zephyrine"  # made-up forbidden strings; no output may carry them
WORKTREE_STRING = "Quillfeather"
COMMITTED_STRING = "Marrowvale"
NO_OBJECT = "0" * 40


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.invalid", *arguments],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def write_local_strings(checkout: Path, *strings: str) -> None:
    (checkout / ".engine-review.local.yaml").write_text(yaml.safe_dump({"forbidden_strings": list(strings)}))


def commit_file(root: Path, path: str, text: str, message: str) -> str:
    (root / path).write_text(text)
    git(root, "add", path)
    git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD").strip()


def located(found: tuple[AddedForbiddenString, ...]) -> list[tuple[int, bool, str, int | None, str | None]]:
    return [(each.match.string_number, each.match.from_local_file, each.match.path, each.match.line, each.commit) for each in found]


@pytest.fixture
def engine(engine_repository: Path) -> Path:
    """A scaffolded engine committed on `main`, its main checkout holding a local list of one string."""
    git(engine_repository, "init", "-q", "-b", "main")
    git(engine_repository, "add", "-A")
    git(engine_repository, "commit", "-q", "-m", "start")
    write_local_strings(engine_repository, LOCAL_STRING)
    return engine_repository


class TestStaged:
    def test_a_staged_line_or_path_carrying_a_string_is_found_by_number_and_place(self, engine: Path) -> None:
        (engine / "notes.md").write_text(f"one\nby {LOCAL_STRING.upper()}\n")
        (engine / f"{LOCAL_STRING.lower()}.md").write_text("clean\n")
        git(engine, "add", "-A")
        check = check_staged(engine)
        assert check.strings_in_force == 1
        assert located(check.found) == [(1, True, "notes.md", 2, None), (1, True, f"{LOCAL_STRING.lower()}.md", None, None)]

    def test_only_what_the_commit_adds_counts(self, engine: Path) -> None:
        commit_file(engine, "notes.md", f"by {LOCAL_STRING}\n", "an earlier commit, made before the list")
        (engine / "notes.md").write_text("rewritten\n")  # the commit removes the line
        (engine / "unstaged.md").write_text(f"by {LOCAL_STRING}\n")  # on disk, never staged
        git(engine, "add", "notes.md")
        assert check_staged(engine).found == ()

    def test_a_string_the_head_commits_stays_in_force_when_the_working_tree_drops_it(self, engine: Path) -> None:
        config_path = engine / ".engine-review.yaml"
        config = yaml.safe_load(config_path.read_text())
        commit_file(engine, ".engine-review.yaml", yaml.safe_dump(config | {"forbidden_strings": [COMMITTED_STRING]}), "list one")
        config_path.write_text(yaml.safe_dump(config | {"forbidden_strings": []}))
        (engine / "notes.md").write_text(f"by {COMMITTED_STRING}\n")
        git(engine, "add", "-A")
        check = check_staged(engine)
        assert check.strings_in_force == 2  # the committed string first, then the local file's
        assert located(check.found) == [(1, False, "notes.md", 1, None)]

    def test_a_first_commit_is_checked_against_the_local_list(self, engine_repository: Path) -> None:
        git(engine_repository, "init", "-q", "-b", "main")
        write_local_strings(engine_repository, LOCAL_STRING)
        (engine_repository / "notes.md").write_text(f"by {LOCAL_STRING}\n")
        git(engine_repository, "add", "-A")
        assert located(check_staged(engine_repository).found) == [(1, True, "notes.md", 1, None)]


class TestExistingContentNeverBlocks:
    """The hooks check what a commit or push adds; text already in the repository never blocks one, wherever it sits."""

    @pytest.fixture
    def carrying(self, engine: Path) -> Path:
        """A string committed before it was listed: in a file's lines and in another file's path."""
        commit_file(engine, "notes.md", f"one\nby {LOCAL_STRING}\nthree\n", "before the list")
        commit_file(engine, f"{LOCAL_STRING.lower()}.md", "clean\n", "a path carrying it, before the list")
        return engine

    def test_editing_another_line_of_a_file_holding_a_string_passes(self, carrying: Path) -> None:
        (carrying / "notes.md").write_text(f"one\nby {LOCAL_STRING}\nthree, edited\n")
        git(carrying, "add", "notes.md")
        assert check_staged(carrying).found == ()

    def test_editing_a_file_whose_path_carries_a_string_passes(self, carrying: Path) -> None:
        (carrying / f"{LOCAL_STRING.lower()}.md").write_text("edited\n")
        git(carrying, "add", "-A")
        assert check_staged(carrying).found == ()

    def test_deleting_a_file_whose_path_carries_a_string_passes(self, carrying: Path) -> None:
        git(carrying, "rm", "-q", f"{LOCAL_STRING.lower()}.md")
        assert check_staged(carrying).found == ()

    def test_renaming_within_paths_that_already_carry_it_passes(self, carrying: Path) -> None:
        git(carrying, "mv", f"{LOCAL_STRING.lower()}.md", f"{LOCAL_STRING.lower()}-renamed.md")
        assert check_staged(carrying).found == ()

    def test_renaming_into_a_path_carrying_a_string_is_refused(self, carrying: Path) -> None:
        git(carrying, "mv", "notes.md", f"docs-{LOCAL_STRING.lower()}.md")
        assert located(check_staged(carrying).found) == [(1, True, f"docs-{LOCAL_STRING.lower()}.md", None, None)]

    def test_pushing_an_edit_to_a_file_the_remote_already_holds_with_a_string_passes(self, carrying: Path, tmp_path: Path) -> None:
        bare = tmp_path / "remote.git"
        git(tmp_path, "init", "-q", "--bare", str(bare))
        git(carrying, "remote", "add", "origin", str(bare))
        git(carrying, "push", "-q", "origin", "main")
        pushed = git(carrying, "rev-parse", "HEAD").strip()
        head = commit_file(carrying, "notes.md", f"one\nby {LOCAL_STRING}\nthree, edited\n", "edits another line")
        assert check_pushed(carrying, f"refs/heads/main {head} refs/heads/main {pushed}\n").found == ()


class TestWorktree:
    def test_a_linked_worktree_reads_the_main_checkouts_list_and_adds_its_own(self, engine: Path, tmp_path: Path) -> None:
        linked = tmp_path / "linked"
        git(engine, "worktree", "add", "-q", str(linked), "-b", "other")
        write_local_strings(linked, WORKTREE_STRING)
        (linked / "notes.md").write_text(f"{LOCAL_STRING}\n{WORKTREE_STRING}\n")
        git(linked, "add", "notes.md")
        check = check_staged(linked)
        assert check.strings_in_force == 2
        assert located(check.found) == [(1, True, "notes.md", 1, None), (2, True, "notes.md", 2, None)]

    def test_without_its_own_file_a_worktree_still_holds_the_main_checkouts(self, engine: Path, tmp_path: Path) -> None:
        linked = tmp_path / "linked"
        git(engine, "worktree", "add", "-q", str(linked), "-b", "other")
        (linked / "notes.md").write_text(f"by {LOCAL_STRING}\n")
        git(linked, "add", "notes.md")
        assert located(check_staged(linked).found) == [(1, True, "notes.md", 1, None)]


class TestPushed:
    @pytest.fixture
    def remote(self, engine: Path, tmp_path: Path) -> Path:
        bare = tmp_path / "remote.git"
        git(tmp_path, "init", "-q", "--bare", str(bare))
        git(engine, "remote", "add", "origin", str(bare))
        git(engine, "push", "-q", "origin", "main")
        return bare

    def push_line(self, engine: Path, remote_object: str) -> str:
        return f"refs/heads/main {git(engine, 'rev-parse', 'HEAD').strip()} refs/heads/main {remote_object}\n"

    def test_a_string_a_later_commit_removes_is_still_refused(self, engine: Path, remote: Path) -> None:
        pushed_base = git(engine, "rev-parse", "HEAD").strip()
        adding = commit_file(engine, "notes.md", f"by {LOCAL_STRING}\n", "adds it")
        commit_file(engine, "notes.md", "clean\n", "removes it")
        check = check_pushed(engine, self.push_line(engine, pushed_base))
        assert located(check.found) == [(1, True, "notes.md", 1, adding)]

    def test_commits_the_remote_already_holds_are_not_checked_again(self, engine: Path, remote: Path) -> None:
        commit_file(engine, "notes.md", f"by {LOCAL_STRING}\n", "pushed before the string was listed")
        git(engine, "push", "-q", "origin", "main")
        pushed = git(engine, "rev-parse", "HEAD").strip()
        commit_file(engine, "other.md", "clean\n", "the new commit")
        assert check_pushed(engine, self.push_line(engine, pushed)).found == ()

    def test_a_new_branch_is_checked_from_what_no_remote_holds(self, engine: Path, remote: Path) -> None:
        git(engine, "checkout", "-q", "-b", "topic")
        adding = commit_file(engine, "notes.md", f"by {LOCAL_STRING}\n", "adds it")
        check = check_pushed(engine, f"refs/heads/topic {adding} refs/heads/topic {NO_OBJECT}\n")
        assert located(check.found) == [(1, True, "notes.md", 1, adding)]

    def test_a_deletion_pushes_nothing(self, engine: Path, remote: Path) -> None:
        assert check_pushed(engine, f"(delete) {NO_OBJECT} refs/heads/topic {'a' * 40}\n").found == ()

    def test_lines_must_have_four_fields(self) -> None:
        assert pushed_refs(f"refs/heads/a {'b' * 40} refs/heads/a {NO_OBJECT}\n\n") == (PushedRef("b" * 40, NO_OBJECT),)
        with pytest.raises(InvalidArgument, match="pre-push input"):
            pushed_refs("refs/heads/a only-three fields\n")


class TestCli:
    def test_a_match_blocks_and_is_reported_without_the_strings_text(self, engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        (engine / "notes.md").write_text(f"by {LOCAL_STRING}\n")
        git(engine, "add", "notes.md")
        assert review_main(["--root", str(engine), "check-forbidden-strings", "--staged"]) == 1
        output = capsys.readouterr()
        assert "- string 1 (local file): notes.md:1" in output.err
        assert LOCAL_STRING.lower() not in (output.out + output.err).lower()

    def test_a_clean_commit_passes_and_says_how_many_strings_were_checked(self, engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        (engine / "notes.md").write_text("clean\n")
        git(engine, "add", "notes.md")
        assert review_main(["--root", str(engine), "check-forbidden-strings", "--staged"]) == 0
        assert "1 forbidden string(s) in force; none in what this commit adds." in capsys.readouterr().out

    def test_the_push_form_reads_gits_lines_from_standard_input(
        self, engine: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        adding = commit_file(engine, "notes.md", f"by {LOCAL_STRING}\n", "adds it")
        monkeypatch.setattr("sys.stdin", io.StringIO(f"refs/heads/main {adding} refs/heads/main {NO_OBJECT}\n"))
        assert review_main(["--root", str(engine), "check-forbidden-strings", "--pushed"]) == 1
        assert f"notes.md:1 in commit {adding[:12]}" in capsys.readouterr().err

    def test_an_unreadable_list_blocks(self, engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        (engine / ".engine-review.local.yaml").write_text(yaml.safe_dump({"forbidden_strings": "not a list"}))
        assert review_main(["--root", str(engine), "check-forbidden-strings", "--staged"]) == 2
        assert "forbidden_strings must be a list" in capsys.readouterr().err


class TestTheHooks:
    @pytest.mark.parametrize("hook", ["pre-commit", "pre-push"])
    def test_the_kernels_hooks_and_the_engines_run_the_check(self, engine_repository: Path, hook: str) -> None:
        form = "--staged" if hook == "pre-commit" else "--pushed"
        for root in (KERNEL_ROOT, engine_repository):
            assert f"uv run --frozen engine-review check-forbidden-strings {form}" in (root / ".githooks" / hook).read_text()

    def test_the_engines_pre_push_hook_is_the_kernels(self, engine_repository: Path) -> None:
        assert (engine_repository / ".githooks" / "pre-push").read_text() == (KERNEL_ROOT / ".githooks" / "pre-push").read_text()

    @pytest.mark.parametrize("outcome", [0, 1])
    def test_the_pre_push_hook_hands_each_step_gits_lines_and_fails_when_a_step_fails(
        self, engine_repository: Path, tmp_path: Path, outcome: int
    ) -> None:
        git(engine_repository, "init", "-q", "-b", "main")
        stub = tmp_path / "bin"
        stub.mkdir()
        (stub / "uv").write_text(f'#!/bin/sh\necho "$*" >> "{tmp_path}/calls"\ncat >> "{tmp_path}/calls"\nexit {outcome}\n')
        (stub / "uv").chmod(0o755)
        line = f"refs/heads/main {'b' * 40} refs/heads/main {NO_OBJECT}"
        result = subprocess.run(
            ["sh", str(engine_repository / ".githooks" / "pre-push"), "origin", "url"],
            input=line + "\n",
            capture_output=True,
            text=True,
            env={"PATH": f"{stub}:/usr/bin:/bin"},
        )
        assert result.returncode == outcome
        assert (tmp_path / "calls").read_text() == f"run --frozen engine-review check-forbidden-strings --pushed\n{line}\n"


class TestThroughGit:
    """The engine's own hooks, run by git itself: a stand-in `uv` sends the forbidden-string check to this build's
    `engine-review` and passes every other step, so only the check decides."""

    @pytest.fixture
    def hooked(self, engine: Path, tmp_path: Path) -> dict[str, str]:
        stub = tmp_path / "bin"
        stub.mkdir()
        engine_review = Path(sys.executable).parent / "engine-review"
        (stub / "uv").write_text(
            '#!/bin/sh\n[ "$1" = run ] && shift\n[ "$1" = --frozen ] && shift\n'
            f'if [ "$1" = engine-review ] && [ "$2" = check-forbidden-strings ]; then shift; exec "{engine_review}" "$@"; fi\nexit 0\n'
        )
        (stub / "uv").chmod(0o755)
        git(engine, "config", "core.hooksPath", ".githooks")
        return dict(os.environ, PATH=f"{stub}{os.pathsep}{os.environ['PATH']}")

    def run_git(self, root: Path, environment: dict[str, str], *arguments: str) -> subprocess.CompletedProcess[str]:
        command = ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.invalid", *arguments]
        return subprocess.run(command, capture_output=True, text=True, env=environment, check=False)

    def test_the_pre_commit_hook_refuses_a_listed_string_and_passes_clean_content(self, engine: Path, hooked: dict[str, str]) -> None:
        (engine / "notes.md").write_text(f"by {LOCAL_STRING}\n")
        git(engine, "add", "notes.md")
        refused = self.run_git(engine, hooked, "commit", "-q", "-m", "carries it")
        assert refused.returncode != 0 and "- string 1 (local file): notes.md:1" in refused.stderr
        assert LOCAL_STRING.lower() not in (refused.stdout + refused.stderr).lower()
        (engine / "notes.md").write_text("clean\n")
        git(engine, "add", "notes.md")
        assert self.run_git(engine, hooked, "commit", "-q", "-m", "clean").returncode == 0

    def test_the_pre_push_hook_refuses_a_listed_string_and_passes_a_clean_push(
        self, engine: Path, hooked: dict[str, str], tmp_path: Path
    ) -> None:
        bare = tmp_path / "remote.git"
        git(tmp_path, "init", "-q", "--bare", str(bare))
        git(engine, "remote", "add", "origin", str(bare))
        assert self.run_git(engine, hooked, "push", "-q", "origin", "main").returncode == 0
        elsewhere = tmp_path / "a-clone-without-the-hooks"  # how a commit the pre-commit hook never saw arrives
        git(tmp_path, "clone", "-q", str(engine), str(elsewhere))
        adding = commit_file(elsewhere, "notes.md", f"by {LOCAL_STRING}\n", "made where the hooks are not installed")
        git(engine, "pull", "-q", "--ff-only", str(elsewhere), "main")
        refused = self.run_git(engine, hooked, "push", "-q", "origin", "main")
        assert refused.returncode != 0 and f"notes.md:1 in commit {adding[:12]}" in refused.stderr
        assert LOCAL_STRING.lower() not in (refused.stdout + refused.stderr).lower()

    def test_a_worktree_commit_is_refused_by_the_main_checkouts_list(self, engine: Path, hooked: dict[str, str], tmp_path: Path) -> None:
        linked = tmp_path / "linked"
        git(engine, "worktree", "add", "-q", str(linked), "-b", "other")
        (linked / "notes.md").write_text(f"by {LOCAL_STRING}\n")
        git(linked, "add", "notes.md")
        refused = self.run_git(linked, hooked, "commit", "-q", "-m", "carries it")
        assert refused.returncode != 0 and "- string 1 (local file): notes.md:1" in refused.stderr
