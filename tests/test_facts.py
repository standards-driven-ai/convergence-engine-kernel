"""The fact kind: a stable fact concluded from sources, citing them, with a point at which it is rechecked."""

import datetime
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import create_fact, create_source
from convergence_engine_kernel.errors import InvalidArgument
from tests.conftest import check_ids, fixed_uuid, lint

# The UUID of the source each fact here cites, saved into the repository by `cited_source`.
CITED_SOURCE_UUID = fixed_uuid(1, 7)
CONCLUDED_ON = datetime.date(2026, 12, 8)


@pytest.fixture(autouse=True)
def cited_source(engine_repository: Path) -> Path:
    return create_source(
        engine_repository,
        "source-forms-read",
        "Source Forms, as Read",
        "received-document",
        "a member's statement, 2026-12-08T10:00:00Z",
        "The forms of a source are eight.\n",
        mint=lambda: CITED_SOURCE_UUID,
    )


def governing(root: Path) -> None:
    """The scaffold governs `facts/`; kept so each test states what it relies on."""
    assert "  - facts\n" in (root / ".engine-lint.yaml").read_text(encoding="utf-8")


class TestFactKind:
    def test_a_fact_is_a_kernel_kind_held_in_any_repository(self) -> None:
        kind = kernel_kinds()["fact"]
        assert kind.repository == "engine" and kind.homes == ("facts/{slug}.md",)
        assert kind.sections == ("Fact", "Basis")
        assert ("recheck_on", "recheck_when") in kind.required_one_of


class TestFactDocuments:
    def test_a_fact_is_created_citing_its_sources_and_lints_clean(self, engine_repository: Path) -> None:
        governing(engine_repository)
        path = create_fact(
            engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_SOURCE_UUID], recheck_when="a source form is added"
        )
        assert path == engine_repository / "facts" / "source-forms.md"
        text = path.read_text(encoding="utf-8")
        assert f"document_uuid: {CITED_SOURCE_UUID}" in text and 'recheck_when: "a source form is added"' in text
        assert "recheck_on" not in text and "concluded_on: 2026-12-08" in text
        assert [finding for finding in lint(engine_repository) if finding.path.startswith("facts/")] == []

    def test_a_recheck_day_and_event_are_both_written(self, engine_repository: Path) -> None:
        path = create_fact(
            engine_repository,
            "source-forms",
            "Source Forms",
            CONCLUDED_ON,
            [CITED_SOURCE_UUID],
            recheck_on=datetime.date(2027, 6, 1),
            recheck_when="a source form is added",
        )
        text = path.read_text(encoding="utf-8")
        assert "recheck_on: 2027-06-01\n" in text and "recheck_when:" in text

    def test_a_fact_without_a_source_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="--cites-source"):
            create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [], recheck_when="later")

    def test_a_fact_without_a_recheck_point_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="rechecked"):
            create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_SOURCE_UUID])

    @pytest.mark.parametrize("recheck_on", [CONCLUDED_ON, datetime.date(2026, 12, 1)])
    def test_a_recheck_day_not_after_the_conclusion_is_refused(self, engine_repository: Path, recheck_on: datetime.date) -> None:
        with pytest.raises(InvalidArgument, match="after the day"):
            create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_SOURCE_UUID], recheck_on=recheck_on)

    def test_a_source_that_names_no_document_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="names no document"):
            create_fact(
                engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, ["00000000-0000-4000-8000-000000000000"], recheck_when="x"
            )

    def test_lint_reports_a_fact_whose_recheck_point_was_removed(self, engine_repository: Path) -> None:
        governing(engine_repository)
        path = create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_SOURCE_UUID], recheck_when="later")
        path.write_text(path.read_text(encoding="utf-8").replace('recheck_when: "later"\n', ""), encoding="utf-8")
        assert any(finding.path == "facts/source-forms.md" for finding in lint(engine_repository))

    def test_lint_reports_a_fact_without_its_sources(self, engine_repository: Path) -> None:
        governing(engine_repository)
        path = create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_SOURCE_UUID], recheck_when="later")
        text = path.read_text(encoding="utf-8")
        start = text.index("cited_sources:")
        end = text.index("recheck_when:")
        path.write_text(text[:start] + text[end:], encoding="utf-8")
        assert "FIELDS_ALLOWED" in check_ids([finding for finding in lint(engine_repository) if finding.path == "facts/source-forms.md"])


class TestTheFactCommand:
    def arguments(self, root: Path, *flags: str) -> list[str]:
        return ["new", "--root", str(root), "fact", "--slug", "source-forms", "--title", "Source Forms", *flags, "--recheck-when", "later"]

    def test_it_takes_each_cited_source_by_cites_source(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert document_main(self.arguments(engine_repository, "--cites-source", CITED_SOURCE_UUID)) == 0
        written = engine_repository / capsys.readouterr().out.strip()
        assert f"document_uuid: {CITED_SOURCE_UUID}" in written.read_text(encoding="utf-8")

    def test_the_retired_source_flag_exits_2_naming_cites_source(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        with pytest.raises(SystemExit) as stopped:
            document_main(self.arguments(engine_repository, "--source", CITED_SOURCE_UUID))
        assert stopped.value.code == 2
        assert "--source is no longer taken: new fact takes --cites-source" in capsys.readouterr().err
        assert not (engine_repository / "facts" / "source-forms.md").exists()

    def test_new_source_still_takes_source(self, engine_repository: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        content = tmp_path / "received.md"
        content.write_text("Received.\n", encoding="utf-8")
        flags = [
            "--slug",
            "read",
            "--title",
            "Read",
            "--form",
            "statement",
            "--obtained-from",
            "a member's statement, 2026-12-08T10:00:00Z",
        ]
        assert document_main(["new", "--root", str(engine_repository), "source", *flags, "--content-file", str(content)]) == 0
        assert capsys.readouterr().out.strip().startswith("sources/")
