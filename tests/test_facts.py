"""The fact kind: a stable fact concluded from sources, citing them, with a point at which it is rechecked."""

import datetime
from pathlib import Path

import pytest

from convergence_engine_kernel.configuration import read_configuration
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.records.create import create_fact
from tests.conftest import add_configuration, check_ids, lint

# A kernel record the fact cites: the Decision on sources, found in the pinned kernel.
CITED_RECORD_UUID = "0bfa7e9a-f571-4c60-8047-3cd5032f21c6"
CONCLUDED_ON = datetime.date(2026, 12, 8)


def governing(root: Path) -> None:
    governed_dirs = read_configuration(root).get("lint.governed_dirs").value
    add_configuration(root, "lint", {"governed_dirs": ["facts", *governed_dirs]})


class TestFactKind:
    def test_a_fact_is_a_kernel_kind_held_in_any_repository(self) -> None:
        kind = kernel_kinds()["fact"]
        assert kind.repository == "engine" and kind.homes == ("facts/{slug}.md",)
        assert kind.sections == ("Fact", "Basis")
        assert ("recheck_on", "recheck_when") in kind.required_one_of


class TestFactRecords:
    def test_a_fact_is_created_citing_its_sources_and_lints_clean(self, engine_repository: Path) -> None:
        governing(engine_repository)
        path = create_fact(
            engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_RECORD_UUID], recheck_when="a source form is added"
        )
        assert path == engine_repository / "facts" / "source-forms.md"
        text = path.read_text(encoding="utf-8")
        assert f"record_uuid: {CITED_RECORD_UUID}" in text and 'recheck_when: "a source form is added"' in text
        assert "recheck_on" not in text and "concluded_on: 2026-12-08" in text
        assert [finding for finding in lint(engine_repository) if finding.path.startswith("facts/")] == []

    def test_a_recheck_day_and_event_are_both_written(self, engine_repository: Path) -> None:
        path = create_fact(
            engine_repository,
            "source-forms",
            "Source Forms",
            CONCLUDED_ON,
            [CITED_RECORD_UUID],
            recheck_on=datetime.date(2027, 6, 1),
            recheck_when="a source form is added",
        )
        text = path.read_text(encoding="utf-8")
        assert "recheck_on: 2027-06-01\n" in text and "recheck_when:" in text

    def test_a_fact_without_a_source_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="--source"):
            create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [], recheck_when="later")

    def test_a_fact_without_a_recheck_point_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="rechecked"):
            create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_RECORD_UUID])

    @pytest.mark.parametrize("recheck_on", [CONCLUDED_ON, datetime.date(2026, 12, 1)])
    def test_a_recheck_day_not_after_the_conclusion_is_refused(self, engine_repository: Path, recheck_on: datetime.date) -> None:
        with pytest.raises(InvalidArgument, match="after the day"):
            create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_RECORD_UUID], recheck_on=recheck_on)

    def test_a_source_that_names_no_record_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="names no record"):
            create_fact(
                engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, ["00000000-0000-4000-8000-000000000000"], recheck_when="x"
            )

    def test_lint_reports_a_fact_whose_recheck_point_was_removed(self, engine_repository: Path) -> None:
        governing(engine_repository)
        path = create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_RECORD_UUID], recheck_when="later")
        path.write_text(path.read_text(encoding="utf-8").replace('recheck_when: "later"\n', ""), encoding="utf-8")
        assert any(finding.path == "facts/source-forms.md" for finding in lint(engine_repository))

    def test_lint_reports_a_fact_without_its_sources(self, engine_repository: Path) -> None:
        governing(engine_repository)
        path = create_fact(engine_repository, "source-forms", "Source Forms", CONCLUDED_ON, [CITED_RECORD_UUID], recheck_when="later")
        text = path.read_text(encoding="utf-8")
        start = text.index("cited_sources:")
        end = text.index("recheck_when:")
        path.write_text(text[:start] + text[end:], encoding="utf-8")
        assert "FIELDS_ALLOWED" in check_ids([finding for finding in lint(engine_repository) if finding.path == "facts/source-forms.md"])
