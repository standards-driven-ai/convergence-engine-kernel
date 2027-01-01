"""STANDARD_BACKED, STORED_STANDING and CONFIGURATION_DESCRIBED: a standard names its Decision, stores no draft standing (it is
draft until a Decision backing it is ratified), and every configuration key is described."""

import re
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import LocatedDocument, kernel_kinds, referenceable_uuid_versions
from convergence_engine_kernel.friction_notices import states_friction_without_risk
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.lint import config as lint_config
from convergence_engine_kernel.lint.checks import DocumentReference, DocumentSummary, Vocabularies, check_document
from convergence_engine_kernel.lint.configuration_checks import (
    CONFIGURATION_KEYS_REGISTRY,
    check_configuration_described,
    check_registry_descriptions,
    parse_key_descriptions,
)
from convergence_engine_kernel.lint.findings import CHECK_IDS, FAIL_CLOSED_CHECK_IDS
from convergence_engine_kernel.lint.repository_checks import check_standards_backed, check_stored_standing
from convergence_engine_kernel.machine_settings import MACHINE_SETTINGS_KEYS
from convergence_engine_kernel.modules import selection
from convergence_engine_kernel.review import config as review_config
from convergence_engine_kernel.standings import living_standing, part_standings
from convergence_engine_kernel.stop_guard import conditions as stop_guard_conditions
from tests.conftest import check_ids, fixed_uuid

DECISION_REFERENCE = DocumentReference("cites_decisions", "decision", "00000000-0000-4000-8000-000000000001", "A ruling")
GOVERNING_REFERENCE = DocumentReference("governed_by", "decision", "00000000-0000-4000-8000-000000000001", "A ruling")


def summary(path: str, kind_name: str, references: tuple[DocumentReference, ...] = ()) -> DocumentSummary:
    return DocumentSummary(path=path, kind_name=kind_name, cited_as=kind_name, slug="s", document_uuid="u", references=references)


class TestStandardsBacked:
    def test_a_guideline_naming_no_decision_is_flagged(self) -> None:
        findings = check_standards_backed([summary("guidelines/g.md", "guideline")], {"guidelines/g.md": "# G\n"}, [])
        assert [(finding.check_id, finding.path) for finding in findings] == [("STANDARD_BACKED", "guidelines/g.md")]

    @pytest.mark.parametrize(
        ("references", "text"),
        [
            ((GOVERNING_REFERENCE,), "# G\n"),
            ((DECISION_REFERENCE,), "# G\n"),
            ((), "# G\n\nWhy: `decision:2026-12-06-a-ruling`.\n"),
        ],
        ids=["governed_by", "another header field, such as a checklist's cites_decisions", "cited in the text"],
    )
    def test_a_guideline_naming_a_decision_passes(self, references: tuple[DocumentReference, ...], text: str) -> None:
        assert check_standards_backed([summary("guidelines/g.md", "guideline", references)], {"guidelines/g.md": text}, []) == []

    def test_a_vocabulary_registry_is_a_standard_and_an_index_is_not(self) -> None:
        local = [summary("registries/v.md", "registry"), summary("registries/registry.md", "registry")]
        texts = {"registries/v.md": "# V\n", "registries/registry.md": "# Index\n"}
        findings = check_standards_backed(local, texts, ["registries/registry.md"])
        assert [finding.path for finding in findings] == ["registries/v.md"]

    def test_a_citation_of_another_kind_does_not_back_a_standard(self) -> None:
        text = "# G\n\nSee `backlog:an-item` and decision:unquoted.\n"
        assert len(check_standards_backed([summary("guidelines/g.md", "guideline")], {"guidelines/g.md": text}, [])) == 1

    def test_other_kinds_are_not_standards(self) -> None:
        assert check_standards_backed([summary("backlog/b.md", "backlog_item"), summary("decisions/d.md", "decision")], {}, []) == []


def backing(part: str | None) -> DocumentReference:
    return DocumentReference("governed_by", "decision", "00000000-0000-4000-8000-000000000001", "A ruling", backs_section=part)


PARTED = "# G\n\n## Rules\n\nOne.\n\n### Detail\n\nTwo.\n\n## Exceptions\n\nThree.\n"


