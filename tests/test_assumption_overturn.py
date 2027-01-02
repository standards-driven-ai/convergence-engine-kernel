"""An Assumption's overturn, kept as a mark: its shape, lint's ASSUMPTION_OVERTURN, and `engine-document overturn-assumption`
(decision:2026-12-28-an-assumptions-overturn-is-kept-as-a-mark)."""

import datetime
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.documents import cli as document_cli
from convergence_engine_kernel.documents.create import create_assumption
from convergence_engine_kernel.documents.overturn import Overturn, overturn_assumption, overturn_problems, overturn_value
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.exception_checks import check_assumption_overturns
from convergence_engine_kernel.yaml_loading import load_yaml
from tests.conftest import check_ids, lint
from tests.written_by_values import MADE_BY_MEMBER, MEMBER

NO_LOSS = ["none"]

CHANGE_UUID = "01a2a000-0000-7000-8000-000000000001"
CHANGE_TITLE = "A change"
STATED = datetime.datetime(2026, 12, 28, 9, 15, 0, tzinfo=datetime.UTC)
ASSUMED = datetime.datetime(2026, 12, 8, 10, 0, 0, tzinfo=datetime.UTC)


def well_formed() -> dict[str, Any]:
    return dict(load_yaml(overturn_value(Overturn(MEMBER, STATED, CHANGE_UUID, CHANGE_TITLE))))


def shape_only(entry: Any) -> str | None:
    return None if isinstance(entry, dict) and {"document_kind", "document_uuid", "document_title"} <= set(entry) else "is malformed"


def problems_of(value: Any) -> list[str]:
    return overturn_problems(value, shape_only, {CHANGE_UUID: CHANGE_TITLE}.get)


class TestTheMark:
    def test_it_names_the_member_the_agreement_the_time_in_utc_and_the_change(self) -> None:
        value = overturn_value(Overturn(MEMBER, STATED, CHANGE_UUID, CHANGE_TITLE))
        assert value == (
            f"{{member_uuid: {MEMBER}, agreed: true, stated_at: 2026-12-28T09:15:00Z, "
            f'applies_to_change: {{document_kind: change, document_uuid: {CHANGE_UUID}, document_title: "A change"}}}}'
        )
        assert problems_of(well_formed()) == []

    @pytest.mark.parametrize(
        ("change", "expected"),
        [
            (lambda mark: mark.pop("agreed"), "holds member_uuid, agreed, stated_at, applies_to_change, in that order"),
            (lambda mark: mark.update(words="the member's answer"), "in that order"),
            (lambda mark: mark.update(member_uuid="someone"), "member's version 4 UUID"),
            (lambda mark: mark.update(agreed=False), "agreed is true"),
            (lambda mark: mark.update(stated_at="2026-12-28T10:15:00+01:00"), "in UTC"),
            (lambda mark: mark.update(stated_at="2026-12-28"), "in UTC"),
            (lambda mark: mark.update(applies_to_change="a change"), "a reference object, is malformed"),
            (lambda mark: mark["applies_to_change"].update(document_kind="decision"), "names the Change that applies"),
            (lambda mark: mark["applies_to_change"].update(document_uuid="01a2a000-0000-7000-8000-000000000009"), "no Change"),
            (lambda mark: mark["applies_to_change"].update(document_title="Another"), "the Change's title, `A change`"),
        ],
    )
    def test_each_fault_is_named(self, change: Any, expected: str) -> None:
        mark = well_formed()
        mark["applies_to_change"] = dict(mark["applies_to_change"])
        change(mark)
        found = problems_of(mark)
        assert len(found) == 1 and expected in found[0]

    def test_a_value_that_is_no_mapping_is_refused(self) -> None:
        assert problems_of("overturned") == ["overturned holds member_uuid, agreed, stated_at, applies_to_change, in that order"]


def summary(path: str, kind_name: str, document_uuid: str, title: str | None = None) -> DocumentSummary:
    return DocumentSummary(path=path, kind_name=kind_name, cited_as=kind_name, slug="s", document_uuid=document_uuid, title=title)


class TestTheLintCheck:
    def test_only_an_assumptions_overturn_is_checked_against_the_changes_here(self) -> None:
        texts = {
            "a.md": f"---\nassumption_uuid: u\noverturned: {overturn_value(Overturn(MEMBER, STATED, CHANGE_UUID, CHANGE_TITLE))}\n---\n",
            "b.md": "---\nassumption_uuid: v\n---\n",
            "d.md": "---\ndecision_uuid: w\noverturned: nonsense\n---\n",
        }
        summaries = [summary("a.md", "assumption", "u"), summary("b.md", "assumption", "v"), summary("d.md", "decision", "w")]
        with_change = [*summaries, summary("c.md", "change", CHANGE_UUID, CHANGE_TITLE)]
        assert check_assumption_overturns(with_change, texts.__getitem__, shape_only) == []
        found = check_assumption_overturns(summaries, texts.__getitem__, shape_only)
        assert [(finding.check_id, finding.path) for finding in found] == [("ASSUMPTION_OVERTURN", "a.md")]

    def test_the_kernel_declares_it_on_the_assumption_and_its_member_counts_only_under_a_statement(self) -> None:
        (overturned,) = [field for field in kernel_kinds()["assumption"].fields if field.name == "overturned"]
        assert overturned.field_type == "structure" and overturned.attested_by_named_member


