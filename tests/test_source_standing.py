"""A source's standing, computed from the later records that end it: current, superseded by a later source, or discarded by
a record in force that retires it; and a source that is not current fading from the context tool's usual answers
(artifact-types/registry.md § Source)."""

import datetime
import subprocess
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from convergence_engine_kernel.context_retrieval import cli, relations, store
from convergence_engine_kernel.context_retrieval.index import open_current_index
from convergence_engine_kernel.documents import cli as document_cli
from convergence_engine_kernel.documents.create import create_decision, create_source
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.relationship_checks import check_not_already_ended
from convergence_engine_kernel.standings import Relationships, SourceStanding, Standing, source_standing
from tests.conftest import check_ids, fixed_uuid, lint

EARLIER = "01a2d000-0000-7000-8000-000000000001"
LATER = "01a2d000-0000-7000-8000-000000000002"
DROPPED = "01a2d000-0000-7000-8000-000000000003"
KEPT = "01a2d000-0000-7000-8000-000000000004"
DECISION = "99999999-9999-4999-8999-999999999999"
MEMBER = "d34b098e-07cd-4331-9010-6bf509f0f0dc"
WHERE = "https://example.com/quotas, read 2027-01-01T12:00:00Z"
IDENTITY = ("-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false")


def reference(kind: str, document_uuid: str, title: str) -> str:
    return f'  - {{document_kind: {kind}, document_uuid: {document_uuid}, document_title: "{title}"}}\n'


def source(slug: str, document_uuid: str, title: str, relations_yaml: str = "", body: str = "") -> str:
    return (
        f'---\nsource_uuid: {document_uuid}\nsource_slug: {slug}\ntitle: "{title}"\ndocument_schema_version: 1\n'
        f'scope: {{scope_kind: repository-wide}}\nsource_form: surface-capture\nsource: "{WHERE}"\n{relations_yaml}---\n\n'
        f"# {title}\n\nThe quota page said the quota is thirty requests.\n{body}"
    )


FILES = {
    "sources/2027/01/01/earlier-quota-page.md": source(
        "earlier-quota-page", EARLIER, "Earlier Quota Page", body=f"\nThe note {KEPT} said the same.\n"
    ),
    "sources/2027/01/01/later-quota-page.md": source(
        "later-quota-page", LATER, "Later Quota Page", "supersedes:\n" + reference("source", EARLIER, "Earlier Quota Page")
    ),
    "sources/2027/01/01/dropped-quota-note.md": source("dropped-quota-note", DROPPED, "Dropped Quota Note"),
    "sources/2027/01/01/kept-quota-note.md": source("kept-quota-note", KEPT, "Kept Quota Note"),
    "decisions/2027/01/2027-01-01-the-quota-note-is-discarded.md": (
        f'---\ndecision_uuid: {DECISION}\ndecision_slug: 2027-01-01-the-quota-note-is-discarded\ntitle: "The quota note is '
        'discarded"\ndocument_schema_version: 4\nscope: {scope_kind: repository-wide}\ndecided_on: 2027-01-01\nconcerns: [sourcing]\n'
        f'ratified: {{member_uuid: {MEMBER}, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T12:00:00Z"}}\n'
        "retires:\n" + reference("source", DROPPED, "Dropped Quota Note") + "---\n\n# The quota note is discarded\n\n"
        "## Decision\n\nThe quota note is discarded.\n"
    ),
}
EARLIER_PATH, LATER_PATH, DROPPED_PATH, KEPT_PATH = list(FILES)[:4]


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *IDENTITY, *arguments], check=True, capture_output=True)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    for relative, text in FILES.items():
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).write_text(text, encoding="utf-8")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "start")
    return tmp_path


def answer_of(repository: Path, capsys: pytest.CaptureFixture[str], *arguments: str) -> str:
    capsys.readouterr()
    cli.main(["--root", str(repository), *arguments])
    return capsys.readouterr().out