class TestPartsBacked:
    def findings(self, *references: DocumentReference) -> list[str]:
        found = check_standards_backed([summary("guidelines/g.md", "guideline", references)], {"guidelines/g.md": PARTED}, [])
        return [finding.message for finding in found]

    def test_a_decision_backing_the_whole_standard_backs_every_part(self) -> None:
        assert self.findings(backing(None), backing("Exceptions")) == []

    def test_with_only_part_backing_every_top_level_part_is_named(self) -> None:
        assert self.findings(backing("Rules"), backing("Exceptions")) == []
        [message] = self.findings(backing("Rules"))
        assert "§ Exceptions" in message and "§ Rules" not in message  # § Detail takes § Rules' backing

    def test_a_part_that_is_not_a_heading_is_refused(self) -> None:
        [message] = self.findings(backing(None), backing("Nowhere"))
        assert "Nowhere" in message

    def test_each_named_part_is_in_force_once_one_of_its_decisions_is_ratified(self) -> None:
        assert part_standings("active", {"Rules": [True], "Exceptions": [False], "Both": [False, True]}) == {
            "Rules": "active",
            "Exceptions": "draft",
            "Both": "active",
        }
        assert part_standings("retired", {"Rules": [False]}) == {"Rules": "retired"}


def standard(kind_name: str, standing: str, path: str = "guidelines/g.md") -> DocumentSummary:
    return DocumentSummary(path=path, kind_name=kind_name, cited_as=kind_name, slug="g", document_uuid="u", standing=standing)


class TestStoredStanding:
    @pytest.mark.parametrize("kind_name", ["guideline", "pattern", "principle", "registry", "checklist"])
    def test_a_living_document_storing_draft_is_refused(self, kind_name: str) -> None:
        findings = check_stored_standing([standard(kind_name, "draft")])
        assert [(finding.check_id, finding.path) for finding in findings] == [("STORED_STANDING", "guidelines/g.md")]

    @pytest.mark.parametrize("standing", ["active", "retired", "superseded"])
    def test_a_standing_once_in_force_is_stored(self, standing: str) -> None:
        assert check_stored_standing([standard("guideline", standing)]) == []

    def test_a_module_manifest_storing_draft_is_refused(self) -> None:
        held = [("modules/m", "modules/m/module.yaml", "draft"), ("modules/n", "modules/n/module.yaml", "active")]
        assert [finding.path for finding in check_stored_standing([], held)] == ["modules/m/module.yaml"]

    def test_standard_backed_cannot_be_lowered_or_waived(self) -> None:
        assert "STANDARD_BACKED" in FAIL_CLOSED_CHECK_IDS
        assert "DRAFT_AFTER_RATIFICATION" not in CHECK_IDS and "STORED_STANDING" in CHECK_IDS


class TestEveryReportedCheckIsKnown:
    """A finding whose check the configuration does not know crashes lint when it filters by severity, and only when the
    check reports something, so a check that passes where it was written still breaks where it first fails."""

    def test_every_check_a_module_reports_is_a_known_check(self) -> None:
        source = Path(lint_config.__file__).parents[1]
        reported = {
            (match[1], str(path.relative_to(source)))
            for path in source.rglob("*.py")
            for match in re.finditer(r'Finding\(\s*"([A-Z_]+)"', path.read_text(encoding="utf-8"))
        }
        assert reported, "the scan found no findings, so it reads the wrong place"
        assert sorted(entry for entry in reported if entry[0] not in CHECK_IDS) == []


class TestLivingStanding:
    @pytest.mark.parametrize(
        ("stored", "ratified", "expected"),
        [
            ("active", [False], "draft"),
            ("active", [False, False], "draft"),
            ("active", [True], "active"),
            ("active", [False, True], "active"),
            ("active", [], "active"),
            ("retired", [False], "retired"),
            ("superseded", [False], "superseded"),
        ],
    )
    def test_an_active_standard_is_draft_until_a_decision_backing_it_is_ratified(
        self, stored: str, ratified: list[bool], expected: str
    ) -> None:
        assert living_standing(stored, ratified) == expected


