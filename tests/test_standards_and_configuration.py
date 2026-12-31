"""STANDARD_BACKED, DRAFT_AFTER_RATIFICATION and CONFIGURATION_DESCRIBED: a standard names its Decision, stops being a draft once
those Decisions are ratified, and every configuration key is described."""

import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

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
from convergence_engine_kernel.settings.descriptions import KeyDescription, kernel_descriptions
from convergence_engine_kernel.settings.keys import SettingsKeys, kernel_settings_keys
from convergence_engine_kernel.settings.sources import kernel_defaults_by_section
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

## review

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

    def test_the_registry_is_read_per_heading(self) -> None:
        assert set(self.described) == {"review"}
        assert self.described["review"]["headless.command"] == "The command"

    def test_a_row_without_a_description_is_flagged(self) -> None:
        findings = check_registry_descriptions(self.described, "registries/configuration-keys.md")
        assert [finding.message for finding in findings] == ["review: `undescribed` has no description"]

    def test_described_keys_pass(self) -> None:
        configuration = {"base": "main", "headless": {"command": ["x"]}, "surfaces": {"records": ["a/**"]}}
        assert check_configuration_described("review", configuration, self.described) == []

    def test_an_unknown_or_undescribed_top_level_key_is_flagged(self) -> None:
        findings = check_configuration_described("review", {"base": "main", "extra": 1, "undescribed": 2}, self.described)
        assert sorted(finding.message for finding in findings) == [
            "`extra` is not described in `registry:configuration-keys`",
            "`undescribed` is not described in `registry:configuration-keys`",
        ]

    def test_a_child_of_a_parent_with_listed_children_must_be_listed(self) -> None:
        findings = check_configuration_described("review", {"headless": {"command": [], "other": 1}}, self.described)
        assert [finding.message for finding in findings] == ["`headless.other` is not described in `registry:configuration-keys`"]

    def test_children_the_repository_names_are_not_checked(self) -> None:
        assert check_configuration_described("review", {"surfaces": {"anything": []}}, self.described) == []

    def test_a_heading_the_registry_does_not_hold_is_flagged(self) -> None:
        findings = check_configuration_described("lint", {"checks": {}}, self.described)
        assert [finding.check_id for finding in findings] == ["CONFIGURATION_DESCRIBED"]

    def test_a_file_sitting_elsewhere_is_named_by_its_path(self) -> None:
        path = ".engine-settings/engine-managed/review.yaml"
        findings = check_configuration_described("review", {"extra": 1}, self.described, path)
        assert [(finding.path, finding.message) for finding in findings] == [
            (path, "`extra` is not described in `registry:configuration-keys` under review")
        ]


def described_under_its_name_now(reader_keys: tuple[tuple[str, str], ...]) -> list[tuple[str, str]]:
    """The keys a reader accepts, each `(heading, key)` as the reader names it, that the kernel's registry does not
    describe under the name the key has now (`settings-keys.yaml` `renamed`, for a key the reader still takes under its
    old name and the settings carry to it)."""
    renamed = kernel_settings_keys().renamed
    missing = []
    for heading, key in reader_keys:
        now = renamed.get(f"{heading}.{key}")
        section, key_now = now.split(".", 1) if now else (heading, key)
        if not TestTheKernelRegistry.described.get(section, {}).get(key_now):
            missing.append((heading, key))
    return missing


def named(heading: str, keys: tuple[str, ...] | frozenset[str], parent: str = "") -> tuple[tuple[str, str], ...]:
    return tuple((heading, f"{parent}.{key}" if parent else key) for key in sorted(keys))


