"""STANDARD_BACKED and CONFIGURATION_DESCRIBED: a standard names its Decision, and every configuration key is described."""

from pathlib import Path

import pytest

from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.lint import config as lint_config
from convergence_engine_kernel.lint.checks import RecordReference, RecordSummary
from convergence_engine_kernel.lint.configuration_checks import (
    CONFIGURATION_KEYS_REGISTRY,
    check_configuration_described,
    check_registry_descriptions,
    parse_key_descriptions,
)
from convergence_engine_kernel.lint.repository_checks import BACKED_BY_DECISIONS_FIELD, STANDARD_KINDS, check_standards_backed
from convergence_engine_kernel.modules import selection
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.review import config as review_config
from convergence_engine_kernel.stop_guard import conditions as stop_guard_conditions

DECISION_REFERENCE = RecordReference("backed_by_decisions", "decision", "00000000-0000-4000-8000-000000000001", "A ruling")
RELATED_DECISION = RecordReference("related_records", "decision", "00000000-0000-4000-8000-000000000001", "A ruling")


def summary(path: str, kind_name: str, references: tuple[RecordReference, ...] = ()) -> RecordSummary:
    return RecordSummary(path=path, kind_name=kind_name, cited_as=kind_name, slug="s", record_uuid="u", references=references)


class TestStandardsBacked:
    def test_a_guideline_naming_no_decision_is_flagged(self) -> None:
        findings = check_standards_backed([summary("guidelines/g.md", "guideline")], {"guidelines/g.md": "# G\n"}, [])
        assert [(finding.check_id, finding.path) for finding in findings] == [("STANDARD_BACKED", "guidelines/g.md")]

    @pytest.mark.parametrize(
        ("references", "text"),
        [((DECISION_REFERENCE,), "# G\n"), ((), "# G\n\nWhy: `decision:2026-12-06-a-ruling`.\n")],
        ids=["backed_by_decisions", "cited in the text"],
    )
    def test_a_guideline_naming_a_decision_passes(self, references: tuple[RecordReference, ...], text: str) -> None:
        assert check_standards_backed([summary("guidelines/g.md", "guideline", references)], {"guidelines/g.md": text}, []) == []

    def test_a_decision_only_in_related_records_no_longer_backs_it_and_the_finding_names_the_migration(self) -> None:
        findings = check_standards_backed([summary("patterns/p.md", "pattern", (RELATED_DECISION,))], {"patterns/p.md": "# P\n"}, [])
        assert [finding.check_id for finding in findings] == ["STANDARD_BACKED"]
        assert "`related_records`" in findings[0].message and "engine-migrate" in findings[0].message
        unrelated = check_standards_backed([summary("patterns/p.md", "pattern")], {"patterns/p.md": "# P\n"}, [])
        assert "engine-migrate" not in unrelated[0].message

    def test_every_standard_kind_declares_the_backing_field_for_decisions_only(self) -> None:
        kinds = kernel_kinds()
        for name in (*STANDARD_KINDS, "registry"):
            backing = next(field for field in kinds[name].fields if field.name == BACKED_BY_DECISIONS_FIELD)
            assert (backing.field_type, backing.reference_kinds, backing.required) == ("references", ("decision",), False)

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
