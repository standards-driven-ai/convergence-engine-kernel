"""The seven measures: recorded events, what is computed from the repository, and the command."""

import datetime
import json
import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.measures import events, report, sources, switches
from convergence_engine_kernel.measures.cli import main as measure_main
from convergence_engine_kernel.measures.events import MeasureEvent, validated_fields
from convergence_engine_kernel.measures.report import AddedDecision, RunLogSummary, StandardUse
from tests.conftest import configuration_path, write_configuration

NOW = datetime.datetime(2026, 12, 7, 12, 0, tzinfo=datetime.UTC)


def event(name: str, branch: str = "b", at: datetime.datetime = NOW, session: str | None = None, **fields: str) -> MeasureEvent:
    return MeasureEvent(name, at, branch, session, fields)


def log(branch: str, *catches: tuple[str, str], at: datetime.datetime = NOW) -> RunLogSummary:
    return RunLogSummary(branch, at, tuple(catches))


class TestEvents:
    def test_fields_are_checked_against_their_values(self) -> None:
        assert validated_fields("intake", {"attested": "full", "reminded_by": None}) == {"attested": "full"}
        assert validated_fields("request", {"outcome": "deferred", "flagged_at": "start"}) == {"outcome": "deferred", "flagged_at": "start"}

    @pytest.mark.parametrize(
        ("name", "fields", "message"),
        [
            ("vote", {}, "not a recorded measure event"),
            ("intake", {}, "needs attested"),
            ("intake", {"attested": "mostly"}, "one of full, none, partial"),
            ("intake", {"attested": "full", "colour": "blue"}, "no field colour"),
            ("question", {"answered_by": "two\nlines"}, "one line"),
            ("request", {"outcome": "done", "flagged_at": "end"}, "a done request has none"),
        ],
    )
    def test_anything_else_is_rejected(self, name: str, fields: dict[str, str | None], message: str) -> None:
        with pytest.raises(InvalidArgument, match=message):
            validated_fields(name, fields)

    def test_events_are_appended_to_an_ignored_log_and_read_back(self, tmp_path: Path) -> None:
        events.append_event(tmp_path, event("blind-readers", session="s1", agreed="yes"))
        events.append_event(tmp_path, event("question", answered_by="guideline:configuration"))
        (tmp_path / ".engine-measures" / "events.jsonl").open("a").write("not json\n")
        assert events.read_events(tmp_path) == [
            event("blind-readers", session="s1", agreed="yes"),
            event("question", answered_by="guideline:configuration"),
        ]
        assert (tmp_path / ".engine-measures" / ".gitignore").read_text() == "*\n"
        assert events.read_events(tmp_path / "elsewhere") == []


