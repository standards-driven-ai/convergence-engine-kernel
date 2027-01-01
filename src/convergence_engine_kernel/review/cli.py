"""engine-review: the review battery's tooling. Scope a change, write the review context and the reviewer files, write the
tasks the session's blind readers and fixture reviewers are launched with, run the hybrid guardrails and compare or evaluate
them, run a standard module's closed-question guardrails on records, report what a run cost. Nothing here runs a model headless: every
agent is a subagent of the session."""

import argparse
import datetime
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.group_configuration.reading import read_group_settings
from convergence_engine_kernel.record_kinds import RUN_LOG_DIRECTORY, VERDICT_CLASSES
from convergence_engine_kernel.review import backfill, cost_phases, cost_trends, costs, turn_classes, turn_trends
from convergence_engine_kernel.review.battery import (
    evaluate_reference,
    explain_back,
    fixture_reviewer,
    gate_merge,
    members_and_grants_govern,
    pause_threshold_minutes,
    reviewer_file_drift,
    run_fixtures_hybrid,
    run_hybrid_review,
    scope_change,
    write_review_context,
    write_reviewer_files,
    write_run_log,
)
from convergence_engine_kernel.review.fixtures import (
    GuardrailFixture,
    answer_file_name,
    fixture_prompt,
    hit_rate,
    load_fixtures,
    render_outcomes,
    scored_answers,
    task_file_name,
)
from convergence_engine_kernel.review.git import WORKING_TREE, git, main_checkout, repository_root, running_kernel_commit
from convergence_engine_kernel.review.hybrid import compare, evaluation
from convergence_engine_kernel.review.hybrid.report import run_json, run_markdown
from convergence_engine_kernel.review.module_checks import (
    check_changed_records,
    check_module_closed_questions,
    module_check_lines,
    owed_brief,
)
from convergence_engine_kernel.review.run_start import end_run, record_run_start, recorded_run_start
from convergence_engine_kernel.review.session_agents import AgentTask, launch_line, opencode_headless_line
from convergence_engine_kernel.review.sign_off import sign_off_line
from convergence_engine_kernel.statements.gate import OFFICIAL_REPOSITORY_GOVERNANCE
from convergence_engine_kernel.tool_commands import runnable

REPORTS_DIRECTORY = ".claude/guard-reports"  # git-ignored


def report_path(root: Path, today: datetime.date, kind: str) -> Path:
    """`.claude/guard-reports/{date}-{branch}.{kind}`, its directory created."""
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip().replace("/", "-")
    path = root / REPORTS_DIRECTORY / f"{today.isoformat()}-{branch}.{kind}"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def context_path(root: Path, today: datetime.date) -> Path:
    return report_path(root, today, "context.md")


def run_start_path(root: Path) -> Path:
    """`.claude/guard-reports/{branch}.run-start`: undated, since a run may cross midnight."""
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip().replace("/", "-")
    return root / REPORTS_DIRECTORY / f"{branch}.run-start"


def _start_run(root: Path) -> int:
    path = run_start_path(root)
    record_run_start(path, datetime.datetime.now(datetime.UTC))
    print(f"run started at {path.read_text(encoding='utf-8').strip()}")
    return 0


def _print_scope(root: Path, base: str | None, head: str, since_reviewed_head: str | None) -> int:
    scope = scope_change(root, base, head, since_reviewed_head=since_reviewed_head)
    change_set = scope.change_set
    if change_set.since_reviewed_head:
        print(f"Re-run: only what changed since {change_set.since_reviewed_head[:12]}")
    print(
        f"Changed: {len(change_set.files)} file(s) to review; {len(change_set.generated)} generated; "
        f"{len(change_set.version_bump_only)} version bump only"
    )
    print(sign_off_line(change_set.sign_off))
    if change_set.change_records:
        state = "every one signed" if change_set.signed else "not all signed"
        print(f"Change records: {len(change_set.change_records)}, {state}")
    for slug, (guardrail, paths) in scope.selection.selected.items():
        beside_signature = slug in scope.selection.not_blocking
        blocking = "\trecorded, not blocking: beside a member's signature during the signing trial" if beside_signature else ""
        print(f"run\t{slug}\t{guardrail.review_pass}\t{len(paths)} path(s){blocking}")
    for slug in scope.selection.not_applicable:
        reason = "\ta member signs the Change, outside a signing trial" if slug in scope.selection.held_by_sign_off else ""
        print(f"not applicable\t{slug}{reason}")
    for slug in scope.selection.not_selected:
        print(f"not selected\t{slug}")
    return 0


