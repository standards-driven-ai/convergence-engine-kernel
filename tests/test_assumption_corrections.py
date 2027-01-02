"""A wrong Assumption trailer is corrected by a later commit, which may change nothing, carrying a repair trailer (a file
to add) or a release trailer (a file to drop); several commits may carry trailers for one Change or Assumption; where
squash merging is on, the Change's stored `assumption_paths` take the corrections its own commits make. Also what round 9
built and the rulings keep: `gap_in` names documents only, a document file is shown like any other file, and the hook refuses
an Assumption trailer on a commit holding a Change or Assumption record
(decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap)."""

from pathlib import Path

import pytest

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.changed_paths import assumption_paths_of, write_changed_paths
from convergence_engine_kernel.change_trailers.commit_checks import CommitRange, check_commits
from convergence_engine_kernel.context_retrieval import cli as context_cli
from convergence_engine_kernel.documents.create import GapIn, create_assumption
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.lint.config import MergePolicy
from convergence_engine_kernel.versions.history import path_trailer, path_trailers
from tests.change_trailers_repository import TrailerRepository
from tests.test_assumption_links import (
    ASSUMED,
    ASSUMPTION,
    C1,
    OTHER_ASSUMPTION,
    RATIFIED,
    SQUASH,
    TRAILER,
    assumption_text,
    relies_on,
    with_assumption,
)
from tests.written_by_values import MADE_BY_MEMBER

REPAIR = "Repairs-Assumption-Path"
RELEASE = "Releases-Assumption-Path"


def facts(
    commit: str, *, named: tuple[str, ...] = (), paths: tuple[str, ...] = (), **corrections: tuple[tuple[str, str], ...]
) -> git.CommitFacts:
    return git.CommitFacts(commit, ("p",), "t", (C1,), paths, named, corrections.get("repairs", ()), corrections.get("releases", ()))


class TestTheTrailerValue:
    def test_an_assumption_and_a_path(self) -> None:
        assert path_trailer(f"{ASSUMPTION} src/a b.py") == (ASSUMPTION, "src/a b.py")

    @pytest.mark.parametrize("value", ["", ASSUMPTION, " src/a.py"])
    def test_any_other_form_is_none(self, value: str) -> None:
        assert path_trailer(value) is None

    def test_several_values_are_read_and_malformed_ones_dropped(self) -> None:
        assert path_trailers(f"{ASSUMPTION} a.py\x1dbad\x1d{OTHER_ASSUMPTION} b.py") == ((ASSUMPTION, "a.py"), (OTHER_ASSUMPTION, "b.py"))


class TestStoredPathsTakeCorrections:
    def test_a_repair_adds_and_a_release_drops_in_order(self) -> None:
        commits = [
            facts("1", named=(ASSUMPTION,), paths=("a.py", "b.py")),
            facts("2", releases=((ASSUMPTION, "b.py"),)),
            facts("3", repairs=((ASSUMPTION, "c.py"),)),
        ]
        assert assumption_paths_of(commits) == {ASSUMPTION: frozenset({"a.py", "c.py"})}

    def test_a_repair_of_a_document_is_ignored_and_an_emptied_assumption_is_dropped(self) -> None:
        commits = [
            facts("1", repairs=((ASSUMPTION, "changes/2026/12/29/x.md"),)),
            facts("2", named=(OTHER_ASSUMPTION,), paths=("a.py",)),
            facts("3", releases=((OTHER_ASSUMPTION, "a.py"),)),
        ]
        assert assumption_paths_of(commits) == {}

    def test_write_changed_paths_stores_the_corrected_list(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True, "squash_merge_allowed": True})
        with_assumption(repository)
        repository.write("src/old.py", "OLD = 1\n")
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first")
        repository.commit("record")
        repository.select(1)
        repository.write("src/a.py", "A = 1\n")
        repository.write("src/b.py", "B = 1\n")
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        repository.commit(
            "correct", "--allow-empty", "--trailer", f"{RELEASE}: {ASSUMPTION} src/b.py", "--trailer", f"{REPAIR}: {ASSUMPTION} src/old.py"
        )
        write_changed_paths(repository.root, "main", SQUASH)
        fields = fields_of((repository.root / repository.change_path(1, "first")).read_text()) or {}
        assert fields["assumption_paths"] == {ASSUMPTION: ["src/a.py", "src/old.py"]}