KINDS = kernel_kinds()
STANDARD_VOCABULARIES = Vocabularies(
    {"standings": frozenset({"draft"}), "pattern-types": frozenset({"data-shape"}), "scope-kinds": frozenset({"repository-wide"})}
)
A_DECISION = f'{{document_kind: decision, document_uuid: {fixed_uuid(1, 4)}, document_title: "A ruling"}}'
A_GUIDELINE = f'{{document_kind: guideline, document_uuid: {fixed_uuid(2, 4)}, document_title: "A guideline"}}'
A_BACKLOG_ITEM = f'{{document_kind: backlog_item, document_uuid: {fixed_uuid(3, 4)}, document_title: "An item"}}'


def standard_findings(kind_name: str, header: str) -> list[str]:
    """The findings on a guideline or a pattern whose header ends in `header`."""
    version = KINDS[kind_name].document_schema_version
    identity = f'{kind_name}_uuid: {fixed_uuid(9, 4)}\n{kind_name}_slug: s\ntitle: "S"\ndocument_schema_version: {version}\n'
    if kind_name == "pattern":
        identity += "scope: {scope_kind: repository-wide}\nstanding: draft\npattern_type: data-shape\n"
        body = "# S\n\n## Applies To\n\n## Shape\n\n## Example\n"
        path = "patterns/data-shape/s.md"
    else:
        identity += "standing: draft\n"
        body = "# S\n\nText.\n"
        path = "guidelines/s.md"
    located = LocatedDocument(kind=KINDS[kind_name], expected_slug="s")
    text = f"---\n{identity}{header}---\n\n{body}"
    return check_ids(check_document(path, located, text, STANDARD_VOCABULARIES, referenceable_uuid_versions(KINDS)).findings)


class TestStandardGovernance:
    """A standard's governed_by names only Decisions, and a standard declares no cites_decisions, so a Decision named in
    its header is in governed_by (decision:2026-12-09-each-relationship-is-a-typed-header-field;
    decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind)."""

    @pytest.mark.parametrize("kind_name", ["guideline", "pattern"])
    def test_decisions_in_governed_by_and_guidelines_in_cites_guidelines_pass(self, kind_name: str) -> None:
        header = f"governed_by:\n  - {A_DECISION}\ncites_guidelines:\n  - {A_GUIDELINE}\n"
        assert standard_findings(kind_name, header) == []

    @pytest.mark.parametrize("kind_name", ["guideline", "pattern"])
    @pytest.mark.parametrize("entry", [A_GUIDELINE, A_BACKLOG_ITEM], ids=["a guideline", "a backlog item"])
    def test_a_governed_by_entry_that_is_not_a_decision_is_refused(self, kind_name: str, entry: str) -> None:
        assert standard_findings(kind_name, f"governed_by:\n  - {A_DECISION}\n  - {entry}\n") == ["STANDARD_GOVERNED_BY_KIND"]

    @pytest.mark.parametrize("kind_name", ["guideline", "pattern"])
    @pytest.mark.parametrize("field", ["cites_decisions", "related_records"])
    def test_a_decision_outside_governed_by_is_refused(self, kind_name: str, field: str) -> None:
        assert standard_findings(kind_name, f"{field}:\n  - {A_DECISION}\n") == ["FIELDS_ALLOWED"]

    def test_another_kinds_governed_by_is_not_checked(self) -> None:
        registry_header = (
            f'registry_uuid: {fixed_uuid(9, 4)}\nregistry_slug: s\ntitle: "S"\ndocument_schema_version: 2\nstanding: draft\n'
            f"governed_by:\n  - {A_GUIDELINE}\n"
        )
        located = LocatedDocument(kind=KINDS["registry"], expected_slug="s")
        text = f"---\n{registry_header}---\n\n# S\n\nText.\n"
        found = check_ids(
            check_document("registries/s.md", located, text, STANDARD_VOCABULARIES, referenceable_uuid_versions(KINDS)).findings
        )
        assert found == []


REGISTRY = """---
registry_slug: configuration-keys
---

# Configuration Keys

## .engine-review.yaml

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `base` | A branch | Required | Where pull requests merge |
| `headless` | Mapping | Not set | How a request is answered |
| `headless.command` | List | Required | The command |
| `surfaces` | Mapping | Required | Named path groups |
| `undescribed` | x | y | |
"""


