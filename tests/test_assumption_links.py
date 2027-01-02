"""An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is
(decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap): the trailer in the
hook, the repair and the range checks, the context tool's reading of it, `gap_in` as the tool writes it, and its lint."""

import datetime
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from convergence_engine_kernel.change_trailers.assumption_trailers import (
    add_assumption_trailers,
    assumption_uuids_at,
    never_rests,
)
from convergence_engine_kernel.change_trailers.changed_paths import write_changed_paths
from convergence_engine_kernel.change_trailers.commit_checks import CommitRange, check_commits
from convergence_engine_kernel.context_retrieval import cli as context_cli
from convergence_engine_kernel.context_retrieval import store
from convergence_engine_kernel.documents.create import GapIn, create_assumption, gap_in_argument
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.config import MergePolicy
from convergence_engine_kernel.lint.exception_checks import check_assumption_gaps
from tests.change_trailers_repository import TrailerRepository, change_uuid
from tests.conftest import fixed_uuid
from tests.written_by_values import MADE_BY_MEMBER, MEMBER

TRAILER = "Relies-On-Assumption-UUID"
ASSUMPTION = fixed_uuid(201, 4)
OTHER_ASSUMPTION = fixed_uuid(202, 4)
GUIDELINE = fixed_uuid(203, 4)
C1 = change_uuid(1)
REQUIRED = MergePolicy(changes_required=True)
SQUASH = MergePolicy(changes_required=True, squash_merge_allowed=True)
ASSUMED = datetime.datetime(2026, 12, 29, 9, 0, 0, tzinfo=datetime.UTC)
RATIFIED = (
    "ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2026-12-29, "
    "stated_at: 2026-12-29T12:00:00Z}\n"
)


def assumption_text(assumption_uuid: str, slug: str) -> str:
    return (
        f'---\nassumption_uuid: {assumption_uuid}\nassumption_slug: 2026-12-29-{slug}\ntitle: "{slug}"\n'
        "document_schema_version: 2\nscope: {scope_kind: repository-wide}\n---\n\n# " + slug + "\n"
    )


def with_assumption(repository: TrailerRepository, assumption_uuid: str = ASSUMPTION, slug: str = "a-limit") -> None:
    repository.write(f"assumptions/2026/12/2026-12-29-{slug}.md", assumption_text(assumption_uuid, slug))


def trailers(repository: TrailerRepository, revision: str = "HEAD") -> list[str]:
    output = repository.git("log", "-1", f"--format=%(trailers:key={TRAILER},valueonly)", revision).stdout
    return [line.strip() for line in output.splitlines() if line.strip()]


def relies_on(assumption_uuid: str) -> str:
    return f'relies_on_assumptions:\n  - {{document_kind: assumption, document_uuid: {assumption_uuid}, document_title: "a-limit"}}\n'


