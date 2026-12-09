"""Assumptions, objections and waivers: creating them, and lint's checks of them (guideline:assumptions-objections-and-waivers)."""

import datetime
from pathlib import Path

import pytest

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.exception_checks import (
    Waiver,
    apply_waivers,
    check_assumption_gates,
    content_sha256,
    finding_fingerprint,
    read_waivers,
)
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.records.create import create_assumption, create_objection, create_waiver

DAY = datetime.date(2026, 12, 8)
MEMBER = "d34b098e-07cd-4331-9010-6bf509f0f0dc"
KERNEL_DECISION = "b499ba2b-011d-4832-8c2a-deb83085e136"  # a Decision the pinned kernel holds
KERNEL_BACKLOG_ITEM = "a2f3e875-c2d8-406d-93cb-8121208bebe8"
MARK = "ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: waive-check, ratified_on: 2026-12-08}\n"


def fields(path: Path) -> dict[str, object]:
    front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
    assert front_matter is not None
    parsed = parse_front_matter(front_matter).fields
    assert parsed is not None
    return dict(parsed)


class TestCreateAssumption:
    def test_an_agents_assumption_is_written_in_its_month_folder(self, tmp_path: Path) -> None:
        path = create_assumption(tmp_path, DAY, "pick-a-limit", "A limit of ten", "missing-requirement", "implementer", None)
        assert path == tmp_path / "assumptions/2026/12/2026-12-08-pick-a-limit.md"
        written = fields(path)
        assert written["assumed_by_agent_name"] == "implementer" and "assumed_by_member_uuid" not in written
        assert written["gap_kind"] == "missing-requirement" and written["assumed_on"] == DAY

    def test_a_members_assumption_names_the_member(self, tmp_path: Path) -> None:
        path = create_assumption(tmp_path, DAY, "pick-a-limit", "A limit of ten", "unclear-standard", None, MEMBER)
        assert fields(path)["assumed_by_member_uuid"] == MEMBER

    @pytest.mark.parametrize(
        "gap_kind, agent, member, expected",
        [
            ("missing-requirement", None, None, "exactly one"),
            ("missing-requirement", "implementer", MEMBER, "exactly one"),
            ("a-guess", "implementer", None, "gap-kinds"),
            ("missing-requirement", None, "not-a-uuid", "not a UUID"),
        ],
    )
    def test_what_is_refused(self, tmp_path: Path, gap_kind: str, agent: str | None, member: str | None, expected: str) -> None:
        with pytest.raises(InvalidArgument, match=expected):
            create_assumption(tmp_path, DAY, "pick-a-limit", "A limit of ten", gap_kind, agent, member)


class TestCreateObjection:
    def test_an_objection_names_the_decision_with_its_kind_and_title(self, tmp_path: Path) -> None:
        path = create_objection(tmp_path, DAY, "look-again", "Look again", KERNEL_DECISION)
        assert path == tmp_path / "objections/2026/12/2026-12-08-look-again.md"
        objects_to = fields(path)["objects_to"]
        assert isinstance(objects_to, dict)
        assert objects_to["record_kind"] == "decision" and objects_to["record_uuid"] == KERNEL_DECISION
        assert str(objects_to["record_title"]).startswith("The two blind readers")

    @pytest.mark.parametrize("target", [KERNEL_BACKLOG_ITEM, "not-a-uuid", "00000000-0000-4000-8000-000000000000"])
    def test_only_a_change_or_a_decision_may_be_objected_to(self, tmp_path: Path, target: str) -> None:
        with pytest.raises(InvalidArgument, match="no Change or Decision"):
            create_objection(tmp_path, DAY, "look-again", "Look again", target)


class TestCreateWaiver:
    def test_a_waiver_binds_the_files_content_and_one_finding(self, tmp_path: Path) -> None:
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        path = create_waiver(tmp_path, DAY, "allow-it", "Allow it", "SECRET_SHAPE", "notes.md", "a secret's shape")
        written = fields(path)
        assert written["content_sha256"] == content_sha256("text\n")
        assert written["finding_fingerprint"] == finding_fingerprint("SECRET_SHAPE", "notes.md", "a secret's shape")
        assert written["waives_check"] == "SECRET_SHAPE" and written["applies_to_path"] == "notes.md"

    def test_without_a_finding_it_names_no_fingerprint(self, tmp_path: Path) -> None:
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        path = create_waiver(tmp_path, DAY, "allow-it", "Allow it", "guardrail:hidden-choice", "notes.md", None)
        written = fields(path)
        assert "finding_fingerprint" not in written and written["waives_check"] == "guardrail:hidden-choice"

    def test_a_missing_file_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidArgument, match="not a file"):
            create_waiver(tmp_path, DAY, "allow-it", "Allow it", "SECRET_SHAPE", "absent.md", None)


