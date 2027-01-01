"""The settings: the resolver's facts, how layers combine, a setting resolved through every layer, the move from the old
layout, the `engine-config` commands, lint's checks of a configuration file, and the tools that read through the resolver."""

import datetime
import subprocess
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.configuration import cli as config_cli
from convergence_engine_kernel.configuration import keys as settings_keys
from convergence_engine_kernel.configuration import read_configuration
from convergence_engine_kernel.configuration.cli import main as config_main
from convergence_engine_kernel.configuration.descriptions import facts_problems_and_sections, kernel_descriptions, parse_descriptions
from convergence_engine_kernel.configuration.keys import (
    ADDS,
    COMBINING_RULES,
    LAYERS,
    MEMBER_VALUE_CLASSES,
    TIERS_VOCABULARY,
    ConfigurationKey,
    kernel_configuration_keys,
    parse_configuration_keys,
)
from convergence_engine_kernel.configuration.merging import NOTHING, combined, least_overlay, merged
from convergence_engine_kernel.configuration.notices import laxer_in_the_group_workspace, starting_notices
from convergence_engine_kernel.configuration.offers import REMIND_LATER_DAYS, offer_is_due
from convergence_engine_kernel.configuration.old_layout import new_layout
from convergence_engine_kernel.configuration.resolution import (
    KERNEL_DEFAULTS,
    Configuration,
    ConfigurationSources,
    Place,
    ResolvedSetting,
    configuration_file_place,
    stricter_of,
)
from convergence_engine_kernel.configuration.sources import OldConfigurationLayout, kernel_defaults, kernel_defaults_by_section
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.kernel_data import read_vocabulary, read_vocabulary_in_order
from convergence_engine_kernel.lint.cli import main as lint_main
from convergence_engine_kernel.lint.findings import FAIL_CLOSED_CHECK_IDS
from convergence_engine_kernel.lint.workspace_path_checks import check_workspace_paths
from convergence_engine_kernel.migrations.cli import main as migrate_main
from convergence_engine_kernel.review.cli import _battery_costs_measured
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.statements.coverage import is_governing_configuration_file, is_governing_file
from tests.conftest import check_ids, fixed_uuid, lint

MEMBER = fixed_uuid(41, 4)
OTHER_MEMBER = fixed_uuid(42, 4)
GROUP_WORKSPACE = fixed_uuid(43, 4)
VOCABULARIES = {"battery-modes": read_vocabulary("battery-modes")}
# The one term the kernel forbids everywhere, read from its defaults so this file never spells it.
KERNEL_TERM = kernel_defaults_by_section()("lint")["forbidden_terms"][0]["term"]


def reader(files: Mapping[str, Any]) -> Any:
    return lambda relative: files.get(relative)


def settings(
    repository: Mapping[str, Any] | None = None,
    group: Mapping[str, Any] | None = None,
    *,
    member_uuid: str | None = None,
    is_group_workspace: bool = False,
    through_machine: bool = False,
    local: Mapping[str, Any] | None = None,
    presets: tuple[str, ...] = (),
    group_presets: tuple[str, ...] = (),
    governed: bool = False,
    official: bool = False,
    check_mark: Any = None,
    keys: Any = None,
) -> Configuration:
    """Configuration read from dictionaries of files by path: the repository's, the group workspace's and the local ones."""
    sources = ConfigurationSources(
        kernel=kernel_defaults(),
        repository=Place("this repository", reader(repository or {}), presets),
        is_group_workspace=is_group_workspace,
        group=Place("the group workspace", reader(group), group_presets) if group is not None else None,
        group_found_through_machine=through_machine,
        local=(("local", reader(local)),) if local is not None else (),
        members_and_grants_govern=governed,
        is_official_repository=official,
        check_mark=check_mark,
    )
    return Configuration(sources, keys or kernel_configuration_keys(), member_uuid)


def engine_managed(section: str) -> str:
    return f".engine-configuration/engine-managed/{section}.yaml"


def group_managed(section: str, under: str = "") -> str:
    return f"{under}/.engine-configuration/group-managed/{section}.yaml" if under else f".engine-configuration/group-managed/{section}.yaml"


def local_file(section: str) -> str:
    return f".engine-configuration/local/{section}.yaml"


def member_file(member_uuid: str, section: str) -> str:
    return f".engine-configuration/members/{member_uuid}/{section}.yaml"


def registry_text(sections: str) -> str:
    return f"---\nregistry_slug: configuration-keys\n---\n\n# Configuration Keys\n\n{sections}"


FACTS_REGISTRY = registry_text(
    "## review\n\n### `base`\n\nWhere pull requests merge.\n\n```yaml\nset_in: [engine]\nrenamed_from: [old.base]\n```\n\n"
    "### `closed_questions`\n\nThe service.\n\n```yaml\nset_in: [engine]\n```\n\n"
    "### `closed_questions.model`\n\nIts model.\n\n"
    "## selected-modules.yaml\n\n### `modules`\n\nThe modules.\n"
)