def write_change(root: Path) -> None:
    path = root / "changes" / "2026" / "12" / "08" / "a-change.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        f'---\nchange_uuid: {CHANGE_UUID}\nchange_slug: a-change\ntitle: "{CHANGE_TITLE}"\n'
        f"document_schema_version: 2\nscope: {{scope_kind: repository-wide}}\nconcerns: [privacy]\nwritten_by: {{member_uuid: {MEMBER}}}\n"
        "---\n\n# A change\n\n## Change\n\nA.\n\n## Rationale\n\nB.\n\n## Consequences\n\nC.\n",
        encoding="utf-8",
    )


def overturn_command(root: Path, document: Path, *, change: str = CHANGE_UUID, stated_at: str = "2026-12-28T10:15:00+01:00") -> int:
    relative = document.relative_to(root).as_posix()
    return document_cli.main(
        ["overturn-assumption", relative, "--root", str(root), "--member-uuid", MEMBER, "--stated-at", stated_at, "--change", change]
    )


class TestTheCommand:
    def test_it_writes_the_mark_in_utc_and_lint_accepts_it(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        write_change(engine_repository)
        document = create_assumption(
            engine_repository, ASSUMED, "a-limit", "A limit", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS
        )
        assert overturn_command(engine_repository, document) == 0
        assert capsys.readouterr().out.strip() == document.relative_to(engine_repository).as_posix()
        mark = (fields_of(document.read_text()) or {})["overturned"]
        assert mark["member_uuid"] == MEMBER and mark["agreed"] is True and mark["applies_to_change"]["document_title"] == CHANGE_TITLE
        assert "stated_at: 2026-12-28T09:15:00Z" in document.read_text()
        assert not {"ASSUMPTION_OVERTURN", "FIELDS_ALLOWED"} & set(check_ids(lint(engine_repository)))

    def test_writing_it_again_replaces_the_earlier_one(self, engine_repository: Path) -> None:
        write_change(engine_repository)
        document = create_assumption(
            engine_repository, ASSUMED, "a-limit", "A limit", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS
        )
        overturn_command(engine_repository, document)
        assert overturn_command(engine_repository, document, stated_at="2026-12-28T11:00:00Z") == 0
        text = document.read_text()
        assert text.count("overturned:") == 1 and "stated_at: 2026-12-28T11:00:00Z" in text

    def test_a_tampered_mark_is_reported(self, engine_repository: Path) -> None:
        write_change(engine_repository)
        document = create_assumption(
            engine_repository, ASSUMED, "a-limit", "A limit", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS
        )
        overturn_command(engine_repository, document)
        document.write_text(document.read_text().replace("agreed: true", "agreed: false"))
        assert "ASSUMPTION_OVERTURN" in check_ids(lint(engine_repository))

    @pytest.mark.parametrize(
        ("change", "stated_at"),
        [
            ("01a2a000-0000-7000-8000-000000000009", "2026-12-28T09:15:00Z"),
            ("not-a-uuid", "2026-12-28T09:15:00Z"),
            (CHANGE_UUID, "2026-12-28"),
        ],
    )
    def test_what_is_refused_writes_nothing(
        self, engine_repository: Path, capsys: pytest.CaptureFixture[str], change: str, stated_at: str
    ) -> None:
        write_change(engine_repository)
        document = create_assumption(
            engine_repository, ASSUMED, "a-limit", "A limit", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS
        )
        before = document.read_text()
        assert overturn_command(engine_repository, document, change=change, stated_at=stated_at) == 2
        assert document.read_text() == before and "engine-document:" in capsys.readouterr().err

    def test_only_an_assumption_takes_it(self, engine_repository: Path) -> None:
        write_change(engine_repository)
        change = engine_repository / "changes" / "2026" / "12" / "08" / "a-change.md"
        with pytest.raises(InvalidArgument, match="not an Assumption"):
            overturn_assumption(
                engine_repository,
                "changes/2026/12/08/a-change.md",
                MEMBER,
                "2026-12-28T09:15:00Z",
                CHANGE_UUID,
                kernel_kinds(),
                lambda _root, _uuid: ("change", CHANGE_TITLE),
            )
        assert "overturned" not in change.read_text()

    def test_a_member_uuid_that_is_not_one_is_refused(self, engine_repository: Path) -> None:
        write_change(engine_repository)
        document = create_assumption(
            engine_repository, ASSUMED, "a-limit", "A limit", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS
        )
        with pytest.raises(InvalidArgument, match="version 4 UUID"):
            overturn_assumption(
                engine_repository,
                document.relative_to(engine_repository).as_posix(),
                "someone",
                "2026-12-28T09:15:00Z",
                CHANGE_UUID,
                kernel_kinds(),
                lambda _root, _uuid: ("change", CHANGE_TITLE),
            )