def summary(path: str, kind_name: str, slug: str = "2026-12-08-a") -> RecordSummary:
    return RecordSummary(path=path, kind_name=kind_name, cited_as=kind_name, slug=slug, record_uuid="u")


ASSUMPTION = "---\nassumption_uuid: u\n{extra}---\n\n# A\n"


class TestAssumptionGate:
    @pytest.mark.parametrize(
        "extra, count",
        [
            ("", 1),
            ("permitted_by: [{record_kind: decision, record_uuid: u, record_title: T}]\n", 0),
            ("ratified: {member_uuid: m}\n", 0),
        ],
    )
    def test_an_unaccepted_assumption_names_what_permitted_it(self, extra: str, count: int) -> None:
        text = ASSUMPTION.format(extra=extra)
        findings = check_assumption_gates([summary("a.md", "assumption"), summary("d.md", "decision")], lambda _path: text)
        assert [f.check_id for f in findings] == ["ASSUMPTION_GATE"] * count


TARGET = "notes.md"
TARGET_TEXT = "text\n"


def waiver_text(check: str = "SECRET_SHAPE", path: str = TARGET, digest: str | None = None, extra: str = MARK) -> str:
    return (
        f"---\nwaiver_uuid: u\nwaives_check: {check!r}\napplies_to_path: {path}\n"
        f"content_sha256: {digest or content_sha256(TARGET_TEXT)}\n{extra}---\n\n# W\n"
    )


def waivers_of(
    text: str, target_text: str = TARGET_TEXT, guardrails: frozenset[str] = frozenset({"hidden-choice"})
) -> tuple[list[Waiver], list[Finding]]:
    files = {"w.md": text, TARGET: target_text}
    return read_waivers([summary("w.md", "waiver", "2026-12-08-allow-it")], files.__getitem__, guardrails, files.__contains__)


class TestWaivers:
    def test_a_signed_waiver_turns_the_finding_it_covers_into_a_notice(self) -> None:
        waivers, problems = waivers_of(waiver_text())
        covered = Finding("SECRET_SHAPE", TARGET, "a secret's shape")
        other_path = Finding("SECRET_SHAPE", "other.md", "a secret's shape")
        other_check = Finding("LINK_RESOLVES", TARGET, "a link")
        result = apply_waivers([covered, other_path, other_check], waivers)
        assert problems == []
        assert [f.check_id for f in result] == ["WAIVED", "SECRET_SHAPE", "LINK_RESOLVES"]
        assert "waiver:2026-12-08-allow-it" in result[0].message and "a secret's shape" in result[0].message

    def test_a_fingerprint_narrows_it_to_one_finding(self) -> None:
        fingerprint = finding_fingerprint("SECRET_SHAPE", TARGET, "one")
        waivers, _ = waivers_of(waiver_text(extra=MARK + f"finding_fingerprint: '{fingerprint}'\n"))
        result = apply_waivers([Finding("SECRET_SHAPE", TARGET, "one"), Finding("SECRET_SHAPE", TARGET, "two")], waivers)
        assert [f.check_id for f in result] == ["WAIVED", "SECRET_SHAPE"]

    def test_an_unsigned_waiver_covers_nothing(self) -> None:
        waivers, problems = waivers_of(waiver_text(extra=""))
        assert waivers == [] and problems == []

    def test_a_changed_file_lapses_the_waiver(self) -> None:
        waivers, problems = waivers_of(waiver_text(), target_text="edited\n")
        assert waivers == [] and [f.check_id for f in problems] == ["WAIVER_LAPSED"]

    def test_a_guardrail_finding_may_be_waived_when_the_guardrail_is_held(self) -> None:
        held, problems = waivers_of(waiver_text(check="guardrail:hidden-choice"))
        assert len(held) == 1 and problems == []
        _, unknown = waivers_of(waiver_text(check="guardrail:absent"))
        assert [f.check_id for f in unknown] == ["WAIVER_TARGET"]

    @pytest.mark.parametrize(
        "text",
        [
            waiver_text(check="NO_SUCH_CHECK"),
            waiver_text(check="WAIVER_LAPSED"),
            waiver_text(path="absent.md"),
            waiver_text(digest="abc"),
            waiver_text(extra=MARK + "finding_fingerprint: x\n"),
        ],
    )
    def test_a_malformed_waiver_is_reported_and_covers_nothing(self, text: str) -> None:
        waivers, problems = waivers_of(text)
        assert waivers == [] and {f.check_id for f in problems} == {"WAIVER_TARGET"}

    def test_the_waiver_checks_themselves_are_never_waived(self) -> None:
        waiver = Waiver("w.md", "2026-12-08-allow-it", "WAIVER_LAPSED", TARGET, None)
        lapsed = Finding("WAIVER_LAPSED", TARGET, "x")
        assert waiver.covers(lapsed) and apply_waivers([lapsed], [waiver]) == [lapsed]