class TestTheFactsInTheRegistry:
    def test_each_settings_facts_sit_under_its_heading(self) -> None:
        described = parse_descriptions(FACTS_REGISTRY)
        assert described["review"]["base"].description == "Where pull requests merge."
        problems, raw = facts_problems_and_sections(described)
        assert problems == []
        assert raw == {
            "sections": {"review": {"base": {"set_in": ["engine"]}, "closed_questions": {"set_in": ["engine"], "children": ["model"]}}},
            "renamed": {"old.base": "review.base"},
        }
        keys = parse_configuration_keys(raw, VOCABULARIES)
        assert keys.named("review.closed_questions").children == ("model",)
        with pytest.raises(InvalidArgument, match=r"now `review\.base`"):
            keys.named("old.base")

    @pytest.mark.parametrize(
        ("sections", "message"),
        [
            ("## review\n\n### `base`\n\nNo facts.\n", "carries its facts in one ```yaml block"),
            ("## review\n\n### `base`\n\n```yaml\nset_in: [engine\n```\n", "its facts do not parse"),
            ("## review\n\n### `base`\n\n```yaml\n- engine\n```\n", "its facts are a mapping"),
            ("## review\n\n### `base`\n\n```yaml\nset_in: [engine]\nchildren: [a]\n```\n", "headed `base.…`"),
            ("## review\n\n### `base`\n\n```yaml\nset_in: [engine]\nrenamed_from: old\n```\n", "renamed_from lists"),
            ("## review\n\n### `a`\n\n```yaml\nset_in: [engine]\n```\n\n### `a.b`\n\n```yaml\nset_in: [engine]\n```\n", "a child key"),
            ("## selected-modules.yaml\n\n### `modules`\n\n```yaml\nset_in: [engine]\n```\n", "a file takes"),
        ],
    )
    def test_facts_that_do_not_fit_are_refused(self, sections: str, message: str) -> None:
        problems, _ = facts_problems_and_sections(parse_descriptions(registry_text(sections)))
        assert any(message in problem for problem in problems), problems

    @pytest.mark.parametrize(
        ("sections", "message"),
        [
            ("## review\n\n### `base`\n\n```yaml\nset_in: [engine]\n```\n\n```yaml\ntier: other\n```\n", "one block of facts"),
            ("## review\n\n### `base`\n\n```yaml\nset_in: [engine]\n", "never closed"),
            ("## review\n\n### `base`\n\n```text\nset_in: [engine]\n```\n", "another fence"),
            ("## review\n\n### base\n\nText.\n", "names no key"),
        ],
    )
    def test_a_registry_whose_keys_cannot_be_read_is_refused(self, sections: str, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            parse_descriptions(registry_text(sections))

    def test_tools_refuse_to_run_on_facts_that_do_not_fit(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        malformed = parse_descriptions(registry_text("## review\n\n### `base`\n\n```yaml\nset_in: [nowhere]\n```\n"))
        monkeypatch.setattr(settings_keys, "kernel_descriptions", lambda: malformed)
        monkeypatch.setattr(settings_keys, "_KERNEL_KEYS", None)
        with pytest.raises(MalformedRecord, match=r"registries/configuration-keys\.md: review\.base: set_in lists layers among"):
            settings_keys.kernel_configuration_keys()
        monkeypatch.setattr(settings_keys, "_KERNEL_KEYS", None)
        assert lint_main([str(tmp_path)]) == 2
        assert "review.base: set_in lists layers among" in capsys.readouterr().err


class TestTheFacts:
    def test_every_section_has_its_kernel_defaults_and_each_default_is_a_known_key(self) -> None:
        keys = kernel_configuration_keys()
        defaults = kernel_defaults_by_section()
        for section in keys.sections():
            assert set(defaults(section)) <= set(keys.in_section(section)), section

    def test_every_key_is_described_in_the_registry_under_its_section(self) -> None:
        keys = kernel_configuration_keys()
        described = kernel_descriptions()
        missing = [name for name, setting in keys.keys.items() if setting.key not in described.get(setting.section, {})]
        assert missing == []

    def test_every_described_key_is_a_setting(self) -> None:
        keys = kernel_configuration_keys()
        extra = [
            f"{section}.{key}"
            for section, rows in kernel_descriptions().items()
            if not section.endswith(".yaml")  # a file that is not settings, such as `selected-modules.yaml`
            for key in rows
            if f"{section}.{key}" not in keys.keys and key.split(".", 1)[0] not in keys.in_section(section)
        ]
        assert extra == []

    def test_an_old_name_is_refused_naming_the_new_one(self) -> None:
        with pytest.raises(InvalidArgument, match=r"now `records\.decision_citation`"):
            kernel_configuration_keys().named("other.decision_citation")

    def test_an_unknown_name_is_refused(self) -> None:
        with pytest.raises(InvalidArgument):
            kernel_configuration_keys().named("review.colour")

    @pytest.mark.parametrize(
        ("facts", "message"),
        [
            ({"set_in": ["nowhere"]}, "set_in lists layers among"),
            ({"set_in": ["repository", "group"]}, "lowest first"),
            ({"set_in": ["group"], "member_values": "sometimes"}, "member_values is one of .*registry:configuration-member-classes"),
            ({"set_in": ["group"], "combines": "multiplies"}, "combines is one of .*registry:configuration-combining-rules"),
            ({"set_in": ["group"], "strictest_last": ["a", "b"]}, "strictest_last"),
            ({"set_in": ["group", "member"], "member_values": "always", "governing": True}, "whose value applies"),
            ({"set_in": ["group"], "colour": "red"}, "holds only"),
        ],
    )
    def test_malformed_facts_are_refused(self, facts: dict[str, Any], message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            parse_configuration_keys({"sections": {"review": {"base": facts}}}, VOCABULARIES)

    def test_the_vocabularies_are_the_registries(self) -> None:
        assert read_vocabulary_in_order("configuration-layers") == LAYERS
        assert read_vocabulary_in_order("configuration-member-classes") == MEMBER_VALUE_CLASSES
        assert read_vocabulary_in_order("configuration-combining-rules") == COMBINING_RULES

    def test_a_name_the_resolver_needs_missing_from_its_registry_stops_the_load(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(settings_keys, "read_vocabulary_in_order", lambda _slug: ("kernel", "engine"))
        with pytest.raises(MalformedRecord, match="registry:configuration-layers lists no module"):
            settings_keys._vocabulary_holding("configuration-layers", ("kernel", "module"))

    def test_the_resolver_reads_its_layers_in_the_registrys_order(self) -> None:
        every_layer = settings({}, {}, member_uuid=MEMBER, presets=("one",), group_presets=("two",), local={})
        with_a_module = Configuration(
            replace(every_layer.sources, modules=(("a module", reader({})),)), kernel_configuration_keys(), MEMBER
        )
        read = [layer for layer, *_ in with_a_module._layer_files("review", "a/b/file.md")]
        in_order = [layer for index, layer in enumerate(read) if layer not in read[:index]]
        assert in_order == [layer for layer in LAYERS if layer in read]
        assert set(LAYERS) - set(read) == {"machine"}  # the machine's settings are read apart, last

    def test_a_rename_to_no_setting_is_refused(self) -> None:
        raw = {"sections": {"review": {"base": {"set_in": ["engine"]}}}, "renamed": {"old.base": "review.head"}}
        with pytest.raises(MalformedRecord, match=r"review\.head"):
            parse_configuration_keys(raw, VOCABULARIES)


def key(combines: str = "replaces") -> ConfigurationKey:
    return ConfigurationKey("review.x", "review", "x", ("engine",), (), combines, False, False, (), None, "never", "advanced", ())


class TestCombining:
    def test_a_mapping_merges_child_by_child_and_a_null_child_is_removed(self) -> None:
        assert merged({"a": 1, "b": {"c": 2, "d": 3}}, {"b": {"c": 5, "d": None}, "e": 6}) == {"a": 1, "b": {"c": 5}, "e": 6}

    def test_a_scalar_or_a_list_replaces(self) -> None:
        assert merged([1, 2], [3]) == [3]
        assert merged({"a": 1}, "x") == "x"

    def test_a_key_that_adds_keeps_every_entry_beneath(self) -> None:
        assert combined(key(ADDS), ["a", "b"], ["b", "c"]) == ["a", "b", "c"]
        assert combined(key(), ["a", "b"], ["b", "c"]) == ["b", "c"]

    def test_the_least_overlay_names_only_what_changes(self) -> None:
        beneath = {"records": ["a/**"], "tooling": ["src/**"], "guidance": ["g/**"]}
        wanted = {"records": ["a/**"], "tooling": ["src/**", "tests/**"]}
        overlay = least_overlay(key(), beneath, wanted)
        assert overlay == {"tooling": ["src/**", "tests/**"], "guidance": None}
        assert merged(beneath, overlay) == wanted

    def test_nothing_is_written_when_the_value_beneath_is_wanted(self) -> None:
        assert least_overlay(key(), {"a": 1}, {"a": 1}) is NOTHING
        assert least_overlay(key(ADDS), ["a"], ["a"]) is NOTHING
        assert least_overlay(key(ADDS), ["a"], ["a", "b"]) == ["b"]


class TestResolution:
    def test_an_unset_key_takes_the_kernels_default(self) -> None:
        found = settings().get("review.change_signer")
        assert (found.value, found.defined_in) == ("person", KERNEL_DEFAULTS)

    def test_an_engine_value_lies_over_the_default_child_by_child(self) -> None:
        found = settings({engine_managed("review"): {"guardrails": {"standard-form": ["guidance"]}}}).get("review.guardrails")
        assert found.value["standard-form"] == ["guidance"]
        assert found.value["explain-back"] == ["all"]
        assert found.defined_in == engine_managed("review")
        assert [source.layer for source in found.sources] == ["kernel", "engine"]

    def test_many_keys_are_answered_at_once(self) -> None:
        found = settings({engine_managed("review"): {"base": "origin/main"}}).values(["review.base", "review.default_mode"])
        assert {name: resolved.value for name, resolved in found.items()} == {
            "review.base": "origin/main",
            "review.default_mode": "agentic",
        }

    def test_a_section_reads_as_one_mapping(self) -> None:
        section = settings({engine_managed("stop-guard"): {"conditions": [{"condition_slug": "x", "callable": "a.b:c"}]}}).section(
            "stop-guard"
        )
        assert section == {"conditions": [{"condition_slug": "x", "callable": "a.b:c"}]}

    def test_a_key_set_where_its_facts_do_not_allow_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="`base` is not set here; it is set in: engine"):
            settings({group_managed("review"): {"base": "main"}}).get("review.base")

    def test_an_unknown_or_renamed_key_in_a_file_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="`colour` is not a key of the review section"):
            settings({engine_managed("review"): {"colour": "red"}}).get("review.base")
        with pytest.raises(MalformedRecord, match=r"now `repository\.signing_trial`"):
            settings({engine_managed("review"): {"signing_trial": {}}}).get("review.base")

    def test_a_value_outside_the_keys_values_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match=r"`review\.default_mode` is one of"):
            settings({group_managed("review"): {"default_mode": "loud"}}).get("review.default_mode")

    def test_the_repository_layer_lies_over_the_group(self) -> None:
        found = settings({group_managed("review"): {"default_mode": "hybrid"}}, {group_managed("review"): {"default_mode": "shadow"}})
        assert found.get("review.default_mode").value == "hybrid"
        assert settings({}, {group_managed("review"): {"default_mode": "shadow"}}).get("review.default_mode").value == "shadow"

    def test_in_the_group_workspace_its_own_group_managed_is_the_groups(self) -> None:
        own = {group_managed("initialization"): {"posture": "permissive"}}
        assert settings(own, is_group_workspace=True).get("initialization.posture").value == "permissive"
        with pytest.raises(MalformedRecord, match="it is set in: group"):
            settings(own).get("initialization.posture")

    def test_the_group_workspaces_own_choices_bind_it_and_no_other_repository(self) -> None:
        own = {group_managed("repository"): {"personal_data_permitted": True}, group_managed("review"): {"change_signer": "none"}}
        in_itself = settings({}, own, is_group_workspace=True)
        assert in_itself.get("repository.personal_data_permitted").value is True
        assert in_itself.get("review.change_signer").value == "none"
        elsewhere = settings({}, own)
        assert elsewhere.get("repository.personal_data_permitted").value is False
        assert elsewhere.get("review.change_signer").value == "person"

    def test_a_folder_binds_the_paths_beneath_it_for_a_key_that_cascades(self) -> None:
        files = {
            group_managed("review"): {"change_signer": "none"},
            group_managed("review", "policies"): {"change_signer": "person"},
        }
        assert settings(files).get("review.change_signer", "policies/deep/file.md").value == "person"
        assert settings(files).get("review.change_signer", "other/file.md").value == "none"
        assert settings(files).get("review.change_signer").value == "none"

    def test_a_folder_holding_a_key_that_does_not_cascade_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="not set here"):
            settings({group_managed("review", "policies"): {"default_mode": "hybrid"}}).get("review.default_mode", "policies/a.md")

    def test_a_member_value_counts_only_where_the_keys_class_allows(self) -> None:
        group = {member_file(MEMBER, "initialization"): {"ratification": "state-to-an-agent"}}
        assert settings({}, group, member_uuid=MEMBER).get("initialization.ratification").value == "state-to-an-agent"
        assert settings({}, group, member_uuid=OTHER_MEMBER).get("initialization.ratification").value == "read-the-record"
        never = {member_file(MEMBER, "initialization"): {"posture": "permissive"}}
        with pytest.raises(MalformedRecord, match="it is set in: group"):
            settings({}, never, member_uuid=MEMBER).get("initialization.posture")

    def test_a_member_citation_counts_only_when_the_group_lets_it(self) -> None:
        member = {member_file(MEMBER, "records"): {"decision_citation": "name-and-member-uuid"}}
        permitted = {group_managed("repository"): {"personal_data_permitted": True}}
        assert settings(permitted, member, member_uuid=MEMBER).get("records.decision_citation").value == "member-uuid-only"
        allowing = {
            **member,
            group_managed("records"): {"decision_citation": {"value": "member-uuid-only", "member_settings_take_precedence": True}},
        }
        assert settings(permitted, allowing, member_uuid=MEMBER).get("records.decision_citation").value == "name-and-member-uuid"

    def test_a_member_value_of_a_key_the_group_allows_counts_only_when_it_does(self) -> None:
        facts = {
            "sections": {
                "review": {
                    "default_mode": {"set_in": ["group", "member"], "values_from": "battery-modes", "member_values": "when-group-allows"}
                }
            }
        }
        keys = parse_configuration_keys(facts, VOCABULARIES)
        member = {member_file(MEMBER, "review"): {"default_mode": "hybrid"}}
        plain = {**member, group_managed("review"): {"default_mode": "shadow"}}
        allowing = {**member, group_managed("review"): {"default_mode": {"value": "shadow", "member_settings_take_precedence": True}}}
        held_back = settings({}, plain, member_uuid=MEMBER, keys=keys).get("review.default_mode")
        assert held_back.value == "shadow" and "passed over" in held_back.notes[0]
        assert settings({}, allowing, member_uuid=MEMBER, keys=keys).get("review.default_mode").value == "hybrid"

    def test_member_settings_take_precedence_is_refused_on_a_key_of_another_class(self) -> None:
        group = {group_managed("initialization"): {"ratification": {"value": "read-the-record", "member_settings_take_precedence": True}}}
        with pytest.raises(MalformedRecord, match="holds only value here"):
            settings({}, group).get("initialization.ratification")

    def test_a_key_that_adds_gains_the_local_entries(self) -> None:
        found = settings(
            {engine_managed("review"): {"forbidden_strings": ["Acme"]}},
            local={".engine-configuration/local/review.yaml": {"forbidden_strings": ["Jane"]}},
        )
        assert found.get("review.forbidden_strings").value == ["Acme", "Jane"]

    def test_the_machine_layer_is_read_last(self) -> None:
        sources = ConfigurationSources(kernel=kernel_defaults(), repository=Place("r", reader({})), machine={"host_uuid": MEMBER})
        assert Configuration(sources, kernel_configuration_keys()).get("machine.host_uuid").value == MEMBER

    def test_two_presets_holding_one_section_are_refused(self) -> None:
        files = {
            ".engine-configuration/presets/careful/review.yaml": {"change_signer": "person"},
            ".engine-configuration/presets/quick/review.yaml": {"change_signer": "none"},
        }
        with pytest.raises(MalformedRecord, match="two presets hold the review section"):
            settings(files, presets=("careful", "quick")).get("review.change_signer")
        assert settings(files, presets=("quick",)).get("review.change_signer").value == "none"

    def test_an_official_repository_reads_only_a_key_that_follows_the_member_from_the_group_workspace(self) -> None:
        group = {
            group_managed("review"): {"default_mode": "hybrid"},
            group_managed("records"): {"decision_citation": {"value": "member-uuid-only", "member_settings_take_precedence": True}},
            member_file(MEMBER, "records"): {"decision_citation": "name-and-member-uuid"},
        }
        official = settings(
            {group_managed("repository"): {"personal_data_permitted": True}}, group, member_uuid=MEMBER, through_machine=True
        )
        assert official.get("review.default_mode").value == "agentic"
        assert official.get("records.decision_citation").value == "name-and-member-uuid"
        workspace = settings({}, group, member_uuid=MEMBER)
        assert workspace.get("review.default_mode").value == "hybrid"

    def test_an_official_repository_never_reads_the_group_workspaces_other_sections(self) -> None:
        # A file the official repository has no use for is not even read, so a fault in it cannot stop the repository's tools.
        group = {group_managed("review"): {"colour": "red"}}
        assert settings({}, group, through_machine=True).get("review.default_mode").value == "agentic"
        with pytest.raises(MalformedRecord):
            settings({}, group).get("review.default_mode")

    def test_a_keys_tier_is_one_the_tiers_registry_lists(self) -> None:
        with_tiers = {**VOCABULARIES, TIERS_VOCABULARY: read_vocabulary(TIERS_VOCABULARY)}
        named = {"sections": {"review": {"base": {"set_in": ["engine"], "tier": "other"}}}}
        assert parse_configuration_keys(named, with_tiers).named("review.base").tier == "other"
        assert (
            parse_configuration_keys({"sections": {"review": {"base": {"set_in": ["engine"]}}}}, with_tiers).named("review.base").tier
            == "advanced"
        )
        unknown = {"sections": {"review": {"base": {"set_in": ["engine"], "tier": "expert"}}}}
        with pytest.raises(MalformedRecord, match="tier is one of"):
            parse_configuration_keys(unknown, with_tiers)

    def test_a_key_that_follows_the_member_is_neither_governing_nor_out_of_the_groups_reach(self) -> None:
        facts = {"sections": {"review": {"base": {"set_in": ["engine"], "follows_member": True}}}}
        with pytest.raises(MalformedRecord, match="follows the member"):
            parse_configuration_keys(facts, VOCABULARIES)
        governing = {"sections": {"review": {"base": {"set_in": ["group"], "governing": True, "follows_member": True}}}}
        with pytest.raises(MalformedRecord, match="follows the member"):
            parse_configuration_keys(governing, VOCABULARIES)

    def test_a_member_turns_a_measure_on_for_themselves_and_never_off_for_the_group(self) -> None:
        mine = {member_file(MEMBER, "measurement"): {"battery_costs": True}}
        assert settings({}, mine, member_uuid=MEMBER).get("measurement.battery_costs").value is True
        assert settings({}, mine, member_uuid=OTHER_MEMBER).get("measurement.battery_costs").value is False
        refusing = {group_managed("measurement"): {"battery_costs": True}, member_file(MEMBER, "measurement"): {"battery_costs": False}}
        resolved = settings({}, refusing, member_uuid=MEMBER).get("measurement.battery_costs")
        assert resolved.value is True and any("never off for the group" in note for note in resolved.notes)

    def test_an_official_repository_measures_by_its_own_settings_and_a_checkout_may_turn_a_measure_off(self) -> None:
        group = {group_managed("measurement"): {"battery_costs": False}}
        own = {group_managed("measurement"): {"battery_costs": True}}
        assert settings(own, group, through_machine=True).get("measurement.battery_costs").value is True
        assert (
            settings({}, {group_managed("measurement"): {"battery_costs": True}}, through_machine=True)
            .get("measurement.battery_costs")
            .value
            is False
        )
        off_here = {local_file("measurement"): {"battery_costs": False}}
        assert settings(own, group, through_machine=True, local=off_here, official=True).get("measurement.battery_costs").value is False

    def test_in_a_repository_neither_official_nor_governed_a_checkout_cannot_turn_a_measure_off(self) -> None:
        own = {group_managed("measurement"): {"battery_costs": True}}
        off_here = {local_file("measurement"): {"battery_costs": False}}
        resolved = settings(own, local=off_here).get("measurement.battery_costs")
        assert resolved.value is True and any("the repository's own value holds" in note for note in resolved.notes)

    def test_where_members_and_grants_govern_a_checkout_cannot_turn_a_measure_off(self) -> None:
        group = {group_managed("measurement"): {"battery_costs": True}}
        off_here = {local_file("measurement"): {"battery_costs": False}}
        resolved = settings({}, group, local=off_here, governed=True).get("measurement.battery_costs")
        assert resolved.value is True and any("the group's root decides" in note for note in resolved.notes)

    def test_the_facts_of_a_key_a_member_may_only_turn_on_and_a_local_value_counted_only_in_official_repositories(self) -> None:
        widening = {
            "sections": {"review": {"base": {"set_in": ["group", "member"], "values": ["a", "b"], "member_values": "turn-on-only"}}}
        }
        with pytest.raises(MalformedRecord, match="only turn on"):
            parse_configuration_keys(widening, VOCABULARIES)
        nowhere = {"sections": {"review": {"base": {"set_in": ["group"], "local_counts_only_in_official_repositories": True}}}}
        with pytest.raises(MalformedRecord, match="local_counts_only_in_official_repositories"):
            parse_configuration_keys(nowhere, VOCABULARIES)

    def test_members_values_take_precedence_key_by_key(self) -> None:
        facts = {
            "sections": {
                "records": {
                    "decision_citation": {
                        "set_in": ["group", "member"],
                        "values": ["member-uuid-only", "name-and-member-uuid"],
                        "member_values": "when-group-allows",
                    },
                    "citation_style": {"set_in": ["group", "member"], "values": ["short", "long"], "member_values": "when-group-allows"},
                },
                "repository": {"personal_data_permitted": {"set_in": ["repository"], "values": [False, True]}},
            }
        }
        keys = parse_configuration_keys(facts, VOCABULARIES)
        group = {
            group_managed("records"): {
                "decision_citation": {"value": "member-uuid-only", "member_settings_take_precedence": True},
                "citation_style": "short",
            },
            member_file(MEMBER, "records"): {"decision_citation": "name-and-member-uuid", "citation_style": "long"},
        }
        found = settings({group_managed("repository"): {"personal_data_permitted": True}}, group, member_uuid=MEMBER, keys=keys)
        assert found.get("records.decision_citation").value == "name-and-member-uuid"
        assert found.get("records.citation_style").value == "short"

    def test_a_repository_without_personal_data_cites_a_member_by_uuid_alone(self) -> None:
        group = {
            group_managed("records"): {"decision_citation": {"value": "member-uuid-only", "member_settings_take_precedence": True}},
            member_file(MEMBER, "records"): {"decision_citation": "name-and-member-uuid"},
        }
        capped = settings({}, group, member_uuid=MEMBER).get("records.decision_citation")
        assert capped.value == "member-uuid-only" and capped.defined_in.startswith("this repository")
        permitted = {group_managed("repository"): {"personal_data_permitted": True}}
        assert settings(permitted, group, member_uuid=MEMBER).get("records.decision_citation").value == "name-and-member-uuid"

    def test_a_malformed_member_uuid_is_refused(self) -> None:
        with pytest.raises(InvalidArgument):
            settings(member_uuid="someone")

    def test_an_unknown_section_is_refused(self) -> None:
        with pytest.raises(InvalidArgument):
            settings().section("colour")
        with pytest.raises(InvalidArgument):
            settings().every(["colour"])