class TestTheStandings:
    def test_each_computed_standing_names_a_source_standing(self) -> None:
        assert {standing: source_standing(standing) for standing in Standing} == {
            Standing.DRAFT: SourceStanding.CURRENT,
            Standing.ACTIVE: SourceStanding.CURRENT,
            Standing.EXPIRED: SourceStanding.CURRENT,
            Standing.SUPERSEDED: SourceStanding.SUPERSEDED,
            Standing.RETIRED: SourceStanding.DISCARDED,
        }

    def test_the_registry_holds_exactly_the_source_standings(self) -> None:
        assert read_vocabulary("source-standings") == {standing.value for standing in SourceStanding}

    def test_the_context_tool_computes_each_sources_standing(self, repository: Path) -> None:
        index = open_current_index(repository)
        reader = relations.Reader(index.conn, index.catalog)
        by_path = {d.path: d for d in index_documents(reader, list(FILES))}
        assert reader.source_standing(by_path[EARLIER_PATH]) == SourceStanding.SUPERSEDED
        assert reader.source_standing(by_path[DROPPED_PATH]) == SourceStanding.DISCARDED
        assert reader.source_standing(by_path[LATER_PATH]) == SourceStanding.CURRENT
        assert reader.source_standing(by_path[KEPT_PATH]) == SourceStanding.CURRENT
        assert reader.source_standing(by_path["decisions/2027/01/2027-01-01-the-quota-note-is-discarded.md"]) is None
        assert reader.standing(by_path[EARLIER_PATH]) == "superseded by source:later-quota-page"
        assert reader.standing(by_path[DROPPED_PATH]) == "discarded by decision:2027-01-01-the-quota-note-is-discarded"
        index.conn.close()

    def test_a_retiring_decision_without_a_mark_discards_nothing(self, repository: Path) -> None:
        path = repository / list(FILES)[4]
        path.write_text(path.read_text(encoding="utf-8").replace("ratified: {", "# ratified: {"), encoding="utf-8")
        index = open_current_index(repository)
        reader = relations.Reader(index.conn, index.catalog)
        (dropped,) = index_documents(reader, [DROPPED_PATH])
        assert reader.source_standing(dropped) == SourceStanding.CURRENT
        index.conn.close()


def index_documents(reader: relations.Reader, paths: list[str]) -> list[store.Document]:
    held = store.documents_by_paths(reader.conn, paths)
    return [held[path] for path in paths]


