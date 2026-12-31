"""The version index on small generated repositories: counts, catch-up and rebuild, faults, citations and agreement."""

import datetime
import sqlite3
import subprocess
import threading
from collections.abc import Iterable
from pathlib import Path

import pytest

from convergence_engine_kernel.section_alterations import Hunk
from convergence_engine_kernel.versions import history, index, parts, queries, store
from convergence_engine_kernel.versions.change_records import (
    change_declaration,
    change_record_folder,
    document_uuid_of,
    minted_at,
    misplaced_change_record,
)
from convergence_engine_kernel.versions.citations import Citation, citations_of, is_full_commit, version_problem
from convergence_engine_kernel.versions.cli import main as versions_main
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import refresh
from convergence_engine_kernel.versions.merge_resolutions import CLEAN, merge_resolution
from convergence_engine_kernel.versions.version_form import PendingVersion
from tests.versions_repository import MERGE_METHODS, Covered, Repository, change_uuid, document_text, standing_uuid

DOCUMENT = standing_uuid(1)
OTHER = standing_uuid(2)
DOCUMENT_PATH = "decisions/record.md"
OTHER_PATH = "decisions/other.md"


def seeded(path: Path) -> Repository:
    """A repository whose first request adds RECORD with its Change."""
    repository = Repository(path)
    repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "First."))
    repository.write_change(change_uuid(1), [Covered(DOCUMENT, "added")])
    repository.commit("Add the record", change_uuid(1))
    return repository


def alter(repository: Repository, number: int, method: str, effect: str = "altered", body: str | None = None) -> str:
    return repository.request(
        f"request-{number}",
        method,
        change_uuid(number),
        [Covered(DOCUMENT, effect)],
        {DOCUMENT_PATH: document_text(DOCUMENT, "record", body or f"Body {number}.")},
    )


def citation(version: str | None = None, document_uuid: str = DOCUMENT) -> Citation:
    return Citation("cites_decisions", document_uuid, "record", None, version)


class TestChangeRecords:
    def test_the_folder_is_the_utc_day_the_uuid_was_minted(self) -> None:
        assert change_record_folder(change_uuid(1, day=0)) == "changes/2026/11/30"
        assert change_record_folder(change_uuid(1, day=2)) == "changes/2026/12/02"
        assert minted_at(change_uuid(1)).tzinfo == datetime.UTC

    def test_a_document_in_its_days_folder_is_placed_and_one_elsewhere_is_not(self) -> None:
        change = change_uuid(5, day=1)
        assert misplaced_change_record(f"changes/2026/12/01/{change}.md", change) is None
        assert "changes/2026/12/01/" in (misplaced_change_record(f"changes/{change}.md", change) or "")

    def test_a_change_declaration_is_read_and_anything_else_is_not(self) -> None:
        text = Repository.__module__  # any non-document text
        assert change_declaration(text) is None
        declaration = change_declaration(
            "---\nchange_uuid: " + change_uuid(1) + "\ncovers_documents:\n  - {document_uuid: " + DOCUMENT + ", effect: altered}\n---\n"
        )
        assert declaration is not None and declaration.covered[0].effect == "altered"
        assert change_declaration("---\nchange_uuid: " + DOCUMENT + "\n---\n") is None  # a version 4 UUID is no Change

    def test_a_documents_uuid_is_its_first_field(self) -> None:
        assert document_uuid_of(document_text(DOCUMENT, "x", "y")) == DOCUMENT
        assert document_uuid_of("---\ntitle: x\ndecision_uuid: " + DOCUMENT + "\n---\n") is None
        assert document_uuid_of("no front matter") is None