class TestReport:
    def test_intake_counts_attestations_prompts_and_the_intake_guardrails_catches(self) -> None:
        lines = report.intake_attestations(
            [event("intake", attested="full"), event("intake", attested="none", reminded_by="intake-completeness")],
            [log("b", ("intake-completeness", "violation")), log("c")],
            None,
        )
        assert lines == [
            "attestations recorded: 2 (full 1, partial 0, none 1)",
            "attestations a guardrail had to prompt: 1",
            "battery runs: 2; of them, intake-completeness catches: 1 (0.50 a run)",
        ]

    def test_requests_split_by_outcome_and_when_flagged_and_findings_by_intake(self) -> None:
        recorded = [
            event("intake", "full-branch", attested="full"),
            event("intake", "partial-branch", attested="partial"),
            event("request", "full-branch", session="s1", outcome="done"),
            event("request", "full-branch", session="s1", outcome="deferred", flagged_at="start"),
            event("request", "partial-branch", session="s2", outcome="declined", flagged_at="end"),
            event("request", "partial-branch", session="s2", outcome="deferred"),
        ]
        logs = [log("full-branch", ("a", "advisory")), log("partial-branch", ("a", "violation"), ("b", "violation"), ("c", "advisory"))]
        assert report.requests_and_outcomes(recorded, logs, None) == [
            "requests recorded: 4 across 2 session(s) (done 1, deferred 2, declined 1)",
            "deferrals and declines flagged at the start: 1; found at the end: 1; unstated: 1",
            "findings a run, median: 1 where intake ran in full (1 run(s)); 3 where it did not (1 run(s))",
        ]

    def test_questions_are_counted_by_the_standard_that_answered_them(self) -> None:
        recorded = [
            event("question", answered_by="guideline:a"),
            event("question", answered_by="guideline:a"),
            event("question", answered_by="registry:b"),
        ]
        assert report.questions_standards_answered(recorded, None) == [
            "questions put to a person that a standard already answered: 3",
            "  guideline:a: 2",
            "  registry:b: 1",
        ]

    def test_decisions_are_counted_by_week_and_ratification(self) -> None:
        decisions = [
            AddedDecision(datetime.date(2026, 11, 25), "a", True),
            AddedDecision(datetime.date(2026, 11, 26), "b", False),
            AddedDecision(datetime.date(2026, 12, 7), "c", False),
        ]
        assert report.decisions_sent_for_ratification(decisions, None) == [
            "new Decisions: 3; ratified since: 1; still drafts: 2",
            "  2026-W48: 2",
            "  2026-W50: 1",
        ]
        assert report.decisions_sent_for_ratification(decisions, NOW)[0] == "new Decisions: 1; ratified since: 0; still drafts: 1"

    def test_send_backs_count_violations_and_escalations_per_branch(self) -> None:
        logs = [
            log("a", ("x", "violation"), ("y", "advisory")),
            log("a", ("x", "escalation")),
            log("b"),
            log("c", at=NOW - datetime.timedelta(days=9)),
        ]
        assert report.review_send_backs(logs, NOW - datetime.timedelta(days=1)) == [
            "branches reviewed: 2; work sent back (violations and escalations caught) a branch, median: 1, most: 2",
            "battery runs a branch, median: 1.5",
        ]

    def test_blind_reader_agreement_is_a_share(self) -> None:
        recorded = [event("blind-readers", agreed="yes"), event("blind-readers", agreed="no"), event("blind-readers", agreed="yes")]
        assert report.blind_reader_agreement(recorded, None) == ["blind readings compared: 3; the two readers agreed: 2 (67%)"]
        assert report.blind_reader_agreement([], None) == ["blind readings compared: 0; the two readers agreed: 0"]

    def test_unused_standards_are_those_neither_loaded_nor_cited(self) -> None:
        uses = [
            StandardUse("guideline:a", "g/a.md", True, False),
            StandardUse("registry:b", "r/b.md", False, False),
            StandardUse("guideline:c", "g/c.md", False, True),
        ]
        assert report.unused_standards(uses) == [
            "standards: 3; never loaded through the context tool: 2; never cited: 2; neither: 1",
            "  registry:b",
        ]

    def test_since_bounds_events_and_run_logs(self) -> None:
        old = NOW - datetime.timedelta(days=30)
        text = report.render_report(
            [event("blind-readers", at=old, agreed="no")],
            [log("b", ("intake-completeness", "violation"), at=old)],
            [],
            [],
            NOW,
            report.MEASURE_TITLES,
        )
        assert "blind readings compared: 0" in text
        assert "battery runs: 0" in text
        assert text.count("## ") == 7

    def test_a_measure_switched_off_is_named_with_its_switch_and_not_computed(self) -> None:
        text = report.render_report([event("blind-readers", agreed="yes")], [], [], [], None, ["review-send-backs"])
        assert text.count("## ") == 7
        assert "blind readings compared" not in text
        assert "off: turn it on with measurement.blind_reader_agreement" in text
        assert "branches reviewed: 0" in text


class TestSwitches:
    def test_a_switch_key_is_the_measure_slug_with_underscores(self) -> None:
        assert switches.switch_key("blind-reader-agreement") == "measurement.blind_reader_agreement"

    def test_only_a_switch_that_is_exactly_true_is_on(self) -> None:
        values = {"measurement.intake_attestations": True, "measurement.review_send_backs": "true"}
        on = switches.switches_on(["intake-attestations", "review-send-backs", "unused-standards"], values.get)
        assert on == frozenset({"intake-attestations"})

    def test_every_recorded_event_feeds_a_registered_measure(self) -> None:
        assert set(switches.MEASURE_OF_EVENT) == set(events.RECORDED_EVENTS)
        assert set(switches.MEASURE_OF_EVENT.values()) <= set(report.MEASURE_TITLES)


MEMBER = "d0000000-0000-4000-8000-000000000001"
OTHER_MEMBER = "d0000000-0000-4000-8000-000000000002"


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for directory in ("guidelines", "registries", "decisions/2026/12", "guard-log"):
        (root / directory).mkdir(parents=True)
    (root / "guidelines" / "used.md").write_text(
        "---\nguideline_uuid: 11111111-1111-4111-8111-111111111111\nguideline_slug: used\ntitle: Used\nrecord_schema_version: 1\n---\n"
    )
    (root / "guidelines" / "unused.md").write_text("---\nguideline_slug: unused\ntitle: Unused\nrecord_schema_version: 1\n---\n")
    (root / "guidelines" / "registry.md").write_text(
        "---\nregistry_slug: guidelines\n---\n| `guideline:used` | x |\n| `guideline:unused` | x |\n"
    )
    (root / "registries" / "terms.md").write_text("---\nregistry_slug: terms\ntitle: Terms\nrecord_schema_version: 1\n---\n")
    (root / "notes.md").write_text("By UUID: 11111111-1111-4111-8111-111111111111.\n")
    (root / "decisions/2026/12/2026-12-01-a.md").write_text(
        "---\ndecision_slug: 2026-12-01-a\ndecided_on: 2026-12-01\nratified: {member_uuid: x}\n---\n"
    )
    (root / "guard-log" / "r.yaml").write_text(
        "run_log_uuid: x\nran_at: 2026-12-02T10:00:00Z\nbranch: kernel/x\ncatches:\n  - {by: explain-back, class: violation, note: n}\n"
    )
    (root / ".engine-context-retrieval").mkdir()
    (root / ".engine-context-retrieval" / "calls.jsonl").write_text(json.dumps({"paths": ["registries/terms.md"]}) + "\nbad\n")
    git(root.parent, "init", "-q", "-b", "main", str(root))
    every_measure = {slug.replace("-", "_"): True for slug in report.MEASURE_TITLES}
    write_configuration(root, "measurement", every_measure, "group-managed")
    (root / "workspace.yaml").write_text(
        "workspace_uuid: 00000000-0000-4000-8000-000000000077\nworkspace_slug: group\nworkspace_name: Group\n"
    )
    commit(root, "guidelines", "registries", "decisions", "guard-log", "notes.md", ".engine-configuration", "workspace.yaml")
    return root


