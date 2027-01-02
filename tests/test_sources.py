"""The source kind: what a tool saved as received, with its form and where it came from, never edited once saved; a fact
cites sources, and a source cites no fact."""

import datetime
import subprocess
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import DocumentKinds, kernel_kinds
from convergence_engine_kernel.documents import cli as document_cli
from convergence_engine_kernel.documents import create
from convergence_engine_kernel.documents.create import create_fact, create_source
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.lint.source_checks import received_text_changed
from tests.conftest import check_ids, fixed_uuid, lint

# A kernel Decision a source may bear on: the Decision on sources, found in the pinned kernel.
DECISION_UUID = "0bfa7e9a-f571-4c60-8047-3cd5032f21c6"
DECISION_TITLE = "A source records its form, where its information came from, and a standing that lets it fade"
RECEIVED = "## What the page said\n\nA tool stores what it fetched, costing $0 in output tokens.\n"
WHERE = "https://example.com/notes, read 2027-01-01T12:00:00Z"
# What a test-result takes beside what every source does; the fixed UUIDs are minted on 1970-01-01.
TEST_RESULT_FIELDS = {
    "tested_on": "1970-01-01",
    "system_under_test": "example-tool",
    "system_under_test_version": "4.2.1",
    "test_steps": "ran `example-tool check` with no arguments in an empty repository",
}
IDENTITY = ("-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false")


@pytest.fixture
def source_minter() -> Callable[[], str]:
    numbers = iter(range(1, 1000))
    return lambda: fixed_uuid(next(numbers), 7)


def a_source(
    root: Path,
    mint: Callable[[], str],
    slug: str = "fetched-notes",
    form: str = "surface-capture",
    obtained_from: str = WHERE,
    received: str = RECEIVED,
) -> Path:
    return create_source(root, slug, "Fetched Notes", form, obtained_from, received, mint=mint)


def findings_on(root: Path, path: Path) -> list[str]:
    relative = path.relative_to(root).as_posix()
    return check_ids([finding for finding in lint(root) if finding.path == relative])


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *IDENTITY, *arguments], check=True, capture_output=True, text=True).stdout


def committed(root: Path) -> None:
    """The repository with everything committed on its default branch, `main`: what reached it is sealed."""
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "Save the source")


def on_a_branch(root: Path) -> None:
    """The repository with an empty commit on `main` and everything else committed on a branch that has not merged."""
    git(root, "init", "-q", "-b", "main")
    git(root, "commit", "-q", "--allow-empty", "-m", "Start")
    git(root, "checkout", "-q", "-b", "work")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "Save the source")


def merged(root: Path) -> None:
    git(root, "commit", "-q", "-am", "Work on the branch")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "Merge the work", "work")


class TestSourceKind:
    def test_a_source_is_a_sealed_time_ordered_kernel_kind(self) -> None:
        kind = kernel_kinds()["source"]
        assert kind.is_sealed and kind.identity_class == "time-ordered" and kind.signed_by is None
        assert kind.homes == ("sources/{YYYY}/{MM}/{DD}/{slug}.md",) and kind.sections == ()
        assert {"source_form", "obtained_from"} <= set(kind.required_fields)

    def test_a_source_cites_no_fact_and_a_fact_cites_only_sources(self) -> None:
        kinds = kernel_kinds()
        assert not [name for name in kinds["source"].allowed_fields if name.endswith("_facts")]
        (cited_sources,) = [field for field in kinds["fact"].fields if field.name == "cited_sources"]
        assert cited_sources.reference_kinds == ("source",)

    def test_the_forms_are_the_eight_of_the_starter_list_and_a_test_result(self) -> None:
        assert read_vocabulary("source-forms") == {
            "conversation-record",
            "working-document",
            "outbound-text",
            "surface-capture",
            "research-report",
            "statement",
            "compilation",
            "received-document",
            "test-result",
        }


