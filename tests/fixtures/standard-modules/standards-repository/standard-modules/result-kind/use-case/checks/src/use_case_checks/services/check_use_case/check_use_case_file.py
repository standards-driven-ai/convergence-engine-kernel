"""Use case: check one use-case file under the definition's rule-based checks."""

from pathlib import Path

from use_case_checks.domain.errors import UseCaseUnreadableError
from use_case_checks.domain.model import Finding, SupersessionChain, UseCase
from use_case_checks.services.check_use_case.parse_use_case import parse_use_case
from use_case_checks.services.check_use_case.run_rule_based_checks import run_rule_based_checks
from use_case_checks.utils.files import read_markdown_beside, read_text
from use_case_checks.utils.supersession import resolve_supersession_chain

NO_EARLIER_VERSIONS = SupersessionChain((), None)


def check_use_case_file(path: Path) -> list[Finding]:
    """The findings for the use case at `path`; raises UseCaseUnreadableError when it cannot be read as one.

    A later version's earlier versions are the use cases beside it; a file there that is not a readable use case is
    not one of them, and a predecessor not found is reported by USE_CASE_VERSIONS.
    """
    use_case = parse_use_case(read_text(path))
    chain = NO_EARLIER_VERSIONS
    if use_case.header.superseded_uuids:
        chain = resolve_supersession_chain(use_case, _readable_use_cases(read_markdown_beside(path)))
    return run_rule_based_checks(use_case, chain)


def _readable_use_cases(texts: tuple[tuple[Path, str], ...]) -> tuple[UseCase, ...]:
    use_cases = []
    for _, text in texts:
        try:
            use_cases.append(parse_use_case(text))
        except UseCaseUnreadableError:
            continue
    return tuple(use_cases)
