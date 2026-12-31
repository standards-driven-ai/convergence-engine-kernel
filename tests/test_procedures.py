"""Procedures and their runs: declarations, extension, run records, what a session still owes, and engine-procedure."""

import datetime
import multiprocessing
import os
import re
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import DocumentExists, InvalidArgument
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.procedures import store
from convergence_engine_kernel.procedures.cli import main as procedure_main
from convergence_engine_kernel.procedures.definitions import (
    DONE,
    PENDING,
    SKIPPED,
    ProcedureStep,
    declaration_from,
    declaration_problems,
    resolve_procedure,
    steps_in_order,
)
from convergence_engine_kernel.procedures.operations import (
    OpenRun,
    UnreadableRun,
    append_items,
    choose_branch,
    open_runs,
    procedure_set_problems,
    record_items,
    record_step,
    record_until_held,
    start_run,
)
from convergence_engine_kernel.procedures.runs import (
    OWES_BRANCH,
    OWES_ITEMS,
    OWES_REPETITION,
    AppendedItem,
    BranchRecord,
    ItemsRecord,
    PendingStep,
    ProcedureRun,
    RecordedStep,
    RepeatRecord,
    StepRecord,
    pending_steps,
    run_file_name,
    run_from,
    run_problems,
    run_shape_problems,
    run_times_not_in_utc,
    runs_started_in,
)
from tests.conftest import check_ids, fixed_uuid, lint

PACIFIC = datetime.timezone(datetime.timedelta(hours=-8))
STARTED = datetime.datetime(2026, 12, 3, 0, 5, tzinfo=datetime.UTC)
SESSION = "session-a"
RUN_UUID = fixed_uuid(600, 7)
RUN_FILE = f"2026-12-03-0005-release-{RUN_UUID}.yaml"

# A release, as one kind of procedure: the first engine built's states and skip reasons, generalized.
RELEASE: dict[str, Any] = {
    "procedure_uuid": fixed_uuid(500, 4),
    "procedure_slug": "release",
    "title": "Release",
    "step_states": {"live": "done", "failed": "done", "not-attempted": "skipped"},
    "skip_reasons": {
        "dependency-failed": "A step it waits on failed or was not attempted",
        "member-stopped": "A member stopped the run or this step",
        "precondition-unmet": "A precondition of the step does not hold",
    },
    "steps": [{"step_slug": "draft"}, {"step_slug": "publish", "after": ["draft"]}, {"step_slug": "announce", "after": ["publish"]}],
}
# An engine pulls the shared release in and extends it.
ARTICLE_RELEASE: dict[str, Any] = {
    "procedure_uuid": fixed_uuid(501, 4),
    "procedure_slug": "article-release",
    "title": "Article release",
    "extends_procedure_slug": "release",
    "skip_reasons": {"surface-unavailable": "The surface could not be reached"},
    "steps": [{"step_slug": "syndicate", "after": ["publish"]}],
}


# Steps that wait on nothing, so every one can be recorded at once.
PARALLEL: dict[str, Any] = RELEASE | {
    "procedure_uuid": fixed_uuid(502, 4),
    "procedure_slug": "parallel",
    "steps": [{"step_slug": f"step-{number}"} for number in range(12)],
}


def declarations(*raws: dict[str, Any]) -> dict[str, Any]:
    return {raw["procedure_slug"]: declaration_from(f"procedures/{raw['procedure_slug']}.yaml", raw) for raw in raws}


def resolved(*raws: dict[str, Any], slug: str | None = None) -> Any:
    procedure, problems = resolve_procedure(slug or raws[-1]["procedure_slug"], declarations(*raws))
    assert problems == [] and procedure is not None
    return procedure


def run_raw(**changes: Any) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "procedure_run_uuid": RUN_UUID,
        "procedure_slug": "release",
        "started_at": STARTED.isoformat(),
        "started_in_session_id": SESSION,
        "recorded_steps": {},
    }
    return raw | changes


def a_run(recorded_steps: dict[str, StepRecord] | None = None, session: str = SESSION, slug: str = "release") -> ProcedureRun:
    return ProcedureRun("procedure-runs/r.yaml", RUN_UUID, slug, STARTED, session, recorded_steps or {})


def write_yaml(path: Path, raw: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(raw, sort_keys=False))


def with_procedures(root: Path, *raws: dict[str, Any]) -> Path:
    for raw in raws:
        write_yaml(root / "procedures" / f"{raw['procedure_slug']}.yaml", raw)
    return root


STEP_OUTCOMES = read_vocabulary("procedure-step-outcomes")


def stopped_at(moment: datetime.datetime) -> Callable[[], datetime.datetime]:
    return lambda: moment


def document_live(root: str, run_path: str, step_slug: str) -> None:
    """One `engine-procedure record`, as a separate process makes it."""
    record_step(Path(root), run_path, step_slug, "live", None)


def start_release(root: str) -> str:
    """One `engine-procedure start`, as a separate process makes it, in the same minute as every other."""
    return start_run(Path(root), "release", SESSION, now=lambda: STARTED).name


def open_run(owed: OpenRun | UnreadableRun) -> OpenRun:
    assert isinstance(owed, OpenRun)
    return owed


class TestDeclaration:
    def test_the_outcomes_the_code_branches_on_are_registered(self) -> None:
        assert {PENDING, DONE, SKIPPED} <= read_vocabulary("procedure-step-outcomes")

    def test_a_state_maps_only_to_an_outcome_the_registry_lists(self) -> None:
        problems = declaration_problems("release", RELEASE, frozenset({PENDING, DONE}))
        assert len(problems) == 1 and "not-attempted must map to one of done" in problems[0]

    def test_an_outcome_the_registry_adds_becomes_declarable(self) -> None:
        widened = RELEASE | {"step_states": RELEASE["step_states"] | {"deferred": "postponed"}}
        refused = declaration_problems("release", widened, STEP_OUTCOMES)
        assert len(refused) == 1 and "deferred must map to one of" in refused[0]
        assert declaration_problems("release", widened, STEP_OUTCOMES | {"postponed"}) == []

    @pytest.mark.parametrize("raw", [RELEASE, ARTICLE_RELEASE])
    def test_a_well_formed_declaration_has_no_problems(self, raw: dict[str, Any]) -> None:
        assert declaration_problems(raw["procedure_slug"], raw, STEP_OUTCOMES) == []

    @pytest.mark.parametrize(
        "raw, expected",
        [
            ([], "YAML mapping"),
            ({"procedure_slug": "release", "procedure_uuid": fixed_uuid(500, 4), "title": "R"}, "starts procedure_uuid"),
            (RELEASE | {"colour": "red"}, "colour"),
            (RELEASE | {"procedure_uuid": fixed_uuid(500, 7)}, "version 4"),
            (RELEASE | {"procedure_slug": "other"}, "equal to the file's name"),
            (RELEASE | {"title": "two\nlines"}, "title is one line"),
            (RELEASE | {"extends_procedure_slug": "release"}, "another procedure"),
            (RELEASE | {"extends_procedure_slug": "Not A Slug"}, "another procedure"),
            (RELEASE | {"step_states": {"live": "finished"}}, "must map to one of done, skipped"),
            (RELEASE | {"step_states": {"pending": "done"}}, "never declares `pending`"),
            (RELEASE | {"step_states": {}}, "maps slugs to values"),
            (RELEASE | {"skip_reasons": {"busy": ""}}, "one-line meaning"),
            (RELEASE | {"skip_reasons": {"Not Slug": "x"}}, "maps slugs to values"),
            (RELEASE | {"steps": []}, "one or more steps"),
            (RELEASE | {"steps": [{"after": []}]}, "holds step_slug"),
            (RELEASE | {"steps": [{"step_slug": "a", "colour": 1}]}, "holds step_slug"),
            (RELEASE | {"steps": [{"step_slug": "A b"}]}, "step_slug is a slug"),
            (RELEASE | {"steps": [{"step_slug": "a"}, {"step_slug": "a"}]}, "declared twice"),
            (RELEASE | {"steps": [{"step_slug": "a", "after": "b"}]}, "distinct step slugs"),
            (RELEASE | {"steps": [{"step_slug": "a", "after": ["b", "b"]}]}, "distinct step slugs"),
        ],
    )
    def test_each_breach_is_found(self, raw: Any, expected: str) -> None:
        problems = declaration_problems("release", raw, STEP_OUTCOMES)
        assert len(problems) == 1 and expected in problems[0]