class TestTheGroupsOwnChoices:
    def test_the_group_may_set_a_key_the_engines_set_for_its_own_workspaces_with_a_warning(self) -> None:
        group = {group_managed("review"): {"guardrails": {"hidden-choice": None}}}
        found = settings({}, group).get("review.guardrails")
        assert "hidden-choice" not in found.value and "explain-back" in found.value
        assert found.warnings and "could break an engine" in found.warnings[0]
        assert settings({}, {}).get("review.guardrails").warnings == ()

    def test_the_groups_own_choice_never_reaches_an_official_repository(self) -> None:
        group = {group_managed("review"): {"guardrails": {"hidden-choice": None}}}
        assert "hidden-choice" in settings({}, group, through_machine=True).get("review.guardrails").value

    def test_a_workspace_of_its_own_still_cannot_set_a_key_the_engines_set(self) -> None:
        # Only the group's own files take the group's choices; a workspace's owners keep to the facts.
        with pytest.raises(MalformedRecord, match="is not set here"):
            settings({group_managed("review"): {"guardrails": {}}}, {}).get("review.guardrails")

    def test_the_group_may_take_an_entry_out_of_a_guard_list_with_a_warning(self) -> None:
        repository = {engine_managed("review"): {"forbidden_strings": ["alpha", "beta"]}}
        group = {group_managed("review"): {"forbidden_strings": {"removes": ["alpha"], "value": ["gamma"]}}}
        found = settings(repository, group, governed=True).get("review.forbidden_strings")
        assert found.value == ["beta", "gamma"] and any("takes `alpha` out" in warning for warning in found.warnings)

    def test_where_members_and_grants_do_not_govern_the_group_takes_no_guard_out(self) -> None:
        repository = {engine_managed("review"): {"forbidden_strings": ["alpha", "beta"]}}
        group = {group_managed("review"): {"forbidden_strings": {"removes": ["alpha"], "value": ["gamma"]}}}
        found = settings(repository, group).get("review.forbidden_strings")
        assert found.value == ["alpha", "beta", "gamma"] and not any("out of" in warning for warning in found.warnings)
        assert any("`removes` passed over" in note for note in found.notes)
        terms = settings({}, {group_managed("lint"): {"forbidden_terms": {"removes": [{"term": KERNEL_TERM}]}}})
        assert [entry["term"] for entry in terms.get("lint.forbidden_terms").value] == [KERNEL_TERM]

    def test_an_official_repository_keeps_the_kernels_guards_whatever_the_group_removes(self) -> None:
        group = {group_managed("lint"): {"forbidden_terms": {"removes": [{"term": KERNEL_TERM}]}}}
        found = settings({}, group, through_machine=True).get("lint.forbidden_terms")
        assert [entry["term"] for entry in found.value] == [KERNEL_TERM] and not found.warnings

    def test_only_the_group_takes_an_entry_out_of_a_guard_list(self) -> None:
        with pytest.raises(MalformedRecord, match="holds only"):
            settings({engine_managed("review"): {"forbidden_strings": {"removes": ["alpha"], "value": []}}}).get("review.forbidden_strings")

    def test_a_key_of_one_checkout_or_one_machine_is_not_the_groups(self) -> None:
        with pytest.raises(MalformedRecord, match="is not set here"):
            settings({}, {group_managed("local"): {"workspace_directory": "/elsewhere"}}).get("local.workspace_directory")

    def test_the_group_workspace_reads_its_own_choices_too(self) -> None:
        files = {group_managed("lint"): {"forbidden_terms": {"removes": [{"term": KERNEL_TERM}]}}}
        found = settings(files, is_group_workspace=True, governed=True).get("lint.forbidden_terms")
        assert found.value == [] and found.warnings
        assert [entry["term"] for entry in settings({}, is_group_workspace=True).get("lint.forbidden_terms").value] == [KERNEL_TERM]