class TestConfigurationDescribed:
    described = parse_key_descriptions(REGISTRY)

    def test_the_registry_is_read_per_file(self) -> None:
        assert set(self.described) == {".engine-review.yaml"}
        assert self.described[".engine-review.yaml"]["headless.command"] == "The command"

    def test_a_row_without_a_description_is_flagged(self) -> None:
        findings = check_registry_descriptions(self.described, "registries/configuration-keys.md")
        assert [finding.message for finding in findings] == [".engine-review.yaml: `undescribed` has no description"]

    def test_described_keys_pass(self) -> None:
        configuration = {"base": "main", "headless": {"command": ["x"]}, "surfaces": {"records": ["a/**"]}}
        assert check_configuration_described(".engine-review.yaml", configuration, self.described) == []

    def test_an_unknown_or_undescribed_top_level_key_is_flagged(self) -> None:
        findings = check_configuration_described(".engine-review.yaml", {"base": "main", "extra": 1, "undescribed": 2}, self.described)
        assert sorted(finding.message for finding in findings) == [
            "`extra` is not described in `registry:configuration-keys`",
            "`undescribed` is not described in `registry:configuration-keys`",
        ]

    def test_a_child_of_a_parent_with_listed_children_must_be_listed(self) -> None:
        findings = check_configuration_described(".engine-review.yaml", {"headless": {"command": [], "other": 1}}, self.described)
        assert [finding.message for finding in findings] == ["`headless.other` is not described in `registry:configuration-keys`"]

    def test_children_the_repository_names_are_not_checked(self) -> None:
        assert check_configuration_described(".engine-review.yaml", {"surfaces": {"anything": []}}, self.described) == []

    def test_a_file_the_registry_does_not_cover_is_flagged(self) -> None:
        findings = check_configuration_described(".engine-lint.yaml", {"checks": {}}, self.described)
        assert [finding.check_id for finding in findings] == ["CONFIGURATION_DESCRIBED"]


class TestTheKernelRegistry:
    described = parse_key_descriptions((kernel_data_root() / CONFIGURATION_KEYS_REGISTRY).read_text(encoding="utf-8"))

    @pytest.mark.parametrize(
        ("file_name", "keys"),
        [
            (".engine-lint.yaml", lint_config._KEYS),
            (".engine-review.yaml", review_config._KEYS),
            (".engine-review.yaml", tuple(f"closed_questions.{key}" for key in review_config._CLOSED_QUESTION_KEYS)),
            (".engine-review.yaml", tuple(f"engine_guardrails.{key}" for key in review_config.ENGINE_CHECKS_KEYS)),
            (".engine-review.local.yaml", review_config._LOCAL_KEYS),
            (".engine-stop-guard.yaml", stop_guard_conditions._CONFIG_KEYS),
            (".engine-harness.yaml", ("models", "model_grades", "standard_grade")),
            (".engine-harness.local.yaml", ("unavailable_models",)),
            (".engine-review.yaml in a subdirectory", review_config.CASCADING_KEYS),
            ("selected-modules.yaml", tuple(selection._SELECTION_KEYS | selection._OPTIONAL_SELECTION_KEYS)),
            ("machine.yaml", MACHINE_SETTINGS_KEYS),
            ("workspaces.yaml", ("workspaces",)),
        ],
    )
    def test_every_key_a_reader_accepts_is_described(self, file_name: str, keys: tuple[str, ...]) -> None:
        assert [key for key in keys if not self.described[file_name].get(key)] == []

    def test_a_subdirectory_file_takes_exactly_the_keys_that_cascade(self) -> None:
        assert set(self.described[".engine-review.yaml in a subdirectory"]) == set(review_config.CASCADING_KEYS)

    def test_every_row_is_described(self) -> None:
        assert check_registry_descriptions(self.described, CONFIGURATION_KEYS_REGISTRY) == []

    def test_every_row_naming_its_friction_names_its_risk(self) -> None:
        """The friction-disclosure notice is written from the row (guideline:configuration § Defaults That Add Friction)."""
        unstated = [
            f"{file_name}: {key}"
            for file_name, rows in self.described.items()
            for key, description in rows.items()
            if states_friction_without_risk(description)
        ]
        assert unstated == []

    def test_the_kernels_own_configuration_is_described(self) -> None:
        from convergence_engine_kernel.yaml_loading import load_yaml

        root = Path(__file__).resolve().parents[1]
        for file_name in (".engine-lint.yaml", ".engine-review.yaml"):
            configuration = load_yaml((root / file_name).read_text(encoding="utf-8"))
            assert check_configuration_described(file_name, configuration, self.described) == []