class TestResolution:
    def test_a_procedure_on_its_own_resolves(self) -> None:
        release = resolved(RELEASE)
        assert [step.step_slug for step in release.steps] == ["draft", "publish", "announce"]
        assert (release.outcome_of("live"), release.outcome_of("not-attempted"), release.outcome_of("pending")) == (
            "done",
            "skipped",
            "pending",
        )
        assert release.outcome_of("unknown") is None

    def test_an_extension_inherits_and_adds(self) -> None:
        article = resolved(RELEASE, ARTICLE_RELEASE)
        assert article.procedure_slug == "article-release" and article.title == "Article release"
        assert [step.step_slug for step in article.steps] == ["draft", "publish", "announce", "syndicate"]
        assert article.skip_reasons == {"dependency-failed", "member-stopped", "precondition-unmet", "surface-unavailable"}
        assert article.step_states == RELEASE["step_states"]

    @pytest.mark.parametrize(
        "extension, expected",
        [
            (ARTICLE_RELEASE | {"extends_procedure_slug": "missing"}, "extends `missing`"),
            (ARTICLE_RELEASE | {"steps": [{"step_slug": "publish"}]}, "redeclares step `publish` from release"),
            (ARTICLE_RELEASE | {"step_states": {"live": "skipped"}}, "redeclares state `live` from release"),
            (ARTICLE_RELEASE | {"skip_reasons": {"member-stopped": "again"}}, "redeclares skip reason `member-stopped`"),
            (ARTICLE_RELEASE | {"steps": [{"step_slug": "syndicate", "after": ["print"]}]}, "waits on `print`"),
            (ARTICLE_RELEASE | {"steps": [{"step_slug": "syndicate", "after": ["syndicate"]}]}, "waits on `syndicate`"),
        ],
    )
    def test_each_extension_breach_is_found(self, extension: dict[str, Any], expected: str) -> None:
        procedure, problems = resolve_procedure("article-release", declarations(RELEASE, extension))
        assert procedure is None and len(problems) == 1 and expected in problems[0]

    def test_a_cycle_of_extensions_is_found(self) -> None:
        looping = RELEASE | {"extends_procedure_slug": "article-release"}
        procedure, problems = resolve_procedure("article-release", declarations(looping, ARTICLE_RELEASE))
        assert procedure is None and problems == ["extends itself through article-release -> release"]

    def test_a_cycle_of_steps_is_found(self) -> None:
        looping = RELEASE | {"steps": [{"step_slug": "a", "after": ["b"]}, {"step_slug": "b", "after": ["a"]}]}
        assert resolve_procedure("release", declarations(looping))[1] == ["the steps' after lists form a cycle"]

    @pytest.mark.parametrize(
        "removed, expected",
        [
            ("steps", "declares no steps"),
            ("skip_reasons", "or no skip reason"),
        ],
    )
    def test_a_procedure_must_let_every_step_close(self, removed: str, expected: str) -> None:
        raw = {key: value for key, value in RELEASE.items() if key != removed}
        problems = resolve_procedure("release", declarations(raw))[1]
        assert len(problems) == 1 and expected in problems[0]

    @pytest.mark.parametrize(
        "states, expected",
        [({"not-attempted": "skipped"}, "outcome is `done`"), ({"live": "done"}, "outcome is `skipped`")],
    )
    def test_a_procedure_needs_a_done_and_a_skipped_state(self, states: dict[str, str], expected: str) -> None:
        problems = resolve_procedure("release", declarations(RELEASE | {"step_states": states}))[1]
        assert len(problems) == 1 and expected in problems[0]

    def test_steps_follow_what_they_wait_on_then_their_declared_order(self) -> None:
        steps = (ProcedureStep("c", ("b",)), ProcedureStep("a"), ProcedureStep("b", ("a",)), ProcedureStep("d"))
        assert [step.step_slug for step in steps_in_order(steps)] == ["a", "b", "c", "d"]


class TestRun:
    def test_the_file_is_named_by_the_start_in_utc_then_the_run_uuid(self) -> None:
        assert run_file_name(STARTED, "release", RUN_UUID) == RUN_FILE

    def test_runs_started_in_one_minute_are_named_apart(self) -> None:
        assert run_file_name(STARTED, "release", fixed_uuid(601, 7)) != RUN_FILE

    def test_a_well_formed_run_has_no_problems(self) -> None:
        raw = run_raw(recorded_steps={"draft": {"state": "live"}, "publish": {"state": "not-attempted", "reason": "member-stopped"}})
        assert run_shape_problems(RUN_FILE, raw) == []

    @pytest.mark.parametrize(
        "raw, expected",
        [
            ("text", "YAML mapping"),
            ({**run_raw(), "extra": 1}, "holds exactly"),
            ({"procedure_slug": "release", **run_raw()}, "holds exactly"),
            (run_raw(procedure_run_uuid=fixed_uuid(600, 4)), "version 7"),
            (run_raw(procedure_slug="Release"), "procedure_slug"),
            (run_raw(started_at="2026-12-03T00:05:00"), "in UTC"),
            (run_raw(started_at="2026-12-03T01:05:00Z"), "the file is named"),
            (run_raw(procedure_run_uuid=fixed_uuid(601, 7)), "the file is named"),
            (run_raw(started_in_session_id=""), "started_in_session_id"),
            (run_raw(recorded_steps=[]), "recorded_steps maps"),
            (run_raw(recorded_steps={"Draft": {"state": "live"}}), "is not a step slug"),
            (run_raw(recorded_steps={"draft": "live"}), "holds state"),
            (run_raw(recorded_steps={"draft": {"state": "live", "when": 1}}), "holds state"),
            (run_raw(recorded_steps={"draft": {"state": "Live"}}), "state is a state slug"),
            (run_raw(recorded_steps={"draft": {"state": "not-attempted", "reason": 3}}), "reason is a skip reason"),
        ],
    )
    def test_each_breach_is_found(self, raw: Any, expected: str) -> None:
        problems = run_shape_problems(RUN_FILE, raw)
        assert len(problems) == 1 and expected in problems[0]

    @pytest.mark.parametrize(
        "step, record, expected",
        [
            ("print", StepRecord("live"), "not a step of procedure `release`"),
            ("draft", StepRecord("finished"), "not a state of procedure `release`"),
            ("draft", StepRecord("not-attempted"), "records a reason from dependency-failed, member-stopped, precondition-unmet"),
            ("draft", StepRecord("not-attempted", "busy"), "records a reason"),
            ("draft", StepRecord("live", "member-stopped"), "only a skipped step records a reason"),
            ("publish", StepRecord("live"), "publish is done before draft"),
            ("publish", StepRecord("failed"), "publish is done before draft"),
        ],
    )
    def test_each_step_record_breach_is_found(self, step: str, record: StepRecord, expected: str) -> None:
        assert [expected in problem for problem in run_problems(a_run({step: record}), resolved(RELEASE))] == [True]

    @pytest.mark.parametrize(
        "step, record",
        [
            ("publish", StepRecord("not-attempted", "dependency-failed")),
            ("publish", StepRecord("pending")),
            ("draft", StepRecord("live")),
        ],
    )
    def test_a_skip_or_pending_needs_no_earlier_step_and_a_first_step_waits_on_none(self, step: str, record: StepRecord) -> None:
        assert run_problems(a_run({step: record}), resolved(RELEASE)) == []

    def test_a_step_done_after_what_it_waits_on_is_accepted(self) -> None:
        run = a_run({"draft": StepRecord("live"), "publish": StepRecord("failed")})
        assert run_problems(run, resolved(RELEASE)) == []

    def test_run_problems_read_every_step(self) -> None:
        run = a_run({"publish": StepRecord("live"), "print": StepRecord("live")})
        assert len(run_problems(run, resolved(RELEASE))) == 2

    def test_pending_steps_name_what_each_waits_on(self) -> None:
        article = resolved(RELEASE, ARTICLE_RELEASE)
        run = a_run({"draft": StepRecord("live")}, slug="article-release")
        assert pending_steps(run, article) == [
            PendingStep("publish", ()),
            PendingStep("announce", ("publish",)),
            PendingStep("syndicate", ("publish",)),
        ]

    def test_a_run_with_every_step_closed_owes_nothing(self) -> None:
        skipped = StepRecord("not-attempted", "member-stopped")
        run = a_run({"draft": StepRecord("live"), "publish": StepRecord("failed"), "announce": skipped})
        assert pending_steps(run, resolved(RELEASE)) == []

    def test_only_the_sessions_own_runs_count(self) -> None:
        mine, theirs = a_run(session=SESSION), a_run(session="session-b")
        assert runs_started_in(SESSION, [mine, theirs]) == [mine]
        assert runs_started_in("session-c", [mine, theirs]) == []