def _gate(root: Path, base: str | None, head: str) -> int:
    if not members_and_grants_govern(root, base, head):
        print(f"The gate does not apply: {OFFICIAL_REPOSITORY_GOVERNANCE}.")
        return 0
    problems = gate_merge(root, base, head)
    for problem in problems:
        print(f"refused\t{problem}")
    print("The gate passes: every mark is covered by its member's signed statement." if not problems else f"{len(problems)} problem(s).")
    return 1 if problems else 0


def _write_context(root: Path, base: str | None, head: str, session_id: str | None, since_reviewed_head: str | None) -> int:
    """The review context, after asking the standard module closed-question guardrails of the change's records (every mode)."""
    scope = scope_change(root, base, head, since_reviewed_head=since_reviewed_head)
    today = datetime.date.today()
    reports = check_changed_records(root, scope.change_set, session_id)
    briefs = {}
    for report in reports:
        if report.run.owed:
            briefs[report.provider_slug] = report_path(root, today, f"closed-questions-{report.provider_slug}.md")
            briefs[report.provider_slug].write_text(owed_brief(report), encoding="utf-8")
    print(write_review_context(root, scope, context_path(root, today), module_check_lines(reports, briefs)))
    return 0


def _write_reviewers(root: Path, check: bool) -> int:
    drift = reviewer_file_drift(root) if check else write_reviewer_files(root)
    for path in drift.differing:
        print(f"{'out of date' if check else 'wrote'}\t{path}")
    for path in drift.stale:
        print(f"{'stale' if check else 'removed'}\t{path}")
    if check and (drift.differing or drift.stale):
        print(
            f"engine-review: reviewer files differ from the guardrails; run `{runnable('engine-review write-reviewers')}`", file=sys.stderr
        )
        return 1
    return 0


def _explain_back(root: Path, base: str | None, head: str, guardrail_slug: str, since_reviewed_head: str | None) -> int:
    reading = explain_back(root, base, head, guardrail_slug, since_reviewed_head)
    today = datetime.date.today()
    task_path = report_path(root, today, f"{guardrail_slug}.diff.md")
    task_path.write_text(reading.task, encoding="utf-8")
    for name in reading.reader_names:
        task = AgentTask(name, task_path, report_path(root, today, f"{name.removeprefix('guard-')}.md"))
        print(launch_line(task))
        headless = opencode_headless_line(root, task)
        if headless is not None:
            print(headless)
    return 0


def offset_time(text: str) -> datetime.datetime:
    """An ISO time with a UTC offset; transcripts carry offsets, so a time without one cannot be compared."""
    try:
        parsed = datetime.datetime.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not an ISO time: {text!r}") from None
    if parsed.utcoffset() is None:
        raise argparse.ArgumentTypeError(f"{text!r} has no UTC offset; add one, such as Z or +02:00")
    return parsed


BATTERY_COSTS = "advanced.measurement.battery_costs"


def _battery_costs_measured(root: Path, member_uuid: str | None, unmeasured: str = "the run log records `cost: {measured: false}`") -> bool:
    """Whether the member running the battery opted in to its cost report (`guideline:configuration` § Measurement Settings)."""
    settings = read_group_settings(root)
    if settings.unresolved:
        print(f"engine-review: the group's settings were not read, so defaults apply: {settings.unresolved}", file=sys.stderr)
    resolved = settings.configuration.setting(BATTERY_COSTS, member_uuid)
    if resolved.value is not True:
        print(
            f"engine-review: not measured: {BATTERY_COSTS} is off ({resolved.defined_in}); {unmeasured}",
            file=sys.stderr,
        )
    return resolved.value is True


@dataclass(frozen=True)
class Measurement:
    runs: list[costs.AgentRun]
    cost: dict[str, Any]
    time: dict[str, int]