PERMITTED = ".engine-configuration/group-managed/repository.yaml"
MARK = {"member_uuid": MEMBER, "capability": "permit-workspace-content", "ratified_on": "2026-12-19"}


class TestPermissions:
    def test_a_value_that_needs_a_grant_is_refused_without_a_mark(self) -> None:
        with pytest.raises(MalformedRecord, match="turned on only with `enabled_by`"):
            settings({PERMITTED: {"workspace_content_permitted": True}}, governed=True).get("repository.workspace_content_permitted")

    def test_turning_it_off_needs_no_mark(self) -> None:
        found = settings({PERMITTED: {"workspace_content_permitted": False}}).get("repository.workspace_content_permitted")
        assert found.value is False and found.enabled_by is None

    def test_a_mark_whose_grant_holds_turns_it_on_and_is_kept(self) -> None:
        checked: list[Any] = []

        def check_mark(_setting: ConfigurationKey, mark: Any) -> list[str]:
            checked.append(mark)
            return []

        files = {PERMITTED: {"workspace_content_permitted": {"value": True, "enabled_by": MARK}}}
        found = settings(files, governed=True, check_mark=check_mark).get("repository.workspace_content_permitted")
        assert found.value is True and found.enabled_by == MARK and checked == [MARK]

    def test_a_mark_whose_grant_does_not_hold_is_refused(self) -> None:
        files = {PERMITTED: {"workspace_content_permitted": {"value": True, "enabled_by": MARK}}}
        with pytest.raises(MalformedRecord, match="does not entitle it: no grant"):
            settings(files, governed=True, check_mark=lambda _setting, _mark: ["no grant"]).get("repository.workspace_content_permitted")

    def test_a_mark_is_refused_where_no_members_or_grants_govern(self) -> None:
        files = {PERMITTED: {"workspace_content_permitted": {"value": True, "enabled_by": MARK}}}
        with pytest.raises(MalformedRecord, match="no members or grants govern"):
            settings(files, check_mark=lambda _setting, _mark: []).get("repository.workspace_content_permitted")

    def test_the_stricter_of_before_and_within_applies_to_a_governing_key(self) -> None:
        setting = kernel_configuration_keys().named("review.change_signer")
        before = ResolvedSetting(setting.name, "person", "before")
        within = ResolvedSetting(setting.name, "none", "within")
        assert stricter_of(before, within, setting) is before
        assert stricter_of(within, before, setting) is before

    @pytest.mark.parametrize(
        ("path", "governing"),
        [
            (".engine-configuration/engine-managed/review.yaml", True),
            (".engine-configuration/engine-managed/harness.yaml", False),
            (".engine-configuration/group-managed/review.yaml", True),
            (".engine-configuration/group-managed/measurement.yaml", True),
            (".engine-configuration/group-managed/records.yaml", False),
            (".engine-configuration/group-managed/lint.yaml", True),  # the group's own choice of the engines' keys
            (".engine-configuration/group-managed/stop-guard.yaml", True),
            (".engine-configuration/group-managed/harness.yaml", False),
            ("policies/.engine-configuration/group-managed/review.yaml", True),
            (".engine-configuration/presets/quick/review.yaml", True),
            (".engine-configuration/members/x/initialization.yaml", False),
            (".engine-configuration/local/review.yaml", False),
            ("notes/review.yaml", False),
        ],
    )
    def test_a_settings_file_is_governing_by_its_directory(self, path: str, governing: bool) -> None:
        assert is_governing_configuration_file(path) is governing
        assert is_governing_file(path) is governing


