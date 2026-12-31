"""The title check runs only on the files a change touches."""

import datetime
import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.documents.create import create_backlog_item
from convergence_engine_kernel.lint import runner
from convergence_engine_kernel.lint.changes import (
    UNCOMMITTED,
    DeletedFile,
    batch_contents,
    changed_paths,
    deleted_files,
    deleted_paths,
    deleted_texts,
    deletions_from_log,
)
from convergence_engine_kernel.lint.cli import main as lint_main
from tests.conftest import check_ids, lint
from tests.written_by_values import MADE_BY_MEMBER

REGISTRY = "registries/registry.md"
DAY = datetime.date(2026, 11, 25)


def git(root: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.invalid", *arguments],
        check=True,
        capture_output=True,
    )


@pytest.fixture
def committed_engine(engine_repository: Path) -> Path:
    git(engine_repository, "init", "-q")
    git(engine_repository, "add", "-A")
    git(engine_repository, "commit", "-q", "-m", "start")
    return engine_repository


def retitle(root: Path) -> None:
    path = root / REGISTRY
    path.write_text(path.read_text().replace('title: "Vocabulary Registry Index"', 'title: "Another title"'))


def title_findings(root: Path, changed: frozenset[str] | None) -> list[str]:
    findings = lint(root, changed)
    return [finding.path for finding in findings if finding.check_id == "TITLE_MATCHES_H1"]


class TestChangedPaths:
    def test_a_clean_tree_has_no_changed_paths(self, committed_engine: Path) -> None:
        assert changed_paths(committed_engine, "HEAD") == frozenset()

    def test_modified_staged_and_untracked_files_are_changed(self, committed_engine: Path) -> None:
        retitle(committed_engine)
        (committed_engine / "backlog" / "new.md").write_text("x")
        (committed_engine / "README.md").write_text("# Changed\n")
        git(committed_engine, "add", "README.md")
        assert changed_paths(committed_engine, "HEAD") == frozenset({REGISTRY, "backlog/new.md", "README.md"})

    def test_outside_git_or_with_an_unknown_revision_there_is_no_answer(
        self, committed_engine: Path, tmp_path_factory: pytest.TempPathFactory
    ) -> None:
        assert changed_paths(committed_engine, "no-such-revision") is None
        assert changed_paths(tmp_path_factory.mktemp("plain"), "HEAD") is None


class TestTitleScope:
    def test_an_untouched_document_is_not_title_checked(self, committed_engine: Path) -> None:
        retitle(committed_engine)
        git(committed_engine, "commit", "-q", "-am", "retitle")
        assert title_findings(committed_engine, changed_paths(committed_engine, "HEAD")) == []

    def test_a_changed_document_is_title_checked(self, committed_engine: Path) -> None:
        retitle(committed_engine)
        assert title_findings(committed_engine, changed_paths(committed_engine, "HEAD")) == [REGISTRY]

    def test_without_a_change_set_every_document_is_title_checked(self, committed_engine: Path) -> None:
        retitle(committed_engine)
        git(committed_engine, "commit", "-q", "-am", "retitle")
        assert title_findings(committed_engine, None) == [REGISTRY]

    def test_since_reaches_back_to_a_base(self, committed_engine: Path) -> None:
        retitle(committed_engine)
        git(committed_engine, "commit", "-q", "-am", "retitle")
        assert title_findings(committed_engine, changed_paths(committed_engine, "HEAD~1")) == [REGISTRY]

    def test_the_cli_scopes_titles_unless_told_otherwise(self, committed_engine: Path) -> None:
        retitle(committed_engine)
        git(committed_engine, "commit", "-q", "-am", "retitle")
        root = str(committed_engine)
        assert lint_main([root]) == 0
        assert lint_main([root, "--since", "HEAD~1"]) == 1
        assert lint_main([root, "--all-titles"]) == 1