def _measure(root: Path, arguments: argparse.Namespace, reviewers_only: bool = True) -> Measurement | None:
    """The run's reviewers, cost and time from the harness's transcripts; None when the member has not opted in. Only
    reviewers whose transcript names this repository's root count, so batteries over other repositories in the same session
    are left out."""
    if not _battery_costs_measured(root, arguments.member_uuid):
        return None
    session_dir = costs.session_directory(costs.config_directory(), main_checkout(root), arguments.session)
    if session_dir is None and not arguments.hybrid_report:
        raise InvalidArgument("no session transcript was found for this repository, and no hybrid report to add")
    runs = (
        []
        if session_dir is None
        else costs.agent_runs(
            session_dir, arguments.since, guards_only=reviewers_only, root=str(root), changed_paths=_changed_paths(root, arguments)
        )
    )
    closed_questions = json.loads(Path(arguments.hybrid_report).read_text(encoding="utf-8")) if arguments.hybrid_report else None
    cost = costs.run_log_cost(runs, closed_questions)
    if arguments.phases:
        if session_dir is None:
            raise InvalidArgument("--phases reads a session's transcript; none was found")
        cost |= _phases(root, session_dir, arguments)
    time = costs.time_block(costs.run_time(runs, pause_threshold_minutes(root)))
    return Measurement(runs, cost, time)


def _changed_paths(root: Path, arguments: argparse.Namespace) -> frozenset[str]:
    """The reviewed change's paths, which the reading-scope measurement counts as the change."""
    scope = scope_change(root, arguments.base, arguments.head, since_reviewed_head=arguments.since_reviewed_head)
    return frozenset(scope.change_set.paths)


def _classify_turns(root: Path, arguments: argparse.Namespace) -> int:
    """What each reviewer turn of the session was spent on, by class, overall and per guardrail."""
    measurement = _measure(root, arguments)
    if measurement is None:
        return 0
    reviewers = [turn_classes.ReviewerTurns(run.guardrail or run.agent, run.model, run.turns or ()) for run in measurement.runs]
    print(turn_classes.render_turns(reviewers, arguments.inside or (turn_classes.OTHER,)), end="")
    return 0


def _report_costs(root: Path, arguments: argparse.Namespace) -> int:
    measurement = _measure(root, arguments, reviewers_only=not arguments.all_agents)
    if measurement is None:
        return 0
    print(costs.render_table(measurement.runs))
    print()
    print(yaml.safe_dump({"cost": measurement.cost, "time": measurement.time}, sort_keys=False), end="")
    return 0


def _phases(root: Path, session_dir: Path, arguments: argparse.Namespace) -> dict[str, Any]:
    """`cost.domain` and `cost.phases`: the main session's requests and every agent, placed in the first pass, the guardrails or
    the rework (guideline:review-battery § Costs)."""
    every_agent = costs.agent_runs(session_dir, arguments.first_pass_from, guards_only=False)
    if arguments.guardrails_from and arguments.rework_from:
        markers = cost_phases.PhaseMarkers(arguments.first_pass_from, arguments.guardrails_from, arguments.rework_from, arguments.until)
    else:
        markers = cost_phases.default_markers(every_agent, arguments.first_pass_from, arguments.until)
        markers = cost_phases.PhaseMarkers(
            markers.first_pass_from,
            arguments.guardrails_from or markers.guardrails_from,
            arguments.rework_from or markers.rework_from,
            markers.until,
        )
    requests = cost_phases.main_session_requests(session_dir.with_suffix(".jsonl"))
    phases = cost_phases.phase_costs(requests, every_agent, markers)
    return {"domain": cost_trends.repository_domain(root), "phases": cost_phases.phases_block(phases)}


EARLIEST_REVIEWER = datetime.timedelta(hours=6)  # how long before its log a backfilled run's reviewers may have started