class TestTheHook:
    def _repository(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        with_assumption(repository)
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first")
        repository.commit("record")
        repository.select(1)
        return repository

    def test_a_trailer_naming_an_assumption_here_is_kept_beside_the_change(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        assert trailers(repository) == [ASSUMPTION] and repository.trailers() == [C1]

    def test_a_trailer_naming_no_assumption_record_is_refused(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.write("src/a.py", "LIMIT = 5\n")
        refused = repository.commit("code", "--trailer", f"{TRAILER}: {OTHER_ASSUMPTION}", check=False)
        assert refused.returncode != 0 and OTHER_ASSUMPTION in refused.stderr

    def test_a_commit_naming_no_assumption_takes_none(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("code")
        assert trailers(repository) == []

    def _relying(self, tmp_path: Path) -> TrailerRepository:
        """A selected Change relying on one Assumption, with a second Assumption held beside it."""
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        with_assumption(repository)
        with_assumption(repository, OTHER_ASSUMPTION, "another")
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first", extra=relies_on(ASSUMPTION))
        repository.commit("record")
        repository.select(1)
        return repository

    def test_the_assumption_the_selected_change_relies_on_is_never_credited_unnamed(self, tmp_path: Path) -> None:
        repository = self._relying(tmp_path)
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("code")
        assert trailers(repository) == [] and repository.trailers() == [C1]

    def test_the_assumption_named_is_kept_in_place_of_the_one_the_change_relies_on(self, tmp_path: Path) -> None:
        repository = self._relying(tmp_path)
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("code", "--trailer", f"{TRAILER}: {OTHER_ASSUMPTION}")
        assert trailers(repository) == [OTHER_ASSUMPTION]

    def test_a_merge_carrying_one_is_refused(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.git("checkout", "-q", "-b", "side")
        repository.write("src/b.py", "B = 1\n")
        repository.commit("side")
        repository.git("checkout", "-q", "work")
        repository.write("src/a.py", "A = 1\n")
        repository.commit("work")
        refused = repository.git("merge", "--no-ff", "-q", "side", "-m", f"merge\n\n{TRAILER}: {ASSUMPTION}", check=False)
        assert refused.returncode != 0 and "a merge carries no" in refused.stderr
        repository.git("merge", "--abort")
        repository.git("merge", "--no-ff", "-q", "side", "-m", "merge")
        assert trailers(repository) == []

    def _squashed(self, tmp_path: Path) -> TrailerRepository:
        repository = self._repository(tmp_path)
        repository.git("checkout", "-q", "-b", "side")
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        repository.git("checkout", "-q", "work")
        repository.git("merge", "--squash", "-q", "side")
        return repository

    def test_a_squash_takes_none_from_the_words_of_the_messages_it_folds_in(self, tmp_path: Path) -> None:
        repository = self._squashed(tmp_path)
        repository.git("commit", "-q", "--no-edit")
        assert trailers(repository) == [] and TRAILER in repository.git("log", "-1", "--format=%B").stdout

    def test_a_squash_carrying_one_is_refused(self, tmp_path: Path) -> None:
        repository = self._squashed(tmp_path)
        refused = repository.git("commit", "-q", "-m", "squash", "--trailer", f"{TRAILER}: {ASSUMPTION}", check=False)
        assert refused.returncode != 0 and "a squash carries no" in refused.stderr

    @pytest.mark.parametrize("record", ["change", "assumption"])
    def test_a_commit_naming_one_beside_a_change_or_assumption_record_is_refused(self, tmp_path: Path, record: str) -> None:
        repository = self._repository(tmp_path)
        repository.write("src/a.py", "LIMIT = 5\n")
        if record == "change":
            repository.write_change(2, "second")
        else:
            with_assumption(repository, OTHER_ASSUMPTION, "another")
        refused = repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}", check=False)
        assert refused.returncode != 0 and "on its own" in refused.stderr

    def test_words_in_the_body_are_no_trailer(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit(f"code\n\n{TRAILER}: {OTHER_ASSUMPTION} is quoted here\n\nmore words")
        assert trailers(repository) == []


class TestAddingATrailer:
    def _branch(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, hook=False)
        with_assumption(repository)
        repository.commit("start")
        remote = tmp_path.parent / f"{tmp_path.name}-remote.git"
        repository.git("init", "-q", "--bare", str(remote))
        repository.git("remote", "add", "origin", str(remote))
        repository.git("push", "-q", "origin", "main")
        repository.git("fetch", "-q", "origin")
        repository.git("checkout", "-q", "-b", "work")
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("code")
        repository.write("src/b.py", "B = 1\n")
        repository.commit("more")
        return repository

    def test_an_unpushed_commit_gains_it_and_its_children_are_made_again_over_the_same_trees(self, tmp_path: Path) -> None:
        repository = self._branch(tmp_path)
        trees = repository.git("log", "--format=%T", "main..HEAD").stdout
        rewritten = add_assumption_trailers(repository.root, {"HEAD~1": [ASSUMPTION]}, dry_run=False)
        assert len(rewritten) == 2
        assert trailers(repository, "HEAD~1") == [ASSUMPTION] and trailers(repository) == []
        assert repository.git("log", "--format=%T", "main..HEAD").stdout == trees

    def test_a_dry_run_changes_nothing(self, tmp_path: Path) -> None:
        repository = self._branch(tmp_path)
        head = repository.head()
        assert add_assumption_trailers(repository.root, {"HEAD": [ASSUMPTION]}, dry_run=True) == {}
        assert repository.head() == head

    def test_a_pushed_commit_is_refused(self, tmp_path: Path) -> None:
        repository = self._branch(tmp_path)
        with pytest.raises(InvalidArgument, match="pushed"):
            add_assumption_trailers(repository.root, {"main": [ASSUMPTION]}, dry_run=False)

    @pytest.mark.parametrize(("assumption", "expected"), [(OTHER_ASSUMPTION, "no Assumption record"), (C1, "version 4")])
    def test_an_assumption_not_held_here_is_refused(self, tmp_path: Path, assumption: str, expected: str) -> None:
        repository = self._branch(tmp_path)
        head = repository.head()
        with pytest.raises(InvalidArgument, match=expected):
            add_assumption_trailers(repository.root, {"HEAD": [assumption]}, dry_run=False)
        assert repository.head() == head

    def test_the_assumptions_held_are_read_from_the_tree(self, tmp_path: Path) -> None:
        repository = self._branch(tmp_path)
        assert assumption_uuids_at(repository.root, ["HEAD"]) == {ASSUMPTION}


class TestTheRangeChecks:
    def _pull_request(self, tmp_path: Path, extra: str) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        with_assumption(repository)
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first", extra=RATIFIED + extra)
        repository.commit("record")
        repository.select(1)
        repository.write("src/a.py", "LIMIT = 5\n")
        return repository

    def check(self, repository: TrailerRepository) -> list[str]:
        return [finding.check_id for finding in check_commits(repository.root, CommitRange("main", "HEAD", False), REQUIRED, frozenset())]

    def test_a_trailer_its_change_relies_on_passes(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, relies_on(ASSUMPTION))
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        assert not {"ASSUMPTION_TRAILER_RESOLVES", "ASSUMPTION_TRAILER_RELIED_ON"} & set(self.check(repository))

    def test_a_trailer_its_change_does_not_rely_on_is_reported(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, "")
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        assert "ASSUMPTION_TRAILER_RELIED_ON" in self.check(repository)

    def test_a_trailer_naming_no_assumption_at_the_tip_does_not_resolve(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, relies_on(ASSUMPTION))
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        repository.git("rm", "-q", "-r", "assumptions")
        repository.commit("drop it", "--no-verify")
        assert "ASSUMPTION_TRAILER_RESOLVES" in self.check(repository)

    def stored(self, repository: TrailerRepository, value: str) -> list[str]:
        path = repository.change_path(1, "first")
        text = (repository.root / path).read_text()
        if value:
            repository.write(path, text.replace("concerns:", f"{value}concerns:", 1))
            repository.commit("store", "--no-verify")
        findings = check_commits(repository.root, CommitRange("main", "HEAD", False), SQUASH, frozenset())
        return [finding.check_id for finding in findings if "assumption_paths" in finding.message]

    def test_where_squash_is_on_a_change_whose_commits_name_one_stores_its_paths(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, relies_on(ASSUMPTION))
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        assert self.stored(repository, "") == ["CHANGE_PATHS_POLICY"]

    def test_stored_paths_agreeing_with_its_commits_pass(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, relies_on(ASSUMPTION))
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        assert self.stored(repository, f"assumption_paths:\n  {ASSUMPTION}: [src/a.py]\n") == []

    def test_stored_paths_differing_from_its_commits_are_reported(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, relies_on(ASSUMPTION))
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        assert self.stored(repository, f"assumption_paths:\n  {ASSUMPTION}: [src/a.py, src/b.py]\n") == ["CHANGE_PATHS_MATCH_SQUASH"]


class TestWritingStoredPaths:
    def test_each_assumptions_paths_are_written_beside_changed_paths_records_left_out(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True, "squash_merge_allowed": True})
        with_assumption(repository)
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first")
        repository.commit("record")
        repository.select(1)
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("code", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        repository.write("src/b.py", "B = 1\n")
        repository.commit("more")
        write_changed_paths(repository.root, "main", SQUASH)
        fields = fields_of((repository.root / repository.change_path(1, "first")).read_text()) or {}
        assert fields["assumption_paths"] == {ASSUMPTION: ["src/a.py"]}
        assert "src/b.py" in fields["changed_paths"]

    @pytest.mark.parametrize(
        ("path", "never"),
        [("changes/2026/12/29/a.md", True), ("assumptions/2026/12/2026-12-29-a.md", True), ("src/a.py", False)],
    )
    def test_only_change_and_assumption_records_never_rest(self, path: str, never: bool) -> None:
        assert never_rests(path) is never


class TestTheContextTool:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, hook=False)
        with_assumption(repository)
        repository.write_change(1, "first", extra=relies_on(ASSUMPTION))
        repository.write("src/a.py", "A = 1\n")
        repository.write("src/b.py", "B = 1\n")
        repository.write("src/c.py", "C = 1\n")
        repository.commit("start", "--trailer", f"Change-UUID: {C1}")
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("rests on it", "--trailer", f"Change-UUID: {C1}", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        repository.write("src/a.py", "LIMIT = 6\n")
        repository.write("src/b.py", "B = 2\n")
        repository.write("src/c.py", "C = 2\n")
        repository.commit("later", "--trailer", f"Change-UUID: {C1}", "--trailer", f"{TRAILER}: {ASSUMPTION}")
        return repository

    def run(self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str], *arguments: str) -> str:
        assert context_cli.main(["--root", str(repository.root), *arguments]) == 0
        return capsys.readouterr().out

    def committed(self, out: str) -> list[str]:
        return [line for line in out.split("## Edges", 1)[1].split("## Items", 1)[0].splitlines() if "committed under" in line]

    def test_a_file_shows_each_assumption_it_was_committed_under_from_its_first_commit(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = self.run(repository, capsys, "gather", "artifact", "src/a.py", "src/b.py")
        first = repository.git("rev-parse", "HEAD~1").stdout.strip()[:12]
        rows = self.committed(out)
        assert any("src/a.py" in row and first in row for row in rows)
        assert any("src/b.py" in row and repository.head()[:12] in row for row in rows)

    def test_a_file_no_commit_naming_one_changed_shows_none(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository.write("src/d.py", "D = 1\n")
        repository.commit("unrelated", "--trailer", f"Change-UUID: {C1}")
        out = self.run(repository, capsys, "gather", "artifact", "src/d.py")
        assert not [row for row in self.committed(out) if row.startswith("| `src/d.py`")] and "made by" in out

    def test_an_assumptions_files_are_present_moved_or_gone_and_records_are_left_out(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository.git("mv", "src/b.py", "src/renamed.py")
        repository.git("rm", "-q", "src/c.py")
        repository.commit("move and remove", "--trailer", f"Change-UUID: {C1}")
        out = self.run(repository, capsys, "gather", "edit-document", ASSUMPTION)
        edges = out.split("## Edges", 1)[1].split("## Items", 1)[0]
        rows = {path: [line for line in edges.splitlines() if f"`{path}`" in line] for path in ("src/a.py", "src/b.py", "src/c.py")}
        assert "present" in rows["src/a.py"][0]
        assert "moved to src/renamed.py" in edges
        assert "gone" in rows["src/c.py"][0]
        assert "changes/" not in edges and "assumptions/" not in edges
        assert "not every file resting on it" in out

    def test_a_document_that_is_no_assumption_lists_no_files(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = self.run(repository, capsys, "gather", "edit-document", C1)
        assert "not every file resting on it" not in out

    def test_a_changes_commits_show_the_assumptions_they_name(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = self.run(repository, capsys, "gather", "change", C1, "--commits")
        assert self.committed(out)

    def test_an_assumption_lookup_gives_only_its_files_present_moved_or_gone(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository.git("mv", "src/b.py", "src/renamed.py")
        repository.git("rm", "-q", "src/c.py")
        repository.commit("move and remove", "--trailer", f"Change-UUID: {C1}")
        out = self.run(repository, capsys, "gather", "assumption", ASSUMPTION)
        rows = [line for line in out.splitlines() if line.startswith("| `assumption:")]
        first = repository.git("rev-parse", "HEAD~2").stdout.strip()[:12]
        assert any("(present; since" in row and first in row and "`src/a.py`" in row for row in rows)
        assert any("moved to src/renamed.py" in row and "`src/b.py`" in row for row in rows)
        assert any("(gone; since" in row and "`src/c.py`" in row for row in rows)
        assert "## Items" not in out and "governs it" not in out and "change:" not in out
        assert "Unresolved document citations" not in out

    def test_an_assumption_lookup_with_known_lists_nothing_twice(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        first = self.run(repository, capsys, "gather", "assumption", ASSUMPTION, "--known", "s")
        again = self.run(repository, capsys, "gather", "assumption", ASSUMPTION, "--known", "s")
        assert "`src/a.py`" in first and "`src/a.py`" not in again and "every edge listed before" in again

    def test_a_subject_that_is_no_assumption_has_no_committed_files(
        self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = self.run(repository, capsys, "gather", "assumption", C1)
        assert "committed under it" not in out and "0 edge(s)" in out


class TestFollowingRenames:
    """A file's renames are followed in order, the last winning even when several fall in one second."""

    @pytest.fixture
    def conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(":memory:")
        store.create_tables(conn)
        yield conn
        conn.close()

    def test_a_chain_in_one_second_ends_at_its_last_name(self, conn: sqlite3.Connection) -> None:
        store.insert_history(conn, [], [store.RenameRow("a.py", "b.py", 100), store.RenameRow("b.py", "c.py", 100)])
        assert store.paths_after_renames(conn, [("a.py", 100), ("b.py", 100), ("x.py", 100)]) == {
            ("a.py", 100): "c.py",
            ("b.py", 100): "c.py",
            ("x.py", 100): "x.py",
        }

    def test_a_rename_before_the_first_commit_is_not_followed(self, conn: sqlite3.Connection) -> None:
        store.insert_history(conn, [], [store.RenameRow("a.py", "b.py", 50)])
        assert store.paths_after_renames(conn, [("a.py", 100)]) == {("a.py", 100): "a.py"}

    def test_the_one_reader_gives_each_file_from_its_first_commit_under_each_assumption(self, conn: sqlite3.Connection) -> None:
        newer = store.CommitRow("c2", 200, "later", (), ("a.py", "b.py"), (), ((ASSUMPTION, "a.py"), (ASSUMPTION, "b.py")))
        older = store.CommitRow("c1", 100, "first", (), ("a.py",), (), ((ASSUMPTION, "a.py"), (OTHER_ASSUMPTION, "a.py")))
        store.insert_history(conn, [newer, older], [])
        assert store.assumption_file_starts(conn, [ASSUMPTION]) == [
            store.FileStart(ASSUMPTION, "a.py", "c1", 100),
            store.FileStart(ASSUMPTION, "b.py", "c2", 200),
        ]
        assert store.assumption_file_starts(conn, [fixed_uuid(299, 4)]) == []

    def test_a_cycle_in_one_second_ends(self, conn: sqlite3.Connection) -> None:
        store.insert_history(conn, [], [store.RenameRow("a.py", "b.py", 100), store.RenameRow("b.py", "a.py", 100)])
        assert store.paths_after_renames(conn, [("a.py", 100)])[("a.py", 100)] in {"a.py", "b.py"}


class TestSquashedHistory:
    """Where squash merging is on, the index reads the paths a relying Change stores beside the trailers."""

    def _squashed(self, tmp_path: Path, squash: bool) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"squash_merge_allowed": squash}, hook=False)
        with_assumption(repository)
        repository.commit("start")
        stored = f"assumption_paths:\n  {ASSUMPTION}: [src/a.py]\n"
        repository.write_change(1, "first", extra=relies_on(ASSUMPTION) + stored)
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.write("src/b.py", "B = 1\n")
        repository.commit("a squash commit with no trailer")
        return repository

    def gathered(self, repository: TrailerRepository, capsys: pytest.CaptureFixture[str]) -> str:
        assert context_cli.main(["--root", str(repository.root), "gather", "edit-document", ASSUMPTION]) == 0
        return capsys.readouterr().out.split("## Edges", 1)[1].split("## Items", 1)[0]

    def test_the_stored_paths_are_committed_under_it(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        edges = self.gathered(self._squashed(tmp_path, squash=True), capsys)
        assert "`src/a.py`" in edges and "`src/b.py`" not in edges

    def test_where_squash_is_off_stored_paths_are_not_read(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        edges = self.gathered(self._squashed(tmp_path, squash=False), capsys)
        assert "`src/a.py`" not in edges


class TestGapIn:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            (GUIDELINE, GapIn(GUIDELINE)),
            (f"{GUIDELINE}=section:Rule", GapIn(GUIDELINE, "section", "Rule")),
            (f"{GUIDELINE}=part:the limit", GapIn(GUIDELINE, "part", "the limit")),
        ],
    )
    def test_a_document_with_its_section_or_part(self, text: str, expected: GapIn) -> None:
        assert gap_in_argument(text) == expected

    @pytest.mark.parametrize("text", [f"{GUIDELINE}=heading:Rule", f"{GUIDELINE}=section:", f"{GUIDELINE}=Rule"])
    def test_any_other_form_is_refused(self, text: str) -> None:
        with pytest.raises(InvalidArgument, match="--gap-in"):
            gap_in_argument(text)

    def _guideline(self, root: Path) -> None:
        (root / "guidelines").mkdir(parents=True)
        (root / "guidelines" / "rule.md").write_text(
            f'---\nguideline_uuid: {GUIDELINE}\nguideline_slug: rule\ntitle: "The Rule"\n---\n\n# The Rule\n', encoding="utf-8"
        )

    def test_the_tool_writes_each_reference_at_its_version(self, tmp_path: Path) -> None:
        self._guideline(tmp_path)
        document = create_assumption(
            tmp_path,
            ASSUMED,
            "a-limit",
            "A limit",
            "unclear-standard",
            MADE_BY_MEMBER,
            losses_if_wrong=["none"],
            gap_in=[GapIn(GUIDELINE, "section", "Rule")],
            version_of=lambda _document: "v3",
        )
        assert (fields_of(document.read_text()) or {})["gap_in"] == [
            {"document_kind": "guideline", "document_uuid": GUIDELINE, "document_title": "The Rule", "section": "Rule", "version": "v3"}
        ]

    def test_without_one_the_field_is_left_out(self, tmp_path: Path) -> None:
        document = create_assumption(
            tmp_path, ASSUMED, "a-limit", "A limit", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=["none"]
        )
        assert "gap_in" not in (fields_of(document.read_text()) or {})

    def test_a_document_not_held_here_writes_nothing(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidArgument, match="--gap-in"):
            create_assumption(
                tmp_path,
                ASSUMED,
                "a-limit",
                "A limit",
                "unclear-standard",
                MADE_BY_MEMBER,
                losses_if_wrong=["none"],
                gap_in=[GapIn(OTHER_ASSUMPTION)],
                version_of=lambda _document: "v1",
            )
        assert not (tmp_path / "assumptions").exists()


class TestGapInLint:
    PATH = "assumptions/2026/12/2026-12-29-a-limit.md"

    def summaries(self) -> list[DocumentSummary]:
        return [DocumentSummary(self.PATH, "assumption", "assumption", "2026-12-29-a-limit", ASSUMPTION, "A limit")]

    def findings(self, extra: str, optional_for: set[str | None]) -> list[str]:
        text = assumption_text(ASSUMPTION, "a-limit").replace("---\n\n#", extra + "---\n\n#")
        asked: list[str | None] = []

        def optional(member_uuid: str | None) -> bool:
            asked.append(member_uuid)
            return member_uuid in optional_for

        return [finding.check_id for finding in check_assumption_gaps(self.summaries(), lambda _path: text, optional)]

    def test_an_assumption_without_gap_in_is_reported_by_default(self) -> None:
        assert self.findings("", set()) == ["ASSUMPTION_GAP_IN"]

    def test_one_naming_its_gap_passes(self) -> None:
        extra = f'gap_in:\n  - {{document_kind: guideline, document_uuid: {GUIDELINE}, document_title: "The Rule", version: v1}}\n'
        assert self.findings(extra, set()) == []

    def test_the_owners_setting_makes_it_optional_for_the_owner_alone(self) -> None:
        owned = f"answer_owned_by_member_uuid: {MEMBER}\n"
        assert self.findings(owned, {MEMBER}) == []
        assert self.findings(owned, {None}) == ["ASSUMPTION_GAP_IN"]

    def test_the_groups_setting_covers_an_assumption_naming_no_owner(self) -> None:
        assert self.findings("", {None}) == []
