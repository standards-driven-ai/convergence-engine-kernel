"""Lint's check of an agent definition document's own fields: what `engine-harness install` would refuse to render,
reported where the document is written (AGENT_DEFINITION; pattern:agent-definition-source)."""

from collections.abc import Callable, Iterable

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.harness.definitions import AGENT_DEFINITION_KIND, parse_agent_definition
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.findings import Finding


def check_agent_definitions(summaries: Iterable[DocumentSummary], texts: Callable[[str], str]) -> list[Finding]:
    findings = []
    for summary in summaries:
        if summary.kind_name != AGENT_DEFINITION_KIND:
            continue
        try:
            parse_agent_definition(summary.slug, texts(summary.path))
        except MalformedDocument as error:
            findings.append(Finding("AGENT_DEFINITION", summary.path, str(error)))
    return findings