class TestTheKernelRegistry:
    """`tests/test_settings.py` checks every key in `settings-keys.yaml` against the registry both ways. These check what
    that does not: the keys each reader accepts, the children of a mapping, and the files that are not settings."""

    described = parse_key_descriptions((kernel_data_root() / CONFIGURATION_KEYS_REGISTRY).read_text(encoding="utf-8"))

    @pytest.mark.parametrize(
        "reader_keys",
        [
            named("lint", lint_config._KEYS),
            named("review", review_config._KEYS),
            named("review", review_config._CLOSED_QUESTION_KEYS, "closed_questions"),
            named("review", review_config.ENGINE_CHECKS_KEYS, "engine_guardrails"),
            named("review", review_config._LOCAL_KEYS),
            named("stop-guard", stop_guard_conditions._CONFIG_KEYS),
            named("machine", MACHINE_SETTINGS_KEYS),
            named("selected-modules.yaml", selection._SELECTION_KEYS | selection._OPTIONAL_SELECTION_KEYS),
            named("workspaces.yaml", ("workspaces",)),
        ],
        ids=["lint", "review", "closed questions", "engine guardrails", "local review", "stop-guard", "machine", "selection", "workspaces"],
    )
    def test_every_key_a_reader_accepts_is_described(self, reader_keys: tuple[tuple[str, str], ...]) -> None:
        assert described_under_its_name_now(reader_keys) == []

    def test_a_key_the_registry_does_not_describe_is_found(self) -> None:
        keys = (("review", "base"), ("review", "nothing"), ("nowhere", "base"))
        assert described_under_its_name_now(keys) == [("review", "nothing"), ("nowhere", "base")]

    def test_a_key_a_reader_takes_under_its_old_name_is_found_under_its_name_now(self) -> None:
        assert described_under_its_name_now((("review", "signing_trial"), ("lint", "personal_data_permitted"))) == []

    def test_every_child_of_a_mapping_is_described(self) -> None:
        settings = kernel_settings_keys().keys.values()
        children = [(setting.section, f"{setting.key}.{child}") for setting in settings for child in setting.children]
        assert children
        assert described_under_its_name_now(tuple(children)) == []

    def test_the_registry_says_a_key_cascades_exactly_when_it_does(self) -> None:
        cascading = {name for name, setting in kernel_settings_keys().keys.items() if setting.cascades}
        said_to_cascade = {
            f"{section}.{key}"
            for section, rows in self.described.items()
            for key, description in rows.items()
            if "It cascades" in description
        }
        assert cascading
        assert said_to_cascade == cascading

    def test_the_registry_gives_each_keys_values_and_default_as_the_kernel_sets_them(self) -> None:
        assert registry_disagreements(kernel_descriptions(), kernel_settings_keys(), kernel_defaults_by_section()) == []

    def test_a_row_that_drifts_from_the_facts_or_the_defaults_is_found(self) -> None:
        keys = kernel_settings_keys()
        rows = {section: dict(described) for section, described in kernel_descriptions().items()}
        rows["review"]["default_mode"] = KeyDescription("`agentic` or `hybrid`", "`agentic`", "x")
        rows["records"]["decision_citation"] = KeyDescription(rows["records"]["decision_citation"].values, "`name-and-member-uuid`", "x")
        rows["repository"]["signing_trial"] = KeyDescription("A mapping", "`false`", "x")
        assert registry_disagreements(rows, keys, kernel_defaults_by_section()) == [
            "records.decision_citation: the default is `member-uuid-only`, not `name-and-member-uuid`",
            "repository.signing_trial: the kernel sets no default, so the row says `Not set`",
            "review.default_mode: the values are agentic, hybrid, shadow, not agentic, hybrid",
        ]

    def test_every_row_is_described(self) -> None:
        assert check_registry_descriptions(self.described, CONFIGURATION_KEYS_REGISTRY) == []

    def test_the_kernels_own_settings_are_described(self) -> None:
        from convergence_engine_kernel.yaml_loading import load_yaml

        root = Path(__file__).resolve().parents[1]
        files = sorted((root / ".engine-settings").rglob("*.yaml"))
        assert files
        for path in files:
            configuration = load_yaml(path.read_text(encoding="utf-8"))
            assert check_configuration_described(path.stem, configuration, self.described, str(path.relative_to(root))) == []


_TICKED = re.compile(r"`([^`]*)`")


def _ticked_values(cell: str) -> list[object]:
    """The backticked values a registry cell names, leaving out a citation such as `registry:battery-modes`."""
    return [yaml.safe_load(text) for text in _TICKED.findall(cell) if ":" not in text]


def registry_disagreements(
    described: Mapping[str, Mapping[str, KeyDescription]], keys: SettingsKeys, defaults: Callable[[str], Mapping[str, Any] | None]
) -> list[str]:
    """Each row whose values differ from the key's facts, or whose default differs from the kernel's: a scalar default is
    named first in its cell, and a key with no default is `Not set`. A mapping or list default is described in words."""
    found = []
    for name, setting in sorted(keys.keys.items()):
        row = described.get(setting.section, {}).get(setting.key)
        if row is None:
            continue  # every key has a row: test_every_key_is_described_in_the_registry_under_its_section
        if setting.values and {str(value) for value in _ticked_values(row.values)} != {str(value) for value in setting.values}:
            listed = ", ".join(str(value) for value in _ticked_values(row.values))
            found.append(f"{name}: the values are {', '.join(str(value) for value in setting.values)}, not {listed}")
        default = (defaults(setting.section) or {}).get(setting.key, _ABSENT)
        if default is _ABSENT and not row.default.startswith("Not set"):
            found.append(f"{name}: the kernel sets no default, so the row says `Not set`")
        elif isinstance(default, (bool, int, float, str)) and _ticked_values(row.default)[:1] != [default]:
            shown = str(default).lower() if isinstance(default, bool) else default
            found.append(f"{name}: the default is `{shown}`, not {row.default}")
    return found


_ABSENT = object()
