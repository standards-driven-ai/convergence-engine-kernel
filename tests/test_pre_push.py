import io
from pathlib import Path

import pytest

from convergence_engine_kernel.change_trailers.commit_checks import CommitRange
from convergence_engine_kernel.change_trailers.pre_push import PushedRange, default_branch_name, pushed_ranges
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.lint.cli import main as lint_main
from tests.change_trailers_repository import TrailerRepository, change_uuid

ZEROS = "0" * 40
LOCAL, REMOTE = "a" * 40, "b" * 40


class TestDefaultBranchName:
    @pytest.mark.parametrize(("ref", "name"), [("refs/remotes/origin/main", "main"), ("refs/heads/trunk", "trunk"), ("main", "main")])
    def test_it_is_the_branch_the_ref_names(self, ref: str, name: str) -> None:
        assert default_branch_name(ref) == name


class TestPushedRanges:
    def test_an_existing_branch_is_read_from_the_default_branch_as_ci_reads_it(self) -> None:
        ranges = pushed_ranges([f"refs/heads/work {LOCAL} refs/heads/work {REMOTE}"], "refs/remotes/origin/main")
        assert ranges == [PushedRange(CommitRange("refs/remotes/origin/main", LOCAL, False), False)]

    def test_a_new_branch_is_read_from_the_default_branch(self) -> None:
        ranges = pushed_ranges([f"refs/heads/work {LOCAL} refs/heads/work {ZEROS}"], "refs/remotes/origin/trunk")
        assert ranges == [PushedRange(CommitRange("refs/remotes/origin/trunk", LOCAL, False), False)]

    def test_a_push_to_the_default_branch_is_marked_so(self) -> None:
        ranges = pushed_ranges([f"refs/heads/main {LOCAL} refs/heads/main {REMOTE}"], "refs/remotes/origin/main")
        assert ranges == [PushedRange(CommitRange(REMOTE, LOCAL, True), True)]
        other = pushed_ranges([f"refs/heads/main {LOCAL} refs/heads/main {REMOTE}"], "refs/remotes/origin/trunk")
        assert other == [PushedRange(CommitRange("refs/remotes/origin/trunk", LOCAL, False), False)]

    def test_a_deletion_sends_nothing_and_blank_lines_are_skipped(self) -> None:
        assert pushed_ranges(["", f"(delete) {ZEROS} refs/heads/old {REMOTE}"], "refs/heads/main") == []

    def test_a_longer_all_zeros_name_also_means_no_commit(self) -> None:
        ranges = pushed_ranges([f"refs/heads/work {LOCAL} refs/heads/work {'0' * 64}"], "refs/heads/main")
        assert ranges[0].commit_range.base == "refs/heads/main"

    def test_a_line_that_is_not_four_fields_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="four fields"):
            pushed_ranges(["refs/heads/work abc"], "refs/heads/main")


class TestThePrePushCheck:
    def _pushing(self, tmp_path: Path) -> tuple[TrailerRepository, str]:
        repository = TrailerRepository(tmp_path / "repository")
        repository.write("README.md", "start\n")
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first")
        repository.write("src/a.py", "a\n")
        repository.commit("work")
        return repository, repository.head()

    def _run(self, repository: TrailerRepository, line: str, monkeypatch: pytest.MonkeyPatch) -> int:
        monkeypatch.setattr("sys.stdin", io.StringIO(line + "\n"))
        return lint_main(["commits", "--pre-push", "--root", str(repository.root)])

    def test_an_unsigned_change_may_be_pushed_for_review(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        repository, head = self._pushing(tmp_path)
        assert self._run(repository, f"refs/heads/work {head} refs/heads/work {ZEROS}", monkeypatch) == 0

    def test_an_unsigned_change_may_not_be_pushed_to_the_default_branch(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository, head = self._pushing(tmp_path)
        main = repository.git("rev-parse", "main").stdout.strip()
        assert self._run(repository, f"refs/heads/work {head} refs/heads/main {main}", monkeypatch) == 1
        assert "CHANGE_REVIEWED" in capsys.readouterr().out

    def test_a_commit_naming_no_change_stops_the_push(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository, _ = self._pushing(tmp_path)
        repository.write("src/b.py", "b\n")
        repository.commit("untrailered", "--no-verify")
        assert self._run(repository, f"refs/heads/work {repository.head()} refs/heads/work {ZEROS}", monkeypatch) == 1
        assert "CHANGE_COMMIT_TRAILED" in capsys.readouterr().out

    def test_a_second_push_of_a_branch_still_reads_its_change_as_open(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository, first = self._pushing(tmp_path)
        repository.write("src/b.py", "b\n")
        repository.commit("more", "--trailer", f"Change-UUID: {change_uuid(1)}")
        assert self._run(repository, f"refs/heads/work {repository.head()} refs/heads/work {first}", monkeypatch) == 0
        assert "already merged" not in capsys.readouterr().out

    def test_base_and_pre_push_are_exclusive(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit):
            lint_main(["commits", "--pre-push", "--base", "main", "--root", str(tmp_path)])
