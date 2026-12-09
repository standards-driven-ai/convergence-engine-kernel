"""Composed: every rule-based check, in the definition's order, on one parsed use case."""

from use_case_checks.domain.model import Finding, SupersessionChain, UseCase
from use_case_checks.utils.checks.constraints import check_constraints
from use_case_checks.utils.checks.criterion_form import check_criterion_form
from use_case_checks.utils.checks.deferrals import check_deferrals
from use_case_checks.utils.checks.flow_coverage import check_flow_coverage
from use_case_checks.utils.checks.flow_links import check_flow_links
from use_case_checks.utils.checks.identifiers import check_identifiers
from use_case_checks.utils.checks.open_questions import check_open_questions
from use_case_checks.utils.checks.parts import check_parts
from use_case_checks.utils.checks.sources import check_sources
from use_case_checks.utils.checks.versions import check_versions


def run_rule_based_checks(use_case: UseCase, chain: SupersessionChain) -> list[Finding]:
    return [
        *check_parts(use_case),
        *check_identifiers(use_case),
        *check_flow_links(use_case),
        *check_criterion_form(use_case),
        *check_flow_coverage(use_case),
        *check_sources(use_case),
        *check_constraints(use_case),
        *check_deferrals(use_case),
        *check_open_questions(use_case),
        *check_versions(use_case, chain),
    ]