def commit(root: Path, *paths: str) -> None:
    """Commit `paths` on the default branch, where the group's own settings are read from."""
    git(root, "add", "--all", *paths)
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "x")


def turn_off_the_groups_switches(root: Path) -> None:
    configuration_path(root, "measurement", "group-managed").unlink()
    commit(root, ".engine-configuration")


class TestSources:
    def test_standards_are_cited_by_id_or_uuid_but_not_by_their_index(self, repository: Path) -> None:
        uses = sources.standard_uses(repository, sources.loaded_paths(sources.worktree_roots(repository)))
        assert [(use.cited_as, use.loaded, use.cited) for use in uses] == [
            ("guideline:unused", False, False),
            ("guideline:used", False, True),
            ("registry:terms", True, False),
        ]

    def test_a_checklist_is_counted_as_a_standard_and_its_index_is_not(self, repository: Path) -> None:
        (repository / "checklists").mkdir()
        (repository / "checklists" / "intake.md").write_text("---\nchecklist_slug: intake\ntitle: Intake\nrecord_schema_version: 1\n---\n")
        (repository / "checklists" / "registry.md").write_text("---\nregistry_slug: checklists\n---\n| `checklist:intake` | x |\n")
        (repository / "notes.md").write_text("Asked at intake: `checklist:intake`.\n")
        git(repository, "add", "checklists", "notes.md")
        uses = {use.cited_as: use for use in sources.standard_uses(repository, set())}
        assert uses["checklist:intake"].cited and uses["checklist:intake"].path == "checklists/intake.md"
        assert "registry:checklists" not in uses and not any(use.path == "checklists/registry.md" for use in uses.values())

    def test_decisions_and_run_logs_are_read_from_the_records(self, repository: Path) -> None:
        assert sources.added_decisions(repository) == [AddedDecision(datetime.date(2026, 12, 1), "2026-12-01-a", True)]
        assert sources.run_log_summaries(repository) == [
            RunLogSummary("kernel/x", datetime.datetime(2026, 12, 2, 10, 0, tzinfo=datetime.UTC), (("explain-back", "violation"),))
        ]


class TestCommand:
    def test_record_then_report(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = ["--root", str(repository), "--member-uuid", MEMBER]
        assert measure_main([*root, "record", "intake", "--attested", "partial", "--reminded-by", "intake-completeness"]) == 0
        assert measure_main([*root, "record", "--session", "s1", "request", "--outcome", "deferred", "--flagged-at", "end"]) == 0
        assert measure_main([*root, "record", "question", "--answered-by", "guideline:used"]) == 0
        assert measure_main([*root, "record", "blind-readers", "--agreed", "no"]) == 0
        assert measure_main([*root, "record", "request", "--outcome", "done", "--flagged-at", "start"]) == 2
        assert measure_main([*root, "report", "--since", "2026-01-01"]) == 0
        out = capsys.readouterr().out
        assert "recorded intake on main" in out
        assert "attestations recorded: 1 (full 0, partial 1, none 0)" in out
        assert "  guideline:used: 1" in out
        assert "the two readers agreed: 0 (0%)" in out
        assert "  guideline:unused" in out

    def test_without_the_groups_switch_nothing_is_recorded_or_reported(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        turn_off_the_groups_switches(repository)  # every switch off by default
        root = ["--root", str(repository), "--member-uuid", MEMBER]
        assert measure_main([*root, "record", "blind-readers", "--agreed", "no"]) == 0
        assert not (repository / ".engine-measures" / "events.jsonl").exists()
        assert measure_main([*root, "report"]) == 0
        out = capsys.readouterr().out
        assert "not recorded: measurement.blind_reader_agreement is off" in out
        assert out.count("off: turn it on with measurement.") == 7

    def test_a_member_turns_a_measure_on_for_themselves_only(self, repository: Path) -> None:
        turn_off_the_groups_switches(repository)
        write_configuration(repository, "measurement", {"blind_reader_agreement": True}, f"members/{MEMBER}")
        commit(repository, ".engine-configuration")
        assert measure_main(["--root", str(repository), "--member-uuid", OTHER_MEMBER, "record", "blind-readers", "--agreed", "no"]) == 0
        assert not (repository / ".engine-measures" / "events.jsonl").exists()
        assert measure_main(["--root", str(repository), "--member-uuid", MEMBER, "record", "blind-readers", "--agreed", "no"]) == 0
        assert (repository / ".engine-measures" / "events.jsonl").exists()
