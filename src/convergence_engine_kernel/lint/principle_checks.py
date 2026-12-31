"""Pure checks on principles and what rests on them
(decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them).

A Decision names the principles that ground it (`principles`), and the principles it sets aside (`principles_set_aside`); a
tension names exactly two principles. Where `decisions_require_principles` is set, a Decision without `principles` fails;
elsewhere one notice counts them. A Decision that sets a principle aside with no tension document naming both, and a document
resting on a principle that has ended, are notices: a re-check list, not a fault. A principle or tension stands alone in a
principles standard module, and a tension's module requires the principles it names
(decision:2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names).
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.standings import ENDED_STANDINGS

DECISION_KIND = "decision"
PRINCIPLE_KIND = "principle"
TENSION_KIND = "tension"
PRINCIPLES_FIELD = "principles"
PRINCIPLES_SET_ASIDE_FIELD = "principles_set_aside"
# What a principles standard module may hold beside principles and tensions: the Decisions that admit them.
PRINCIPLES_MODULE_KINDS = frozenset({PRINCIPLE_KIND, TENSION_KIND, DECISION_KIND})


@dataclass(frozen=True)
class HeldModule:
    """A standard module the repository holds, as the principle checks need it: its manifest's path, its slug and the
    slugs of the standard modules it requires directly."""

    manifest_path: str
    module_slug: str
    required_slugs: frozenset[str]


def _named(summary: DocumentSummary, field_name: str) -> list[str]:
    return [reference.document_uuid for reference in summary.references if reference.field == field_name]


def check_decision_principles(local: Iterable[DocumentSummary], required: bool, registry_path: str) -> list[Finding]:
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


def check_principle_placement(
    local: Iterable[DocumentSummary], is_kernel: bool, is_inside_a_module: Callable[[str], bool]
) -> list[Finding]:
    """PRINCIPLE_PLACEMENT. The kernel defines the principle and tension kinds and holds no document of either; and a principle a
    document inside one of the repository's standard modules rests on lives in a standard module, never at the repository's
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
        summary.document_uuid: summary for summary in local if summary.kind_name == PRINCIPLE_KIND and not is_inside_a_module(summary.path)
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


def check_tension_pairs(local: Iterable[DocumentSummary]) -> list[Finding]:
    """A tension names exactly two different principles."""
    return [
        Finding("TENSION_PAIR", summary.path, "a tension names exactly two different principles, under principles")
        for summary in local
        if summary.kind_name == TENSION_KIND and len(set(_named(summary, PRINCIPLES_FIELD))) != 2
    ]


def _declared_pairs(documents: Iterable[DocumentSummary]) -> frozenset[frozenset[str]]:
    return frozenset(
        frozenset(_named(summary, PRINCIPLES_FIELD))
        for summary in documents
        if summary.kind_name == TENSION_KIND and len(set(_named(summary, PRINCIPLES_FIELD))) == 2
    )


def check_undeclared_tensions(local: Iterable[DocumentSummary], known: Iterable[DocumentSummary]) -> list[Finding]:
    """Each pair of a principle a document sets aside and a principle it rests on, with no tension document naming both."""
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
                            f"principle {leader} leads over {set_aside} here, and no tension document names the two",
                        )
                    )
    return findings


def check_ended_principles(local: Iterable[DocumentSummary], by_uuid: Mapping[str, DocumentSummary]) -> list[Finding]:
    """Each document resting on a principle that is retired or superseded: something to re-check."""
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


def check_principles_stand_alone(
    local: Iterable[DocumentSummary], module_root_of: Callable[[str], str | None], held: Mapping[str, HeldModule]
) -> list[Finding]:
    """PRINCIPLES_STAND_ALONE. A standard module the repository holds that holds a principle or a tension holds exactly one
    of them, and beside it only the Decisions that admit it."""
    by_root: dict[str, list[DocumentSummary]] = {}
    for summary in local:
        root = module_root_of(summary.path)
        if root is not None:
            by_root.setdefault(root, []).append(summary)
    findings = []
    for root, summaries in sorted(by_root.items()):
        if not any(summary.kind_name in (PRINCIPLE_KIND, TENSION_KIND) for summary in summaries):
            continue
        module = held.get(root)
        where = module.manifest_path if module else root
        others = sorted(f"{summary.cited_as}:{summary.slug}" for summary in summaries if summary.kind_name not in PRINCIPLES_MODULE_KINDS)
        if others:
            findings.append(
                Finding(
                    "PRINCIPLES_STAND_ALONE",
                    where,
                    f"it holds principles or tensions and also {', '.join(others)}; a principle or tension stands alone in a"
                    " principles standard module, which holds only principles, tensions and the Decisions that admit them",
                )
            )
        held_together = sorted(
            f"{summary.cited_as}:{summary.slug}" for summary in summaries if summary.kind_name in (PRINCIPLE_KIND, TENSION_KIND)
        )
        if len(held_together) > 1:
            findings.append(
                Finding(
                    "PRINCIPLES_STAND_ALONE",
                    where,
                    f"it holds {', '.join(held_together)}; a principles standard module holds one principle or one tension, so"
                    " each is selected, required and released on its own",
                )
            )
    return findings


def check_tension_requirements(
    local: Iterable[DocumentSummary],
    installed: Iterable[DocumentSummary],
    module_root_of: Callable[[str], str | None],
    held: Mapping[str, HeldModule],
) -> list[Finding]:
    """TENSION_REQUIRES. Each principle a tension in a held standard module names is defined in that module or in a standard
    module it requires directly; never at the repository's home."""
    local = list(local)
    local_principles = {summary.document_uuid: summary for summary in local if summary.kind_name == PRINCIPLE_KIND}
    installed_principles = {summary.document_uuid: summary for summary in installed if summary.kind_name == PRINCIPLE_KIND}
    slug_of_root = {root: module.module_slug for root, module in held.items()}
    findings = []
    for tension in local:
        root = module_root_of(tension.path) if tension.kind_name == TENSION_KIND else None
        if root is None or root not in held:
            continue
        module = held[root]
        for principle_uuid in sorted(set(_named(tension, PRINCIPLES_FIELD))):
            if principle_uuid in local_principles:
                principle = local_principles[principle_uuid]
                defining_root = module_root_of(principle.path)
                if defining_root == root:
                    continue
                defining_slug = slug_of_root.get(defining_root) if defining_root is not None else None
                if defining_root is None:
                    problem = f"principle:{principle.slug} is defined at the repository's home, outside any standard module"
                elif defining_slug is None or defining_slug in module.required_slugs:
                    continue
                else:
                    problem = f"principle:{principle.slug} is defined in {defining_slug}, which {module.module_slug} does not require"
            elif principle_uuid in installed_principles:
                principle = installed_principles[principle_uuid]
                defining_slug = principle.selected_module_slug
                if defining_slug is None or defining_slug in module.required_slugs:
                    continue
                problem = f"principle:{principle.slug} is defined in {defining_slug}, which {module.module_slug} does not require"
            else:
                continue
            findings.append(
                Finding(
                    "TENSION_REQUIRES",
                    tension.path,
                    f"{problem}; a tension's standard module defines or requires directly every principle the tension names",
                )
            )
    return findings
