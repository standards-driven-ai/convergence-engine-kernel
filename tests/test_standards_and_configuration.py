"""STANDARD_BACKED, DRAFT_AFTER_RATIFICATION and CONFIGURATION_DESCRIBED: a standard names its Decision, stops being a draft once
those Decisions are ratified, and every configuration key is described."""

from pathlib import Path

import pytest

from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.lint import config as lint_config
from convergence_engine_kernel.lint.checks import RecordReference, RecordSummary, Vocabularies, check_record
from convergence_engine_kernel.lint.configuration_checks import (
    CONFIGURATION_KEYS_REGISTRY,
    check_configuration_described,
    check_registry_descriptions,
    parse_key_descriptions,
)
from convergence_engine_kernel.lint.repository_checks import check_draft_after_ratification, check_standards_backed
from convergence_engine_kernel.machine_settings import MACHINE_SETTINGS_KEYS
from convergence_engine_kernel.modules import selection
from convergence_engine_kernel.record_kinds import LocatedRecord, kernel_kinds, referenceable_uuid_versions
from convergence_engine_kernel.review import config as review_config
from convergence_engine_kernel.stop_guard import conditions as stop_guard_conditions
from tests.conftest import check_ids, fixed_uuid

DECISION_REFERENCE = RecordReference("related_records", "decision", "00000000-0000-4000-8000-000000000001", "A ruling")
GOVERNING_REFERENCE = RecordReference("governed_by", "decision", "00000000-0000-4000-8000-000000000001", "A ruling")


def summary(path: str, kind_name: str, references: tuple[RecordReference, ...] = ()) -> RecordSummary:
    return RecordSummary(path=path, kind_name=kind_name, cited_as=kind_name, slug="s", record_uuid="u", references=references)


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
        ids=["governed_by", "related_records, before the migration", "cited in the text"],
    )
    def test_a_guideline_naming_a_decision_passes(self, references: tuple[RecordReference, ...], text: str) -> None:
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


RATIFIED_UUID = "00000000-0000-4000-8000-000000000001"
UNRATIFIED_UUID = "00000000-0000-4000-8000-000000000002"


def decision(slug: str, record_uuid: str, ratified: bool, path: str | None = None) -> RecordSummary:
    return RecordSummary(
        path=path or f"decisions/2026/12/{slug}.md",
        kind_name="decision",
        cited_as="decision",
        slug=slug,
        record_uuid=record_uuid,
        ratified=ratified,
    )


def standard(kind_name: str, standing: str, references: tuple[RecordReference, ...] = (), path: str = "guidelines/g.md") -> RecordSummary:
    return RecordSummary(
        path=path, kind_name=kind_name, cited_as=kind_name, slug="g", record_uuid="u", references=references, standing=standing
    )


def naming(record_uuid: str) -> RecordReference:
    return RecordReference("related_records", "decision", record_uuid, "A ruling")


DECISIONS = [decision("2026-12-09-ratified", RATIFIED_UUID, True), decision("2026-12-09-unratified", UNRATIFIED_UUID, False)]


class TestDraftAfterRatification:
    @pytest.mark.parametrize("kind_name", ["guideline", "pattern", "principle", "registry"])
    def test_a_draft_standard_whose_decisions_are_all_ratified_is_flagged(self, kind_name: str) -> None:
        local = [standard(kind_name, "draft", (naming(RATIFIED_UUID),))]
        findings = check_draft_after_ratification(local, DECISIONS, {}, [])
        assert [(finding.check_id, finding.path) for finding in findings] == [("DRAFT_AFTER_RATIFICATION", "guidelines/g.md")]

    def test_a_decision_cited_in_the_text_counts(self) -> None:
        texts = {"guidelines/g.md": "# G\n\nWhy: `decision:2026-12-09-ratified`.\n"}
        assert len(check_draft_after_ratification([standard("guideline", "draft")], DECISIONS, texts, [])) == 1

    def test_one_unratified_decision_keeps_it_draft(self) -> None:
        local = [standard("guideline", "draft", (naming(RATIFIED_UUID),))]
        texts = {"guidelines/g.md": "# G\n\nAlso `decision:2026-12-09-unratified`.\n"}
        assert check_draft_after_ratification(local, DECISIONS, texts, []) == []

    def test_a_decision_not_found_here_is_not_judged(self) -> None:
        local = [standard("guideline", "draft", (naming(RATIFIED_UUID), naming("00000000-0000-4000-8000-000000000009")))]
        assert check_draft_after_ratification(local, DECISIONS, {}, []) == []

    @pytest.mark.parametrize("standing", ["active", "retired", "superseded"])
    def test_a_standard_that_is_not_draft_passes(self, standing: str) -> None:
        assert check_draft_after_ratification([standard("guideline", standing, (naming(RATIFIED_UUID),))], DECISIONS, {}, []) == []

    def test_a_standard_naming_no_decision_is_left_to_standard_backed(self) -> None:
        assert check_draft_after_ratification([standard("guideline", "draft")], DECISIONS, {}, []) == []

    def test_an_index_registry_and_other_kinds_are_not_standards(self) -> None:
        local = [
            standard("registry", "draft", (naming(RATIFIED_UUID),), path="registries/registry.md"),
            standard("backlog_item", "draft", (naming(RATIFIED_UUID),), path="backlog/b.md"),
        ]
        assert check_draft_after_ratification(local, DECISIONS, {}, ["registries/registry.md"]) == []

    def test_a_draft_module_whose_decisions_are_all_ratified_is_flagged(self) -> None:
        inside = decision("2026-12-09-inside", RATIFIED_UUID, True, path="modules/m/decisions/2026/12/2026-12-09-inside.md")
        held = [("modules/m", "modules/m/module.yaml", "draft"), ("modules/n", "modules/n/module.yaml", "draft")]
        findings = check_draft_after_ratification([inside], [], {}, [], held)
        assert [(finding.check_id, finding.path) for finding in findings] == [("DRAFT_AFTER_RATIFICATION", "modules/m/module.yaml")]

    def test_a_module_holding_an_unratified_decision_or_already_active_passes(self) -> None:
        local = [
            decision("2026-12-09-a", RATIFIED_UUID, True, path="modules/m/decisions/2026/12/2026-12-09-a.md"),
            decision("2026-12-09-b", UNRATIFIED_UUID, False, path="modules/m/decisions/2026/12/2026-12-09-b.md"),
            decision("2026-12-09-c", RATIFIED_UUID, True, path="modules/n/decisions/2026/12/2026-12-09-c.md"),
        ]
        held = [("modules/m", "modules/m/module.yaml", "draft"), ("modules/n", "modules/n/module.yaml", "active")]
        assert check_draft_after_ratification(local, [], {}, [], held) == []