class TestInARepository:
    def test_a_run_is_started_recorded_and_finished(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        path = start_run(root, "release", SESSION, now=lambda: STARTED, mint=lambda: RUN_UUID)
        relative = path.relative_to(root).as_posix()
        assert relative == f"procedure-runs/{RUN_FILE}"
        assert lint(root) == []
        assert [step.step_path for step in open_run(open_runs(root, SESSION)[0]).pending] == ["draft", "publish", "announce"]
        assert open_runs(root, "session-b") == []
        record_step(root, relative, "draft", "live", None)
        record_step(root, relative, "publish", "not-attempted", "precondition-unmet")
        assert [step.step_path for step in open_run(open_runs(root, SESSION)[0]).pending] == ["announce"]
        record_step(root, relative, "announce", "not-attempted", "dependency-failed")
        assert open_runs(root, SESSION) == []
        assert lint(root) == []
        written = yaml.safe_load(path.read_text())
        assert list(written) == ["procedure_run_uuid", "procedure_slug", "started_at", "started_in_session_id", "recorded_steps"]
        assert written["recorded_steps"]["publish"] == {"state": "not-attempted", "reason": "precondition-unmet"}

    @pytest.mark.parametrize(
        "procedure, session",
        [("missing", SESSION), ("release", ""), ("release", "two\nlines")],
    )
    def test_a_run_needs_a_procedure_and_a_session(self, engine_repository: Path, procedure: str, session: str) -> None:
        root = with_procedures(engine_repository, RELEASE)
        with pytest.raises(InvalidArgument):
            start_run(root, procedure, session, now=lambda: STARTED)
        assert not (root / "procedure-runs").exists()

    def test_two_runs_in_one_minute_are_both_started_and_told_apart(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        first = start_run(root, "release", SESSION, now=lambda: STARTED)
        second = start_run(root, "release", SESSION, now=lambda: STARTED)
        assert first != second and first.name.startswith("2026-12-03-0005-release-")
        record_step(root, first.relative_to(root).as_posix(), "draft", "live", None)
        owed = {open_run(found).run.path: [step.step_path for step in open_run(found).pending] for found in open_runs(root, SESSION)}
        assert owed == {
            first.relative_to(root).as_posix(): ["publish", "announce"],
            second.relative_to(root).as_posix(): ["draft", "publish", "announce"],
        }
        assert lint(root) == []

    def test_a_minted_uuid_that_is_already_a_runs_name_is_refused(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        start_run(root, "release", SESSION, now=lambda: STARTED, mint=lambda: RUN_UUID)
        with pytest.raises(DocumentExists):
            start_run(root, "release", SESSION, now=lambda: STARTED, mint=lambda: RUN_UUID)

    @pytest.mark.parametrize(
        "run", ["procedures/release.yaml", "procedure-runs/../procedures/release.yaml", "/etc/hosts", "procedure-runs/sub/r.yaml"]
    )
    def test_a_record_names_a_run_file_in_the_runs_directory(self, engine_repository: Path, run: str) -> None:
        root = with_procedures(engine_repository, RELEASE)
        before = (root / "procedures" / "release.yaml").read_text()
        with pytest.raises(InvalidArgument, match="names a run file in procedure-runs/"):
            record_step(root, run, "draft", "live", None)
        assert (root / "procedures" / "release.yaml").read_text() == before

    def test_a_record_reads_only_its_own_run(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        path = start_run(root, "release", SESSION, now=lambda: STARTED)
        (root / "procedure-runs" / "damaged.yaml").write_text("}\n")
        record_step(root, path.relative_to(root).as_posix(), "draft", "live", None)
        assert yaml.safe_load(path.read_text())["recorded_steps"] == {"draft": {"state": "live"}}

    @pytest.mark.parametrize(
        "run, step, state, reason, expected",
        [
            ("procedure-runs/missing.yaml", "draft", "live", None, "not a readable procedure run"),
            ("", "publish", "live", None, "publish is done before draft"),
            ("", "draft", "not-attempted", None, "records a reason"),
        ],
    )
    def test_a_wrong_document_is_refused_and_not_written(
        self, engine_repository: Path, run: str, step: str, state: str, reason: str | None, expected: str
    ) -> None:
        root = with_procedures(engine_repository, RELEASE)
        path = start_run(root, "release", SESSION, now=lambda: STARTED)
        before = path.read_text()
        with pytest.raises(InvalidArgument, match=expected):
            record_step(root, run or path.relative_to(root).as_posix(), step, state, reason)
        assert path.read_text() == before

    def test_an_unreadable_run_is_named_when_recording(self, engine_repository: Path) -> None:
        write_yaml(engine_repository / "procedure-runs" / "x.yaml", {"procedure_run_uuid": "x"})
        with pytest.raises(InvalidArgument, match="holds exactly"):
            record_step(engine_repository, "procedure-runs/x.yaml", "draft", "live", None)

    def test_a_run_whose_procedure_is_gone_is_still_owed(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        start_run(root, "release", SESSION, now=lambda: STARTED)
        (root / "procedures" / "release.yaml").unlink()
        owed = [open_run(found) for found in open_runs(root, SESSION)]
        assert len(owed) == 1 and owed[0].pending == () and owed[0].unresolved is not None
        assert check_ids(lint(root)) == ["PROCEDURE_RUN"]

    def test_lint_reports_procedures_and_runs(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE | {"title": ""}, ARTICLE_RELEASE | {"extends_procedure_slug": "gone"})
        write_yaml(root / "procedure-runs" / "bad.yaml", run_raw())
        (root / "procedures" / "broken.yaml").write_text("[unclosed\n")
        found = sorted((finding.check_id, finding.path) for finding in lint(root))
        assert found == [
            ("PROCEDURE", "procedures/article-release.yaml"),
            ("PROCEDURE", "procedures/broken.yaml"),
            ("PROCEDURE", "procedures/release.yaml"),
            ("PROCEDURE_RUN", "procedure-runs/bad.yaml"),
        ]

    def test_a_run_is_started_in_utc_whatever_the_clock_says(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        path = start_run(root, "release", SESSION, now=lambda: datetime.datetime(2026, 12, 2, 16, 5, 7, 12, tzinfo=PACIFIC))
        assert path.name.startswith("2026-12-03-0005-release-")
        assert "started_at: 2026-12-03T00:05:07Z\n" in path.read_text()
        assert lint(root) == []

    def test_a_run_time_with_another_offset_is_not_in_utc(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        path = start_run(root, "release", SESSION, now=lambda: STARTED)
        path.write_text(path.read_text().replace("2026-12-03T00:05:00Z", "2026-12-02T12:05:00-12:00"))
        assert check_ids(lint(root)) == ["TIME_IN_UTC"]
        assert open_run(open_runs(root, SESSION)[0]).run.started_at == STARTED

    def test_run_times_not_in_utc_name_each_time(self) -> None:
        pacific = datetime.datetime(2026, 12, 2, 16, 5, tzinfo=PACIFIC)
        each = ItemsRecord({"site": {}}, (AppendedItem("site", pacific, "session-b"),))
        run = structured_run({"route": BranchRecord("approved", {"publish-each": each})})
        assert run_times_not_in_utc(run) == [
            "route/approved/publish-each/site/appended_at is a time in UTC, written with Z (2026-12-04T11:36:00Z)"
        ]
        assert run_times_not_in_utc(structured_run({})) == []
        late = ProcedureRun(run.path, run.procedure_run_uuid, run.procedure_slug, pacific, SESSION, {})
        assert run_times_not_in_utc(late) == ["started_at is a time in UTC, written with Z (2026-12-04T11:36:00Z)"]

    def test_runs_sharing_a_uuid_are_found(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        path = start_run(root, "release", SESSION, now=lambda: STARTED, mint=lambda: RUN_UUID)
        copy = path.with_name(path.name.replace("-0005-", "-0006-"))
        copy.write_text(path.read_text().replace("00:05:00Z", "00:06:00Z"))
        assert check_ids(lint(root)) == ["UUID_UNIQUE"]

    def test_an_engine_extends_a_kernel_procedure(
        self, engine_repository: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        kernel = with_procedures(tmp_path_factory.mktemp("kernel"), RELEASE)
        monkeypatch.setattr(store, "kernel_data_root", lambda: kernel)
        root = with_procedures(engine_repository, ARTICLE_RELEASE)
        start_run(root, "article-release", SESSION, now=lambda: STARTED)
        assert [step.step_path for step in open_run(open_runs(root, SESSION)[0]).pending] == ["draft", "publish", "announce", "syndicate"]
        assert lint(root) == []
        with_procedures(root, RELEASE)
        assert [problem.message for problem in procedure_set_problems(store.load_procedure_set(root))] == [
            "the kernel already declares `release`; extend it instead"
        ]

    def test_a_broken_kernel_procedure_is_not_reported_in_the_engine(
        self, engine_repository: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        kernel = with_procedures(tmp_path_factory.mktemp("kernel"), RELEASE | {"title": ""})
        monkeypatch.setattr(store, "kernel_data_root", lambda: kernel)
        assert store.load_procedure_set(engine_repository).problems == []
        assert store.load_procedure_set(engine_repository).declarations == {}


class TestConcurrentDocuments:
    """Two `engine-procedure record` calls 4 ms apart once lost one update and left half a file behind."""

    def test_documents_made_at_once_by_separate_processes_all_land(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, PARALLEL)
        starts = [STARTED + datetime.timedelta(minutes=minute) for minute in range(6)]
        runs = [start_run(root, "parallel", SESSION, now=stopped_at(start)) for start in starts]
        steps = [step["step_slug"] for step in PARALLEL["steps"]]
        with ProcessPoolExecutor(max_workers=len(steps), mp_context=multiprocessing.get_context("spawn")) as pool:
            assert all(future.result() for future in [pool.submit(os.getpid) for _ in steps])  # every worker up first
            for run in runs:
                relative = run.relative_to(root).as_posix()
                futures = [pool.submit(document_live, str(root), relative, step) for step in steps]
                for future in futures:
                    future.result()
        for run in runs:
            assert set(yaml.safe_load(run.read_text())["recorded_steps"]) == set(steps)
        assert open_runs(root, SESSION) == []
        assert lint(root) == []

    def test_starts_made_at_once_in_one_minute_each_create_their_own_run(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        starts = 16
        with ProcessPoolExecutor(max_workers=starts, mp_context=multiprocessing.get_context("spawn")) as pool:
            assert all(future.result() for future in [pool.submit(os.getpid) for _ in range(starts)])  # every worker up first
            names = list(pool.map(start_release, [str(root)] * starts))
        assert len(set(names)) == starts and all(name.startswith("2026-12-03-0005-release-") for name in names)
        assert sorted(entry.name for entry in (root / "procedure-runs").iterdir() if not entry.name.startswith(".")) == sorted(names)
        assert len(open_runs(root, SESSION)) == starts
        assert lint(root) == []

    def test_no_temporary_file_is_left_beside_the_runs(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        path = start_run(root, "release", SESSION, now=lambda: STARTED)
        record_step(root, path.relative_to(root).as_posix(), "draft", "live", None)
        assert sorted(entry.name for entry in path.parent.iterdir()) == [path.name]


class TestDamagedRuns:
    """A run file that cannot be read is owed work: never skipped, always named with how to repair it."""

    @pytest.mark.parametrize(
        "content, expected",
        [
            (b"procedure_run_uuid: x\nrecorded_steps:\n  draft: {state: live}\n}\n", "does not parse"),
            (b"", "a procedure run is a YAML mapping"),
            (b"\xff\xfe not text", "cannot be read"),
            (yaml.safe_dump({"procedure_run_uuid": "x"}).encode(), "holds exactly"),
        ],
        ids=["stray-brace", "empty", "not-utf-8", "wrong-shape"],
    )
    def test_every_session_is_held_to_a_run_that_cannot_be_read(self, engine_repository: Path, content: bytes, expected: str) -> None:
        root = with_procedures(engine_repository, RELEASE)
        (root / "procedure-runs").mkdir()
        (root / "procedure-runs" / "2026-12-03-0005-release.yaml").write_bytes(content)
        for session in (SESSION, "session-b"):
            owed = open_runs(root, session)
            assert len(owed) == 1 and isinstance(owed[0], UnreadableRun)
            assert owed[0].path == "procedure-runs/2026-12-03-0005-release.yaml"
            assert expected in "; ".join(owed[0].problems)

    def test_a_run_file_that_is_not_a_file_is_owed(self, engine_repository: Path) -> None:
        (engine_repository / "procedure-runs" / "2026-12-03-0005-release.yaml").mkdir(parents=True)
        owed = open_runs(engine_repository, SESSION)
        assert len(owed) == 1 and isinstance(owed[0], UnreadableRun) and "cannot be read" in owed[0].problems[0]

    def test_an_unreadable_run_comes_before_the_readable_ones(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, RELEASE)
        start_run(root, "release", SESSION, now=lambda: STARTED)
        (root / "procedure-runs" / "2026-12-03-0006-release.yaml").write_text("}\n")
        assert [type(owed).__name__ for owed in open_runs(root, SESSION)] == ["UnreadableRun", "OpenRun"]

    def test_a_failed_write_leaves_the_run_as_it_was(self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = with_procedures(engine_repository, RELEASE)
        path = start_run(root, "release", SESSION, now=lambda: STARTED)
        before = path.read_text()

        def interrupted(source: Any, destination: Any) -> None:
            raise OSError("disk full")

        monkeypatch.setattr(os, "replace", interrupted)
        with pytest.raises(OSError, match="disk full"):
            record_step(root, path.relative_to(root).as_posix(), "draft", "live", None)
        assert path.read_text() == before
        assert sorted(entry.name for entry in path.parent.iterdir()) == [path.name]


class TestCli:
    def test_start_record_and_open(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = str(with_procedures(engine_repository, RELEASE))
        assert procedure_main(["--root", root, "start", "release", "--session-id", SESSION]) == 0
        run = capsys.readouterr().out.strip()
        assert re.fullmatch(r"procedure-runs/\d{4}-\d{2}-\d{2}-\d{4}-release-[0-9a-f-]{36}\.yaml", run)
        assert procedure_main(["--root", root, "record", run, "draft", "live"]) == 0
        assert procedure_main(["--root", root, "open", "--session-id", SESSION]) == 1
        assert capsys.readouterr().out.strip() == f"{run} (release): pending publish, announce (waits on publish)"
        assert procedure_main(["--root", root, "open", "--session-id", "session-b"]) == 0
        assert capsys.readouterr().out == ""

    def test_errors_exit_2_with_a_message(self, engine_repository: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = str(with_procedures(engine_repository, RELEASE))
        assert procedure_main(["--root", root, "start", "missing", "--session-id", SESSION]) == 2
        assert "procedure `missing` cannot be used" in capsys.readouterr().err
        assert procedure_main(["--root", str(tmp_path / "nowhere"), "open", "--session-id", SESSION]) == 2

    def test_an_unresolved_run_is_described(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = with_procedures(engine_repository, RELEASE)
        start_run(root, "release", SESSION, now=lambda: STARTED)
        (root / "procedures" / "release.yaml").unlink()
        assert procedure_main(["--root", str(root), "open", "--session-id", SESSION]) == 1
        assert "does not resolve" in capsys.readouterr().out

    def test_an_unreadable_run_is_named_with_its_repair(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        (engine_repository / "procedure-runs").mkdir()
        (engine_repository / "procedure-runs" / "2026-12-03-0005-release.yaml").write_text("recorded_steps: {}\n}\n")
        assert procedure_main(["--root", str(engine_repository), "open", "--session-id", SESSION]) == 1
        out = capsys.readouterr().out
        assert out.startswith("procedure-runs/2026-12-03-0005-release.yaml cannot be read, so it is owed by every session: does not parse")
        assert "`uv run --frozen engine-lint .`" in out


# A procedure whose steps branch, repeat and run per item, one inside another.
STRUCTURED: dict[str, Any] = RELEASE | {
    "procedure_uuid": fixed_uuid(503, 4),
    "procedure_slug": "structured",
    "steps": [
        {"step_slug": "draft"},
        {
            "step_slug": "review",
            "after": ["draft"],
            "repeat": {
                "until": "The reviewers find nothing new",
                "at_most": 3,
                "steps": [{"step_slug": "read"}, {"step_slug": "revise", "after": ["read"]}],
            },
        },
        {
            "step_slug": "route",
            "after": ["review"],
            "branches": {
                "approved": [
                    {
                        "step_slug": "publish-each",
                        "for_each": {
                            "items": "Each surface the release goes to",
                            "steps": [{"step_slug": "post"}, {"step_slug": "confirm", "after": ["post"]}],
                        },
                    }
                ],
                "rejected": [],
            },
        },
    ],
}
# Per item, a bounded repeat with no condition, holding a branch.
NESTED: dict[str, Any] = RELEASE | {
    "procedure_uuid": fixed_uuid(504, 4),
    "procedure_slug": "nested",
    "steps": [
        {
            "step_slug": "each-surface",
            "for_each": {
                "items": "Each surface",
                "steps": [
                    {
                        "step_slug": "try",
                        "repeat": {
                            "at_most": 2,
                            "steps": [
                                {"step_slug": "attempt"},
                                {
                                    "step_slug": "outcome",
                                    "after": ["attempt"],
                                    "branches": {"worked": [], "failed": [{"step_slug": "report"}]},
                                },
                            ],
                        },
                    }
                ],
            },
        }
    ],
}
LIVE = StepRecord("live")
SKIP = StepRecord("not-attempted", "member-stopped")
APPENDED_SITE: dict[str, Any] = {"item_slug": "site", "appended_at": "2026-12-03T01:00:00Z", "appended_in_session_id": "session-b"}


def structured_run(recorded_steps: dict[str, Any], slug: str = "structured") -> ProcedureRun:
    return a_run(recorded_steps, slug=slug)


def owed_paths(run: ProcedureRun, raw: dict[str, Any]) -> list[str]:
    return [step.step_path for step in pending_steps(run, resolved(raw))]


class TestStructuredDeclaration:
    @pytest.mark.parametrize("raw", [STRUCTURED, NESTED])
    def test_a_well_formed_structured_declaration_has_no_problems(self, raw: dict[str, Any]) -> None:
        assert declaration_problems(raw["procedure_slug"], raw, STEP_OUTCOMES) == []
        assert resolve_procedure(raw["procedure_slug"], declarations(raw))[1] == []

    @pytest.mark.parametrize(
        "step, expected",
        [
            ({"step_slug": "s", "branches": {"only": []}}, "two or more branches"),
            ({"step_slug": "s", "branches": {"Not Slug": [], "b": []}}, "two or more branches"),
            ({"step_slug": "s", "branches": {"a": {}, "b": []}}, "branch `a` lists its steps"),
            ({"step_slug": "s", "branches": []}, "two or more branches"),
            ({"step_slug": "s", "repeat": {"steps": [{"step_slug": "t"}]}}, "until, at_most or both"),
            ({"step_slug": "s", "repeat": {"at_most": 0, "steps": [{"step_slug": "t"}]}}, "at_most is a whole number"),
            ({"step_slug": "s", "repeat": {"at_most": True, "steps": [{"step_slug": "t"}]}}, "at_most is a whole number"),
            ({"step_slug": "s", "repeat": {"at_most": "2", "steps": [{"step_slug": "t"}]}}, "at_most is a whole number"),
            ({"step_slug": "s", "repeat": {"until": "", "steps": [{"step_slug": "t"}]}}, "until states"),
            ({"step_slug": "s", "repeat": {"at_most": 2, "steps": [{"step_slug": "t"}], "while": "x"}}, "repeat holds"),
            ({"step_slug": "s", "repeat": {"at_most": 2, "steps": []}}, "one or more steps"),
            ({"step_slug": "s", "repeat": "twice"}, "repeat holds"),
            ({"step_slug": "s", "for_each": {"steps": [{"step_slug": "t"}]}}, "for_each holds"),
            ({"step_slug": "s", "for_each": {"items": "two\nlines", "steps": [{"step_slug": "t"}]}}, "items states"),
            ({"step_slug": "s", "for_each": {"items": "Each", "steps": []}}, "one or more steps"),
            ({"step_slug": "s", "for_each": {"items": "Each", "steps": [{"step_slug": "s"}]}}, "declared twice"),
            ({"step_slug": "s", "for_each": {"items": "Each", "steps": [{"step_slug": "T"}]}}, "step_slug is a slug"),
            ({"step_slug": "s", "repeat": {"at_most": 2, "steps": [{"step_slug": "t"}]}, "branches": {"a": [], "b": []}}, "only one of"),
        ],
    )
    def test_each_structure_breach_is_found(self, step: dict[str, Any], expected: str) -> None:
        problems = declaration_problems("release", RELEASE | {"steps": [step]}, STEP_OUTCOMES)
        assert len(problems) == 1 and expected in problems[0], problems

    def test_a_nested_step_waits_only_on_a_step_beside_it(self) -> None:
        reaching = STRUCTURED | {
            "steps": [
                *STRUCTURED["steps"][:1],
                {"step_slug": "loop", "repeat": {"at_most": 1, "steps": [{"step_slug": "in", "after": ["draft"]}]}},
            ]
        }
        problems = resolve_procedure("structured", declarations(reaching))[1]
        assert len(problems) == 1 and "`in` waits on `draft`" in problems[0]

    def test_a_cycle_inside_a_structure_is_found(self) -> None:
        looping = RELEASE | {
            "steps": [
                {
                    "step_slug": "s",
                    "for_each": {"items": "Each", "steps": [{"step_slug": "a", "after": ["b"]}, {"step_slug": "b", "after": ["a"]}]},
                }
            ]
        }
        assert resolve_procedure("release", declarations(looping))[1] == ["the steps' after lists form a cycle"]

    def test_an_extension_never_redeclares_a_nested_step(self) -> None:
        extension = ARTICLE_RELEASE | {"extends_procedure_slug": "structured", "steps": [{"step_slug": "post"}]}
        problems = resolve_procedure("article-release", declarations(STRUCTURED, extension))[1]
        assert problems == ["article-release redeclares step `post` from structured"]


class TestStructuredRunShape:
    def test_a_well_formed_structured_run_has_no_problems(self) -> None:
        raw = run_raw(
            procedure_slug="structured",
            recorded_steps={
                "draft": {"state": "live"},
                "review": {"repetitions": [{"read": {"state": "live"}, "revise": {"state": "live"}}], "until_held": True},
                "route": {
                    "branch": "approved",
                    "recorded_steps": {"publish-each": {"items": {"site": {"post": {"state": "live"}}, "feed": {}}}},
                },
            },
        )
        name = run_file_name(STARTED, "structured", RUN_UUID)
        assert run_shape_problems(name, raw) == []
        run = run_from(f"procedure-runs/{name}", raw)
        assert run_problems(run, resolved(STRUCTURED)) == []
        assert yaml.safe_load(store.render_run(run))["recorded_steps"] == raw["recorded_steps"]

    @pytest.mark.parametrize(
        "entry, expected",
        [
            ({"branch": "approved"}, "holds state"),
            ({"branch": "Approved", "recorded_steps": {}}, "branch is a branch's slug"),
            ({"branch": "approved", "recorded_steps": []}, "recorded_steps maps"),
            ({"branch": "approved", "recorded_steps": {"post": "live"}}, "route.recorded_steps.post holds state"),
            ({"repetitions": []}, "repetitions lists"),
            ({"repetitions": {}}, "repetitions lists"),
            ({"repetitions": [[]]}, "repetitions[1] maps"),
            ({"repetitions": [{}], "until_held": False}, "until_held is true"),
            ({"repetitions": [{}], "until_held": "yes"}, "until_held is true"),
            ({"items": []}, "items maps"),
            ({"items": {"Not Slug": {}}}, "items maps"),
            ({"items": {"site": {"post": {"state": "Live"}}}}, "route.items.site.post.state is a state slug"),
            ({"items": {"site": {}}, "appended_items": []}, "appended_items lists each appended item"),
            ({"items": {"site": {}}, "appended_items": ["site"]}, "appended_items lists each appended item"),
            ({"items": {"site": {}}, "appended_items": [{"item_slug": "site"}]}, "holds exactly item_slug, appended_at"),
            ({"items": {"site": {}}, "appended_items": [APPENDED_SITE | {"item_slug": "feed"}]}, "item_slug names one of"),
            ({"items": {"site": {}}, "appended_items": [APPENDED_SITE | {"item_slug": ["site"]}]}, "item_slug names one of"),
            ({"items": {"site": {}}, "appended_items": [APPENDED_SITE | {"appended_at": "2026-12-03"}]}, "appended_at is a date and time"),
            ({"items": {"site": {}}, "appended_items": [APPENDED_SITE | {"appended_in_session_id": ""}]}, "appended_in_session_id names"),
            ({"items": {"site": {}}, "appended_items": [APPENDED_SITE, APPENDED_SITE]}, "names each appended item once"),
            ({"items": {"site": {}}, "appended": []}, "holds state"),
            ({"state": "live", "branch": "approved"}, "holds state"),
        ],
    )
    def test_each_structured_shape_breach_is_found(self, entry: dict[str, Any], expected: str) -> None:
        raw = run_raw(recorded_steps={"route": entry})
        problems = run_shape_problems(RUN_FILE, raw)
        assert len(problems) == 1 and expected in problems[0], problems


class TestStructuredRunProblems:
    @pytest.mark.parametrize(
        "recorded, expected",
        [
            ({"draft": BranchRecord("approved", {})}, "draft records a branch, but the step is a plain step"),
            ({"draft": LIVE, "review": StepRecord("live")}, "review is closed by its own steps"),
            (
                {"draft": LIVE, "review": RepeatRecord(({"read": LIVE, "revise": LIVE},), True), "route": BranchRecord("maybe", {})},
                "`maybe` is not a branch of route",
            ),
            ({"review": RepeatRecord(({},))}, "review is begun before draft"),
            ({"draft": LIVE, "review": RepeatRecord(({"read": LIVE},), True)}, "until_held is recorded before repetition 1"),
            ({"draft": LIVE, "review": RepeatRecord(({"read": LIVE}, {}))}, "review/1 is followed by another repetition"),
            (
                {"draft": LIVE, "review": RepeatRecord(({"read": LIVE, "revise": LIVE},) * 4)},
                "review records 4 repetitions, more than its at_most of 3",
            ),
            ({"draft": LIVE, "review": RepeatRecord(({"revise": LIVE},))}, "review/1/revise is done before review/1/read"),
            ({"draft": LIVE, "review": RepeatRecord(({"print": LIVE},))}, "`review/1/print` is not a step"),
        ],
    )
    def test_each_breach_is_found(self, recorded: dict[str, Any], expected: str) -> None:
        problems = run_problems(structured_run(recorded), resolved(STRUCTURED))
        assert any(expected in problem for problem in problems), problems

    def test_until_held_needs_an_until(self) -> None:
        run = structured_run({"each-surface": ItemsRecord({"site": {"try": RepeatRecord(({"attempt": LIVE},), True)}})}, slug="nested")
        assert any("declares no until" in problem for problem in run_problems(run, resolved(NESTED)))

    def test_a_structured_step_may_be_skipped_whole(self) -> None:
        run = structured_run({"draft": LIVE, "review": SKIP, "route": BranchRecord("rejected", {})})
        assert run_problems(run, resolved(STRUCTURED)) == []
        assert pending_steps(run, resolved(STRUCTURED)) == []


class TestStructuredPending:
    def test_a_fresh_run_owes_the_first_repetition_and_a_branch_choice(self) -> None:
        assert pending_steps(structured_run({}), resolved(STRUCTURED)) == [
            PendingStep("draft", ()),
            PendingStep("review/1/read", ("draft",)),
            PendingStep("review/1/revise", ("draft", "review/1/read")),
            PendingStep("route", ("review",), OWES_BRANCH, ("approved", "rejected")),
        ]

    def test_a_closed_repetition_owes_the_next_or_its_until(self) -> None:
        run = structured_run({"draft": LIVE, "review": RepeatRecord(({"read": LIVE, "revise": LIVE},))})
        assert pending_steps(run, resolved(STRUCTURED))[0] == PendingStep(
            "review/2", (), OWES_REPETITION, until="The reviewers find nothing new"
        )

    def test_an_open_repetition_owes_its_steps(self) -> None:
        run = structured_run({"draft": LIVE, "review": RepeatRecord(({"read": LIVE, "revise": LIVE}, {"read": LIVE}))})
        assert owed_paths(run, STRUCTURED) == ["review/2/revise", "route"]

    @pytest.mark.parametrize("repetitions, until_held", [(1, True), (3, False)])
    def test_a_repeat_closes_when_its_until_holds_or_its_bound_is_reached(self, repetitions: int, until_held: bool) -> None:
        run = structured_run({"draft": LIVE, "review": RepeatRecord(({"read": LIVE, "revise": LIVE},) * repetitions, until_held)})
        assert pending_steps(run, resolved(STRUCTURED)) == [PendingStep("route", (), OWES_BRANCH, ("approved", "rejected"))]

    def test_a_chosen_branch_owes_only_its_own_steps(self) -> None:
        closed_review = RepeatRecord(({"read": LIVE, "revise": LIVE},), True)
        approved = structured_run({"draft": LIVE, "review": closed_review, "route": BranchRecord("approved", {})})
        assert pending_steps(approved, resolved(STRUCTURED)) == [PendingStep("route/approved/publish-each", (), OWES_ITEMS)]
        rejected = structured_run({"draft": LIVE, "review": closed_review, "route": BranchRecord("rejected", {})})
        assert pending_steps(rejected, resolved(STRUCTURED)) == []

    def test_each_item_owes_its_own_steps(self) -> None:
        each = ItemsRecord({"site": {"post": LIVE}, "feed": {}})
        run = structured_run(
            {
                "draft": LIVE,
                "review": RepeatRecord(({"read": LIVE, "revise": LIVE},), True),
                "route": BranchRecord("approved", {"publish-each": each}),
            }
        )
        assert pending_steps(run, resolved(STRUCTURED)) == [
            PendingStep("route/approved/publish-each/site/confirm", ()),
            PendingStep("route/approved/publish-each/feed/post", ()),
            PendingStep("route/approved/publish-each/feed/confirm", ("route/approved/publish-each/feed/post",)),
        ]

    def test_an_appended_item_owes_its_steps_like_any_other(self) -> None:
        appended = (AppendedItem("feed", STARTED, "session-b"),)
        each = ItemsRecord({"site": {"post": LIVE, "confirm": LIVE}, "feed": {}}, appended)
        run = structured_run(
            {
                "draft": LIVE,
                "review": RepeatRecord(({"read": LIVE, "revise": LIVE},), True),
                "route": BranchRecord("approved", {"publish-each": each}),
            }
        )
        assert owed_paths(run, STRUCTURED) == ["route/approved/publish-each/feed/post", "route/approved/publish-each/feed/confirm"]

    def test_an_empty_item_list_owes_nothing(self) -> None:
        run = structured_run({"each-surface": ItemsRecord({})}, slug="nested")
        assert pending_steps(run, resolved(NESTED)) == []

    def test_nesting_four_deep_owes_the_innermost_step(self) -> None:
        failed: dict[str, RecordedStep] = {"attempt": LIVE, "outcome": BranchRecord("failed", {})}
        run = structured_run({"each-surface": ItemsRecord({"site": {"try": RepeatRecord((failed,))}})}, slug="nested")
        assert owed_paths(run, NESTED) == ["each-surface/site/try/1/outcome/failed/report"]
        worked_twice: dict[str, RecordedStep] = {"attempt": LIVE, "outcome": BranchRecord("worked", {})}
        bounded = structured_run({"each-surface": ItemsRecord({"site": {"try": RepeatRecord((worked_twice,) * 2)}})}, slug="nested")
        assert owed_paths(bounded, NESTED) == []
        once = structured_run({"each-surface": ItemsRecord({"site": {"try": RepeatRecord((worked_twice,))}})}, slug="nested")
        assert pending_steps(once, resolved(NESTED)) == [PendingStep("each-surface/site/try/2", (), OWES_REPETITION)]

    def test_a_record_that_does_not_fit_its_step_is_still_owed(self) -> None:
        run = structured_run({"draft": LIVE, "review": BranchRecord("approved", {})})
        assert owed_paths(run, STRUCTURED)[:2] == ["review/1/read", "review/1/revise"]


class TestStructuredInARepository:
    def test_a_structured_run_is_carried_out_to_its_end(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, STRUCTURED)
        run = start_run(root, "structured", SESSION, now=lambda: STARTED).relative_to(root).as_posix()
        record_step(root, run, "draft", "live", None)
        record_step(root, run, "review/1/read", "live", None)
        record_step(root, run, "review/1/revise", "live", None)
        record_step(root, run, "review/2/read", "live", None)
        record_step(root, run, "review/2/revise", "failed", None)
        record_until_held(root, run, "review")
        choose_branch(root, run, "route", "approved")
        record_items(root, run, "route/approved/publish-each", ["site", "feed"])
        for item in ("site", "feed"):
            record_step(root, run, f"route/approved/publish-each/{item}/post", "live", None)
            record_step(root, run, f"route/approved/publish-each/{item}/confirm", "live", None)
        assert open_runs(root, SESSION) == []
        assert lint(root) == []
        recorded = yaml.safe_load((root / run).read_text())["recorded_steps"]
        assert recorded["review"] == {
            "repetitions": [
                {"read": {"state": "live"}, "revise": {"state": "live"}},
                {"read": {"state": "live"}, "revise": {"state": "failed"}},
            ],
            "until_held": True,
        }
        assert recorded["route"]["branch"] == "approved"
        assert list(recorded["route"]["recorded_steps"]["publish-each"]["items"]) == ["site", "feed"]

    @pytest.mark.parametrize(
        "steps, change, expected",
        [
            ([], lambda root, run: choose_branch(root, run, "draft", "approved"), "draft does not branch"),
            ([], lambda root, run: record_items(root, run, "draft", ["a"]), "draft does not run per item"),
            ([], lambda root, run: record_until_held(root, run, "draft"), "draft does not repeat"),
            ([], lambda root, run: choose_branch(root, run, "route", "maybe"), "`maybe` is not a branch of route"),
            ([], lambda root, run: record_step(root, run, "route/approved/publish-each", "live", None), "choose a branch of route first"),
            ([], lambda root, run: record_step(root, run, "review/2/read", "live", None), "review is at repetition 0"),
            ([], lambda root, run: record_step(root, run, "review/x/read", "live", None), "review/x is not a repetition"),
            ([], lambda root, run: record_step(root, run, "review/1", "live", None), "does not name a step"),
            ([], lambda root, run: record_step(root, run, "review/1/read/1", "live", None), "read has no steps inside it"),
            ([], lambda root, run: record_step(root, run, "review", "live", None), "review is closed by its own steps"),
            ([], lambda root, run: record_until_held(root, run, "review"), "review has no repetition yet"),
            ([], lambda root, run: record_step(root, run, "review/1/read", "live", None), "review is begun before draft"),
            (
                [("draft", "live"), ("review/1/read", "live")],
                lambda root, run: record_until_held(root, run, "review"),
                "before repetition 1",
            ),
            (
                [("draft", "live"), ("review/1/read", "live")],
                lambda root, run: record_step(root, run, "review/2/read", "live", None),
                "review/1 is followed by another repetition",
            ),
            (
                [("draft", "live"), ("review/1/read", "live"), ("review/1/revise", "live")],
                lambda root, run: record_step(root, run, "review/1/read", "failed", None),
                None,
            ),
            (
                [("draft", "live"), ("review/1/read", "live")],
                lambda root, run: record_step(root, run, "review", "not-attempted", "member-stopped"),
                "review has begun",
            ),
        ],
    )
    def test_a_wrong_change_is_refused_and_not_written(
        self, engine_repository: Path, steps: list[tuple[str, str]], change: Callable[[Path, str], Path], expected: str | None
    ) -> None:
        root = with_procedures(engine_repository, STRUCTURED)
        run = start_run(root, "structured", SESSION, now=lambda: STARTED).relative_to(root).as_posix()
        for step, state in steps:
            record_step(root, run, step, state, None)
        before = (root / run).read_text()
        if expected is None:  # a closed repetition's own steps may still be corrected
            change(root, run)
            assert (root / run).read_text() != before
            return
        with pytest.raises(InvalidArgument, match=re.escape(expected)):
            change(root, run)
        assert (root / run).read_text() == before

    def test_a_repetition_beyond_the_bound_is_refused(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, STRUCTURED)
        run = start_run(root, "structured", SESSION, now=lambda: STARTED).relative_to(root).as_posix()
        record_step(root, run, "draft", "live", None)
        for repetition in (1, 2, 3):
            record_step(root, run, f"review/{repetition}/read", "live", None)
            record_step(root, run, f"review/{repetition}/revise", "live", None)
        with pytest.raises(InvalidArgument, match="more than its at_most of 3"):
            record_step(root, run, "review/4/read", "live", None)
        with pytest.raises(InvalidArgument, match="review/2 is finished"):
            record_step(root, run, "review/2/read", "failed", None)

    def test_a_branch_or_items_may_be_changed_only_before_anything_is_recorded_in_them(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, STRUCTURED)
        run = start_run(root, "structured", SESSION, now=lambda: STARTED).relative_to(root).as_posix()
        for step in ("draft", "review/1/read", "review/1/revise"):
            record_step(root, run, step, "live", None)
        record_until_held(root, run, "review")
        choose_branch(root, run, "route", "rejected")
        choose_branch(root, run, "route", "approved")
        record_items(root, run, "route/approved/publish-each", ["site"])
        record_items(root, run, "route/approved/publish-each", ["site", "feed"])
        with pytest.raises(InvalidArgument, match="`blog` is not an item of route/approved/publish-each"):
            record_step(root, run, "route/approved/publish-each/blog/post", "live", None)
        with pytest.raises(InvalidArgument, match="route took branch `approved`, not `rejected`"):
            record_step(root, run, "route/rejected/post", "live", None)
        record_step(root, run, "route/approved/publish-each/site/post", "live", None)
        with pytest.raises(InvalidArgument, match="items of route/approved/publish-each are begun"):
            record_items(root, run, "route/approved/publish-each", ["site"])
        with pytest.raises(InvalidArgument, match="route took branch `approved` and has steps recorded in it"):
            choose_branch(root, run, "route", "rejected")
        with pytest.raises(InvalidArgument, match="items are distinct slugs"):
            record_items(root, run, "route/approved/publish-each", ["Site", "site"])

    def _approved_with_items(self, engine_repository: Path, items: list[str]) -> tuple[Path, str]:
        root = with_procedures(engine_repository, STRUCTURED)
        run = start_run(root, "structured", SESSION, now=lambda: STARTED).relative_to(root).as_posix()
        for step in ("draft", "review/1/read", "review/1/revise"):
            record_step(root, run, step, "live", None)
        record_until_held(root, run, "review")
        choose_branch(root, run, "route", "approved")
        record_items(root, run, "route/approved/publish-each", items)
        return root, run

    def test_an_item_is_appended_while_earlier_items_are_worked(self, engine_repository: Path) -> None:
        root, run = self._approved_with_items(engine_repository, ["site", "feed"])
        record_step(root, run, "route/approved/publish-each/site/post", "live", None)
        appended_at = datetime.datetime(2026, 12, 3, 1, 0, 30, 999, tzinfo=PACIFIC)
        append_items(root, run, "route/approved/publish-each", ["blog"], SESSION, now=lambda: appended_at)
        written = yaml.safe_load((root / run).read_text())["recorded_steps"]["route"]["recorded_steps"]["publish-each"]
        assert written["items"] == {"site": {"post": {"state": "live"}}, "feed": {}, "blog": {}}
        assert written["appended_items"] == [
            {
                "item_slug": "blog",
                "appended_at": datetime.datetime(2026, 12, 3, 9, 0, 30, tzinfo=datetime.UTC),
                "appended_in_session_id": SESSION,
            }
        ]
        assert "appended_at: 2026-12-03T09:00:30Z" in (root / run).read_text()
        owed = [step.step_path for step in open_run(open_runs(root, SESSION)[0]).pending]
        assert owed == [
            "route/approved/publish-each/site/confirm",
            "route/approved/publish-each/feed/post",
            "route/approved/publish-each/feed/confirm",
            "route/approved/publish-each/blog/post",
            "route/approved/publish-each/blog/confirm",
        ]
        assert lint(root) == []

    def test_an_item_appended_after_every_item_closed_reopens_the_step(self, engine_repository: Path) -> None:
        root, run = self._approved_with_items(engine_repository, ["site"])
        record_step(root, run, "route/approved/publish-each/site/post", "live", None)
        record_step(root, run, "route/approved/publish-each/site/confirm", "live", None)
        assert open_runs(root, SESSION) == []
        append_items(root, run, "route/approved/publish-each", ["feed"], SESSION, now=lambda: STARTED)
        owed = [step.step_path for step in open_run(open_runs(root, SESSION)[0]).pending]
        assert owed == ["route/approved/publish-each/feed/post", "route/approved/publish-each/feed/confirm"]
        record_step(root, run, "route/approved/publish-each/feed/post", "live", None)
        record_step(root, run, "route/approved/publish-each/feed/confirm", "live", None)
        assert open_runs(root, SESSION) == []
        written = yaml.safe_load((root / run).read_text())["recorded_steps"]["route"]["recorded_steps"]["publish-each"]
        assert written["items"]["site"] == {"post": {"state": "live"}, "confirm": {"state": "live"}}
        assert lint(root) == []

    def test_the_guard_holds_the_appending_session_to_its_unfinished_items(self, engine_repository: Path) -> None:
        root, run = self._approved_with_items(engine_repository, ["site"])
        assert open_runs(root, "session-b") == []
        append_items(root, run, "route/approved/publish-each", ["feed"], "session-b", now=lambda: STARTED)
        owed_by_appender = open_runs(root, "session-b")
        assert [step.step_path for step in open_run(owed_by_appender[0]).pending] == [
            "route/approved/publish-each/feed/post",
            "route/approved/publish-each/feed/confirm",
        ]
        assert [step.step_path for step in open_run(open_runs(root, SESSION)[0]).pending] == [
            "route/approved/publish-each/site/post",
            "route/approved/publish-each/site/confirm",
            "route/approved/publish-each/feed/post",
            "route/approved/publish-each/feed/confirm",
        ]
        assert open_runs(root, "session-c") == []
        record_step(root, run, "route/approved/publish-each/feed/post", "live", None)
        record_step(root, run, "route/approved/publish-each/feed/confirm", "live", None)
        assert open_runs(root, "session-b") == []
        assert open_runs(root, SESSION) != []

    @pytest.mark.parametrize(
        "items, expected",
        [
            (["site"], "already lists site"),
            ([], "appended items are one or more distinct slugs"),
            (["blog", "blog"], "appended items are one or more distinct slugs"),
            (["Blog"], "appended items are one or more distinct slugs"),
        ],
    )
    def test_a_wrong_append_is_refused_and_not_written(self, engine_repository: Path, items: list[str], expected: str) -> None:
        root, run = self._approved_with_items(engine_repository, ["site"])
        record_step(root, run, "route/approved/publish-each/site/post", "live", None)
        before = (root / run).read_text()
        with pytest.raises(InvalidArgument, match=re.escape(expected)):
            append_items(root, run, "route/approved/publish-each", items, SESSION, now=lambda: STARTED)
        assert (root / run).read_text() == before

    def test_items_are_appended_only_to_a_recorded_list_of_a_per_item_step(self, engine_repository: Path) -> None:
        root = with_procedures(engine_repository, STRUCTURED)
        run = start_run(root, "structured", SESSION, now=lambda: STARTED).relative_to(root).as_posix()
        with pytest.raises(InvalidArgument, match="draft does not run per item"):
            append_items(root, run, "draft", ["a"], SESSION)
        for step in ("draft", "review/1/read", "review/1/revise"):
            record_step(root, run, step, "live", None)
        record_until_held(root, run, "review")
        choose_branch(root, run, "route", "approved")
        with pytest.raises(InvalidArgument, match="record the items of route/approved/publish-each first"):
            append_items(root, run, "route/approved/publish-each", ["site"], SESSION)
        record_items(root, run, "route/approved/publish-each", ["site"])
        with pytest.raises(InvalidArgument, match="names the session appending"):
            append_items(root, run, "route/approved/publish-each", ["feed"], " ")

    def test_working_an_item_keeps_the_record_of_what_was_appended(self, engine_repository: Path) -> None:
        root, run = self._approved_with_items(engine_repository, ["site"])
        append_items(root, run, "route/approved/publish-each", ["feed"], "session-b", now=lambda: STARTED)
        record_step(root, run, "route/approved/publish-each/feed/post", "live", None)
        written = yaml.safe_load((root / run).read_text())["recorded_steps"]["route"]["recorded_steps"]["publish-each"]
        assert [entry["item_slug"] for entry in written["appended_items"]] == ["feed"]

    def test_cli_appends_items(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root, run = self._approved_with_items(engine_repository, [])
        assert procedure_main(["--root", str(root), "open", "--session-id", SESSION]) == 0
        assert procedure_main(["--root", str(root), "append", run, "route/approved/publish-each", "site", "--session-id", "session-b"]) == 0
        assert procedure_main(["--root", str(root), "open", "--session-id", "session-b"]) == 1
        assert capsys.readouterr().out.strip() == (
            f"{run} (structured): pending route/approved/publish-each/site/post, "
            "route/approved/publish-each/site/confirm (waits on route/approved/publish-each/site/post)"
        )
        assert procedure_main(["--root", str(root), "append", run, "route/approved/publish-each", "site", "--session-id", SESSION]) == 2
        assert "already lists site" in capsys.readouterr().err

    def test_cli_describes_and_records_each_structure(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = str(with_procedures(engine_repository, STRUCTURED))
        assert procedure_main(["--root", root, "start", "structured", "--session-id", SESSION]) == 0
        run = capsys.readouterr().out.strip()
        for step in ("draft", "review/1/read", "review/1/revise"):
            assert procedure_main(["--root", root, "record", run, step, "live"]) == 0
        assert procedure_main(["--root", root, "open", "--session-id", SESSION]) == 1
        assert capsys.readouterr().out.strip() == (
            f"{run} (structured): pending review/2 (begin it, or record that its until holds: The reviewers find nothing new), "
            "route (waits on review) (choose approved or rejected)"
        )
        assert procedure_main(["--root", root, "until", run, "review"]) == 0
        assert procedure_main(["--root", root, "choose", run, "route", "approved"]) == 0
        assert procedure_main(["--root", root, "open", "--session-id", SESSION]) == 1
        assert capsys.readouterr().out.strip() == f"{run} (structured): pending route/approved/publish-each (record its items)"
        assert procedure_main(["--root", root, "items", run, "route/approved/publish-each"]) == 0
        assert procedure_main(["--root", root, "open", "--session-id", SESSION]) == 0
        assert procedure_main(["--root", root, "choose", run, "route", "rejected"]) == 2
        assert procedure_main(["--root", root, "choose", run, "draft", "rejected"]) == 2
        assert "draft does not branch" in capsys.readouterr().err