class TestCreatingASource:
    @pytest.mark.parametrize("form", sorted(read_vocabulary("source-forms")))
    def test_a_source_of_each_form_is_created_and_lints_clean(
        self, engine_repository: Path, source_minter: Callable[[], str], form: str
    ) -> None:
        fields = TEST_RESULT_FIELDS if form == "test-result" else None
        path = create_source(
            engine_repository, "fetched-notes", "Fetched Notes", form, WHERE, RECEIVED, mint=source_minter, form_fields=fields
        )
        assert path == engine_repository / "sources" / "1970" / "01" / "01" / "fetched-notes.md"
        text = path.read_text(encoding="utf-8")
        assert f"source_form: {form}\n" in text and f'obtained_from: "{WHERE}"\n' in text
        assert findings_on(engine_repository, path) == []

    def test_the_received_text_is_written_after_the_title_as_given(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        assert path.read_text(encoding="utf-8").endswith("\n---\n\n# Fetched Notes\n\n" + RECEIVED)

    def test_a_source_names_no_document_it_bears_on(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        declared = kernel_kinds()["source"].allowed_field_set
        assert not {field for field in declared if field.startswith(("bears_on_", "cites_"))}
        header = a_source(engine_repository, source_minter).read_text(encoding="utf-8").split("\n---\n")[0]
        assert "bears_on" not in header and "cites_" not in header

    @pytest.mark.parametrize("form", ["", "web-page"], ids=["missing", "unknown"])
    def test_a_missing_or_unknown_form_is_refused(self, engine_repository: Path, source_minter: Callable[[], str], form: str) -> None:
        with pytest.raises(InvalidArgument, match="source-forms"):
            a_source(engine_repository, source_minter, form=form)
        assert not (engine_repository / "sources").exists()

    @pytest.mark.parametrize("where", ["", "two\nlines"], ids=["missing", "two-lines"])
    def test_a_missing_or_broken_obtained_from_field_is_refused(
        self, engine_repository: Path, source_minter: Callable[[], str], where: str
    ) -> None:
        with pytest.raises(InvalidArgument, match="--obtained-from"):
            a_source(engine_repository, source_minter, obtained_from=where)

    def test_empty_received_content_is_refused(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        with pytest.raises(InvalidArgument, match="empty"):
            a_source(engine_repository, source_minter, received="\n \n")

    def test_the_command_takes_no_document_it_bears_on(
        self, engine_repository: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
    ) -> None:
        content = tmp_path_factory.mktemp("fetched") / "page.md"
        content.write_text(RECEIVED, encoding="utf-8")
        arguments = ["new", "--root", str(engine_repository), "source", "--slug", "page", "--title", "Page", "--form", "statement"]
        with pytest.raises(SystemExit) as refused:
            document_cli.main([*arguments, "--obtained-from", WHERE, "--content-file", str(content), "--bears-on", DECISION_UUID])
        assert refused.value.code == 2 and "--bears-on" in capsys.readouterr().err
        assert not (engine_repository / "sources").exists()

    def test_the_retired_source_flag_exits_2_naming_obtained_from(
        self, engine_repository: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
    ) -> None:
        content = tmp_path_factory.mktemp("fetched") / "page.md"
        content.write_text(RECEIVED, encoding="utf-8")
        arguments = ["new", "--root", str(engine_repository), "source", "--slug", "page", "--title", "Page", "--form", "statement"]
        with pytest.raises(SystemExit) as refused:
            document_cli.main([*arguments, "--source", WHERE, "--content-file", str(content)])
        assert refused.value.code == 2
        assert "--source is no longer taken: new source takes --obtained-from" in capsys.readouterr().err
        assert not (engine_repository / "sources").exists()

    def test_the_command_reads_the_received_text_from_a_file(
        self, engine_repository: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
    ) -> None:
        content = tmp_path_factory.mktemp("fetched") / "page.md"
        content.write_text(RECEIVED, encoding="utf-8")
        arguments = ["new", "--root", str(engine_repository), "source", "--slug", "page", "--title", "Page", "--form", "statement"]
        assert document_cli.main([*arguments, "--obtained-from", WHERE, "--content-file", str(content)]) == 0
        written = engine_repository / capsys.readouterr().out.strip()
        assert written.read_text(encoding="utf-8").endswith(RECEIVED) and "source_form: statement\n" in written.read_text()

    def test_the_command_refuses_content_that_is_not_text(
        self, engine_repository: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
    ) -> None:
        content = tmp_path_factory.mktemp("fetched") / "page.bin"
        content.write_bytes(b"\xff\xfe\x00binary")
        arguments = ["new", "--root", str(engine_repository), "source", "--slug", "page", "--title", "Page", "--form", "statement"]
        assert document_cli.main([*arguments, "--obtained-from", WHERE, "--content-file", str(content)]) == 2
        assert "not UTF-8 text" in capsys.readouterr().err


def uuid_of(path: Path) -> str:
    return path.read_text(encoding="utf-8").splitlines()[1].split(": ")[1]


class TestLintOnSources:
    def test_a_source_without_its_obtained_from_field_is_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        path.write_text(path.read_text(encoding="utf-8").replace(f'obtained_from: "{WHERE}"\n', ""), encoding="utf-8")
        assert "FIELDS_ALLOWED" in findings_on(engine_repository, path)

    def test_a_source_with_an_unknown_form_is_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        path.write_text(path.read_text(encoding="utf-8").replace("surface-capture", "web-page"), encoding="utf-8")
        assert "FIELD_VALUE" in findings_on(engine_repository, path)

    def test_a_source_citing_a_fact_is_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        cited = a_source(engine_repository, source_minter, slug="cited")
        fact = create_fact(engine_repository, "a-fact", "A Fact", datetime.date(2027, 1, 1), [uuid_of(cited)], recheck_when="never")
        path = a_source(engine_repository, source_minter)
        reference = f"  - {{document_kind: fact, document_uuid: {uuid_of(fact)}, document_title: A Fact}}\n"
        path.write_text(path.read_text(encoding="utf-8").replace("\n---\n\n#", f"\ncites_facts:\n{reference}---\n\n#"), encoding="utf-8")
        assert "FIELDS_ALLOWED" in findings_on(engine_repository, path)

    @pytest.mark.parametrize("field", ["bears_on_decisions", "bears_on_changes", "bears_on_backlog_items"])
    def test_a_source_naming_a_document_it_bears_on_is_reported(
        self, engine_repository: Path, source_minter: Callable[[], str], field: str
    ) -> None:
        path = a_source(engine_repository, source_minter)
        reference = f"  - {{document_kind: decision, document_uuid: {DECISION_UUID}, document_title: A Decision}}\n"
        path.write_text(path.read_text(encoding="utf-8").replace("\n---\n\n#", f"\n{field}:\n{reference}---\n\n#"), encoding="utf-8")
        assert "FIELDS_ALLOWED" in findings_on(engine_repository, path)


class TestASourceIsNeverEdited:
    def test_an_edit_after_it_was_committed_is_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        committed(engine_repository)
        path.write_text(path.read_text(encoding="utf-8").replace("costing $0", "costing nothing"), encoding="utf-8")
        assert "SOURCE_UNEDITED" in findings_on(engine_repository, path)

    def test_an_edit_committed_later_is_still_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        committed(engine_repository)
        path.write_text(path.read_text(encoding="utf-8") + "A line added later.\n", encoding="utf-8")
        git(engine_repository, "commit", "-q", "-am", "Edit the source")
        assert "SOURCE_UNEDITED" in findings_on(engine_repository, path)

    def test_an_unedited_committed_source_is_clean(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        committed(engine_repository)
        assert "SOURCE_UNEDITED" not in findings_on(engine_repository, path)

    def test_a_header_kept_by_the_tools_may_change(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        committed(engine_repository)
        path.write_text(path.read_text(encoding="utf-8").replace("scope: {scope_kind: repository-wide}\n", ""), encoding="utf-8")
        assert "SOURCE_UNEDITED" not in findings_on(engine_repository, path)

    def test_a_source_on_an_unmerged_branch_may_be_edited(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        on_a_branch(engine_repository)
        path.write_text(path.read_text(encoding="utf-8") + "A line added on the branch.\n", encoding="utf-8")
        git(engine_repository, "commit", "-q", "-am", "Edit the source on the branch")
        assert "SOURCE_UNEDITED" not in findings_on(engine_repository, path)

    def test_once_merged_it_is_compared_with_the_text_it_reached_the_default_branch_with(
        self, engine_repository: Path, source_minter: Callable[[], str]
    ) -> None:
        path = a_source(engine_repository, source_minter)
        on_a_branch(engine_repository)
        path.write_text(path.read_text(encoding="utf-8") + "A line added before the merge.\n", encoding="utf-8")
        merged(engine_repository)
        assert "SOURCE_UNEDITED" not in findings_on(engine_repository, path)
        path.write_text(
            path.read_text(encoding="utf-8").replace("A line added before the merge.", "A line edited after it."), encoding="utf-8"
        )
        assert "SOURCE_UNEDITED" in findings_on(engine_repository, path)

    def test_a_source_not_yet_committed_may_be_changed(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_source(engine_repository, source_minter)
        path.write_text(path.read_text(encoding="utf-8") + "More.\n", encoding="utf-8")
        assert "SOURCE_UNEDITED" not in findings_on(engine_repository, path)

    @pytest.mark.parametrize(
        ("saved", "current", "changed"),
        [
            ("---\na: 1\n---\n\nBody\n", "---\na: 2\n---\n\nBody\n", False),
            ("---\na: 1\n---\n\nBody\n", "---\na: 1\n---\n\nBody.\n", True),
            ("---\na: 1\n---\n\nBody\n", "---\na: 1\n---\n\nBody\n\n", True),
        ],
        ids=["header-only", "body-word", "trailing-line"],
    )
    def test_only_the_text_after_the_header_is_compared(self, saved: str, current: str, changed: bool) -> None:
        assert received_text_changed(saved, current) is changed


class TestAFactCitesSources:
    def test_a_fact_citing_a_source_passes(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        cited = a_source(engine_repository, source_minter)
        fact = create_fact(engine_repository, "a-fact", "A Fact", datetime.date(2027, 1, 1), [uuid_of(cited)], recheck_when="never")
        assert findings_on(engine_repository, fact) == []

    def test_a_fact_citing_a_document_that_is_not_a_source_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match=r"names a document of kind source .*names a decision"):
            create_fact(engine_repository, "a-fact", "A Fact", datetime.date(2027, 1, 1), [DECISION_UUID], recheck_when="never")
        assert not (engine_repository / "facts" / "a-fact.md").exists()

    def test_the_kinds_a_fact_may_cite_are_read_from_the_declaration(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        declared = kernel_kinds()
        fact = declared["fact"]
        widened = replace(
            fact,
            fields=tuple(
                replace(field, reference_kinds=("source", "decision")) if field.name == "cited_sources" else field for field in fact.fields
            ),
        )
        monkeypatch.setattr(
            create, "kernel_kinds", lambda: DocumentKinds(tuple(widened if kind.name == "fact" else kind for kind in declared.kinds))
        )
        path = create_fact(engine_repository, "a-fact", "A Fact", datetime.date(2027, 1, 1), [DECISION_UUID], recheck_when="never")
        assert f"document_uuid: {DECISION_UUID}" in path.read_text(encoding="utf-8")

    def test_lint_reports_a_fact_citing_a_document_that_is_not_a_source(
        self, engine_repository: Path, source_minter: Callable[[], str]
    ) -> None:
        cited = a_source(engine_repository, source_minter)
        fact = create_fact(engine_repository, "a-fact", "A Fact", datetime.date(2027, 1, 1), [uuid_of(cited)], recheck_when="never")
        text = fact.read_text(encoding="utf-8")
        start = text.index("  - {document_kind: source")
        end = text.index("\n", start)
        reference = f'  - {{document_kind: decision, document_uuid: {DECISION_UUID}, document_title: "{DECISION_TITLE}"}}'
        fact.write_text(text[:start] + reference + text[end:], encoding="utf-8")
        assert findings_on(engine_repository, fact) == ["REFERENCE_OBJECT"]