class TestFading:
    def test_find_leaves_out_sources_that_are_not_current_and_says_so(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        out = answer_of(repository, capsys, "find", "quota")
        assert LATER_PATH in out and KEPT_PATH in out
        assert EARLIER_PATH not in out and DROPPED_PATH not in out
        assert "Left out 2 source(s) that are not current" in out and "--with-faded-sources gives them" in out

    def test_find_gives_them_when_asked(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        out = answer_of(repository, capsys, "--with-faded-sources", "find", "quota")
        assert EARLIER_PATH in out and DROPPED_PATH in out and "Left out" not in out

    def test_topic_leaves_them_out_unless_asked(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        usual = answer_of(repository, capsys, "topic", "quota page")
        asked = answer_of(repository, capsys, "--with-faded-sources", "topic", "quota page")
        assert EARLIER_PATH not in usual and "source(s) that are not current" in usual
        assert EARLIER_PATH in asked

    def test_cited_by_leaves_out_a_faded_source_that_cites_the_subject(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        usual = answer_of(repository, capsys, "cited-by", "source:kept-quota-note")
        asked = answer_of(repository, capsys, "--with-faded-sources", "cited-by", "source:kept-quota-note")
        assert EARLIER_PATH not in usual and relations.faded_sources_note(1) in usual
        assert EARLIER_PATH in asked
        assert "the-quota-note-is-discarded" in answer_of(repository, capsys, "cited-by", "source:dropped-quota-note")

    def test_a_faded_source_named_as_the_subject_is_answered(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert cli.main(["--root", str(repository), "governs", "source:earlier-quota-page"]) == 0
        shown = answer_of(repository, capsys, "show", "source:earlier-quota-page")
        assert "superseded by source:later-quota-page" in shown
        read = answer_of(repository, capsys, "read", "source:dropped-quota-note")
        assert "thirty requests" in read

    def test_a_usual_answer_leaves_out_a_faded_source_that_is_not_the_subject(self, repository: Path) -> None:
        index = open_current_index(repository)
        reader = relations.Reader(index.conn, index.catalog)
        subject = relations.require_subject(reader, "source:kept-quota-note")
        answer = relations.cited_by_many(reader, [subject])[subject.file_id]
        assert EARLIER_PATH in answer.paths
        faded = reader.without_faded_sources(answer)
        assert EARLIER_PATH not in faded.paths and relations.faded_sources_note(1) in faded.coverage
        index.conn.close()

    def test_a_reader_that_shows_them_leaves_nothing_out(self, repository: Path) -> None:
        index = open_current_index(repository)
        reader = relations.Reader(index.conn, index.catalog, faded_sources_shown=True)
        subject = relations.require_subject(reader, "source:kept-quota-note")
        answer = reader.without_faded_sources(relations.cited_by_many(reader, [subject])[subject.file_id])
        assert EARLIER_PATH in answer.paths and not reader.faded_left_out
        index.conn.close()


@pytest.fixture
def source_minter() -> Callable[[], str]:
    numbers = iter(range(1, 1000))
    return lambda: fixed_uuid(next(numbers), 7)


def uuid_of(path: Path) -> str:
    return path.read_text(encoding="utf-8").splitlines()[1].split(": ")[1]


def findings_on(root: Path, path: Path) -> list[str]:
    relative = path.relative_to(root).as_posix()
    return check_ids([finding for finding in lint(root) if finding.path == relative])


class TestSupersedingASource:
    def a_source(self, root: Path, mint: Callable[[], str], slug: str, supersedes: str | None = None) -> Path:
        return create_source(
            root, slug, slug.replace("-", " ").title(), "surface-capture", WHERE, "Read.\n", mint=mint, supersedes_uuid=supersedes
        )

    def test_a_later_source_names_the_one_it_supersedes_and_lints_clean(
        self, engine_repository: Path, source_minter: Callable[[], str]
    ) -> None:
        earlier = self.a_source(engine_repository, source_minter, "earlier-reading")
        later = self.a_source(engine_repository, source_minter, "later-reading", uuid_of(earlier))
        assert f"supersedes:\n  - {{document_kind: source, document_uuid: {uuid_of(earlier)}" in later.read_text(encoding="utf-8")
        assert findings_on(engine_repository, later) == []

    def test_superseding_anything_but_a_source_is_refused(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        decision = create_decision(engine_repository, datetime.date(2027, 1, 1), "a-ruling", "A Ruling", ["sourcing"])
        with pytest.raises(InvalidArgument, match="a source supersedes only an earlier source"):
            self.a_source(engine_repository, source_minter, "later-reading", uuid_of(decision))

    def test_two_sources_superseding_one_are_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        earlier = self.a_source(engine_repository, source_minter, "earlier-reading")
        first = self.a_source(engine_repository, source_minter, "first-later-reading", uuid_of(earlier))
        self.a_source(engine_repository, source_minter, "second-later-reading", uuid_of(earlier))
        assert "ONE_SUCCESSOR" in findings_on(engine_repository, first) + findings_on(
            engine_repository, engine_repository / "sources/1970/01/01/second-later-reading.md"
        )

    def test_a_source_naming_a_decision_in_supersedes_is_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        decision = create_decision(engine_repository, datetime.date(2027, 1, 1), "a-ruling", "A Ruling", ["sourcing"])
        path = self.a_source(engine_repository, source_minter, "later-reading")
        line = f"supersedes:\n  - {{document_kind: decision, document_uuid: {uuid_of(decision)}, document_title: A Ruling}}\n"
        path.write_text(path.read_text(encoding="utf-8").replace("\n---\n\n#", f"\n{line}---\n\n#"), encoding="utf-8")
        assert "REFERENCE_OBJECT" in findings_on(engine_repository, path)

    def test_the_command_takes_supersedes(
        self,
        engine_repository: Path,
        source_minter: Callable[[], str],
        tmp_path_factory: pytest.TempPathFactory,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        earlier = self.a_source(engine_repository, source_minter, "earlier-reading")
        content = tmp_path_factory.mktemp("read") / "page.md"
        content.write_text("Read again.\n", encoding="utf-8")
        arguments = ["new", "--root", str(engine_repository), "source", "--slug", "later", "--title", "Later", "--form", "surface-capture"]
        assert (
            document_cli.main([*arguments, "--obtained-from", WHERE, "--content-file", str(content), "--supersedes", uuid_of(earlier)]) == 0
        )
        written = engine_repository / capsys.readouterr().out.strip()
        assert uuid_of(earlier) in written.read_text(encoding="utf-8")


class TestAnUnsignedSealedRecordIsInForceOnceMerged:
    def summary(
        self, document_uuid: str, unsigned_sealed: bool, ratified: bool = False, supersedes: tuple[str, ...] = ()
    ) -> DocumentSummary:
        return DocumentSummary(
            path=f"{document_uuid}.md",
            kind_name="source",
            cited_as="source",
            slug=document_uuid,
            document_uuid=document_uuid,
            relationships=Relationships(supersedes=supersedes),
            sealed=True,
            ratified=ratified,
            unsigned_sealed=unsigned_sealed,
        )

    def test_a_source_counts_as_in_force_without_a_mark(self) -> None:
        assert self.summary(LATER, unsigned_sealed=True).in_force_once_merged
        assert not self.summary(LATER, unsigned_sealed=False).in_force_once_merged
        assert self.summary(LATER, unsigned_sealed=False, ratified=True).in_force_once_merged

    def test_relating_to_a_source_a_later_source_already_ended_is_reported_once_dated(self) -> None:
        ender = replace(self.summary(LATER, True, supersedes=(EARLIER,)), decided_on=datetime.date(2027, 1, 1))
        late = replace(self.summary(KEPT, True, supersedes=(EARLIER,)), decided_on=datetime.date(2027, 1, 2))
        assert [finding.check_id for finding in check_not_already_ended([late], [ender, late])] == ["RELATION_ENDED"]
        unmarked = replace(ender, unsigned_sealed=False)
        assert check_not_already_ended([late], [unmarked, late]) == []