def _backfill_run_log(root: Path, arguments: argparse.Namespace) -> int:
    """A version-1 run log's cost and time, from the session's transcripts, written beside it, when the member measures
    battery costs."""
    if not _battery_costs_measured(root, arguments.member_uuid, "nothing is backfilled"):
        return 0
    logged = backfill.read_run_log(Path(arguments.run_log))
    session_dir = costs.session_directory(costs.config_directory(), main_checkout(root), arguments.session)
    if session_dir is None:
        raise InvalidArgument("the session's transcripts were not found")
    started_after = arguments.since or backfill.window_start(root / RUN_LOG_DIRECTORY, logged, EARLIEST_REVIEWER)
    if (arguments.reviewed_since is None) != (arguments.reviewed_head is None):
        raise InvalidArgument("--reviewed-since and --reviewed-head are given together, or not at all")
    changed_paths = (
        frozenset(git(root, "diff", "--name-only", arguments.reviewed_since, arguments.reviewed_head).split())
        if arguments.reviewed_since
        else None
    )
    kernel_commit = running_kernel_commit()
    if kernel_commit is None:
        raise InvalidArgument("the kernel these tools run from records no commit, so the backfill cannot name the rules it used")
    runs = costs.agent_runs(
        session_dir,
        started_after,
        guards_only=True,
        root=arguments.reviewed_root or str(root),
        before=logged.ran_at + datetime.timedelta(minutes=1),  # ran_at is kept to the minute
        changed_paths=changed_paths,
        guardrail_from=backfill.legacy_guardrail(logged.ran),
    )
    time = costs.time_block(costs.run_time(runs, pause_threshold_minutes(root)))
    today = datetime.datetime.now(datetime.UTC).date()
    found = _findings_by_guardrail(arguments.findings) if arguments.findings else None
    path = backfill.write_backfill(root, logged, costs.run_log_cost(runs, None), time, today, kernel_commit, guardrail_findings=found)
    print(f"{path.relative_to(root)}\t{len(runs)} reviewer(s)")
    return 0


def _cost_trends(arguments: argparse.Namespace) -> int:
    runs = cost_trends.read_run_logs([Path(repository) for repository in arguments.repositories])
    domain_trends = cost_trends.trends(runs)
    print("\n".join(cost_trends.headline(domain_trends)))
    print()
    print(cost_trends.render_text(domain_trends), end="")
    run_costs = cost_trends.read_run_costs([Path(repository) for repository in arguments.repositories])
    print()
    print(cost_trends.render_cost_against_size(run_costs), end="")
    print()
    run_turns = turn_trends.read_run_turns([Path(repository) for repository in arguments.repositories])
    print(turn_trends.render_turns_by_guardrail(run_turns), end="")
    if arguments.graph:
        Path(arguments.graph).write_text(cost_trends.render_svg(domain_trends), encoding="utf-8")
        print(f"graph: {arguments.graph}")
    return 0


def _slugs(text: str | None) -> frozenset[str] | None:
    return frozenset(slug.strip() for slug in text.split(",") if slug.strip()) if text else None


def _run_hybrid(root: Path, arguments: argparse.Namespace) -> int:
    description = Path(arguments.description).read_text(encoding="utf-8") if arguments.description else None
    review = run_hybrid_review(
        root, arguments.base, arguments.head, description, _slugs(arguments.guardrails), since_reviewed_head=arguments.since_reviewed_head
    )
    change_set, price = review.scope.change_set, review.closed_questions.input_price_per_million_tokens
    today = datetime.date.today()
    extra: dict[str, object] = {"base": change_set.base, "head": change_set.head, "version_bump_only": list(change_set.version_bump_only)}
    json_path = report_path(root, today, "hybrid.json")
    json_path.write_text(run_json(review.run, price, extra) + "\n", encoding="utf-8")
    markdown = run_markdown(review.run, price, f"{git(root, 'rev-parse', '--abbrev-ref', 'HEAD').strip()} against {change_set.base}")
    report_path(root, today, "hybrid.md").write_text(markdown, encoding="utf-8")
    print(markdown, end="")
    print(f"\nReport: {json_path}")
    return 0


PASSED, FINDINGS, OWED = 0, 1, 3  # a check owed to a review agent is never a pass


def _closed_questions(root: Path, arguments: argparse.Namespace) -> int:
    record_paths = []
    for name in arguments.files:
        path = Path(name).resolve()
        if not path.is_relative_to(root):
            print(f"engine-review: {name} is not in the repository at {root}", file=sys.stderr)
            return 2
        record_paths.append(path.relative_to(root).as_posix())
    report = check_module_closed_questions(root, arguments.provider, tuple(record_paths), arguments.session_id)
    run = report.run
    for finding in report.findings:
        print(f"{finding.path}: {finding.check_id} {finding.message}")
    for entry in run.owed:
        print(f"{entry.item.path}: {entry.item.check_id} {entry.item.at}: owed to a review agent: {entry.reason}")
    print(
        f"\n{len(report.plan.items)} closed questions: {run.by_service} answered by the service ({run.requests} requests, "
        f"{run.failed_requests} failed, {run.withheld_requests} withheld), {len(run.owed)} owed to the session's review agents"
    )
    if run.owed:
        brief = report_path(root, datetime.date.today(), f"closed-questions-{arguments.provider}.md")
        brief.write_text(owed_brief(report), encoding="utf-8")
        print(f"Owed to a review agent, with each check's review-agent form: {brief}")
        if report.owed_run_path:
            listing = f"{runnable('engine-procedure open')} --session-id {arguments.session_id}"
            print(f"Recorded as owed in {report.owed_run_path}; `{listing}` lists it")
        return OWED
    return FINDINGS if report.findings else PASSED