class TestRetiredDocuments:
    def item(self, root: Path) -> Path:
        index_uuid = (root / REGISTRY).read_text().splitlines()[1].split(": ")[1]
        return create_backlog_item(root, "a-gap", "A gap", "on-request", ["gap"], ["privacy"], MADE_BY_MEMBER, [index_uuid], DAY)

    def test_deleted_files_are_read_from_history_and_the_tree(self, committed_engine: Path) -> None:
        self.item(committed_engine)
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "add")
        (committed_engine / "README.md").unlink()
        git(committed_engine, "rm", "-q", "backlog/a-gap.md")
        git(committed_engine, "commit", "-q", "-m", "retire")
        assert deleted_paths(committed_engine) == frozenset({"backlog/a-gap.md", "README.md"})

    def test_outside_git_nothing_was_deleted(self, tmp_path: Path) -> None:
        assert deleted_paths(tmp_path) == frozenset()

    def test_a_citation_of_a_retired_item_still_resolves(self, committed_engine: Path) -> None:
        self.item(committed_engine)
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "add")
        git(committed_engine, "rm", "-q", "backlog/a-gap.md")
        git(committed_engine, "commit", "-q", "-m", "retire")
        (committed_engine / "notes").mkdir()
        notes = committed_engine / "notes" / "README.md"
        notes.write_text("Resolved: `backlog:a-gap`.\n")
        assert lint(committed_engine) == []
        notes.write_text("Resolved: `backlog:never-existed`.\n")
        assert check_ids(lint(committed_engine)) == ["REF_RESOLVES"]

    def referring_item(self, root: Path) -> Path:
        retired_uuid = (root / "backlog" / "a-gap.md").read_text().splitlines()[1].split(": ")[1]
        return create_backlog_item(
            root, "a-follow-up", "A follow-up", "on-request", ["gap"], ["privacy"], MADE_BY_MEMBER, [retired_uuid], DAY
        )

    @pytest.mark.parametrize("commit_the_retirement", [True, False])
    def test_a_reference_object_to_a_retired_item_still_resolves(self, committed_engine: Path, commit_the_retirement: bool) -> None:
        self.item(committed_engine)
        follow_up = self.referring_item(committed_engine)
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "add")
        git(committed_engine, "rm", "-q", "backlog/a-gap.md")
        if commit_the_retirement:
            git(committed_engine, "commit", "-q", "-m", "retire")
        assert lint(committed_engine) == []
        follow_up.write_text(follow_up.read_text().replace('document_title: "A gap"', 'document_title: "Another gap"'))
        assert check_ids(lint(committed_engine)) == ["REFERENCE_TITLE"]

    def test_a_reference_object_to_a_document_never_committed_does_not_resolve(self, committed_engine: Path) -> None:
        self.item(committed_engine)
        self.referring_item(committed_engine)
        (committed_engine / "backlog" / "a-gap.md").unlink()
        assert "REFERENCE_RESOLVES" in check_ids(lint(committed_engine))

    def test_an_item_retired_while_resolving_a_merge_still_resolves(self, committed_engine: Path) -> None:
        self.item(committed_engine)
        self.referring_item(committed_engine)
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "add")
        git(committed_engine, "checkout", "-q", "-b", "side")
        (committed_engine / "side.txt").write_text("side\n")
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "side")
        git(committed_engine, "checkout", "-q", "-")
        git(committed_engine, "merge", "-q", "--no-commit", "--no-ff", "side")
        git(committed_engine, "rm", "-q", "backlog/a-gap.md")
        git(committed_engine, "commit", "-q", "-m", "merge, retiring the item")
        assert "backlog/a-gap.md" in deleted_paths(committed_engine)
        assert lint(committed_engine) == []


def uuid_of(path: Path) -> str:
    return path.read_text().splitlines()[1].split(": ")[1]


class TestHistoryReads:
    def test_the_log_is_read_as_commits_and_their_deleted_paths(self) -> None:
        lines = ["\x00c2", "backlog/b.md", "notes.md", "\x00c1", "backlog/a.md"]
        assert deletions_from_log(lines) == [
            DeletedFile("backlog/b.md", "c2^"),
            DeletedFile("notes.md", "c2^"),
            DeletedFile("backlog/a.md", "c1^"),
        ]
        assert deletions_from_log(["stray-before-any-commit.md"]) == []

    def test_a_batch_is_split_into_contents_in_request_order(self) -> None:
        output = b"abc blob 3\nxyz\nmissing-one missing\ndef blob 0\n\n"
        assert batch_contents(output, 3) == [b"xyz", None, b""]

    def test_a_deleted_file_is_read_at_the_revision_that_still_held_it(self, committed_engine: Path) -> None:
        (committed_engine / "gone.md").write_text("first\n")
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "add")
        git(committed_engine, "rm", "-q", "gone.md")
        git(committed_engine, "commit", "-q", "-m", "delete")
        (committed_engine / "README.md").unlink()
        deleted = deleted_files(committed_engine)
        assert [(file.path, file.revision == UNCOMMITTED) for file in deleted] == [("README.md", True), ("gone.md", False)]
        texts = deleted_texts(committed_engine, deleted)
        assert texts[deleted[1]] == "first\n" and texts[deleted[0]].startswith("#")
        assert deleted_texts(committed_engine, [DeletedFile("never.md", UNCOMMITTED)]) == {}
        assert deleted_texts(committed_engine, []) == {}

    def test_a_deletion_beside_a_similar_new_file_is_not_read_as_a_rename(self, committed_engine: Path) -> None:
        # Root cause of a missed retirement: git's default rename detection paired the deleted item with a similar new one.
        body = "".join(f"line {number} of a long shared body\n" for number in range(40))
        (committed_engine / "backlog" / "old.md").write_text(body)
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "add")
        git(committed_engine, "rm", "-q", "backlog/old.md")
        (committed_engine / "backlog" / "new.md").write_text(body + "one more\n")
        assert "backlog/old.md" in deleted_paths(committed_engine)  # uncommitted
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "replace")
        assert "backlog/old.md" in deleted_paths(committed_engine)  # committed

    def test_outside_git_no_text_is_read(self, tmp_path: Path) -> None:
        assert deleted_texts(tmp_path, [DeletedFile("x.md", UNCOMMITTED)]) == {}


