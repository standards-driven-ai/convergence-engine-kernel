"""Pure checks on principles and what rests on them
(decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them).

A Decision names the principles that ground it (`principles`), and the principles it sets aside (`principles_set_aside`); a
tension names exactly two principles. Where `decisions_require_principles` is set, a Decision without `principles` fails;
elsewhere one notice counts them. A Decision that sets a principle aside with no tension record naming both, and a record
resting on a principle that has ended, are notices: a re-check list, not a fault.
"""

from collections.abc import Callable, Iterable, Mapping

from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.standings import ENDED_STANDINGS

DECISION_KIND = "decision"
PRINCIPLE_KIND = "principle"
TENSION_KIND = "tension"
PRINCIPLES_FIELD = "principles"
PRINCIPLES_SET_ASIDE_FIELD = "principles_set_aside"


def _named(summary: RecordSummary, field_name: str) -> list[str]:
    return [reference.record_uuid for reference in summary.references if reference.field == field_name]


def check_decision_principles(local: Iterable[RecordSummary], required: bool, registry_path: str) -> list[Finding]:
    """Each Decision names its principles where that is required; elsewhere one notice counts those that do not."""
    decisions = [summary for summary in local if summary.kind_name == DECISION_KIND]
    without = [summary for summary in decisions if not _named(summary, PRINCIPLES_FIELD)]
    if required:
        return [
            Finding("DECISION_PRINCIPLES", summary.path, "a Decision names the principles that ground it, under principles")
            for summary in without
        ]
    if not without:
        return []
    return [
        Finding("DECISION_PRINCIPLES", registry_path, f"{len(without)} of {len(decisions)} Decisions name no principle that grounds them")
    ]


def check_principle_placement(local: Iterable[RecordSummary], is_kernel: bool, is_inside_a_module: Callable[[str], bool]) -> list[Finding]:
    """PRINCIPLE_PLACEMENT. The kernel defines the principle and tension kinds and holds no record of either; and a principle a
    record inside one of the repository's standard modules rests on lives in a standard module, never at the repository's
    home, since a selectable standard rests on it."""
    local = list(local)
    if is_kernel:
        return [
            Finding(
                "PRINCIPLE_PLACEMENT", summary.path, f"the kernel defines the {summary.kind_name} kind and holds no {summary.kind_name}"
            )
            for summary in local
            if summary.kind_name in (PRINCIPLE_KIND, TENSION_KIND)
        ]
    at_home = {
        summary.record_uuid: summary for summary in local if summary.kind_name == PRINCIPLE_KIND and not is_inside_a_module(summary.path)
    }
    resting: dict[str, list[str]] = {}
    for summary in local:
        if not is_inside_a_module(summary.path):
            continue
        for field_name in (PRINCIPLES_FIELD, PRINCIPLES_SET_ASIDE_FIELD):
            for principle_uuid in _named(summary, field_name):
                if principle_uuid in at_home:
                    resting.setdefault(principle_uuid, []).append(f"{summary.cited_as}:{summary.slug}")
    return [
        Finding(
            "PRINCIPLE_PLACEMENT",
            at_home[principle_uuid].path,
            f"{', '.join(sorted(set(citing)))} inside a standard module rests on it, so it lives in a principles standard module, not at"
            " the repository's home",
        )
        for principle_uuid, citing in sorted(resting.items(), key=lambda item: at_home[item[0]].path)
    ]


def check_tension_pairs(local: Iterable[RecordSummary]) -> list[Finding]:
    """A tension names exactly two different principles."""
    return [
        Finding("TENSION_PAIR", summary.path, "a tension names exactly two different principles, under principles")
        for summary in local
        if summary.kind_name == TENSION_KIND and len(set(_named(summary, PRINCIPLES_FIELD))) != 2
    ]


def _declared_pairs(records: Iterable[RecordSummary]) -> frozenset[frozenset[str]]:
    return frozenset(
        frozenset(_named(summary, PRINCIPLES_FIELD))
        for summary in records
        if summary.kind_name == TENSION_KIND and len(set(_named(summary, PRINCIPLES_FIELD))) == 2
    )


def check_undeclared_tensions(local: Iterable[RecordSummary], known: Iterable[RecordSummary]) -> list[Finding]:
    """Each pair of a principle a record sets aside and a principle it rests on, with no tension record naming both."""
    local = list(local)
    declared = _declared_pairs([*local, *known])
    findings = []
    for summary in local:
        set_aside_principles = _named(summary, PRINCIPLES_SET_ASIDE_FIELD)
        if not set_aside_principles:
            continue
        leading = _named(summary, PRINCIPLES_FIELD)
        if not leading:
            findings.append(
                Finding(
                    "TENSION_UNDECLARED", summary.path, "it names principles it sets aside, but no principle that leads, under principles"
                )
            )
        for set_aside in set_aside_principles:
            for leader in leading:
                if leader != set_aside and frozenset({leader, set_aside}) not in declared:
                    findings.append(
                        Finding(
                            "TENSION_UNDECLARED",
                            summary.path,
                            f"principle {leader} leads over {set_aside} here, and no tension record names the two",
                        )
                    )
    return findings


def check_ended_principles(local: Iterable[RecordSummary], by_uuid: Mapping[str, RecordSummary]) -> list[Finding]:
    """Each record resting on a principle that is retired or superseded: something to re-check."""
    findings = []
    for summary in local:
        for principle_uuid in _named(summary, PRINCIPLES_FIELD):
            principle = by_uuid.get(principle_uuid)
            if principle is not None and principle.standing in ENDED_STANDINGS:
                findings.append(
                    Finding(
                        "PRINCIPLE_ENDED",
                        summary.path,
                        f"it rests on principle:{principle.slug}, which is {principle.standing}; re-check it",
                    )
                )
    return findings