class TestTheHook:
    def _repository(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        with_assumption(repository)
        repository.write("src/a.py", "A = 1\n")
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first")
        repository.commit("record")
        repository.select(1)
        return repository

    def test_an_empty_commit_may_carry_a_repair_and_a_release(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        result = repository.commit(
            "correct", "--allow-empty", "--trailer", f"{REPAIR}: {ASSUMPTION} src/a.py", "--trailer", f"{RELEASE}: {ASSUMPTION} src/b.py"
        )
        assert result.returncode == 0 and repository.trailers() == [C1]

    @pytest.mark.parametrize(
        ("trailer", "expected"),
        [
            (f"{REPAIR}: {OTHER_ASSUMPTION} src/a.py", "names no Assumption record"),
            (f"{REPAIR}: {ASSUMPTION} src/missing.py", "not in this commit's tree"),
            (f"{REPAIR}: {ASSUMPTION} assumptions/2026/12/2026-12-29-a-limit.md", "never rests on an Assumption"),
            (f"{RELEASE}: {ASSUMPTION}", "is not `ASSUMPTION_UUID PATH`"),
        ],
    )
    def test_a_wrong_correction_is_refused(self, tmp_path: Path, trailer: str, expected: str) -> None:
        repository = self._repository(tmp_path)
        refused = repository.commit("correct", "--allow-empty", "--trailer", trailer, check=False)
        assert refused.returncode != 0 and expected in refused.stderr

    def test_the_hook_still_refuses_an_assumption_trailer_beside_a_document(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.write("src/a.py", "A = 2\n")
        repository.write_change(1, "first", extra="# touched\n")
        refused = repository.commit("both", "--trailer", f"{TRAILER}: {ASSUMPTION}", check=False)
        assert refused.returncode != 0 and "commit" in refused.stderr and "on its own" in refused.stderr


class TestTheRangeCheck:
    def _pull_request(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        with_assumption(repository)
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first", extra=RATIFIED + relies_on(ASSUMPTION))
        repository.commit("record")
        repository.select(1)
        repository.write("src/a.py", "A = 1\n")
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        return repository

    def check(self, repository: TrailerRepository) -> list[str]:
        findings = check_commits(repository.root, CommitRange("main", "HEAD", False), MergePolicy(changes_required=True), frozenset())
        return [finding.message for finding in findings if finding.check_id == "ASSUMPTION_TRAILER_REPAIR"]

    def test_releasing_a_file_committed_under_it_passes(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.commit("release", "--allow-empty", "--trailer", f"{RELEASE}: {ASSUMPTION} src/a.py")
        assert self.check(repository) == []

    def test_releasing_a_file_never_committed_under_it_is_reported(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.commit("release", "--allow-empty", "--trailer", f"{RELEASE}: {ASSUMPTION} src/other.py")
        assert [message for message in self.check(repository) if "src/other.py" in message]

    def test_a_correction_naming_an_assumption_gone_at_the_tip_is_reported(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.commit("repair", "--allow-empty", "--trailer", f"{REPAIR}: {ASSUMPTION} src/a.py")
        repository.git("rm", "-q", "-r", "assumptions")
        repository.commit("drop", "--no-verify")
        assert [message for message in self.check(repository) if "not in the range's tip" in message]


class TestTheContextTool:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, hook=False)
        with_assumption(repository)
        repository.write_change(1, "first", extra=relies_on(ASSUMPTION))
        repository.write("src/a.py", "A = 1\n")
        repository.write("src/b.py", "B = 1\n")
        repository.write("guidelines/limits.md", "# Limits\n")
        repository.commit("start", "--trailer", f"Change-UUID: {C1}")
        repository.write("src/a.py", "A = 2\n")
        repository.write("src/wrong.py", "W = 1\n")
        repository.commit("rests", "--trailer", f"Change-UUID: {C1}", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        repository.write("src/a.py", "A = 3\n")
        repository.commit("more", "--trailer", f"Change-UUID: {C1}", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        return repository

    def files(self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]) -> str:
        assert context_cli.main(["--root", str(repository.root), "gather", "edit-document", ASSUMPTION]) == 0
        return capsys.readouterr().out.split("## Edges", 1)[1].split("## Items", 1)[0]

    def test_several_commits_carry_trailers_for_one_change_and_one_assumption(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        first = repository.git("rev-parse", "HEAD~1").stdout.strip()[:12]
        rows = [line for line in self.files(repository, capsys).splitlines() if "`src/a.py`" in line]
        assert len(rows) == 1 and first in rows[0]

    def test_a_repair_adds_a_file_from_its_commit_and_a_release_drops_one(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository.commit(
            "correct",
            "--allow-empty",
            "--trailer",
            f"Change-UUID: {C1}",
            "--trailer",
            f"{REPAIR}: {ASSUMPTION} src/b.py",
            "--trailer",
            f"{RELEASE}: {ASSUMPTION} src/wrong.py",
        )
        edges = self.files(repository, capsys)
        assert "src/wrong.py" not in edges
        assert [line for line in edges.splitlines() if "`src/b.py`" in line and repository.head()[:12] in line]

    def test_a_file_released_and_named_again_is_back(self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]) -> None:
        repository.commit(
            "release", "--allow-empty", "--trailer", f"Change-UUID: {C1}", "--trailer", f"{RELEASE}: {ASSUMPTION} src/wrong.py"
        )
        repository.write("src/wrong.py", "W = 2\n")
        repository.commit("again", "--trailer", f"Change-UUID: {C1}", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        assert "src/wrong.py" in self.files(repository, capsys)

    def test_a_document_file_starts_at_its_first_commit_under_it_with_no_version_shown(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository.write("guidelines/limits.md", "# Limits\n\nFive.\n")
        repository.commit("record rests", "--trailer", f"Change-UUID: {C1}", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        rows = [line for line in self.files(repository, capsys).splitlines() if "guidelines/limits.md" in line]
        assert len(rows) == 1 and repository.head()[:12] in rows[0] and " v1" not in rows[0]


class TestGapInTakesDocumentsOnly:
    def test_a_path_is_refused(self, tmp_path: Path) -> None:
        (tmp_path / "src").mkdir()
        (tmp_path / "src" / "a.py").write_text("A = 1\n")
        with pytest.raises(InvalidArgument):
            create_assumption(
                tmp_path,
                ASSUMED,
                "a-limit",
                "A limit",
                "missing-standard",
                MADE_BY_MEMBER,
                losses_if_wrong=["none"],
                gap_in=[GapIn("src/a.py")],
            )


class TestAReplacementPending:
    def test_an_assumption_a_draft_would_supersede_says_so_beside_its_standing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository = TrailerRepository(tmp_path, hook=False)
        with_assumption(repository)
        replacement = assumption_text(OTHER_ASSUMPTION, "a-new-limit").replace(
            "scope:", f'supersedes:\n  - {{document_kind: assumption, document_uuid: {ASSUMPTION}, document_title: "a-limit"}}\nscope:'
        )
        repository.write("assumptions/2026/12/2026-12-29-a-new-limit.md", replacement)
        repository.commit("start", "--trailer", f"Change-UUID: {C1}")
        assert context_cli.main(["--root", str(repository.root), "gather", "edit-document", ASSUMPTION]) == 0
        assert "replacement pending" in capsys.readouterr().out

    def test_an_assumption_nothing_would_supersede_says_nothing(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = TrailerRepository(tmp_path, hook=False)
        with_assumption(repository)
        repository.commit("start", "--trailer", f"Change-UUID: {C1}")
        assert context_cli.main(["--root", str(repository.root), "gather", "edit-document", ASSUMPTION]) == 0
        assert "replacement pending" not in capsys.readouterr().out


class TestAReleaseOfAPathAnEarlierSquashStored:
    """A later pull request may release a file an earlier squash-merged Change stored in `assumption_paths`: the squash
    commit carries no trailer, so the stored paths are what hold the file under the Assumption."""

    STORED = f"assumption_paths:\n  {ASSUMPTION}: [src/a.py]\n"

    def _squashed_then_released(self, tmp_path: Path, squash: bool) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"changes_required": True, "squash_merge_allowed": squash})
        with_assumption(repository)
        repository.write_change(1, "first", extra=RATIFIED + relies_on(ASSUMPTION) + self.STORED)
        repository.write("src/a.py", "A = 1\n")
        repository.commit("an earlier squash, with no trailer", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.commit("release", "--allow-empty", "--no-verify", "--trailer", f"{RELEASE}: {ASSUMPTION} src/a.py")
        return repository

    def findings(self, repository: TrailerRepository, policy: MergePolicy) -> list[str]:
        found = check_commits(repository.root, CommitRange("main", "HEAD", False), policy, frozenset())
        return [finding.message for finding in found if finding.check_id == "ASSUMPTION_TRAILER_REPAIR"]

    def test_where_squash_is_on_the_release_is_of_a_held_file(self, tmp_path: Path) -> None:
        assert self.findings(self._squashed_then_released(tmp_path, squash=True), SQUASH) == []

    def test_where_squash_is_off_stored_paths_hold_nothing_and_the_release_is_reported(self, tmp_path: Path) -> None:
        policy = MergePolicy(changes_required=True)
        assert [message for message in self.findings(self._squashed_then_released(tmp_path, squash=False), policy) if "src/a.py" in message]

    def test_the_context_tool_leaves_the_released_file_out(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = self._squashed_then_released(tmp_path, squash=True)
        assert context_cli.main(["--root", str(repository.root), "gather", "edit-document", ASSUMPTION]) == 0
        assert "src/a.py" not in capsys.readouterr().out.split("## Edges", 1)[1].split("## Items", 1)[0]