class TestPlacement:
    @pytest.mark.parametrize(
        ("path", "in_group_workspace", "place"),
        [
            (".engine-configuration/engine-managed/lint.yaml", False, ("engine", "lint")),
            (".engine-configuration/group-managed/review.yaml", False, ("repository", "review")),
            (".engine-configuration/group-managed/review.yaml", True, ("group", "review")),
            ("a/.engine-configuration/group-managed/review.yaml", False, ("folder", "review")),
            (".engine-configuration/local/review.yaml", False, ("local", "review")),
            (".engine-configuration/presets/quick/review.yaml", True, ("group-preset", "review")),
            (f".engine-configuration/members/{MEMBER}/records.yaml", True, ("member", "records")),
            ("docs/review.yaml", False, None),
        ],
    )
    def test_a_file_is_read_in_the_layer_its_directory_names(self, path: str, in_group_workspace: bool, place: Any) -> None:
        assert configuration_file_place(path, in_group_workspace) == place

    @pytest.mark.parametrize(
        ("path", "in_group_workspace", "problem"),
        [
            (f".engine-configuration/members/{MEMBER}/records.yaml", False, "only in the group workspace"),
            (".engine-configuration/members/someone/records.yaml", True, "not a member"),
            (".engine-configuration/wiring/review.yaml", False, "no layer reads"),
            (".engine-configuration/engine-managed/review.yml", False, "{section}.yaml"),
        ],
    )
    def test_a_file_where_no_layer_reads_is_a_problem(self, path: str, in_group_workspace: bool, problem: str) -> None:
        found = configuration_file_place(path, in_group_workspace)
        assert isinstance(found, str) and problem in found


class TestTheMove:
    def move(self, old: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
        return new_layout(old, kernel_configuration_keys(), kernel_defaults_by_section())

    def test_an_engines_review_file_keeps_only_what_differs_and_splits_the_owners_choices(self) -> None:
        defaults = dict(kernel_defaults_by_section()("review"))
        old = {**defaults, "base": "origin/main", "default_mode": "hybrid", "signing_trial": {"start": "2026-12-01"}}
        old["closed_questions"] = {**(defaults.get("closed_questions") or {}), "workspace_content_permitted_by": MARK}
        files = self.move({".engine-review.yaml": old})
        assert files[engine_managed("review")] == {"base": "origin/main"}
        assert files[group_managed("review")] == {"default_mode": "hybrid"}
        assert files[group_managed("repository")] == {
            "signing_trial": {"start": "2026-12-01"},
            "workspace_content_permitted": {"value": True, "enabled_by": MARK},
        }

    def test_what_the_move_writes_resolves_to_what_the_old_file_held(self) -> None:
        defaults = dict(kernel_defaults_by_section()("review"))
        guardrails = {name: sections for name, sections in defaults["guardrails"].items() if name != "explain-back"}
        old = {**defaults, "guardrails": guardrails, "generated_files": ["a.md"]}
        files = self.move({".engine-review.yaml": old})
        moved = settings(files)
        assert moved.get("review.guardrails").value == guardrails
        assert moved.get("review.generated_files").value == ["a.md"]

    def test_a_key_the_old_file_left_out_keeps_the_old_readers_meaning(self) -> None:
        files = self.move({".engine-lint.yaml": {"governed_dirs": ["decisions"]}})
        assert settings(files).get("lint.index_registries").value == {}
        assert settings(files).get("lint.governed_dirs").value == ["decisions"]

    def test_the_lint_files_repository_keys_move_to_the_owners(self) -> None:
        files = self.move({".engine-lint.yaml": {"personal_data_permitted": True}})
        assert files[group_managed("repository")] == {"personal_data_permitted": True}

    def test_the_local_files_move_to_local(self) -> None:
        files = self.move(
            {
                ".engine-review.local.yaml": {"forbidden_strings": ["Jane"]},
                ".engine-harness.local.yaml": {"unavailable_models": {"claude-code": ["x"]}},
            }
        )
        assert files[".engine-configuration/local/review.yaml"] == {"forbidden_strings": ["Jane"]}
        assert files[".engine-configuration/local/harness.yaml"] == {"unavailable_models": {"claude-code": ["x"]}}

    def test_the_groups_file_moves_by_its_new_names(self) -> None:
        old = {
            "set_at_initialization": {"ratification": "state-to-an-agent"},
            "advanced": {"measurement": {"battery_costs": True}},
            "members": {MEMBER: {"other": {"decision_citation": "name-and-member-uuid"}}},
            "engines": {"steward": {"other": {"manual_compaction": True}}},
        }
        files = self.move({"group-configuration.yaml": old})
        assert files[group_managed("initialization")] == {"ratification": "state-to-an-agent"}
        assert files[group_managed("measurement")] == {"battery_costs": True}
        assert files[member_file(MEMBER, "records")] == {"decision_citation": "name-and-member-uuid"}
        assert files[group_managed("steward")] == {"manual_compaction": True}

    def test_a_members_own_value_a_setting_no_longer_takes_is_refused_by_the_move_and_dropped_when_read_through_it(self) -> None:
        old = {"group-configuration.yaml": {"members": {MEMBER: {"set_at_initialization": {"posture": "permissive"}}}}}
        with pytest.raises(MalformedRecord, match=r"no longer takes; set it for the group"):
            self.move(old)
        assert new_layout(old, kernel_configuration_keys(), kernel_defaults_by_section(), drop_refused_member_values=True) == {}

    def test_a_members_own_measurement_switch_moves_to_their_own_file(self) -> None:
        old = {"group-configuration.yaml": {"members": {MEMBER: {"advanced": {"measurement": {"battery_costs": True}}}}}}
        assert self.move(old) == {member_file(MEMBER, "measurement"): {"battery_costs": True}}

    def test_an_old_group_key_with_no_new_name_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="no name in the configuration directory"):
            self.move({"group-configuration.yaml": {"other": {"colour": "red"}}})