class TestNumbers:
    @pytest.mark.parametrize("method", MERGE_METHODS)
    def test_each_altering_change_raises_the_number_once_however_it_merged(self, tmp_path: Path, method: str) -> None:
        repository = seeded(tmp_path)
        before = repository.head()
        alter(repository, 2, method)
        alter(repository, 3, method)
        found = refresh(tmp_path)
        assert queries.document_number(found, DOCUMENT) == 3
        assert queries.document_number(found, DOCUMENT, store.line_seq(found.conn, before)) == 1
        assert [version.number for version in queries.document_versions(found, DOCUMENT)] == [1, 2, 3]

    def test_a_correction_makes_a_version_and_never_makes_a_citation_out_of_date(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge", effect="corrected")
        found = refresh(tmp_path)
        assert queries.document_number(found, DOCUMENT) == 2
        states = queries.document_states(found, DOCUMENT)
        assert [(state.number, state.altered, state.changes) for state in states] == [
            (1, False, ((change_uuid(1), "added"),)),
            (2, False, ((change_uuid(2), "corrected"),)),
        ]
        state = queries.citation_state(found, tmp_path, citation("v1"))
        assert (state.status, state.cited_number, state.current_number) == ("current", 1, 2)

    def test_two_changes_merged_together_make_one_version_listing_both(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("both")
        for number, effect in ((2, "altered"), (3, "corrected")):
            repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", f"Edit {number}."))
            repository.write_change(change_uuid(number), [Covered(DOCUMENT, effect)])
            repository.commit(f"Edit {number}", change_uuid(number))
        repository.merge("both", "merge")
        found = refresh(tmp_path)
        assert queries.document_number(found, DOCUMENT) == 2
        last = queries.document_states(found, DOCUMENT)[-1]
        assert last.changes == ((change_uuid(2), "altered"), (change_uuid(3), "corrected")) and last.altered
        assert queries.pending_number(found, DOCUMENT, PendingVersion(1, change_uuid(3)[-6:])) == 2

    def test_a_move_alone_makes_no_version_and_an_edit_with_it_makes_one(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.git("mv", DOCUMENT_PATH, "decisions/moved.md")
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "corrected")])
        repository.commit("Move", change_uuid(2))
        assert queries.document_number(refresh(tmp_path), DOCUMENT) == 1
        repository.git("mv", "decisions/moved.md", DOCUMENT_PATH)
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Moved back and edited."))
        repository.write_change(change_uuid(3), [Covered(DOCUMENT, "altered")])
        repository.commit("Move back", change_uuid(3))
        assert queries.document_number(refresh(tmp_path), DOCUMENT) == 2

    def test_states_before_changes_are_versions_with_no_change(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "First."))
        repository.commit("Before Changes")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Second."))
        repository.commit("Still before Changes")
        found = refresh(tmp_path)
        assert [(state.number, state.changes) for state in queries.document_states(found, DOCUMENT)] == [(1, ()), (2, ())]
        assert queries.version_seq(found, DOCUMENT, 1) == 1 and queries.version_seq(found, DOCUMENT, 3) is None

    def test_a_migration_makes_a_version_and_never_makes_a_citation_out_of_date(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        read_at = repository.head()
        alter(repository, 2, "merge", effect="migrated")
        found = refresh(tmp_path)
        seq = store.line_seq(found.conn, read_at)
        assert seq is not None
        assert queries.document_number(found, DOCUMENT) == 2
        assert [(version.number, version.effect) for version in queries.document_versions(found, DOCUMENT)] == [
            (1, "added"),
            (2, "migrated"),
        ]
        assert [row.effect for row in queries.changes_since(found, DOCUMENT, seq)] == ["migrated"]
        state = queries.citation_state(found, tmp_path, citation("v1"))
        assert (state.status, state.cited_number, state.current_number) == ("current", 1, 2)
        assert queries.citation_state(found, tmp_path, citation("v2")).status == "current"
        alter(repository, 3, "merge", effect="corrected")
        alter(repository, 4, "merge")
        found = refresh(tmp_path)
        assert queries.document_number(found, DOCUMENT) == 4
        assert [version.number for version in queries.document_versions(found, DOCUMENT)] == [1, 2, 3, 4]
        assert [row.effect for row in queries.changes_since(found, DOCUMENT, seq)] == ["migrated", "corrected", "altered"]
        assert queries.citation_state(found, tmp_path, citation("v2")).status == "out-of-date"

    def test_a_migration_merged_with_an_altering_change_makes_one_version(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("both")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Migrated."))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "migrated")])
        repository.commit("Migrate", change_uuid(2))
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Altered."))
        repository.write_change(change_uuid(3), [Covered(DOCUMENT, "altered")])
        repository.commit("Alter", change_uuid(3))
        repository.merge("both", "merge")
        found = refresh(tmp_path)
        assert queries.document_number(found, DOCUMENT) == 2
        assert queries.version_seq(found, DOCUMENT, 2) == found.tip_seq
        assert queries.version_seq(found, DOCUMENT, 3) is None

    def test_migrations_merged_apart_each_make_a_version(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge", effect="migrated")
        alter(repository, 3, "squash", effect="migrated")
        found = refresh(tmp_path)
        assert queries.document_number(found, DOCUMENT) == 3
        assert queries.version_seq(found, DOCUMENT, 2) != queries.version_seq(found, DOCUMENT, 3)

    def test_a_change_touching_a_document_it_does_not_declare_gives_no_effect(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.request("undeclared", "merge", change_uuid(2), [Covered(OTHER, "added")], {
            DOCUMENT_PATH: document_text(DOCUMENT, "record", "Undeclared."), OTHER_PATH: document_text(OTHER, "other", "x"),
        })  # fmt: skip
        found = queries.change_touches(refresh(tmp_path), DOCUMENT, change_uuid(2))
        assert isinstance(found, queries.ChangeTouches)
        assert found.effect is None and [touch.path for touch in found.touches] == [DOCUMENT_PATH]

    def test_a_backlog_only_change_makes_no_version_of_its_backlog_items(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        backlog_path = "backlog/a-gap.md"
        repository.request(
            "add-gap", "merge", change_uuid(2), [Covered(OTHER, "added")], {backlog_path: document_text(OTHER, "a-gap", "x")}
        )
        repository.request(
            "edit-gap", "merge", change_uuid(3), [Covered(OTHER, "altered")], {backlog_path: document_text(OTHER, "a-gap", "y")}
        )
        found = refresh(tmp_path)
        assert queries.document_number(found, OTHER) == 1
        assert [version.change_uuid for version in queries.document_versions(found, OTHER)] == []

    def test_a_change_covering_a_backlog_item_and_more_makes_a_version_of_the_others_alone(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        backlog_path = "backlog/a-gap.md"
        repository.request(
            "add-gap", "merge", change_uuid(2), [Covered(OTHER, "added")], {backlog_path: document_text(OTHER, "a-gap", "x")}
        )
        repository.request(
            "edit-both",
            "merge",
            change_uuid(3),
            [Covered(OTHER, "altered"), Covered(DOCUMENT, "altered")],
            {backlog_path: document_text(OTHER, "a-gap", "y"), DOCUMENT_PATH: document_text(DOCUMENT, "record", "y")},
        )
        found = refresh(tmp_path)
        assert (queries.document_number(found, OTHER), queries.document_number(found, DOCUMENT)) == (1, 2)
        assert queries.document_versions(found, OTHER) == []
        assert [version.change_uuid for version in queries.document_versions(found, DOCUMENT)] == [change_uuid(1), change_uuid(3)]

    def test_a_pull_request_covering_a_backlog_item_and_more_counts_the_others_alone(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        backlog_path = "backlog/a-gap.md"
        repository.request(
            "add-gap", "merge", change_uuid(2), [Covered(OTHER, "added")], {backlog_path: document_text(OTHER, "a-gap", "x")}
        )
        base = repository.head()
        repository.start_branch("edit-both")
        repository.write(backlog_path, document_text(OTHER, "a-gap", "y"))
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "y"))
        repository.write_change(change_uuid(3), [Covered(OTHER, "altered"), Covered(DOCUMENT, "altered")])
        repository.commit("Edit both", change_uuid(3))
        pull_request = index.pull_request_index(tmp_path, base, "HEAD")
        counted = pull_request.conn.execute("SELECT document_uuid, counted FROM covered WHERE change_uuid = ?", (change_uuid(3),))
        assert dict(counted.fetchall()) == {OTHER: 0, DOCUMENT: 1}

    def test_a_backlog_item_is_cited_with_no_version(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.request(
            "add-gap", "merge", change_uuid(2), [Covered(OTHER, "added")], {"backlog/a-gap.md": document_text(OTHER, "a-gap", "x")}
        )
        found = refresh(tmp_path)
        unversioned = queries.citation_state(found, tmp_path, citation(None, OTHER))
        versioned = queries.citation_state(found, tmp_path, citation("v1", OTHER))
        assert (unversioned.status, versioned.status) == ("current", "invalid")
        assert "takes no version" in versioned.detail
        assert queries.citation_state(found, tmp_path, citation(None)).status == "invalid"  # any other document names one

    def test_a_backlog_item_edited_with_no_change_is_no_disagreement(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.write("backlog/a-gap.md", document_text(OTHER, "a-gap", "x"))
        repository.commit("Log a gap")
        assert queries.agreement_problems(refresh(tmp_path)) == []
        repository.write(OTHER_PATH, document_text(standing_uuid(3), "other", "x"))
        repository.commit("Unnamed")
        assert [problem.problem_kind for problem in queries.agreement_problems(refresh(tmp_path))] == ["unnamed-change"]

    def test_two_documents_are_counted_apart(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.request("other", "merge", change_uuid(2), [Covered(OTHER, "added")], {OTHER_PATH: document_text(OTHER, "other", "x")})
        alter(repository, 3, "merge")
        found = refresh(tmp_path)
        assert (queries.document_number(found, DOCUMENT), queries.document_number(found, OTHER)) == (2, 1)

    def test_a_request_of_two_commits_merged_by_rebase_makes_a_version_per_commit(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("two-commits")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "One."))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")])
        repository.commit("First half", change_uuid(2))
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Two."))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")], note="Amended.")
        repository.commit("Second half", change_uuid(2))
        repository.merge("two-commits", "rebase")
        assert queries.document_number(refresh(tmp_path), DOCUMENT) == 3  # each commit on the line is a state: why a rebase is refused

    def test_a_request_of_two_commits_merged_by_merge_commit_makes_one_version(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("two-commits")
        for body in ("One.", "Two."):
            repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", body))
            repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")], note=body)
            repository.commit(body, change_uuid(2))
        repository.merge("two-commits", "merge")
        assert queries.document_number(refresh(tmp_path), DOCUMENT) == 2

    def test_a_change_record_edited_after_it_merged_changes_no_count_and_is_reported(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge")
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered"), Covered(OTHER, "altered")], note="Signed.")
        repository.commit("Seal the Change", change_uuid(2))
        found = refresh(tmp_path)
        assert queries.document_number(found, DOCUMENT) == 2
        assert queries.document_number(found, OTHER) == 1
        assert any("edited after it first reached the line" in problem.message for problem in queries.agreement_problems(found))


class TestCatchUpAndRebuild:
    def test_catching_up_gives_the_same_rows_as_a_full_rebuild(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge")
        refresh(tmp_path)
        alter(repository, 3, "squash")
        alter(repository, 4, "rebase")
        caught_up = refresh(tmp_path)
        caught_up_rows = _rows(caught_up.conn)
        rebuilt = refresh(tmp_path, rebuild=True)
        assert caught_up_rows == _rows(rebuilt.conn)
        assert queries.document_number(rebuilt, DOCUMENT) == 4

    def test_a_catch_up_reads_only_the_new_commits(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge")
        first = refresh(tmp_path)
        alter(repository, 3, "merge")
        seen: list[str | None] = []
        original = history.first_parent_line

        def spy(root: Path, tip: str, since: str | None) -> list[history.LineCommit]:
            seen.append(since)
            return original(root, tip, since)

        monkeypatch.setattr(history, "first_parent_line", spy)
        refresh(tmp_path)
        assert seen == [first.tip]

    def test_nothing_new_reads_no_history(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        seeded(tmp_path)
        refresh(tmp_path)
        monkeypatch.setattr(history, "first_parent_line", _fail)
        assert refresh(tmp_path).tip_seq == 1

    def test_a_rewritten_branch_is_rebuilt_from_scratch(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge")
        refresh(tmp_path)
        repository.git("reset", "-q", "--hard", "HEAD~1")
        alter(repository, 3, "squash")
        found = refresh(tmp_path)
        assert [version.change_uuid for version in queries.document_versions(found, DOCUMENT)] == [change_uuid(1), change_uuid(3)]

    def test_every_worktree_of_a_clone_shares_one_index(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path / "main")
        repository.git("worktree", "add", "-q", str(tmp_path / "other"), "-b", "other")
        refresh(tmp_path / "main")
        assert (tmp_path / "main" / ".git" / "convergence-engine" / store.INDEX_FILE).is_file()
        assert refresh(tmp_path / "other").tip == repository.git("rev-parse", "main")
        assert not (tmp_path / "other" / ".git").is_dir()

    def test_a_question_about_an_older_commit_never_rebuilds(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        repository = seeded(tmp_path)
        old = repository.head()
        alter(repository, 2, "merge")
        found = refresh(tmp_path)
        monkeypatch.setattr(store, "clear_rows", _fail)
        monkeypatch.setattr(history, "first_parent_line", _fail)
        again = refresh(tmp_path)
        assert queries.document_number(again, DOCUMENT, queries.line_position(again, tmp_path, old)) == 1
        assert again.tip == found.tip


class TestFaults:
    def test_a_shallow_clone_is_refused(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path / "origin")
        alter(repository, 2, "merge")
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{tmp_path / 'origin'}", str(tmp_path / "shallow")], check=True)
        with pytest.raises(HistoryUnavailable, match="shallow"):
            refresh(tmp_path / "shallow")

    def test_a_full_clone_is_not_refused(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path / "origin")
        alter(repository, 2, "merge")
        subprocess.run(["git", "clone", "-q", f"file://{tmp_path / 'origin'}", str(tmp_path / "full")], check=True)
        found = refresh(tmp_path / "full")
        assert found.branch_ref == "refs/remotes/origin/main"
        assert queries.document_number(found, DOCUMENT) == 2

    def test_a_clone_without_file_contents_fetches_what_it_needs_in_one_request(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        repository = seeded(tmp_path / "origin")
        alter(repository, 2, "merge")
        alter(repository, 3, "rebase")
        repository.git("config", "uploadpack.allowFilter", "true")
        repository.git("config", "uploadpack.allowAnySHA1InWant", "true")
        partial = tmp_path / "partial"
        subprocess.run(
            ["git", "clone", "-q", "--no-checkout", "--filter=blob:none", f"file://{tmp_path / 'origin'}", str(partial)], check=True
        )
        fetches: list[int] = []
        original = history.fetch_objects

        def spy(root: Path, remote: str, ids: Iterable[str]) -> None:
            wanted = list(ids)
            fetches.append(len(wanted))
            original(root, remote, wanted)

        monkeypatch.setattr(history, "fetch_objects", spy)
        found = refresh(partial)
        assert len(fetches) == 1 and fetches[0] > 0
        assert queries.document_number(found, DOCUMENT) == 3

    def test_a_damaged_index_is_deleted_and_rebuilt(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        path = refresh(tmp_path).conn.execute("PRAGMA database_list").fetchone()[2]
        Path(path).write_bytes(b"not a database at all, just bytes" * 100)
        assert queries.document_number(refresh(tmp_path), DOCUMENT) == 1

    def test_an_index_of_another_format_is_rebuilt(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        found = refresh(tmp_path)
        found.conn.execute("UPDATE meta SET value = 'older' WHERE key = 'index_format'")
        assert store.meta(refresh(tmp_path).conn, "index_format") == store.INDEX_FORMAT

    def test_a_missing_default_branch_is_reported(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        with pytest.raises(HistoryUnavailable, match="has no commit"):
            refresh(tmp_path, branch="refs/heads/absent")

    def test_one_writer_at_a_time_and_the_second_finds_nothing_to_add(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        first = refresh(tmp_path)
        blocker = sqlite3.connect(first.conn.execute("PRAGMA database_list").fetchone()[2], isolation_level=None)
        blocker.execute("BEGIN IMMEDIATE")
        results: list[int] = []
        worker = threading.Thread(target=lambda: results.append(refresh(tmp_path, rebuild=True).tip_seq))
        worker.start()
        blocker.execute("COMMIT")
        worker.join()
        assert results == [1]


class TestDefaultBranchAtADate:
    def test_a_side_commit_dated_earlier_is_never_the_answer(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        first = repository.head()
        repository.start_branch("side")
        repository.write(OTHER_PATH, document_text(OTHER, "other", "side"))
        side = repository.commit("Side work")
        repository.merge("side", "merge")
        side_time = int(repository.git("show", "-s", "--format=%ct", side))
        found = refresh(tmp_path)
        assert queries.commit_at(found, datetime.datetime.fromtimestamp(side_time, tz=datetime.UTC)) == first

    def test_before_the_first_commit_there_is_no_answer(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        assert queries.commit_at(refresh(tmp_path), datetime.datetime(2000, 1, 1, tzinfo=datetime.UTC)) is None


class TestReadAt:
    def test_a_branch_commit_is_not_on_the_line(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("work")
        branch_commit = repository.commit("Branch work")
        with pytest.raises(queries.NotOnLine):
            queries.line_position(refresh(tmp_path), tmp_path, branch_commit)


class TestCitationsUnderEachMergeMethod:
    @pytest.mark.parametrize("method", MERGE_METHODS)
    def test_a_merged_version_keeps_resolving_and_goes_out_of_date_on_an_alteration(self, tmp_path: Path, method: str) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, method, effect="corrected")
        assert queries.citation_state(refresh(tmp_path), tmp_path, citation("v1")).status == "current"
        alter(repository, 3, method)
        state = queries.citation_state(refresh(tmp_path), tmp_path, citation("v1"))
        assert (state.status, state.cited_number, state.current_number) == ("out-of-date", 1, 3)

    @pytest.mark.parametrize("method", MERGE_METHODS)
    def test_a_citation_by_the_requests_own_change_resolves_after_any_merge(self, tmp_path: Path, method: str) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("request-2")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Changed."))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")])
        repository.commit("Request", change_uuid(2))
        assert (
            queries.citation_state(refresh(tmp_path), tmp_path, citation("v1+" + change_uuid(2).replace("-", "")[-6:])).status == "pending"
        )
        repository.merge("request-2", method)
        state = queries.citation_state(refresh(tmp_path), tmp_path, citation("v1+" + change_uuid(2).replace("-", "")[-6:]))
        assert (state.status, state.cited_number) == ("current", 2)
        alter(repository, 3, method)
        assert (
            queries.citation_state(refresh(tmp_path), tmp_path, citation("v1+" + change_uuid(2).replace("-", "")[-6:])).status
            == "out-of-date"
        )

    def test_a_document_held_elsewhere_is_unchecked(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        assert queries.citation_state(refresh(tmp_path), tmp_path, citation("v1", document_uuid=OTHER)).status == "unchecked"

    def test_a_citation_with_no_version_is_invalid(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        assert queries.citation_state(refresh(tmp_path), tmp_path, citation()).status == "invalid"


class TestCitationsOfAResult:
    def test_each_reference_object_gives_its_version(self) -> None:
        fields = {
            "cites_decisions": [
                {"document_kind": "decision", "document_uuid": DOCUMENT, "document_title": "x"},
                {"document_kind": "decision", "document_uuid": OTHER, "document_title": "y", "version": "v4+00ab12"},
            ],
        }
        assert [item.version for item in citations_of(fields)] == [None, "v4+00ab12"]

    def test_a_version_has_the_version_form_and_a_read_at_commit_is_retired(self) -> None:
        assert is_full_commit("a" * 40) and is_full_commit("b" * 64)
        assert not is_full_commit("a" * 7) and not is_full_commit("A" * 40)
        assert version_problem({"read_at_commit": "a" * 40}) is not None
        for good in ("v1", "v12", "v3+0a1b2c", "v3+0a1b2c3d"):
            assert version_problem({"version": good}) is None
        for bad in ("v0", "3", "v3+", "v3+0a1b2", "v3+0A1B2C", "v3-0a1b2c", "V3", 3):
            assert version_problem({"version": bad}) is not None

    def test_a_backlog_item_is_cited_with_no_version(self) -> None:
        assert version_problem({"document_kind": "backlog_item", "document_uuid": OTHER}) is None
        assert "takes no version" in (version_problem({"document_kind": "backlog_item", "version": "v1"}) or "")
        assert version_problem({"document_kind": "decision", "version": "v1"}) is None


class TestAgreement:
    def test_a_request_whose_change_and_commits_agree_reports_nothing(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge")
        assert queries.agreement_problems(refresh(tmp_path)) == []

    def test_a_declared_document_no_commit_touched_is_reported(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.request(
            "r2",
            "merge",
            change_uuid(2),
            [Covered(DOCUMENT, "altered"), Covered(OTHER, "altered")],
            {DOCUMENT_PATH: document_text(DOCUMENT, "record", "x")},
        )
        messages = [problem.message for problem in queries.agreement_problems(refresh(tmp_path))]
        assert any(OTHER in message and "no commit of it touched" in message for message in messages)

    def test_a_superseded_document_need_not_be_touched(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.request(
            "r2",
            "merge",
            change_uuid(2),
            [Covered(DOCUMENT, "altered"), Covered(OTHER, "superseded")],
            {DOCUMENT_PATH: document_text(DOCUMENT, "record", "x")},
        )
        assert queries.agreement_problems(refresh(tmp_path)) == []

    def test_a_touched_document_the_change_does_not_declare_is_reported(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.request(
            "r2",
            "merge",
            change_uuid(2),
            [Covered(DOCUMENT, "altered")],
            {DOCUMENT_PATH: document_text(DOCUMENT, "record", "x"), OTHER_PATH: document_text(OTHER, "other", "y")},
        )
        messages = [problem.message for problem in queries.agreement_problems(refresh(tmp_path))]
        assert any(OTHER in message and "does not declare" in message for message in messages)

    def test_a_commit_with_no_change_touching_a_document_is_reported(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Unrecorded."))
        repository.commit("No Change")
        messages = [problem.message for problem in queries.agreement_problems(refresh(tmp_path))]
        assert any("names no Change" in message for message in messages)

    def test_an_index_registry_is_left_out(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.write("decisions/registry.md", "---\nregistry_uuid: " + standing_uuid(9) + "\nregistry_slug: decisions\n---\n")
        repository.commit("Registry")
        assert queries.agreement_problems(refresh(tmp_path), frozenset({"decisions/registry.md"})) == []

    def test_a_trailer_naming_a_change_with_no_document_is_reported(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "x"))
        repository.commit("Orphan", change_uuid(7))
        messages = [problem.message for problem in queries.agreement_problems(refresh(tmp_path))]
        assert any("no record of it reached the line" in message for message in messages)

    def test_a_change_record_outside_its_days_folder_is_reported(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "x"))
        repository.write(
            f"changes/{change_uuid(2)}.md",
            "---\nchange_uuid: " + change_uuid(2) + "\ncovers_documents:\n  - {document_uuid: " + DOCUMENT + ", effect: altered}\n---\n",
        )
        repository.commit("Flat", change_uuid(2))
        messages = [problem.message for problem in queries.agreement_problems(refresh(tmp_path))]
        assert any("puts it in changes/2026/11/30/" in message for message in messages)

    def test_a_squash_commit_without_trailers_belongs_to_the_changes_it_adds(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "squash")
        assert queries.agreement_problems(refresh(tmp_path)) == []


class TestPullRequestCheck:
    def _two_changes_altering_one_document(self, repository: Repository) -> None:
        repository.start_branch("request")
        for number in (2, 3):
            repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", f"Edit {number}."))
            repository.write_change(change_uuid(number), [Covered(DOCUMENT, "altered")])
            repository.commit(f"Edit {number}", change_uuid(number))

    def test_two_changes_altering_one_document_in_a_pull_request_are_no_disagreement(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        self._two_changes_altering_one_document(repository)
        assert queries.agreement_problems(index.range_index(tmp_path, "main", "request")) == []

    def test_one_change_per_document_passes(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("request")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Edit."))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")])
        repository.commit("Edit", change_uuid(2))
        assert queries.agreement_problems(index.range_index(tmp_path, "main", "request")) == []

    def _change_corrected_after_it_first_reached_the_line(self, repository: Repository) -> None:
        repository.start_branch("request")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Edit."))
        repository.write_change(change_uuid(2), [Covered(OTHER, "altered")])
        repository.commit("Edit, declaring the wrong record", change_uuid(2))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")])
        repository.commit("Declare the record the edit touched", change_uuid(2))

    def test_a_change_declares_what_its_document_says_at_the_pull_requests_head(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        self._change_corrected_after_it_first_reached_the_line(repository)
        assert queries.agreement_problems(index.pull_request_index(tmp_path, "main", "request")) == []

    def test_a_change_still_drafted_at_the_head_is_judged_by_that_draft(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("request")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Edit."))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")])
        repository.commit("Edit", change_uuid(2))
        repository.write_change(change_uuid(2), [Covered(OTHER, "altered")])
        repository.commit("Declare the wrong record", change_uuid(2))
        problems = queries.agreement_problems(index.pull_request_index(tmp_path, "main", "request"))
        assert sorted(problem.problem_kind for problem in problems) == ["undeclared-touch", "untouched-declaration"]

    def test_the_range_alone_keeps_what_a_change_first_declared(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        self._change_corrected_after_it_first_reached_the_line(repository)
        problems = queries.agreement_problems(index.range_index(tmp_path, "main", "request"))
        assert sorted(problem.problem_kind for problem in problems) == ["edited-record", "undeclared-touch", "untouched-declaration"]

    def test_an_unknown_base_fails_closed(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        with pytest.raises(HistoryUnavailable):
            index.range_index(tmp_path, "absent", "HEAD")

    def test_a_range_crossing_the_shallow_boundary_fails_closed(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path / "origin")
        alter(repository, 2, "rebase")
        alter(repository, 3, "rebase")
        shallow = tmp_path / "shallow"
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{tmp_path / 'origin'}", str(shallow)], check=True)
        subprocess.run(["git", "-C", str(shallow), "fetch", "-q", "--depth", "2", "origin"], check=True)
        root_commit = subprocess.run(
            ["git", "-C", str(tmp_path / "origin"), "rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        subprocess.run(["git", "-C", str(shallow), "fetch", "-q", "--depth", "1", "origin", root_commit], check=True)
        with pytest.raises(HistoryUnavailable, match="shallow boundary"):
            index.range_index(shallow, root_commit, "HEAD")


class TestCommandLine:
    def test_number_and_list(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge")
        assert versions_main(["--root", str(tmp_path), "number", DOCUMENT]) == 0
        assert versions_main(["--root", str(tmp_path), "list", DOCUMENT]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert lines[0] == "2"
        assert lines[1].startswith("v1 first") and lines[1].endswith(f"{change_uuid(1)}:added")
        assert lines[2].startswith("v2 altered") and lines[2].endswith(f"{change_uuid(2)}:altered")

    def test_list_gives_a_migrations_version(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "merge", effect="migrated")
        alter(repository, 3, "merge")
        assert versions_main(["--root", str(tmp_path), "list", DOCUMENT]) == 0
        listed = [[*line.split()[:2], line.split()[-1]] for line in capsys.readouterr().out.splitlines()]
        assert listed == [
            ["v1", "first", f"{change_uuid(1)}:added"],
            ["v2", "same-meaning", f"{change_uuid(2)}:migrated"],
            ["v3", "altered", f"{change_uuid(3)}:altered"],
        ]

    @pytest.mark.parametrize("method", MERGE_METHODS)
    def test_diff_shows_what_a_migration_did_to_the_document(self, tmp_path: Path, capsys: pytest.CaptureFixture[str], method: str) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, method, effect="migrated", body="Migrated.")
        assert versions_main(["--root", str(tmp_path), "diff", DOCUMENT, change_uuid(2)]) == 0
        out = capsys.readouterr().out
        assert out.startswith(f"{change_uuid(2)} migrated {DOCUMENT}: 1 commit(s)\n")
        assert f"--- {DOCUMENT_PATH} before " in out and "-First.\n" in out and "+Migrated.\n" in out

    def test_diff_takes_the_end_of_the_changes_uuid_and_gives_each_commit(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("two-commits")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Second."))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")])
        repository.commit("One", change_uuid(2))
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Third."))
        repository.commit("Two", change_uuid(2))
        repository.merge("two-commits", "merge")
        tag = change_uuid(2).replace("-", "")[-6:]
        assert versions_main(["--root", str(tmp_path), "diff", DOCUMENT, tag]) == 0
        out = capsys.readouterr().out
        assert "2 commit(s)" in out.splitlines()[0]
        assert out.index("+Second.") < out.index("-Second.") < out.index("+Third.")

    def test_diff_refuses_a_change_that_never_touched_the_document(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        repository.request("other", "merge", change_uuid(2), [Covered(OTHER, "added")], {OTHER_PATH: document_text(OTHER, "other", "x")})
        assert versions_main(["--root", str(tmp_path), "diff", DOCUMENT, change_uuid(2)]) == 1
        assert "names no Change whose commits touched" in capsys.readouterr().err
        assert versions_main(["--root", str(tmp_path), "diff", DOCUMENT, change_uuid(1).replace("-", "")[-5:]]) == 1

    def test_diff_with_a_base_reads_an_unmerged_change(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("request")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Pending."))
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "migrated")])
        repository.commit("Migrate", change_uuid(2))
        assert versions_main(["--root", str(tmp_path), "diff", DOCUMENT, change_uuid(2)]) == 1
        capsys.readouterr()
        assert versions_main(["--root", str(tmp_path), "diff", DOCUMENT, change_uuid(2), "--base", "main"]) == 0
        out = capsys.readouterr().out
        assert out.startswith(f"{change_uuid(2)} migrated") and "+Pending.\n" in out

    def test_stale_exits_one_for_an_out_of_date_citation_and_zero_when_current(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        cited = f"  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: record, version: v1}}\n"
        result = f"---\ncites_decisions:\n{cited}---\n"
        repository.write("results/result.md", result)
        assert versions_main(["--root", str(tmp_path), "stale", "results/result.md"]) == 0
        alter(repository, 2, "merge")
        assert versions_main(["--root", str(tmp_path), "stale", "results/result.md"]) == 1

    def test_a_shallow_clone_exits_two_naming_the_fix(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        seeded(tmp_path / "origin")
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{tmp_path / 'origin'}", str(tmp_path / "shallow")], check=True)
        assert versions_main(["--root", str(tmp_path / "shallow"), "number", DOCUMENT]) == 2
        assert "git fetch --unshallow" in capsys.readouterr().err

    def test_prepare_turns_on_changed_path_filters(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        assert versions_main(["--root", str(tmp_path), "prepare"]) == 0
        assert history.commit_graph_files_exist(tmp_path)
        configured = subprocess.run(
            ["git", "-C", str(tmp_path), "config", "fetch.writeCommitGraph"], capture_output=True, text=True, check=True
        )
        assert configured.stdout.strip() == "true"

    def test_at_date_and_agreement(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        assert versions_main(["--root", str(tmp_path), "at-date", "2099-01-01T00:00:00Z"]) == 0
        assert versions_main(["--root", str(tmp_path), "at-date", "2000-01-01"]) == 1
        assert versions_main(["--root", str(tmp_path), "agreement"]) == 0
        assert capsys.readouterr().out.splitlines()[0] == repository.head()

    def test_check_changes_reads_the_range(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("request")
        repository.write(OTHER_PATH, document_text(OTHER, "other", "Undeclared."))
        repository.commit("Undeclared edit")
        assert versions_main(["--root", str(tmp_path), "check-changes", "--base", "main", "--head", "request"]) == 1

    def test_check_changes_reads_each_change_at_the_head(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("request")
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Edit."))
        repository.write_change(change_uuid(2), [Covered(OTHER, "altered")])
        repository.commit("Edit, declaring the wrong record", change_uuid(2))
        assert versions_main(["--root", str(tmp_path), "check-changes", "--base", "main", "--head", "request"]) == 1
        repository.write_change(change_uuid(2), [Covered(DOCUMENT, "altered")])
        repository.commit("Declare the record the edit touched", change_uuid(2))
        capsys.readouterr()
        assert versions_main(["--root", str(tmp_path), "check-changes", "--base", "main", "--head", "request"]) == 0
        assert OTHER not in capsys.readouterr().out


def _rows(conn: sqlite3.Connection) -> dict[str, list[tuple[object, ...]]]:
    return {table: sorted(conn.execute(f"SELECT * FROM {table}").fetchall()) for table in store.DATA_TABLES}


def _fail(*_: object, **__: object) -> None:
    raise AssertionError("must not be called")


class TestParts:
    """Which Change made which part of a version: from its commits under a merge commit, from what it stored under a squash."""

    def _two_changes_on_two_sections(self, repository: Repository, stored: bool) -> None:
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "## One\n\na\n\n## Two\n\nb"))
        repository.commit("Before Changes")
        repository.start_branch("both")
        for number, (one, two, part) in ((2, ("A", "b", "§ One")), (3, ("A", "B", "§ Two"))):
            repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", f"## One\n\n{one}\n\n## Two\n\n{two}"))
            path = repository.write_change(change_uuid(number), [Covered(DOCUMENT, "altered")])
            if stored:
                text = (
                    (repository.path / path)
                    .read_text()
                    .replace("covers_documents:", f'changed_sections: {{{DOCUMENT_PATH}: ["{part}"]}}\ncovers_documents:')
                )
                repository.write(path, text)
            repository.commit(f"Edit {part}", change_uuid(number))

    @pytest.mark.parametrize(("method", "read_from"), [("merge", "commits"), ("squash", "stored")])
    def test_each_change_is_given_the_part_it_made(self, tmp_path: Path, method: str, read_from: str) -> None:
        repository = Repository(tmp_path)
        self._two_changes_on_two_sections(repository, stored=method == "squash")
        repository.merge("both", method)
        found = parts.version_parts(refresh(tmp_path), tmp_path, DOCUMENT)
        assert [version.number for version in found] == [1, 2]
        assert [(part.change_uuid, part.sections, part.read_from) for part in found[1].parts] == [
            (change_uuid(2), ("§ One",), read_from),
            (change_uuid(3), ("§ Two",), read_from),
        ]
        assert found[0].parts == ()

    def test_the_parts_command_names_each_version_and_its_changes(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = Repository(tmp_path)
        self._two_changes_on_two_sections(repository, stored=False)
        repository.merge("both", "merge")
        assert versions_main(["--root", str(tmp_path), "parts", DOCUMENT]) == 0
        out = capsys.readouterr().out.splitlines()
        assert out[0].startswith("v1 first") and out[1].startswith("v2 altered")
        assert out[2] == f"  {change_uuid(2)} altered: § One (commits)"

    def test_hunks_name_the_lines_each_side_holds(self) -> None:
        assert parts.hunks_between("a\nb\nc", "a\nB\nc\nd") == [Hunk((2,), (2,)), Hunk((), (4,))]
        assert parts.hunks_between("same", "same") == []


class TestLanding:
    def test_each_commit_is_landed_by_the_first_parent_commit_that_brought_it(self) -> None:
        line = [history.LineCommit("m1", 1), history.LineCommit("m2", 2)]
        parents = {"m1": ("root", "b1"), "b1": ("root",), "m2": ("m1", "b3"), "b3": ("b2",), "b2": ("b1",)}
        landing = index.landed_by(line, parents)
        assert landing == {"m1": "m1", "b1": "m1", "m2": "m2", "b3": "m2", "b2": "m2"}  # root is before the range's line


SECTIONED = "## One\n\n{one}\n\n## Two\n\n{two}"


class TestResolvingMerges:
    """A merge that resolved conflicts lists the Changes it names by trailer in the version it makes; a clean merge none."""

    def _sectioned(self, one: str, two: str = "b") -> str:
        return document_text(DOCUMENT, "record", SECTIONED.format(one=one, two=two))

    def _main_and_request(self, repository: Repository, main_one: str = "main", request_one: str = "request") -> None:
        """Change 1 adds the document; Change 2 lands on main; Change 3, branched before it, edits § One on a request."""
        repository.write(DOCUMENT_PATH, self._sectioned("a"))
        repository.write_change(change_uuid(1), [Covered(DOCUMENT, "added")])
        repository.commit("Add", change_uuid(1))
        repository.start_branch("request")
        repository.write(DOCUMENT_PATH, self._sectioned(request_one))
        repository.write_change(change_uuid(3), [Covered(DOCUMENT, "corrected")])
        repository.commit("Request", change_uuid(3))
        repository.git("checkout", "-q", "main")
        repository.request("main-edit", "merge", change_uuid(2), [Covered(DOCUMENT, "altered")], {DOCUMENT_PATH: self._sectioned(main_one)})

    def _merge_resolving(self, repository: Repository, into: str, other: str, resolved: str, trailers: Iterable[str]) -> str:
        repository.git("checkout", "-q", into)
        with pytest.raises(subprocess.CalledProcessError):
            repository.git("merge", "-q", "--no-ff", other)
        repository.write(DOCUMENT_PATH, resolved)
        repository.git("add", "-A")
        named = "".join(f"\nChange-UUID: {change}" for change in trailers)
        repository.git("commit", "-q", "-m", f"Merge {other} into {into}\n{named}")
        return repository.head()

    def test_a_merge_of_main_into_a_request_lists_the_changes_it_resolved_in_the_requests_version(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository)
        self._merge_resolving(repository, "request", "main", self._sectioned("both"), (change_uuid(2), change_uuid(3)))
        repository.merge("request", "merge")
        states = queries.document_states(refresh(tmp_path), DOCUMENT)
        assert [state.changes for state in states] == [
            ((change_uuid(1), "added"),),
            ((change_uuid(2), "altered"),),
            ((change_uuid(2), "altered"), (change_uuid(3), "corrected")),
        ]
        assert states[-1].altered  # the resolved Change's effect counts in the version the merge made

    def test_a_resolving_merge_onto_the_line_lists_the_changes_it_resolved(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository)
        self._merge_resolving(repository, "main", "request", self._sectioned("both"), (change_uuid(2), change_uuid(3)))
        last = queries.document_states(refresh(tmp_path), DOCUMENT)[-1]
        assert last.changes == ((change_uuid(2), "altered"), (change_uuid(3), "corrected"))

    def test_a_clean_merge_names_no_change_so_the_version_lists_only_the_requests(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository, main_one="a")
        repository.git("checkout", "-q", "main")
        repository.write(OTHER_PATH, document_text(OTHER, "other", "Other."))
        repository.write_change(change_uuid(4), [Covered(OTHER, "added")])
        repository.commit("Other", change_uuid(4))
        repository.git("checkout", "-q", "request")
        repository.git("merge", "-q", "--no-ff", "-m", "Merge main into request", "main")
        repository.merge("request", "merge")
        last = queries.document_states(refresh(tmp_path), DOCUMENT)[-1]
        assert last.changes == ((change_uuid(3), "corrected"),)

    def test_a_named_change_is_listed_only_for_the_documents_its_commits_touched(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository)
        repository.git("checkout", "-q", "main")
        repository.write(OTHER_PATH, document_text(OTHER, "other", "Other."))
        repository.write_change(change_uuid(4), [Covered(OTHER, "added")])
        repository.commit("Other", change_uuid(4))
        trailers = (change_uuid(2), change_uuid(3), change_uuid(4))
        self._merge_resolving(repository, "request", "main", self._sectioned("both"), trailers)
        repository.merge("request", "merge")
        found = refresh(tmp_path)
        assert [change for change, _ in queries.document_states(found, DOCUMENT)[-1].changes] == [change_uuid(2), change_uuid(3)]
        assert [state.changes for state in queries.document_states(found, OTHER)] == [((change_uuid(4), "added"),)]

    def test_a_change_named_by_trailer_whose_commits_touched_nothing_resolved_is_not_listed(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository)
        self._merge_resolving(repository, "request", "main", self._sectioned("both"), (change_uuid(3),))
        repository.merge("request", "merge")
        assert queries.document_states(refresh(tmp_path), DOCUMENT)[-1].changes == ((change_uuid(3), "corrected"),)

    def test_the_range_index_of_a_pull_request_lists_the_changes_its_resolving_merge_names(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository)
        base = repository.head()
        self._merge_resolving(repository, "request", "main", self._sectioned("both"), (change_uuid(2), change_uuid(3)))
        repository.merge("request", "merge")
        found = index.range_index(tmp_path, base, "main")
        assert queries.document_states(found, DOCUMENT)[-1].changes == ((change_uuid(2), "altered"), (change_uuid(3), "corrected"))

    def test_parts_give_a_resolved_change_the_sections_the_merge_left_differing_from_both_sides(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository)
        self._merge_resolving(repository, "request", "main", self._sectioned("both"), (change_uuid(2), change_uuid(3)))
        repository.git("checkout", "-q", "request")
        repository.write(DOCUMENT_PATH, self._sectioned("both", "B"))
        repository.commit("Request edits § Two", change_uuid(3))
        repository.merge("request", "merge")
        found = parts.version_parts(refresh(tmp_path), tmp_path, DOCUMENT)
        assert [(part.change_uuid, part.sections) for part in found[1].parts] == [(change_uuid(2), ("§ One",))]
        assert [(part.change_uuid, part.sections) for part in found[2].parts] == [
            (change_uuid(2), ("§ One",)),
            (change_uuid(3), ("§ One", "§ Two")),
        ]

    def test_the_list_command_shows_the_resolved_changes(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository)
        self._merge_resolving(repository, "request", "main", self._sectioned("both"), (change_uuid(2), change_uuid(3)))
        repository.merge("request", "merge")
        assert versions_main(["--root", str(tmp_path), "list", DOCUMENT]) == 0
        last = capsys.readouterr().out.splitlines()[-1]
        assert last.startswith("v3 altered") and last.endswith(f"{change_uuid(2)}:altered {change_uuid(3)}:corrected")

    def test_a_merge_resolution_maps_each_resolved_path_to_the_changes_that_touched_it(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        self._main_and_request(repository)
        merge = self._merge_resolving(repository, "request", "main", self._sectioned("both"), (change_uuid(2), change_uuid(3)))
        parents = tuple(repository.git("rev-parse", f"{merge}^1", f"{merge}^2").split())
        tree = repository.git("rev-parse", f"{merge}^{{tree}}")
        resolution = merge_resolution(tmp_path, parents, tree)
        assert not resolution.clean
        assert resolution.changes_by_path == {DOCUMENT_PATH: (change_uuid(3), change_uuid(2))}
        clean_tree = repository.git("rev-parse", f"{parents[0]}^{{tree}}")
        assert merge_resolution(tmp_path, (parents[0], parents[0]), clean_tree).clean
        assert merge_resolution(tmp_path, (parents[0],), tree) == CLEAN
