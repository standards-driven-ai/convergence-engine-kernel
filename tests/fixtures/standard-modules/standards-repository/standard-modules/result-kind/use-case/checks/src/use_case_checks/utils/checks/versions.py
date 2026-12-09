"""USE_CASE_VERSIONS: a later version's slug, and criterion numbers never reused for a different criterion."""

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Finding, SupersessionChain, UseCase
from use_case_checks.domain.vocabulary import CRITERION_PARTS

SUPERSEDES = "supersedes"
SLUG = "use_case_slug"


def check_versions(use_case: UseCase, chain: SupersessionChain) -> list[Finding]:
    if not use_case.header.superseded_uuids:
        return []
    if chain.unresolved_uuid is not None:
        return [Finding(CheckCode.VERSIONS, SUPERSEDES, f"names {chain.unresolved_uuid}, and no version beside this file has that UUID")]
    findings: list[Finding] = []
    first_slug = chain.earlier_versions[-1].header.use_case_slug
    expected_slug = f"{first_slug}-v{len(chain.earlier_versions) + 1}"
    if use_case.header.use_case_slug != expected_slug:
        findings.append(Finding(CheckCode.VERSIONS, SLUG, f"is `{use_case.header.use_case_slug}`, not `{expected_slug}`"))
    earlier_names: dict[str, set[str]] = {}
    for version in chain.earlier_versions:
        for criterion in version.entries(*CRITERION_PARTS):
            if criterion.identifier:
                earlier_names.setdefault(criterion.identifier, set()).add(criterion.short_name)
    findings.extend(
        Finding(
            CheckCode.VERSIONS,
            criterion.name,
            f"was `{', '.join(sorted(earlier_names[criterion.identifier]))}` in an earlier version; "
            "a new or changed criterion takes a number never used",
        )
        for criterion in use_case.entries(*CRITERION_PARTS)
        if criterion.identifier in earlier_names and earlier_names[criterion.identifier] != {criterion.short_name}
    )
    return findings