KINDS = kernel_kinds()
STANDARD_VOCABULARIES = Vocabularies({"standings": frozenset({"draft"}), "pattern-types": frozenset({"data-shape"})})
A_DECISION = f'{{record_kind: decision, record_uuid: {fixed_uuid(1, 4)}, record_title: "A ruling"}}'
A_GUIDELINE = f'{{record_kind: guideline, record_uuid: {fixed_uuid(2, 4)}, record_title: "A guideline"}}'
A_BACKLOG_ITEM = f'{{record_kind: backlog_item, record_uuid: {fixed_uuid(3, 4)}, record_title: "An item"}}'


def standard_findings(kind_name: str, header: str, schema_version: int = 2) -> list[str]:
    """The findings on a guideline or a pattern whose header ends in `header`."""
    identity = f'{kind_name}_uuid: {fixed_uuid(9, 4)}\n{kind_name}_slug: s\ntitle: "S"\nrecord_schema_version: {schema_version}\n'
    if kind_name == "pattern":
        identity += "scope: repository\nstanding: draft\npattern_type: data-shape\n"
        body = "# S\n\n## Applies To\n\n## Shape\n\n## Example\n"
        path = "patterns/data-shape/s.md"
    else:
        identity += "standing: draft\n"
        body = "# S\n\nText.\n"
        path = "guidelines/s.md"
    located = LocatedRecord(kind=KINDS[kind_name], expected_slug="s")
    text = f"---\n{identity}{header}---\n\n{body}"
    return check_ids(check_record(path, located, text, STANDARD_VOCABULARIES, referenceable_uuid_versions(KINDS)).findings)


class TestStandardGovernance:
    """A standard's governed_by names only Decisions, and a migrated standard names its Decisions there, never in
    related_records (decision:2026-12-09-each-relationship-is-a-typed-header-field)."""

    @pytest.mark.parametrize("kind_name", ["guideline", "pattern"])
    def test_decisions_in_governed_by_and_other_records_in_related_records_pass(self, kind_name: str) -> None:
        header = f"governed_by:\n  - {A_DECISION}\nrelated_records:\n  - {A_BACKLOG_ITEM}\n"
        assert standard_findings(kind_name, header) == []

    @pytest.mark.parametrize("kind_name", ["guideline", "pattern"])
    @pytest.mark.parametrize("entry", [A_GUIDELINE, A_BACKLOG_ITEM], ids=["a guideline", "a backlog item"])
    def test_a_governed_by_entry_that_is_not_a_decision_is_refused(self, kind_name: str, entry: str) -> None:
        assert standard_findings(kind_name, f"governed_by:\n  - {A_DECISION}\n  - {entry}\n") == ["STANDARD_GOVERNED_BY_KIND"]

    @pytest.mark.parametrize("kind_name", ["guideline", "pattern"])
    def test_a_decision_in_related_records_is_refused_once_migrated(self, kind_name: str) -> None:
        assert standard_findings(kind_name, f"related_records:\n  - {A_DECISION}\n") == ["STANDARD_DECISION_FIELD"]

    def test_a_record_still_to_be_migrated_is_left_to_the_migration(self) -> None:
        assert standard_findings("guideline", f"related_records:\n  - {A_DECISION}\n", schema_version=1) == ["RECORD_SCHEMA_BEHIND"]

    def test_another_kinds_governed_by_and_related_records_are_not_checked(self) -> None:
        registry_header = (
            f'registry_uuid: {fixed_uuid(9, 4)}\nregistry_slug: s\ntitle: "S"\nrecord_schema_version: 1\nscope: repository\n'
            f"governed_by:\n  - {A_GUIDELINE}\nrelated_records:\n  - {A_DECISION}\n"
        )
        located = LocatedRecord(kind=KINDS["registry"], expected_slug="s")
        text = f"---\n{registry_header}---\n\n# S\n\nText.\n"
        found = check_ids(
            check_record("registries/s.md", located, text, STANDARD_VOCABULARIES, referenceable_uuid_versions(KINDS)).findings
        )
        assert not {"STANDARD_GOVERNED_BY_KIND", "STANDARD_DECISION_FIELD"} & set(found)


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

    def test_the_kernels_own_configuration_is_described(self) -> None:
        from convergence_engine_kernel.yaml_loading import load_yaml

        root = Path(__file__).resolve().parents[1]
        for file_name in (".engine-lint.yaml", ".engine-review.yaml"):
            configuration = load_yaml((root / file_name).read_text(encoding="utf-8"))
            assert check_configuration_described(file_name, configuration, self.described) == []
