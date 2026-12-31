"""engine-measure: record the measures a session observes, and report all eight.

`record` appends one event to the main checkout's ignored measures log; `report` computes the measures from those
events, the run logs, the git history and the context tool's call logs. Each measure is taken only when the member has
turned its switch on (`advanced.measurement` in the group's configuration, `registry:measures`). Nothing leaves the
machine.
"""

import argparse
import datetime
import sys
from pathlib import Path

from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.measures import events, report, sources, switches
from convergence_engine_kernel.review.git import git, main_checkout, repository_root

EXIT_ERROR = 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine-measure", description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=".", help="the repository (default: the current directory)")
    parser.add_argument("--member-uuid", help="the member whose switches apply (default: the group's own settings)")
    commands = parser.add_subparsers(dest="command", required=True)
    document = commands.add_parser("record", help="record one observed event")
    document.add_argument("--session", help="the session's ID, when known, to count requests per session")
    kinds = document.add_subparsers(dest="event", required=True)
    intake = kinds.add_parser("intake", help="the session's intake attestation (measure 1)")
    intake.add_argument("--attested", required=True, choices=sorted(events.RECORDED_EVENTS["intake"]["attested"] or ()))
    intake.add_argument("--reminded-by", help="the guardrail that had to prompt the attestation, when one did")
    request = kinds.add_parser("request", help="one separate request and what became of it (measure 2)")
    request.add_argument("--outcome", required=True, choices=sorted(events.RECORDED_EVENTS["request"]["outcome"] or ()))
    request.add_argument(
        "--flagged-at", choices=sorted(events.RECORDED_EVENTS["request"]["flagged_at"] or ()), help="for a deferral or decline"
    )
    question = kinds.add_parser("question", help="a question put to a person that a standard already answered (measure 3)")
    question.add_argument("--answered-by", required=True, help="the standard that answered it, as kind:slug")
    readers = kinds.add_parser("blind-readers", help="whether the two blind readers agreed (measure 6)")
    readers.add_argument("--agreed", required=True, choices=sorted(events.RECORDED_EVENTS["blind-readers"]["agreed"] or ()))
    show = commands.add_parser("report", help="all eight measures")
    show.add_argument("--since", type=datetime.date.fromisoformat, help="count only what happened on or after this date (YYYY-MM-DD)")
    return parser


def _document(root: Path, arguments: argparse.Namespace) -> int:
    names = {
        "intake": ("attested", "reminded_by"),
        "request": ("outcome", "flagged_at"),
        "question": ("answered_by",),
        "blind-readers": ("agreed",),
    }
    fields = events.validated_fields(arguments.event, {name: getattr(arguments, name) for name in names[arguments.event]})
    measure = switches.MEASURE_OF_EVENT[arguments.event]
    if not _switched_on(root, [measure], arguments.member_uuid):
        print(f"not recorded: {switches.switch_key(measure)} is off")
        return 0
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    now = datetime.datetime.now(datetime.UTC)
    events.append_event(main_checkout(root), events.MeasureEvent(arguments.event, now, branch, arguments.session, fields))
    print(f"recorded {arguments.event} on {branch}")
    return 0


def _switched_on(root: Path, measures: list[str], member_uuid: str | None) -> frozenset[str]:
    found = switches.read_switches(root, measures, member_uuid)
    if found.unresolved:
        print(f"engine-measure: the group's settings were not read, so every measure is off: {found.unresolved}", file=sys.stderr)
    return found.on


def _report(root: Path, arguments: argparse.Namespace) -> int:
    main = main_checkout(root)
    on = _switched_on(root, list(report.MEASURE_TITLES), arguments.member_uuid)
    since = datetime.datetime.combine(arguments.since, datetime.time(), datetime.UTC) if arguments.since else None
    given = sources.loaded_paths(sources.worktree_roots(root))
    print(
        report.render_report(
            events.read_events(main),
            sources.run_log_summaries(root),
            sources.added_decisions(root),
            sources.standard_uses(root, given),
            since,
            on,
            sources.ask_records(root),
        ),
        end="",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        root = repository_root(Path(arguments.root))
        return _document(root, arguments) if arguments.command == "record" else _report(root, arguments)
    except KernelError as error:
        print(f"engine-measure: {error}", file=sys.stderr)
        return EXIT_ERROR