def _compare(root: Path, arguments: argparse.Namespace) -> int:
    hybrid = compare.hybrid_places(Path(arguments.hybrid_report).read_text(encoding="utf-8"), arguments.include_advisory)
    if arguments.fix_commit:
        reference = compare.fix_places(git(root, "diff", "-U0", "--no-color", f"{arguments.fix_commit}^", arguments.fix_commit))
        name = "fix"
    else:
        reference = compare.agentic_places(Path(arguments.agentic).read_text(encoding="utf-8"))
        name = "agentic"
    print(compare.render(compare.compare(reference, hybrid), name), end="")
    return 0


def _evaluate(root: Path, arguments: argparse.Namespace) -> int:
    reference = evaluation.reference_from_json(Path(arguments.reference).read_text(encoding="utf-8"))
    result = evaluate_reference(root, reference, _slugs(arguments.guardrails))
    print(evaluation.summary(arguments.label, reference, result.score))
    for kind, places in (("missed", result.missed), ("hybrid-only", result.hybrid_only)):
        for place in places:
            print(f"  {kind}: {place.guardrail} {place.path}{':' + str(place.line) if place.line else ''}: {place.note[:100]}")
    evaluation.append_experiment(root, evaluation.log_line(arguments.label, reference, result.score, result.run.model))
    if arguments.report:
        Path(arguments.report).write_text(
            run_json(result.run, result.closed_questions.input_price_per_million_tokens, {"reference": reference.name})
        )
    return 0


def _write_fixture_tasks(root: Path, guardrail_slug: str, fixtures_directory: str, fixtures: list[GuardrailFixture]) -> int:
    reviewer = fixture_reviewer(root, guardrail_slug)
    directory = report_path(root, datetime.date.today(), f"{guardrail_slug}.fixtures")
    directory.mkdir(exist_ok=True)
    for fixture in fixtures:
        task_path = directory / task_file_name(fixture)
        task_path.write_text(fixture_prompt(fixture), encoding="utf-8")
        print(launch_line(AgentTask(reviewer, task_path, directory / answer_file_name(fixture))))
    print(f"then\trun-fixtures --guardrail {guardrail_slug} --fixtures {fixtures_directory} --answers {directory}")
    return 0


def _run_fixtures(root: Path, arguments: argparse.Namespace) -> int:
    fixtures = load_fixtures(Path(arguments.fixtures))
    if arguments.mode == "hybrid":
        outcomes = run_fixtures_hybrid(root, arguments.guardrail, fixtures).outcomes
    elif arguments.answers is None:
        return _write_fixture_tasks(root, arguments.guardrail, arguments.fixtures, fixtures)
    else:
        fixture_reviewer(root, arguments.guardrail)
        outcomes = scored_answers(fixtures, Path(arguments.answers))
    report = render_outcomes(arguments.guardrail, arguments.mode, outcomes)
    path = report_path(root, datetime.date.today(), f"{arguments.guardrail}.fixtures.{arguments.mode}.md")
    path.write_text(report, encoding="utf-8")
    print(hit_rate(outcomes).render())
    print(path)
    return 0


def lint_count(text: str) -> tuple[str, int]:
    check_id, separator, count = text.partition("=")
    if not separator or not check_id or not count.isdigit() or int(count) < 1:
        raise argparse.ArgumentTypeError(f"{text!r} is not CHECK_ID=COUNT, the count at least 1")
    return check_id, int(count)