class TestRetiredReferences:
    """A reference object naming a document deleted once its work was done resolves from history; a wrong one does not."""

    def items(self, root: Path) -> tuple[Path, Path]:
        index_uuid = uuid_of(root / REGISTRY)
        done = create_backlog_item(root, "done-work", "Done work", "on-request", ["gap"], ["privacy"], MADE_BY_MEMBER, [index_uuid], DAY)
        citing = create_backlog_item(
            root, "follow-up", "Follow-up", "on-request", ["gap"], ["privacy"], MADE_BY_MEMBER, [uuid_of(done)], DAY
        )
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "add")
        return done, citing

    def test_a_reference_to_a_deleted_item_resolves(self, committed_engine: Path) -> None:
        done, _ = self.items(committed_engine)
        git(committed_engine, "rm", "-q", str(done.relative_to(committed_engine)))
        git(committed_engine, "commit", "-q", "-m", "retire")
        assert lint(committed_engine) == []

    def test_a_deletion_not_yet_committed_also_resolves(self, committed_engine: Path) -> None:
        done, _ = self.items(committed_engine)
        done.unlink()
        assert lint(committed_engine) == []

    def test_a_wrong_uuid_is_still_reported(self, committed_engine: Path) -> None:
        done, citing = self.items(committed_engine)
        done_uuid = uuid_of(done)
        git(committed_engine, "rm", "-q", str(done.relative_to(committed_engine)))
        citing.write_text(citing.read_text().replace(done_uuid, "0" * 8 + done_uuid[8:]))
        findings = lint(committed_engine)
        assert check_ids(findings) == ["REFERENCE_RESOLVES"] and "history of deleted documents" in findings[0].message

    def test_a_reference_must_still_name_the_deleted_items_title(self, committed_engine: Path) -> None:
        done, citing = self.items(committed_engine)
        git(committed_engine, "rm", "-q", str(done.relative_to(committed_engine)))
        citing.write_text(citing.read_text().replace('document_title: "Done work"', 'document_title: "Other work"'))
        assert check_ids(lint(committed_engine)) == ["REFERENCE_TITLE"]

    def test_every_document_a_reused_path_held_resolves(self, committed_engine: Path) -> None:
        done, citing = self.items(committed_engine)
        first_uuid = uuid_of(done)
        git(committed_engine, "rm", "-q", str(done.relative_to(committed_engine)))
        git(committed_engine, "commit", "-q", "-m", "retire")
        index_uuid = uuid_of(committed_engine / REGISTRY)
        again = create_backlog_item(
            committed_engine, "done-work", "Done work", "on-request", ["gap"], ["privacy"], MADE_BY_MEMBER, [index_uuid], DAY
        )
        assert uuid_of(again) != first_uuid  # the newest deletion of the path holds another document
        git(committed_engine, "add", "-A")
        git(committed_engine, "commit", "-q", "-m", "again")
        git(committed_engine, "rm", "-q", str(again.relative_to(committed_engine)))
        git(committed_engine, "commit", "-q", "-m", "retire again")
        assert first_uuid in citing.read_text() and lint(committed_engine) == []

    def test_history_is_not_read_while_every_reference_resolves(self, committed_engine: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.items(committed_engine)
        reads: list[int] = []

        def counted_read(root: Path, deleted: list[DeletedFile]) -> dict[DeletedFile, str]:
            reads.append(len(deleted))
            return {}

        monkeypatch.setattr(runner, "deleted_texts", counted_read)
        assert lint(committed_engine) == [] and reads == []