def commit_all(root: Path) -> None:
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "x"],
        check=True,
        capture_output=True,
    )


def write(path: Path, values: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(values))


def group_workspace(root: Path, files: Mapping[str, Any] | None = None) -> Path:
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True, capture_output=True)
    (root / "workspace.yaml").write_text(f"workspace_uuid: {GROUP_WORKSPACE}\nworkspace_slug: group\nworkspace_name: Group\n")
    for relative, values in (files or {}).items():
        write(root / relative, values)
    commit_all(root)
    return root


class TestReadingARepository:
    def test_the_old_layout_in_the_working_tree_is_refused_naming_the_move(self, tmp_path: Path) -> None:
        (tmp_path / ".engine-review.yaml").write_text("base: main\n")
        with pytest.raises(OldConfigurationLayout, match="engine-migrate"):
            read_configuration(tmp_path)

    def test_an_old_local_file_is_read_as_the_new_layout_says_it(self, tmp_path: Path) -> None:
        (tmp_path / ".engine-review.local.yaml").write_text("forbidden_strings: [Jane]\n")
        assert read_configuration(tmp_path).get("review.forbidden_strings").value == ["Jane"]

    def test_the_group_workspace_reads_its_own_settings_where_it_is_read(self, tmp_path: Path) -> None:
        # As any repository's own files are: a change's own settings count, and a revision reads that revision's.
        root = group_workspace(tmp_path / "group", {group_managed("measurement"): {"battery_costs": True}})
        write(root / group_managed("measurement"), {"battery_costs": False})
        assert read_configuration(root).get("measurement.battery_costs").value is False
        assert read_configuration(root, "HEAD").get("measurement.battery_costs").value is True

    def test_a_group_workspace_still_in_the_old_layout_is_read_through_the_move(self, tmp_path: Path) -> None:
        group_workspace(tmp_path / "group", {"group-configuration.yaml": {"advanced": {"measurement": {"battery_costs": True}}}})
        engine = tmp_path / "engine"
        write(engine / engine_managed("lint"), {"members_and_grants_workspace_uuid": GROUP_WORKSPACE})
        write(tmp_path / "home-directory.yaml", {"workspaces": [{"workspace_uuid": GROUP_WORKSPACE, "path": str(tmp_path / "group")}]})
        write(engine / ".engine-configuration/local/local.yaml", {"workspace_directory": str(tmp_path / "home-directory.yaml")})
        assert read_configuration(engine).get("measurement.battery_costs").value is True

    def test_a_named_workspace_not_found_leaves_the_defaults_and_says_why(self, tmp_path: Path) -> None:
        write(tmp_path / engine_managed("lint"), {"members_and_grants_workspace_uuid": GROUP_WORKSPACE})
        found = read_configuration(tmp_path)
        assert found.unresolved is not None and "not in this machine's workspace directory" in found.unresolved
        assert found.get("measurement.battery_costs").defined_in == KERNEL_DEFAULTS