def guardrail_findings(text: str) -> tuple[str, dict[str, int]]:
    """`GUARDRAIL=VERDICT:COUNT,...`: a guardrail's findings by verdict class; `GUARDRAIL=` when it found nothing."""
    guardrail, separator, listed = text.partition("=")
    counts: dict[str, int] = {}
    for item in filter(None, listed.split(",")):
        verdict, colon, count = item.partition(":")
        if not colon or verdict not in VERDICT_CLASSES or verdict in counts or not count.isdigit():
            verdicts = ", ".join(VERDICT_CLASSES)
            raise argparse.ArgumentTypeError(f"{text!r}: each item is VERDICT:COUNT, once each, VERDICT one of {verdicts}")
        counts[verdict] = int(count)
    if not separator or not guardrail:
        raise argparse.ArgumentTypeError(f"{text!r} is not GUARDRAIL=VERDICT:COUNT,... (GUARDRAIL= for none)")
    return guardrail, counts


def _findings_by_guardrail(pairs: list[tuple[str, dict[str, int]]]) -> dict[str, dict[str, int]]:
    by_guardrail: dict[str, dict[str, int]] = {}
    for guardrail, counts in pairs:
        if guardrail in by_guardrail:
            raise InvalidArgument(f"--findings gives {guardrail} twice; give each guardrail once, with all its reviewers' findings")
        by_guardrail[guardrail] = counts
    return by_guardrail


