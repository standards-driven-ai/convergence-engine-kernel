"""The checklist kind: closed questions asked of one subject at one named point, a standard backed by a Decision."""

from pathlib import Path

import pytest

from convergence_engine_kernel.discovery.manifest import ProvidedStandard, is_standard_path, standard_of
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.records.cli import main as record_main
from tests.conftest import check_ids, lint

BACKING_DECISION = "decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice"


def governing_checklists(root: Path) -> None:
    config = root / ".engine-lint.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace("governed_dirs:\n", "governed_dirs:\n  - checklists\n", 1))


def new_checklist(root: Path, *arguments: str) -> int:
    return record_main(["new", "--root", str(root), "checklist", "--slug", "design-intake", "--title", "Design Intake", *arguments])


def checklist_findings(root: Path) -> list[str]:
    return check_ids([finding for finding in lint(root) if finding.path.startswith("checklists/")])


class TestChecklistKind:
    def test_a_checklist_is_a_kernel_kind_with_its_three_sections(self) -> None:
        kind = kernel_kinds()["checklist"]
        assert kind.repository == "engine" and kind.homes == ("checklists/{slug}.md",)
        assert kind.sections == ("Applies To", "Items", "When an Item Fails")
        assert kind.template == "templates/records/checklist.template.md"

    def test_its_items_name_the_standards_they_check_in_the_field_a_guardrail_uses(self) -> None:
        checklist_fields = {field.name: field.field_type for field in kernel_kinds()["checklist"].fields}
        guardrail_fields = {field.name: field.field_type for field in kernel_kinds()["guardrail"].fields}
        assert checklist_fields["enforces"] == guardrail_fields["enforces"] == "references"


class TestChecklistRecords:
    def test_a_checklist_is_created_from_its_template_at_its_home(self, engine_repository: Path) -> None:
        assert new_checklist(engine_repository) == 0
        text = (engine_repository / "checklists" / "design-intake.md").read_text(encoding="utf-8")
        assert "checklist_slug: design-intake\n" in text and "scope: repository\n" in text and "# Design Intake\n" in text
        assert "## Applies To" in text and "## Items" in text and "## When an Item Fails" in text
        assert "\n#" not in text.split("---")[1]

    def test_a_checklist_is_a_standard_so_one_naming_no_decision_is_reported(self, engine_repository: Path) -> None:
        governing_checklists(engine_repository)
        assert new_checklist(engine_repository) == 0
        assert "STANDARD_BACKED" in checklist_findings(engine_repository)

    def test_a_checklist_citing_its_decision_lints_clean(self, engine_repository: Path) -> None:
        governing_checklists(engine_repository)
        assert new_checklist(engine_repository) == 0
        path = engine_repository / "checklists" / "design-intake.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("## Applies To\n\n", f"## Applies To\n\nWhy: `{BACKING_DECISION}`. ", 1), encoding="utf-8")
        assert checklist_findings(engine_repository) == []

    def test_a_checklist_without_its_failure_outcome_is_reported(self, engine_repository: Path) -> None:
        governing_checklists(engine_repository)
        assert new_checklist(engine_repository) == 0
        path = engine_repository / "checklists" / "design-intake.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.split("## When an Item Fails")[0] + f"Why: `{BACKING_DECISION}`.\n", encoding="utf-8")
        assert "SECTIONS" in checklist_findings(engine_repository)


class TestChecklistsInTheCatalog:
    def test_a_checklist_is_listed_as_a_standard(self) -> None:
        text = '---\nchecklist_uuid: 00000000-0000-4000-8000-000000000001\nchecklist_slug: design-intake\ntitle: "Design Intake"\n---\n'
        assert standard_of(text) == ProvidedStandard("checklist:design-intake", "Design Intake")

    @pytest.mark.parametrize(("path", "expected"), [("checklists/design-intake.md", True), ("checklists/notes.txt", False)])
    def test_only_markdown_directly_in_checklists_is_a_standard_path(self, path: str, expected: bool) -> None:
        assert is_standard_path(path) is expected
