"""Overriding a kernel term in an engine's own terms registry (TERM_OVERRIDABLE), and the overridden phrase reported
where it appears, naming the replacement (TERM_OVERRIDE, a warning by default)."""

from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.runner import lint_every_scope
from convergence_engine_kernel.lint.term_checks import (
    TermOverride,
    check_overridden_phrases,
    check_overrides,
    declared_overrides,
    overridable_terms,
)
from tests.conftest import fixed_uuid

KERNEL_TERMS = """| Term | Meaning | Overridable |
| --- | --- | --- |
| `the-individual` | A person | yes |
| `member` | One served | no |
"""


def own_terms(*rows: str) -> str:
    return "| Term | Meaning | Overrides |\n| --- | --- | --- |\n" + "".join(row + "\n" for row in rows)


class TestPure:
    def test_reads_which_kernel_terms_are_overridable(self) -> None:
        assert overridable_terms(KERNEL_TERMS) == {"the-individual": True, "member": False}

    def test_reads_only_rows_that_override(self) -> None:
        body = own_terms("| `the-professional` | The person served | `the-individual` |", "| `posting` | A job posting | |")
        assert declared_overrides(body) == [TermOverride("the-professional", "the-individual")]

    def test_an_overridable_term_holds(self) -> None:
        override = TermOverride("the-professional", "the-individual")
        assert check_overrides("t.md", [override], overridable_terms(KERNEL_TERMS)) == ([], [override])

    @pytest.mark.parametrize(
        ("overrides", "expected"),
        [
            ([TermOverride("the-person", "member")], "which the kernel does not let an engine override"),
            ([TermOverride("the-person", "no-such-term")], "which is no kernel term"),
            ([TermOverride("a", "the-individual"), TermOverride("b", "the-individual")], "overridden by more than one row"),
        ],
    )
    def test_an_override_that_does_not_hold_is_refused(self, overrides: list[TermOverride], expected: str) -> None:
        findings, holding = check_overrides("t.md", overrides, overridable_terms(KERNEL_TERMS))
        assert [finding.check_id for finding in findings] == ["TERM_OVERRIDABLE"] and expected in findings[0].message
        assert len(holding) == len(overrides) - 1

    def test_the_phrase_is_reported_with_its_replacement(self) -> None:
        text = "Ask the individual.\nNothing here.\nThe Individual decides.\nthe-individual is a term ID.\n"
        findings = check_overridden_phrases("a.md", text, [TermOverride("the-professional", "the-individual")])
        assert [finding.path for finding in findings] == ["a.md:1", "a.md:3"]
        assert 'say "the professional"' in findings[0].message

    def test_another_override_reports_its_own_phrase(self) -> None:
        findings = check_overridden_phrases("a.md", "the person\n", [TermOverride("the-person", "the-individual")])
        assert findings == []


def write_terms(root: Path, body: str) -> None:
    (root / "registries" / "terms.md").write_text(
        f'---\nregistry_uuid: {fixed_uuid(801, 4)}\nregistry_slug: terms\ntitle: "Engine Terms"\ndocument_schema_version: 2\nstanding: active\n---\n\n'  # noqa: E501
        f"# Engine Terms\n\nThe engine's own terms (`decision:2026-11-26-document-kinds-are-extended-by-declaration`).\n\n{body}"
    )
    index = root / "registries" / "registry.md"
    text = index.read_text(encoding="utf-8")
    if "`registry:terms`" not in text:
        index.write_text(text.rstrip("\n") + "\n| `registry:terms` | Engine Terms |\n")


def test_an_engine_override_warns_where_the_phrase_appears(engine_repository: Path) -> None:
    write_terms(engine_repository, own_terms("| `the-professional` | The person served | `the-individual` |"))
    (engine_repository / "guidelines" / "notes.md").write_text("Ask the individual first.\n")
    found = lint_every_scope(engine_repository, "HEAD", all_titles=True)
    overrides = [(finding.check_id, finding.path, severity) for finding, severity in found if finding.check_id.startswith("TERM")]
    assert ("TERM_OVERRIDE", "guidelines/notes.md:1", "warning") in overrides
    assert {check_id for check_id, _, _ in overrides} == {"TERM_OVERRIDE"}
    assert {severity for _, _, severity in overrides} == {"warning"}
    assert not any(path.startswith("registries/terms.md") for _, path, _ in overrides)


def test_overriding_a_term_that_may_not_be_overridden_blocks(engine_repository: Path) -> None:
    write_terms(engine_repository, own_terms("| `the-person` | One served | `member` |"))
    found = [(finding.check_id, severity) for finding, severity in lint_every_scope(engine_repository, "HEAD", all_titles=True)]
    assert ("TERM_OVERRIDABLE", "blocking") in found


def test_the_warning_may_be_made_blocking(engine_repository: Path) -> None:
    config = engine_repository / ".engine-lint.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace("checks:\n", "checks:\n  TERM_OVERRIDE: blocking\n", 1))
    assert read_config(engine_repository, kernel_kinds()).severities["TERM_OVERRIDE"] == "blocking"


def test_the_kernel_overrides_nothing() -> None:
    root = Path(__file__).parent.parent
    assert not [finding for finding, _ in lint_every_scope(root, "HEAD", all_titles=False) if finding.check_id.startswith("TERM")]