def _new_run_log(root: Path, arguments: argparse.Namespace) -> int:
    """The run's log, at the time `start-run` recorded; its reviewers are counted from then unless `--since` says otherwise.
    Logging ends the run, so a second log of it is refused."""
    start_path = run_start_path(root)
    started_at = recorded_run_start(start_path)
    measurement = _measure(root, argparse.Namespace(**vars(arguments) | {"since": arguments.since or started_at}))
    findings = dict(arguments.lint_finding)
    path = write_run_log(
        root,
        arguments.base,
        arguments.mode,
        findings,
        costs.NOT_MEASURED if measurement is None else measurement.cost,
        started_at,
        head=arguments.head,
        since_reviewed_head=arguments.since_reviewed_head,
        time=None if measurement is None else measurement.time,
        guardrail_findings=_findings_by_guardrail(arguments.findings),
    )
    end_run(start_path)
    print(path.relative_to(root))
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine-review", description=__doc__)
    parser.add_argument("--root", default=".", help="the repository to review (default: the one holding the current directory)")
    commands = parser.add_subparsers(dest="command", required=True)
    scope = commands.add_parser("scope", help="list the changed files and the guardrails they select")
    _range_arguments(scope)
    _since_reviewed_head_argument(scope)
    context = commands.add_parser(
        "write-context",
        help="ask the standard module closed-question guardrails of the changed records, then write the review context "
        "every reviewer reads first",
    )
    context.add_argument("--session-id", help="record what is owed to a review agent as a run this session owes")
    _range_arguments(context)
    _since_reviewed_head_argument(context)
    _range_arguments(commands.add_parser("gate", help="before a merge: refuse any mark not covered by a statement its member signed"))
    reviewers = commands.add_parser("write-reviewers", help="write the selected guardrails' agent definitions and the review-battery skill")
    reviewers.add_argument("--check", action="store_true", help="write nothing; fail if any file is out of date or stale")
    blind = commands.add_parser(
        "explain-back", help="write a blind-reading guardrail's task (only the reviewed diff) and print each reader's launch line"
    )
    blind.add_argument("--guardrail", default="explain-back", help="the blind-reading guardrail (default: explain-back)")
    _range_arguments(blind)
    _since_reviewed_head_argument(blind)
    hybrid = commands.add_parser("run-hybrid", help="run the hybrid guardrails of the selected guardrails and write their report")
    hybrid.add_argument("--description", help="the draft pull request description's path, for guardrails that read it")
    hybrid.add_argument("--guardrails", help="comma-separated guardrail slugs (default: every selected one with a hybrid guardrail)")
    _range_arguments(hybrid)
    _since_reviewed_head_argument(hybrid)
    questions = commands.add_parser(
        "closed-questions",
        help="run a standard module's closed-question guardrails on records: the service where permitted, review agents otherwise",
    )
    questions.add_argument("--provider", required=True, help="the standard module's closed-question provider, by its slug")
    questions.add_argument("--session-id", help="record what is owed to a review agent as a run this session owes")
    questions.add_argument("files", nargs="+", help="the records to check")
    comparison = commands.add_parser("compare", help="set a hybrid report beside the agentic findings, or beside a fix commit")
    comparison.add_argument("hybrid_report", help="a run-hybrid report (JSON)")
    against = comparison.add_mutually_exclusive_group(required=True)
    against.add_argument(
        "--agentic", help="a JSON list of the agentic findings on the same diff: {guardrail, path, line?, section?, verdict, note?}"
    )
    against.add_argument("--fix-commit", help="the commit that fixed a past battery's findings on the same diff")
    comparison.add_argument("--include-advisory", action="store_true", help="count advisory hybrid findings too")
    evaluate = commands.add_parser("evaluate", help="score today's hybrid guardrails on a past change against its reference, and log it")
    evaluate.add_argument("reference", help="a reference JSON: {name, base, head, description?, places: [...]}")
    evaluate.add_argument("--label", required=True, help="what this evaluation tests, for the experiments log")
    evaluate.add_argument("--guardrails", help="comma-separated guardrail slugs (default: every selected one with a hybrid guardrail)")
    evaluate.add_argument("--report", help="also write the run's JSON report here")
    fixtures = commands.add_parser(
        "run-fixtures", help="give a guardrail its fixtures and report its hit rate; agentic mode first prints each reviewer's launch line"
    )
    fixtures.add_argument("--guardrail", required=True, help="the guardrail's slug")
    fixtures.add_argument("--fixtures", required=True, help="the directory of fixtures (description.md, change.diff, expected.yaml each)")
    fixtures.add_argument(
        "--mode", choices=("agentic", "hybrid"), default="agentic", help="its reviewer as a subagent (default), or its hybrid guardrail"
    )
    fixtures.add_argument("--answers", help="agentic: the directory of saved answers to score, as the first run printed")
    commands.add_parser(
        "start-run", help="record that a battery run begins now; its run log's ran_at, and where its reviewers are counted from"
    )
    log = commands.add_parser(
        "new-run-log", help="write the run log of the battery `start-run` began, at the time it recorded; prints its path"
    )
    log.add_argument("--mode", help="the run's battery mode (default: default_mode in .engine-review.yaml)")
    log.add_argument(
        "--base", default=None, help="the branch the change merges into (default: `base` in .engine-review.yaml on the default branch)"
    )
    log.add_argument("--lint-finding", type=lint_count, action="append", default=[], help="CHECK_ID=COUNT found before fixes; repeat")
    _findings_argument(log, "required for each")
    log.add_argument("--head", default=WORKING_TREE, help=f"the revision reviewed, or {WORKING_TREE} (default) for the files on disk")
    _since_reviewed_head_argument(log)
    _measurement_arguments(log)
    cost = commands.add_parser("report-costs", help="tokens and time of a session's reviewers, from the harness's transcripts")
    _measurement_arguments(cost)
    _range_arguments(cost)
    _since_reviewed_head_argument(cost)
    cost.add_argument("--all-agents", action="store_true", help="include agents that are not reviewers")
    classifying = commands.add_parser(
        "classify-turns", help="what each reviewer turn of a session was spent on, by class, overall and per guardrail"
    )
    _measurement_arguments(classifying)
    classifying.add_argument(
        "--inside",
        action="append",
        metavar="CLASS",
        choices=list(turn_classes.class_parents()),
        help="list the commonest turns inside this class of registry:turn-classes (repeatable; `other` when not given)",
    )
    _range_arguments(classifying)
    _since_reviewed_head_argument(classifying)
    backfilling = commands.add_parser(
        "backfill-run-log",
        help="write the cost and time of a run logged before run logs recorded them, beside its log",
        description="Counts every reviewer started since the branch's previous run log, at most six hours before this one, "
        "whose transcript names the reviewed root. A reviewer launched before the guard: tag is known by its description "
        "naming a guardrail the log says ran.",
    )
    backfilling.add_argument("run_log", help="the run log, in guard-log/")
    backfilling.add_argument("--session", required=True, help="the session whose reviewers ran the battery")
    backfilling.add_argument("--member-uuid", help="the member running it, whose own opt-in applies (default: the group's setting)")
    backfilling.add_argument(
        "--reviewed-root", help="the repository's root as the transcripts name it, such as a worktree since removed (default: --root)"
    )
    backfilling.add_argument(
        "--since",
        type=offset_time,
        help="an ISO time with a UTC offset; count only agents started at or after it (default: the branch's previous run "
        "log, at most six hours before)",
    )
    backfilling.add_argument(
        "--reviewed-since",
        help="the commit the run's reviewed diff started from; with --reviewed-head, also record what each reviewer read and "
        "its turns by class (a past run's own range, so not --base or --since-reviewed-head, which read the branch as it is now)",
    )
    backfilling.add_argument("--reviewed-head", help="the commit the run reviewed; given with --reviewed-since")
    _findings_argument(backfilling, "counted from each reviewer's report; give all or none")
    trends = commands.add_parser(
        "cost-trends",
        help="per domain, across run logs: what guardrails and rework add to the first pass, cost against change size, and turns "
        "per guardrail and class",
    )
    trends.add_argument("repositories", nargs="+", help="each repository whose guard-log/ to read")
    trends.add_argument("--graph", help="also write a small SVG graph here")
    return parser


