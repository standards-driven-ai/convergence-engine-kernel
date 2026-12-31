"""An agent records an objection for the member who raised it (`artifact-types/registry.md` § Assumption, Objection and
Waiver): `written_by` is the agent's form and `raised` names the member and when they stated it."""

import datetime
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import create_objection
from convergence_engine_kernel.documents.objection_raising import RaisedBy, raised_by_given, raised_problems, raised_value
from convergence_engine_kernel.documents.written_by import MakerNotKnown
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from tests.conftest import check_ids, lint, outside_a_harness
from tests.written_by_values import MADE_BY_ENGINE_LEAD, MADE_BY_MEMBER, MEMBER

KERNEL_DECISION = "b499ba2b-011d-4832-8c2a-deb83085e136"  # a Decision the pinned kernel holds
OTHER_MEMBER = "11111111-1111-4111-8111-111111111111"
STATED = datetime.datetime(2026, 12, 28, 18, 5, 0, tzinfo=datetime.UTC)
AGENT_FORM = {"agent_definition": {"document_kind": "agent_definition"}, "model": "m", "harness": "h", "effort": "e"}
DAY = datetime.date(2026, 12, 28)


def fields(path: Path) -> dict[str, Any]:
    front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
    assert front_matter is not None
    return dict(parse_front_matter(front_matter).fields or {})


class TestWhoRaisedIt:
    def test_an_agents_document_takes_the_member_and_the_time_in_utc(self) -> None:
        raised = raised_by_given(MADE_BY_ENGINE_LEAD, MEMBER, "2026-12-28T06:05:00-12:00")
        assert raised == RaisedBy(MEMBER, STATED)
        other = raised_by_given(MADE_BY_ENGINE_LEAD, OTHER_MEMBER, "2026-12-28T18:05:00Z")
        assert other == RaisedBy(OTHER_MEMBER, STATED)
        assert raised_value(RaisedBy(MEMBER, STATED)) == f"{{member_uuid: {MEMBER}, stated_at: 2026-12-28T18:05:00Z}}"

    @pytest.mark.parametrize(
        ("member_uuid", "stated_at", "refusal"),
        [
            (None, "2026-12-28T18:05:00Z", "only for a member"),
            (MEMBER, None, "only for a member"),
            ("not-a-uuid", "2026-12-28T18:05:00Z", "version 4 UUID"),
            (MEMBER, "2026-12-28", "with an offset"),
        ],
    )
    def test_an_agents_document_without_the_member_and_a_time_is_refused(
        self, member_uuid: str | None, stated_at: str | None, refusal: str
    ) -> None:
        with pytest.raises(InvalidArgument, match=refusal):
            raised_by_given(MADE_BY_ENGINE_LEAD, member_uuid, stated_at)

    def test_a_members_own_document_names_no_one_else_and_needs_nothing(self) -> None:
        assert raised_by_given(MADE_BY_MEMBER, None, None) is None
        with pytest.raises(InvalidArgument, match="a member's own names them"):
            raised_by_given(MADE_BY_MEMBER, MEMBER, "2026-12-28T18:05:00Z")
        assert raised_by_given(MakerNotKnown(None, "predates-field"), None, None) is None


class TestTheCheck:
    def test_a_well_formed_value_on_an_agents_document_passes(self) -> None:
        assert raised_problems({"member_uuid": MEMBER, "stated_at": STATED}, AGENT_FORM, DAY) == []

    @pytest.mark.parametrize(
        ("value", "written_by", "problem"),
        [
            (None, AGENT_FORM, "names the member who raised it"),
            ({"member_uuid": MEMBER, "stated_at": STATED}, {"member_uuid": MEMBER}, "holds no raised"),
            ({"stated_at": STATED, "member_uuid": MEMBER}, AGENT_FORM, "in that order"),
            ({"member_uuid": "x", "stated_at": STATED}, AGENT_FORM, "version 4 UUID"),
            ({"member_uuid": MEMBER, "stated_at": "soon"}, AGENT_FORM, "in UTC"),
            ({"member_uuid": MEMBER, "stated_at": STATED + datetime.timedelta(days=1)}, AGENT_FORM, "falls on raised_on"),
        ],
    )
    def test_a_missing_or_malformed_value_is_reported(self, value: Any, written_by: Any, problem: str) -> None:
        assert any(problem in found for found in raised_problems(value, written_by, DAY))

    def test_a_members_own_and_a_maker_not_known_need_none(self) -> None:
        assert raised_problems(None, {"member_uuid": MEMBER}, DAY) == []
        assert raised_problems(None, {"not_known_because": "predates-field"}, DAY) == []


class TestCreating:
    def test_an_agent_records_an_objection_for_a_member_on_the_day_they_stated_it(
        self, engine_repository: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        tmp_path = engine_repository
        arguments = ["objection", "--slug", "look-again", "--title", "Look again", "--objects-to", KERNEL_DECISION]
        given = ["--raised-by", MEMBER, "--stated-at", "2026-12-28T18:05:00Z"]
        assert document_main(["new", "--root", str(tmp_path), *arguments, *given]) == 0
        path = tmp_path / capsys.readouterr().out.strip()
        written = fields(path)
        assert "agent_definition" in written["written_by"]
        assert written["raised"] == {"member_uuid": MEMBER, "stated_at": STATED}
        assert written["raised_on"] == DAY and path.name.startswith("2026-12-28-")
        assert "OBJECTION_RAISED" not in check_ids(lint(tmp_path))

    def test_an_agent_recording_one_without_a_member_writes_nothing(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        arguments = ["objection", "--slug", "look-again", "--title", "Look again", "--objects-to", KERNEL_DECISION]
        assert document_main(["new", "--root", str(tmp_path), *arguments]) == 2
        assert "only for a member" in capsys.readouterr().err
        assert not (tmp_path / "objections").exists()

    def test_a_member_records_their_own_from_their_terminal_without_raised(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        outside_a_harness(monkeypatch)
        arguments = ["objection", "--slug", "look-again", "--title", "Look again", "--objects-to", KERNEL_DECISION]
        assert document_main(["new", "--root", str(tmp_path), *arguments, "--member-uuid", MEMBER]) == 0
        written = fields(tmp_path / capsys.readouterr().out.strip())
        assert written["written_by"] == {"member_uuid": MEMBER} or written["written_by"]["member_uuid"] == MEMBER
        assert "raised" not in written

    def test_a_stated_time_off_the_day_given_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidArgument, match="falls on 2026-12-28"):
            create_objection(
                tmp_path,
                DAY + datetime.timedelta(days=1),
                "look-again",
                "Look again",
                KERNEL_DECISION,
                MADE_BY_ENGINE_LEAD,
                raised=RaisedBy(MEMBER, STATED),
            )

    def test_lint_reports_an_agents_objection_naming_no_member(self, engine_repository: Path) -> None:
        tmp_path = engine_repository
        create_objection(tmp_path, DAY, "look-again", "Look again", KERNEL_DECISION, MADE_BY_ENGINE_LEAD)
        assert "OBJECTION_RAISED" in check_ids(lint(tmp_path))
