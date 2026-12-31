"""Entry shell for engine-lint: the kernel's check provider API, version 1 (the kernel's artifact-types/registry.md § Module Manifest)."""

from pathlib import Path

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.errors import UseCaseUnreadableError
from use_case_checks.services.check_use_case import check_use_case_file


def check_documents(root: str, module_root: str, document_paths: list[str]) -> list[tuple[str, str, str]]:
    """Every rule-based finding on each use case; a file that cannot be read as one fails USE_CASE_PARTS."""
    findings: list[tuple[str, str, str]] = []
    for relative in document_paths:
        try:
            found = check_use_case_file(Path(root) / relative)
        except UseCaseUnreadableError as error:
            findings.append((str(CheckCode.PARTS), relative, f"cannot be read as a use case: {error}"))
            continue
        findings.extend((str(finding.check), relative, f"{finding.at}: {finding.reason}") for finding in found)
    return findings
