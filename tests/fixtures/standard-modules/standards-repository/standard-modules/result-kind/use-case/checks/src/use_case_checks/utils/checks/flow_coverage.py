"""USE_CASE_FLOW_COVERAGE: every flow covered by an acceptance criterion; every Covers entry names a flow."""

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Finding, UseCase
from use_case_checks.domain.vocabulary import ACCEPTANCE_CRITERIA, COVERS, MAIN, MAIN_FLOW


def check_flow_coverage(use_case: UseCase) -> list[Finding]:
    flows = ([MAIN] if use_case.part(MAIN_FLOW) else []) + [flow.identifier for flow in use_case.flows if flow.identifier]
    findings: list[Finding] = []
    covered: set[str] = set()
    for criterion in use_case.entries(ACCEPTANCE_CRITERIA):
        for entry in (entry.strip() for value in criterion.values_of(COVERS) for entry in value.split(",")):
            covered.add(entry)
            if entry not in flows:
                findings.append(Finding(CheckCode.FLOW_COVERAGE, criterion.name, f"Covers names `{entry}`, which is no flow"))
    findings.extend(
        Finding(CheckCode.FLOW_COVERAGE, flow, "is covered by no acceptance criterion") for flow in flows if flow not in covered
    )
    return findings