def _findings_argument(command: argparse.ArgumentParser, which: str) -> None:
    command.add_argument(
        "--findings",
        type=guardrail_findings,
        action="append",
        default=[],
        help=f"GUARDRAIL=VERDICT:COUNT,... for each guardrail that ran ({which}): all its reviewers' findings by verdict class "
        "(GUARDRAIL= for none); repeat",
    )


def _measurement_arguments(command: argparse.ArgumentParser) -> None:
    """What `report-costs` and `new-run-log` read the reviewers' cost and time from."""
    command.add_argument("--member-uuid", help="the member running the battery, whose own opt-in applies (default: the group's setting)")
    command.add_argument("--session", help="the session ID (default: the most recent)")
    command.add_argument(
        "--since",
        type=offset_time,
        help="an ISO time with a UTC offset; count only agents started at or after it (new-run-log's default: the run's start)",
    )
    command.add_argument("--hybrid-report", help="a run-hybrid report (JSON) whose closed-question service cost to add")
    command.add_argument("--phases", action="store_true", help="add cost.phases (first pass, guardrails, rework) and cost.domain")
    command.add_argument("--first-pass-from", type=offset_time, help="with --phases: when the work began (default: the session's start)")
    command.add_argument(
        "--guardrails-from", type=offset_time, help="with --phases: when the guardrails began (default: the first reviewer)"
    )
    command.add_argument(
        "--rework-from", type=offset_time, help="with --phases: when rework began (default: the first wave of reviewers finished)"
    )
    command.add_argument("--until", type=offset_time, help="with --phases: when the work ended (default: the session's last request)")


def _range_arguments(command: argparse.ArgumentParser) -> None:
    command.add_argument(
        "--base", default=None, help="the branch the change merges into (default: `base` in .engine-review.yaml on the default branch)"
    )
    command.add_argument("--head", default=WORKING_TREE, help=f"the revision to review, or {WORKING_TREE} (default) for the files on disk")


def _since_reviewed_head_argument(command: argparse.ArgumentParser) -> None:
    command.add_argument(
        "--since-reviewed-head",
        help="on a re-run after fixes: the head the battery last reviewed (`reviewed_head` in its run log); "
        "review only what changed after it",
    )


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        if arguments.command == "cost-trends":  # reads the repositories it is given, not the one it runs in
            return _cost_trends(arguments)
        root = repository_root(Path(arguments.root))
        if arguments.command == "scope":
            return _print_scope(root, arguments.base, arguments.head, arguments.since_reviewed_head)
        if arguments.command == "write-context":
            return _write_context(root, arguments.base, arguments.head, arguments.session_id, arguments.since_reviewed_head)
        if arguments.command == "gate":
            return _gate(root, arguments.base, arguments.head)
        if arguments.command == "explain-back":
            return _explain_back(root, arguments.base, arguments.head, arguments.guardrail, arguments.since_reviewed_head)
        if arguments.command == "report-costs":
            return _report_costs(root, arguments)
        if arguments.command == "run-hybrid":
            return _run_hybrid(root, arguments)
        if arguments.command == "closed-questions":
            return _closed_questions(root, arguments)
        if arguments.command == "compare":
            return _compare(root, arguments)
        if arguments.command == "evaluate":
            return _evaluate(root, arguments)
        if arguments.command == "run-fixtures":
            return _run_fixtures(root, arguments)
        if arguments.command == "start-run":
            return _start_run(root)
        if arguments.command == "new-run-log":
            return _new_run_log(root, arguments)
        if arguments.command == "classify-turns":
            return _classify_turns(root, arguments)
        if arguments.command == "backfill-run-log":
            return _backfill_run_log(root, arguments)
        return _write_reviewers(root, arguments.check)
    except KernelError as error:
        print(f"engine-review: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