class TestCommands:
    def test_get_answers_many_keys_in_one_call(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        write(tmp_path / engine_managed("review"), {"base": "origin/main"})
        assert config_main(["--root", str(tmp_path), "get", "review.base", "review.change_signer"]) == 0
        assert capsys.readouterr().out.splitlines() == [
            f"review.base\torigin/main\t{engine_managed('review')}",
            f"review.change_signer\tperson\t{KERNEL_DEFAULTS}",
        ]

    def test_get_as_json_with_every_layer(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        write(tmp_path / engine_managed("review"), {"base": "origin/main"})
        assert config_main(["--root", str(tmp_path), "get", "review.base", "--json", "--explain"]) == 0
        document = yaml.safe_load(capsys.readouterr().out)
        found = document["settings"]["review.base"]
        assert found["value"] == "origin/main"
        assert [layer["layer"] for layer in found["layers"]] == ["kernel", "engine"]

    def test_get_a_section(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert config_main(["--root", str(tmp_path), "get", "--section", "measurement"]) == 0
        names = [line.split("\t")[0] for line in capsys.readouterr().out.splitlines()]
        assert (
            names == list(kernel_configuration_keys().in_section("measurement").keys())
            and all(name.startswith("measurement.") for name in names)
        ) or names == [setting.name for setting in kernel_configuration_keys().in_section("measurement").values()]

    def test_get_with_nothing_named_or_an_unknown_key_is_refused(self, tmp_path: Path) -> None:
        assert config_main(["--root", str(tmp_path), "get"]) == 2
        assert config_main(["--root", str(tmp_path), "get", "review.colour"]) == 2
        assert config_main(["--root", str(tmp_path), "get", "review.base", "--member-uuid", "someone"]) == 2

    def test_list_prints_every_setting_without_descriptions_by_default(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert config_main(["--root", str(tmp_path), "list"]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert [line.split("\t")[0] for line in lines] == list(kernel_configuration_keys().keys)
        assert all(len(line.split("\t")) == 3 for line in lines)

    def test_list_with_descriptions(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert config_main(["--root", str(tmp_path), "list", "--section", "review", "--descriptions"]) == 0
        line = capsys.readouterr().out.splitlines()[0]
        assert line.startswith("review.base\t") and len(line.split("\t")) == 4 and line.split("\t")[3]

    def test_describe_prints_a_keys_facts(self, capsys: pytest.CaptureFixture[str]) -> None:
        assert config_main(["describe", "review.change_signer", "--json"]) == 0
        facts = yaml.safe_load(capsys.readouterr().out)["settings"][0]
        assert facts["governing"] is True and facts["strictest_last"] == ["none", "person"]
        assert facts["description"]

    def test_setup_without_answers_and_no_terminal_asks_and_writes_nothing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = group_workspace(tmp_path / "group")
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        assert config_main(["--root", str(root), "setup"]) == 2
        assert "initialization.ratification" in capsys.readouterr().err
        assert not (root / ".engine-configuration").exists()

    def test_setup_writes_the_answers_for_a_member(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = group_workspace(tmp_path / "group")
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        arguments = ["--root", str(root), "setup", "--member-uuid", MEMBER, "--set", "initialization.ratification=state-to-an-agent"]
        assert config_main(arguments) == 0
        written = root / member_file(MEMBER, "initialization")
        assert yaml.safe_load(written.read_text()) == {"ratification": "state-to-an-agent"}
        assert written.read_text().startswith("# Written by `engine-config setup`")

    def test_setup_refuses_a_key_it_does_not_ask(self, tmp_path: Path) -> None:
        root = group_workspace(tmp_path / "group")
        assert config_main(["--root", str(root), "setup", "--set", "measurement.battery_costs=true"]) == 2

    def test_setup_asks_on_a_terminal(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = group_workspace(tmp_path / "group")
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr("builtins.input", lambda _prompt: "")
        assert config_main(["--root", str(root), "setup"]) == 0
        assert yaml.safe_load((root / group_managed("initialization")).read_text()) == {
            "ratification": "read-the-record",
            "posture": "restrictive",
        }


class TestEngineMigrate:
    def test_the_old_files_move_and_the_local_directory_is_ignored(self, tmp_path: Path) -> None:
        (tmp_path / ".engine-review.yaml").write_text("base: origin/main\ndefault_mode: hybrid\n")
        (tmp_path / ".engine-review.local.yaml").write_text("forbidden_strings: [Jane]\n")
        (tmp_path / ".gitignore").write_text(".engine-review.local.yaml\n.venv/\n")
        assert migrate_main([str(tmp_path)]) == 0
        assert not (tmp_path / ".engine-review.yaml").exists() and not (tmp_path / ".engine-review.local.yaml").exists()
        assert yaml.safe_load((tmp_path / engine_managed("review")).read_text())["base"] == "origin/main"
        assert yaml.safe_load((tmp_path / ".engine-configuration/local/review.yaml").read_text()) == {"forbidden_strings": ["Jane"]}
        ignored = (tmp_path / ".gitignore").read_text().splitlines()
        assert ".engine-configuration/local/" in ignored and ".engine-review.local.yaml" in ignored, (
            "another checkout keeps its old file until it moves"
        )
        assert read_configuration(tmp_path).get("review.default_mode").value == "hybrid"
        assert migrate_main([str(tmp_path), "--check"]) == 0

    def test_check_reports_the_old_files_and_changes_nothing(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        (tmp_path / ".engine-lint.yaml").write_text("governed_dirs: [decisions]\n")
        assert migrate_main([str(tmp_path), "--check"]) == 1
        assert ".engine-lint.yaml needs settings-into-one-directory" in capsys.readouterr().out
        assert (tmp_path / ".engine-lint.yaml").exists()

    def test_a_new_file_that_exists_already_is_never_overwritten(self, tmp_path: Path) -> None:
        (tmp_path / ".engine-review.yaml").write_text("base: origin/main\n")
        write(tmp_path / engine_managed("review"), {"base": "main"})
        assert migrate_main([str(tmp_path)]) == 1
        assert (tmp_path / ".engine-review.yaml").exists()
        assert yaml.safe_load((tmp_path / engine_managed("review")).read_text()) == {"base": "main"}


class TestLint:
    def test_the_scaffolded_settings_lint_clean(self, engine_repository: Path) -> None:
        assert lint(engine_repository) == []

    def test_an_unknown_key_a_wrong_value_and_a_misplaced_file_are_found(self, engine_repository: Path) -> None:
        write(engine_repository / group_managed("review"), {"default_mode": "loud"})
        write(engine_repository / engine_managed("review"), {"colour": "red"})
        write(engine_repository / ".engine-configuration/wiring/review.yaml", {})
        findings = [finding for finding in lint(engine_repository) if finding.check_id in {"SETTINGS_FILE", "CONFIGURATION_DESCRIBED"}]
        messages = " ".join(finding.message for finding in findings)
        assert "`colour` is not a key" in messages and "`review.default_mode` is one of" in messages and "no layer reads" in messages

    def test_an_old_layout_file_is_found_naming_the_move(self, engine_repository: Path) -> None:
        (engine_repository / "policies").mkdir()
        (engine_repository / "policies" / ".engine-review.yaml").write_text("change_signer: none\n")
        findings = [finding for finding in lint(engine_repository) if finding.check_id == "SETTINGS_FILE"]
        assert findings and "engine-migrate" in findings[0].message

    def test_a_file_that_does_not_parse_is_found(self, engine_repository: Path) -> None:
        (engine_repository / group_managed("records")).parent.mkdir(parents=True, exist_ok=True)
        (engine_repository / group_managed("records")).write_text("decision_citation: [\n")
        assert "SETTINGS_FILE" in check_ids(lint(engine_repository))


class TestMeasurement:
    def test_the_cost_report_waits_for_the_groups_switch(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group")
        assert review_main(["--root", str(root), "report-costs", "--member-uuid", OTHER_MEMBER]) == 0
        out = capsys.readouterr().out
        assert "not measured" in out and "measurement.battery_costs" in out and "cost:" not in out

    def test_while_nobody_has_chosen_the_member_is_offered_three_answers_and_the_cost(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = group_workspace(tmp_path / "group")
        assert review_main(["--root", str(root), "report-costs", "--member-uuid", OTHER_MEMBER]) == 0
        out = capsys.readouterr().out
        assert f"engine-config set measurement.battery_costs=true --member-uuid {OTHER_MEMBER}" in out
        assert f"engine-config set measurement.battery_costs=false --member-uuid {OTHER_MEMBER}" in out
        assert "engine-config remind-later measurement.battery_costs" in out
        assert "--for-group" in out and "committed" in out and f"made again in {REMIND_LATER_DAYS} days" in out

    def test_the_offer_is_made_once_and_again_after_it_was_put_off(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group")
        first = datetime.date(2026, 12, 1)
        _battery_costs_measured(root, OTHER_MEMBER, first)
        assert "remind-later" in capsys.readouterr().out
        _battery_costs_measured(root, OTHER_MEMBER, first + datetime.timedelta(days=REMIND_LATER_DAYS - 1))
        assert "remind-later" not in capsys.readouterr().out
        _battery_costs_measured(root, OTHER_MEMBER, first + datetime.timedelta(days=REMIND_LATER_DAYS))
        assert "remind-later" in capsys.readouterr().out
        tracked = subprocess.run(["git", "-C", str(root), "ls-files"], check=True, capture_output=True, text=True).stdout
        assert "local.yaml" not in tracked

    def test_remind_later_puts_the_offer_off_for_the_days_asked(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group")
        assert config_main(["--root", str(root), "remind-later", "measurement.battery_costs", "--days", "30"]) == 0
        until = datetime.date.today() + datetime.timedelta(days=30)
        assert until.isoformat() in capsys.readouterr().out
        _battery_costs_measured(root, OTHER_MEMBER, until - datetime.timedelta(days=1))
        assert "remind-later" not in capsys.readouterr().out
        _battery_costs_measured(root, OTHER_MEMBER, until)
        assert "remind-later" in capsys.readouterr().out

    def test_remind_later_refuses_an_unknown_setting_or_no_days(self, tmp_path: Path) -> None:
        root = group_workspace(tmp_path / "group")
        assert config_main(["--root", str(root), "remind-later", "measurement.colour"]) == 2
        assert config_main(["--root", str(root), "remind-later", "measurement.battery_costs", "--days", "0"]) == 2

    def test_a_postponement_that_is_not_a_date_is_refused(self) -> None:
        assert offer_is_due({}, "measurement.battery_costs", datetime.date(2026, 12, 1))
        assert not offer_is_due({"measurement.battery_costs": "2026-12-02"}, "measurement.battery_costs", datetime.date(2026, 12, 1))
        assert offer_is_due({"measurement.other": "2026-12-02"}, "measurement.battery_costs", datetime.date(2026, 12, 1))
        with pytest.raises(MalformedRecord, match="is a date"):
            offer_is_due({"measurement.battery_costs": "soon"}, "measurement.battery_costs", datetime.date(2026, 12, 1))

    def test_a_members_own_answer_ends_the_offer_for_them_only(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group", {member_file(OTHER_MEMBER, "measurement"): {"battery_costs": False}})
        _battery_costs_measured(root, OTHER_MEMBER, datetime.date(2026, 12, 1))
        assert "remind-later" not in capsys.readouterr().out
        _battery_costs_measured(root, MEMBER, datetime.date(2026, 12, 1))
        assert "remind-later" in capsys.readouterr().out

    def test_once_the_group_has_chosen_off_nothing_is_offered(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group", {group_managed("measurement"): {"battery_costs": False}})
        assert review_main(["--root", str(root), "report-costs", "--member-uuid", OTHER_MEMBER]) == 0
        out = capsys.readouterr().out
        assert "not measured" in out and "engine-config set" not in out

    def test_with_the_switch_on_it_is_measured(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = group_workspace(tmp_path / "group", {group_managed("measurement"): {"battery_costs": True}})
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "no-sessions"))
        # Measured, so it goes on to look for the session's transcripts.
        assert review_main(["--root", str(root), "report-costs", "--member-uuid", MEMBER]) == 1
        assert "not measured" not in capsys.readouterr().out


class TestStartingNotices:
    def test_an_official_repository_says_where_the_group_workspace_is_laxer(self) -> None:
        group = {
            group_managed("review"): {"change_signer": "none", "guardrails": {"hidden-choice": None}},
            group_managed("lint"): {"forbidden_terms": {"removes": [{"term": KERNEL_TERM}]}},
        }
        found = laxer_in_the_group_workspace(settings({}, group, through_machine=True))
        assert any(line.startswith("review.change_signer: `none` in the group workspace, `person` here") for line in found)
        assert any(line.startswith("review.guardrails:") and "hidden-choice" in line for line in found)
        assert any(line.startswith("lint.forbidden_terms:") for line in found)
        lines = starting_notices(settings({}, group, through_machine=True))
        assert "its own settings apply here" in lines[0] and len(lines) == len(found) + 1

    def test_nothing_is_said_where_the_group_workspace_is_as_strict_or_stricter(self) -> None:
        stricter = {group_managed("review"): {"forbidden_strings": ["extra"]}}
        assert starting_notices(settings({}, stricter, through_machine=True)) == []
        assert starting_notices(settings({}, {group_managed("review"): {"change_signer": "none"}})) == []  # a workspace

    def test_this_checkouts_private_guard_entries_are_never_compared_or_printed(self) -> None:
        local = {".engine-configuration/local/review.yaml": {"forbidden_strings": ["private-name"]}}
        assert starting_notices(settings({}, {}, through_machine=True, local=local)) == []

    def test_the_command_prints_nothing_when_there_is_nothing_to_say(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert config_main(["--root", str(tmp_path), "notices"]) == 0
        assert capsys.readouterr().out == ""


class TestSettingAtAMembersRequest:
    def test_a_members_own_value_is_written_in_the_group_workspace(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group")
        arguments = ["--root", str(root), "set", "initialization.ratification=state-to-an-agent", "--member-uuid", MEMBER]
        assert config_main(arguments) == 0
        assert yaml.safe_load((root / member_file(MEMBER, "initialization")).read_text()) == {"ratification": "state-to-an-agent"}
        assert read_configuration(root, member_uuid=MEMBER).get("initialization.ratification").value == "state-to-an-agent"
        assert "Commit it in the group workspace" in capsys.readouterr().out

    def test_a_key_that_takes_no_members_value_is_refused_naming_the_groups(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = group_workspace(tmp_path / "group")
        assert config_main(["--root", str(root), "set", "harness.grade_fallback_order=less-capable-first", "--member-uuid", MEMBER]) == 2
        assert "--for-group" in capsys.readouterr().err

    def test_a_change_is_made_only_at_a_named_members_request(self, tmp_path: Path) -> None:
        root = group_workspace(tmp_path / "group")
        assert config_main(["--root", str(root), "set", "initialization.ratification=read-the-record"]) == 2

    def test_a_value_outside_a_keys_values_is_refused(self, tmp_path: Path) -> None:
        root = group_workspace(tmp_path / "group")
        assert config_main(["--root", str(root), "set", "initialization.ratification=shout", "--member-uuid", MEMBER]) == 2
        assert not (root / member_file(MEMBER, "initialization")).exists()

    def test_a_root_signed_file_is_changed_only_by_the_root_or_its_delegate(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = group_workspace(tmp_path / "group")
        arguments = ["--root", str(root), "set", "measurement.battery_costs=true", "--for-group", "--member-uuid", MEMBER]
        assert config_main(arguments) == 2
        assert "root-signed" in capsys.readouterr().err and not (root / group_managed("measurement")).exists()
        monkeypatch.setattr(config_cli, "_may_change_root_signed", lambda _checkout, member: member == MEMBER)
        assert config_main(arguments) == 0
        assert read_configuration(root).get("measurement.battery_costs").value is True

    def test_the_groups_value_keeps_its_precedence_for_members(self, tmp_path: Path) -> None:
        held = {"decision_citation": {"value": "name-and-member-uuid", "member_settings_take_precedence": True}}
        root = group_workspace(tmp_path / "group", {group_managed("records"): held})
        arguments = ["--root", str(root), "set", "records.decision_citation=member-uuid-only", "--for-group", "--member-uuid", MEMBER]
        assert config_main(arguments) == 0
        written = yaml.safe_load((root / group_managed("records")).read_text())
        assert written == {"decision_citation": {"value": "member-uuid-only", "member_settings_take_precedence": True}}

    def test_the_groups_choice_of_an_engines_key_is_written_with_a_warning(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = group_workspace(tmp_path / "group")
        arguments = ["--root", str(root), "set", "harness.standard_grade={design: capable}", "--for-group", "--member-uuid", MEMBER]
        assert config_main(arguments) == 0
        assert "could break an engine" in capsys.readouterr().err

    def test_a_key_turned_on_by_a_grant_is_not_turned_on_here(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group")
        arguments = ["--root", str(root), "set", "repository.workspace_content_permitted=true", "--for-group", "--member-uuid", MEMBER]
        assert config_main(arguments) == 2
        assert "mark naming a grant" in capsys.readouterr().err

    def test_without_a_group_workspace_it_says_why(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        arguments = ["--root", str(tmp_path), "set", "initialization.ratification=read-the-record", "--member-uuid", MEMBER]
        assert config_main(arguments) == 2
        assert "group workspace was not found" in capsys.readouterr().err


class TestTheGroupsChoicesInLint:
    def test_the_groups_choice_of_an_engines_key_is_warned_of_never_refused(self, tmp_path: Path) -> None:
        lint_settings = {"workspace_identity_file": "workspace.yaml", "index_registries": {}, "governed_dirs": []}
        root = group_workspace(tmp_path / "group", {engine_managed("lint"): lint_settings})
        write(root / group_managed("review"), {"guardrails": {"hidden-choice": None}})
        findings = [finding for finding in lint(root) if finding.check_id in {"GROUP_ENGINE_OVERRIDE", "SETTINGS_FILE"}]
        assert [finding.check_id for finding in findings] == ["GROUP_ENGINE_OVERRIDE"]
        write(root / group_managed("review"), {"default_mode": "hybrid"})
        assert "GROUP_ENGINE_OVERRIDE" not in check_ids(lint(root))


class TestNoWorkspacePointerIsCommitted:
    def test_a_local_file_is_never_committed_anywhere(self) -> None:
        for path in (".engine-configuration/local/local.yaml", ".engine-review.local.yaml", "nested/.engine-workspace.local.yaml"):
            for is_workspace in (False, True):
                assert check_ids(check_workspace_paths([path], is_workspace, lambda _path: "", None)) == ["WORKSPACE_PATH_TRACKED"]

    def test_outside_a_workspace_no_workspace_and_no_workspace_directory_is_committed(self) -> None:
        texts = {"notes/workspaces.yaml": "workspaces: [{workspace_uuid: x, path: /somewhere}]\n", "other/workspaces.yaml": "a: 1\n"}
        paths = ["career/workspace.yaml", "notes/workspaces.yaml", "other/workspaces.yaml", "README.md"]
        found = check_workspace_paths(paths, False, texts.__getitem__, None)
        assert [finding.path for finding in found] == ["career/workspace.yaml", "notes/workspaces.yaml"]
        assert check_workspace_paths(["workspace.yaml"], True, texts.__getitem__, None) == []

    def test_an_engine_names_no_workspace(self) -> None:
        found = check_workspace_paths([], False, lambda _path: "", ".engine-configuration/engine-managed/lint.yaml")
        assert [finding.path for finding in found] == [".engine-configuration/engine-managed/lint.yaml"]

    def test_lint_finds_a_committed_local_file_but_not_an_ignored_one(self, tmp_path: Path) -> None:
        root = group_workspace(tmp_path / "group")  # a workspace, so its own identity file is its own
        write(root / ".engine-configuration/local/local.yaml", {"workspace_directory": "/somewhere"})
        assert [finding.path for finding in lint(root) if finding.check_id == "WORKSPACE_PATH_TRACKED"] == [
            ".engine-configuration/local/local.yaml"
        ]
        (root / ".gitignore").write_text(".engine-configuration/local/\n")
        assert "WORKSPACE_PATH_TRACKED" not in check_ids(lint(root))

    def test_lint_finds_a_workspace_committed_inside_an_engine(self, engine_repository: Path) -> None:
        subprocess.run(["git", "init", "-q", str(engine_repository)], check=True, capture_output=True)
        (engine_repository / "my-workspace").mkdir()
        (engine_repository / "my-workspace" / "workspace.yaml").write_text("workspace_uuid: x\n")
        found = [finding.path for finding in lint(engine_repository) if finding.check_id == "WORKSPACE_PATH_TRACKED"]
        assert found == ["my-workspace/workspace.yaml"]

    def test_the_check_cannot_be_lowered(self) -> None:
        assert "WORKSPACE_PATH_TRACKED" in FAIL_CLOSED_CHECK_IDS
