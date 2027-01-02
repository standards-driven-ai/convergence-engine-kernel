"""The group's configuration: its options read from the registry, the file checked against them, a setting resolved in
order, setup's answers, the reader finding the group workspace, lint, and the measurement opt-in it gates."""

import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any, ClassVar

import pytest
import yaml

from convergence_engine_kernel.context_retrieval.text_budget import read_text_budget
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.group_configuration.cli import main as config_main
from convergence_engine_kernel.group_configuration.options import GROUP_CONFIGURATION_FILE, parse_options, tier_section
from convergence_engine_kernel.group_configuration.reading import (
    DELEGATE_BRIEF_KEY,
    kernel_options,
    locate_group_workspace,
    personal_data_permitted,
    read_group_settings,
)
from convergence_engine_kernel.group_configuration.settings import (
    REGISTRY_DEFAULT,
    GroupConfiguration,
    ResolvedOption,
    group_configuration_problems,
    within_repository_limits,
)
from convergence_engine_kernel.group_configuration.setup import first_tier, parse_answer, parse_assignment, question, with_answers
from convergence_engine_kernel.harness.model_grades import GRADE_FALLBACK_ORDER_KEY
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.measures.report import MEASURE_TITLES
from convergence_engine_kernel.measures.switches import switch_key
from convergence_engine_kernel.review.cli import main as review_main
from tests.conftest import check_ids, fixed_uuid, lint

TIERS = read_vocabulary("configuration-option-tiers")
MEMBER = fixed_uuid(41, 4)
OTHER_MEMBER = fixed_uuid(42, 4)
WORKSPACE = fixed_uuid(43, 4)
CITATION = "other.decision_citation"
RATIFICATION = "set_at_initialization.ratification"
POSTURE = "set_at_initialization.posture"
BATTERY_COSTS = "advanced.measurement.battery_costs"
TEXT_BUDGET = "advanced.context_text_budget_tokens"

REGISTRY = """---
registry_uuid: 00000000-0000-4000-8000-000000000001
registry_slug: configuration-keys
title: "Configuration Keys"
document_schema_version: 2
standing: active
---

# Configuration Keys

## group-configuration.yaml

| Key | Values | Default | Ruled by | Description |
| --- | --- | --- | --- | --- |
| `other` | Mapping | Not set | r | Parent |
| `other.colour` | `red` or `blue` | `red` | r | The colour |
| `advanced` | Mapping | Not set | r | Parent |
| `advanced.loud` | `true` or `false` | `false` | r | Whether it is loud |
| `members` | Mapping | Not set | r | Members |

## group-configuration.yaml in a subdirectory

| Key | Values | Default | Ruled by | Description |
| --- | --- | --- | --- | --- |
| `other` | Mapping | Not set | r | Parent |
| `other.colour` | `red` or `blue` | The value above it | r | The colour here |
"""


ZONE_ROW = "| `other.zone` | `UTC` or an IANA time zone name | `UTC` | r | The zone |"


def files_reader(files: Mapping[str, Any]) -> Any:
    return lambda relative: files.get(relative)


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)


def commit_all(root: Path) -> None:
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "settings")


def group_workspace(root: Path, configuration: Mapping[str, Any] | None, workspace_uuid: str = WORKSPACE) -> Path:
    """A workspace holding its own members and grants, with its identity and configuration committed on main."""
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    (root / "workspace.yaml").write_text(f"workspace_uuid: {workspace_uuid}\nworkspace_slug: group\nworkspace_name: Group\n")
    if configuration is not None:
        (root / GROUP_CONFIGURATION_FILE).write_text(yaml.safe_dump(dict(configuration)))
    commit_all(root)
    return root


class TestOptions:
    def test_the_kernels_options_carry_tier_values_default_and_cascade(self) -> None:
        options = kernel_options()
        measure_switches = {switch_key(slug) for slug in MEASURE_TITLES}
        known = {
            RATIFICATION,
            POSTURE,
            CITATION,
            BATTERY_COSTS,
            GRADE_FALLBACK_ORDER_KEY,
            TEXT_BUDGET,
            "advanced.context_manifest_budget_tokens",
            DELEGATE_BRIEF_KEY,
            "advanced.assumptions.gap_filling",
            "advanced.assumptions.unasked_overturns",
            "advanced.assumptions.unasked_overturns_of_accepted",
            "advanced.assumptions.gap_in_optional",
            "advanced.assumptions.gaps_proposed_as_standard_changes",
            "advanced.assumptions.no_view_revisions",
            "advanced.assumptions.settled_overturns_told",
            "other.commit_timezone",
            *measure_switches,
        }
        assert set(options) == known
        assert (
            options[DELEGATE_BRIEF_KEY].values == ("off", "purpose-summary", "full-brief") and options[DELEGATE_BRIEF_KEY].default == "off"
        )
        assert options[TEXT_BUDGET].values == (2000, 4000, 8000, 16000, 32000) and options[TEXT_BUDGET].default == 4000
        assert options[TEXT_BUDGET].tier == "advanced" and not options[TEXT_BUDGET].cascades
        assert options[GRADE_FALLBACK_ORDER_KEY].tier == "advanced"
        assert all(options[key].default is False and options[key].tier == "advanced" for key in measure_switches)
        assert options[RATIFICATION].tier == "set-at-initialization"
        assert options[CITATION].values == ("member-uuid-only", "name-and-member-uuid")
        assert options[CITATION].default == "member-uuid-only" and options[CITATION].cascades
        assert options[BATTERY_COSTS].default is False and options[BATTERY_COSTS].tier == "advanced"
        assert not options[BATTERY_COSTS].cascades

    def test_the_commit_timezone_takes_utc_or_any_zone(self) -> None:
        option = kernel_options()["other.commit_timezone"]
        assert (option.tier, option.default, option.open_kind) == ("other", "UTC", "an IANA time zone name")
        assert option.accepts("Europe/Paris") and not option.accepts("Nowhere/Here")

    def test_every_tier_has_a_section_name(self) -> None:
        assert {tier_section(tier) for tier in TIERS} == {"set_at_initialization", "other", "advanced"}

    def test_an_engines_options_sit_under_its_slug(self) -> None:
        options = parse_options(REGISTRY, TIERS, engine_slug="steward")
        assert set(options) == {"engines.steward.other.colour", "engines.steward.advanced.loud"}

    @pytest.mark.parametrize(
        ("row", "expected"),
        [
            ("| `colour.x` | `a` or `b` | `a` | r | d |", "starts with a tier's section"),
            ("| `other.x` | `a` | `a` | r | d |", "at least two different values"),
            ("| `other.x` | `a` or `a` | `a` | r | d |", "at least two different values"),
            ("| `other.x` | `a` or `b` | `c` | r | d |", "its default is one of its values"),
            ("| `other.x` | `a` or `b` | Not set | r | d |", "its default is one of its values"),
            ("| `other.x` | `a` or `b` | `a` | r |  |", "has no description"),
        ],
    )
    def test_a_row_that_is_not_an_option_is_refused(self, row: str, expected: str) -> None:
        text = REGISTRY.replace("| `members` |", row + "\n| `members` |")
        with pytest.raises(MalformedDocument, match=expected):
            parse_options(text, TIERS)

    def test_a_whole_number_value_reads_as_an_integer_and_a_word_as_text(self) -> None:
        text = REGISTRY.replace("| `members` |", "| `advanced.size` | `10` or `20` | `20` | r | How big |\n| `members` |")
        option = parse_options(text, TIERS)["advanced.size"]
        assert (option.values, option.default) == ((10, 20), 20)
        assert parse_options(text, TIERS)["other.colour"].values == ("red", "blue")

    def test_an_open_kind_takes_any_value_of_its_kind_beside_those_listed(self) -> None:
        text = REGISTRY.replace("| `members` |", f"{ZONE_ROW}\n| `members` |")
        option = parse_options(text, TIERS)["other.zone"]
        assert (option.open_kind, option.default) == ("an IANA time zone name", "UTC")
        assert option.accepts("UTC") and option.accepts("Europe/Paris") and option.accepts("America/New_York")
        assert not option.accepts("Mars/Olympus") and not option.accepts(True) and not option.accepts(3)

    def test_a_closed_option_takes_only_its_listed_values(self) -> None:
        option = parse_options(REGISTRY, TIERS)["other.colour"]
        assert option.open_kind is None
        assert option.accepts("red") and not option.accepts("Europe/Paris")

    def test_an_option_listing_one_value_and_no_open_kind_is_refused(self) -> None:
        text = REGISTRY.replace("| `members` |", "| `other.zone` | `UTC`, a zone | `UTC` | r | Zone |\n| `members` |")
        with pytest.raises(MalformedDocument, match="names an open kind of value"):
            parse_options(text, TIERS)

    def test_a_cascading_row_must_be_an_option(self) -> None:
        text = REGISTRY.replace("| `other.colour` | `red` or `blue` | The value above it |", "| `other.size` | `s` or `m` | x |")
        with pytest.raises(MalformedDocument, match=r"other\.size is not an option"):
            parse_options(text, TIERS)


class TestChecking:
    options = parse_options(REGISTRY, TIERS)

    def problems(self, raw: Any, at_root: bool = True) -> list[tuple[str, str]]:
        return [(problem.check_id, problem.message) for problem in group_configuration_problems(raw, self.options, "f", at_root)]

    def test_a_valid_file_has_no_problems(self) -> None:
        raw = {
            "other": {"colour": "blue"},
            "advanced": {"loud": True},
            "members": {MEMBER: {"other": {"colour": "red"}}},
            "engines": {"unknown-engine": {"anything": 1}},
        }
        assert self.problems(raw) == []

    def test_an_absent_file_has_no_problems(self) -> None:
        assert self.problems(None) == []

    def test_an_unknown_key_is_refused_naming_the_migrate_command(self) -> None:
        found = self.problems({"other": {"color": "blue"}})
        assert [check_id for check_id, _ in found] == ["CONFIGURATION_DESCRIBED"]
        assert "`other.color`" in found[0][1] and "engine-migrate" in found[0][1]

    def test_an_unknown_section_is_refused(self) -> None:
        assert [check_id for check_id, _ in self.problems({"basic": {}})] == ["CONFIGURATION_DESCRIBED"]

    @pytest.mark.parametrize("value", ["green", "true", 1, None, ["red"]])
    def test_a_value_outside_the_options_values_is_refused(self, value: Any) -> None:
        raw = {"other": {"colour": value}} if value != "true" else {"advanced": {"loud": "true"}}
        found = self.problems(raw)
        assert [check_id for check_id, _ in found] == ["GROUP_CONFIGURATION"]
        assert "is one of" in found[0][1]

    @pytest.mark.parametrize(("value", "problems"), [(8000, 0), ("8000", 1), (3000, 1), (True, 1)])
    def test_a_whole_number_option_takes_only_its_listed_numbers(self, value: Any, problems: int) -> None:
        found = group_configuration_problems({"advanced": {"context_text_budget_tokens": value}}, kernel_options(), "f", True)
        assert len(found) == problems

    def test_an_open_kinds_value_is_checked_by_its_kind(self) -> None:
        options = parse_options(REGISTRY.replace("| `members` |", f"{ZONE_ROW}\n| `members` |"), TIERS)
        assert group_configuration_problems({"other": {"zone": "Europe/Paris"}}, options, GROUP_CONFIGURATION_FILE, at_root=True) == []
        problems = group_configuration_problems({"other": {"zone": "Nowhere/Here"}}, options, GROUP_CONFIGURATION_FILE, at_root=True)
        assert [problem.message for problem in problems] == [
            f"{GROUP_CONFIGURATION_FILE}: `other.zone` is one of `UTC` or an IANA time zone name, not `Nowhere/Here`"
        ]
        assert parse_answer(options["other.zone"], "Asia/Tokyo") == "Asia/Tokyo"
        with pytest.raises(InvalidArgument):
            parse_answer(options["other.zone"], "Nowhere/Here")

    def test_a_section_that_is_not_a_mapping_is_refused(self) -> None:
        assert [check_id for check_id, _ in self.problems({"other": "blue"})] == ["GROUP_CONFIGURATION"]

    def test_a_file_that_is_not_a_mapping_is_refused(self) -> None:
        assert [check_id for check_id, _ in self.problems(["other"])] == ["GROUP_CONFIGURATION"]

    def test_members_are_named_by_version_4_uuid(self) -> None:
        found = self.problems({"members": {"someone": {}, fixed_uuid(5, 7): {}}})
        assert [check_id for check_id, _ in found] == ["GROUP_CONFIGURATION", "GROUP_CONFIGURATION"]

    def test_a_members_settings_are_checked_like_the_groups(self) -> None:
        found = self.problems({"members": {MEMBER: {"other": {"colour": "green"}, "members": {}}}})
        assert [check_id for check_id, _ in found] == ["GROUP_CONFIGURATION", "CONFIGURATION_DESCRIBED"]

    def test_a_known_engines_settings_are_checked(self) -> None:
        options = {**self.options, **parse_options(REGISTRY, TIERS, engine_slug="steward")}
        found = group_configuration_problems({"engines": {"steward": {"other": {"colour": "green"}}}}, options, "f", True)
        assert [problem.check_id for problem in found] == ["GROUP_CONFIGURATION"]

    def test_a_subdirectory_holds_only_options_that_cascade(self) -> None:
        assert self.problems({"other": {"colour": "blue"}}, at_root=False) == []
        found = self.problems({"advanced": {"loud": True}, "members": {}}, at_root=False)
        assert [check_id for check_id, _ in found] == ["CONFIGURATION_DESCRIBED", "CONFIGURATION_DESCRIBED"]


class TestResolution:
    options = parse_options(REGISTRY, TIERS)
    root: ClassVar[dict[str, Any]] = {
        "other": {"colour": "blue"},
        "members": {MEMBER: {"other": {"colour": "red"}, "advanced": {"loud": True}}},
    }

    def configuration(self, extra: Mapping[str, Any] | None = None) -> GroupConfiguration:
        return GroupConfiguration(self.options, files_reader({GROUP_CONFIGURATION_FILE: self.root, **(extra or {})}))

    def test_an_unset_option_takes_the_registrys_default(self) -> None:
        empty = GroupConfiguration(self.options, files_reader({}))
        assert empty.setting("other.colour") == ResolvedOption("red", REGISTRY_DEFAULT)
        assert self.configuration().setting("advanced.loud") == ResolvedOption(False, REGISTRY_DEFAULT)

    def test_the_groups_setting_replaces_the_default(self) -> None:
        assert self.configuration().setting("other.colour") == ResolvedOption("blue", GROUP_CONFIGURATION_FILE)

    def test_a_members_own_setting_replaces_the_groups_for_that_member_only(self) -> None:
        configuration = self.configuration()
        assert configuration.setting("other.colour", MEMBER).value == "red"
        assert configuration.setting("other.colour", MEMBER).defined_in.endswith(f"members.{MEMBER}")
        assert configuration.setting("other.colour", OTHER_MEMBER).value == "blue"
        assert configuration.setting("advanced.loud", MEMBER).value is True

    def test_a_subdirectory_binds_every_member_beneath_it(self) -> None:
        configuration = self.configuration({f"policies/{GROUP_CONFIGURATION_FILE}": {"other": {"colour": "blue"}}})
        assert configuration.setting("other.colour", MEMBER, "policies/a.md") == ResolvedOption(
            "blue", f"policies/{GROUP_CONFIGURATION_FILE}"
        )
        assert configuration.setting("other.colour", MEMBER, "notes/a.md").value == "red"
        assert configuration.setting("other.colour", MEMBER).value == "red"

    def test_the_deepest_subdirectory_decides(self) -> None:
        configuration = self.configuration(
            {
                f"policies/{GROUP_CONFIGURATION_FILE}": {"other": {"colour": "blue"}},
                f"policies/drafts/{GROUP_CONFIGURATION_FILE}": {"other": {"colour": "red"}},
            }
        )
        assert configuration.setting("other.colour", OTHER_MEMBER, "policies/drafts/a.md").value == "red"
        assert configuration.setting("other.colour", OTHER_MEMBER, "policies/a.md").value == "blue"

    def test_a_subdirectory_holding_an_option_that_does_not_cascade_is_refused(self) -> None:
        configuration = self.configuration({f"policies/{GROUP_CONFIGURATION_FILE}": {"advanced": {"loud": True}}})
        with pytest.raises(MalformedDocument, match=r"`advanced` is not a setting"):
            configuration.setting("other.colour", path="policies/a.md")

    def test_a_path_does_not_change_an_option_that_does_not_cascade(self) -> None:
        configuration = self.configuration({f"policies/{GROUP_CONFIGURATION_FILE}": {"other": {"colour": "red"}}})
        assert configuration.setting("advanced.loud", MEMBER, "policies/a.md").value is True

    def test_an_unknown_option_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="not an option"):
            self.configuration().setting("other.size")

    def test_a_malformed_root_file_is_refused_when_read(self) -> None:
        with pytest.raises(MalformedDocument, match="engine-migrate"):
            GroupConfiguration(self.options, files_reader({GROUP_CONFIGURATION_FILE: {"other": {"color": "x"}}}))

    def test_a_repository_without_personal_data_cites_by_uuid_alone(self) -> None:
        named = ResolvedOption("name-and-member-uuid", GROUP_CONFIGURATION_FILE)
        assert within_repository_limits(CITATION, named, personal_data_permitted=False).value == "member-uuid-only"
        assert within_repository_limits(CITATION, named, personal_data_permitted=True) == named
        assert within_repository_limits("other.colour", ResolvedOption("x", "f"), personal_data_permitted=False).value == "x"


class TestSetup:
    options = kernel_options()

    def test_setup_asks_the_first_tier_only(self) -> None:
        assert [option.key for option in first_tier(self.options)] == [RATIFICATION, POSTURE]
        assert [option.key for option in first_tier(self.options, for_member=True)] == [RATIFICATION]
        assert "read-the-record (default)" in question(self.options[RATIFICATION])

    def test_an_answer_is_one_of_the_values_and_empty_takes_the_default(self) -> None:
        option = self.options[RATIFICATION]
        assert parse_answer(option, " state-to-an-agent ") == "state-to-an-agent"
        assert parse_answer(option, "") == "read-the-record"
        assert parse_answer(self.options[BATTERY_COSTS], "true") is True
        with pytest.raises(InvalidArgument, match="read-the-record"):
            parse_answer(option, "maybe")

    def test_an_assignment_names_an_option(self) -> None:
        assert parse_assignment(self.options, f"{BATTERY_COSTS}=true") == (BATTERY_COSTS, True)
        for bad in ("other.size=x", BATTERY_COSTS):
            with pytest.raises(InvalidArgument):
                parse_assignment(self.options, bad)

    def test_answers_go_to_the_group_or_to_one_member_without_changing_the_input(self) -> None:
        raw = {"other": {"decision_citation": "member-uuid-only"}}
        group = with_answers(raw, {RATIFICATION: "state-to-an-agent"}, None)
        assert group == {"other": {"decision_citation": "member-uuid-only"}, "set_at_initialization": {"ratification": "state-to-an-agent"}}
        member = with_answers(raw, {"other.decision_citation": "name-and-member-uuid"}, MEMBER)
        assert member["members"][MEMBER] == {"other": {"decision_citation": "name-and-member-uuid"}}
        assert raw == {"other": {"decision_citation": "member-uuid-only"}}


class TestReading:
    def test_the_context_tools_text_budget_is_read_from_the_groups_settings(self, tmp_path: Path) -> None:
        root = group_workspace(tmp_path / "group", {"advanced": {"context_text_budget_tokens": 16000}})
        budget = read_text_budget(root)
        assert (budget.tokens, budget.defined_in, budget.unresolved) == (16000, GROUP_CONFIGURATION_FILE, None)

    def test_a_repository_naming_no_workspace_reads_its_own_default_branch(self, tmp_path: Path) -> None:
        root = group_workspace(tmp_path / "group", {"advanced": {"measurement": {"battery_costs": True}}})
        (root / GROUP_CONFIGURATION_FILE).write_text("advanced: {measurement: {battery_costs: false}}\n")
        settings = read_group_settings(root)
        assert settings.unresolved is None
        assert settings.configuration.setting(BATTERY_COSTS).value is True  # the uncommitted change is not relied on

    def test_a_named_workspace_is_found_through_the_machines_directory(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        workspace = tmp_path / "group"
        group_workspace(workspace, {"members": {MEMBER: {"other": {"decision_citation": "name-and-member-uuid"}}}})
        engine = tmp_path / "engine"
        engine.mkdir()
        (engine / ".engine-lint.yaml").write_text(f"members_and_grants_workspace_uuid: {WORKSPACE}\n")
        directory = tmp_path / "workspaces.yaml"
        directory.write_text(yaml.safe_dump({"workspaces": [{"workspace_uuid": WORKSPACE, "path": str(workspace)}]}))
        monkeypatch.setenv("ENGINE_WORKSPACE_DIRECTORY", str(directory))
        assert locate_group_workspace(engine).root == workspace
        assert read_group_settings(engine).configuration.setting(CITATION, MEMBER).value == "name-and-member-uuid"

    def test_a_workspace_not_found_leaves_the_defaults_and_says_why(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        engine = tmp_path / "engine"
        engine.mkdir()
        (engine / ".engine-lint.yaml").write_text(f"members_and_grants_workspace_uuid: {WORKSPACE}\n")
        monkeypatch.setenv("ENGINE_WORKSPACE_DIRECTORY", str(tmp_path / "absent.yaml"))
        settings = read_group_settings(engine)
        assert settings.unresolved is not None and "not in this machine's workspace directory" in settings.unresolved
        assert settings.configuration.setting(BATTERY_COSTS) == ResolvedOption(False, REGISTRY_DEFAULT)

    def test_personal_data_is_permitted_only_when_declared(self, tmp_path: Path) -> None:
        assert not personal_data_permitted(tmp_path)
        (tmp_path / ".engine-lint.yaml").write_text("personal_data_permitted: true\n")
        assert personal_data_permitted(tmp_path)


class TestCommand:
    def test_get_prints_the_value_and_where_it_was_set(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group", {"members": {MEMBER: {"other": {"decision_citation": "name-and-member-uuid"}}}})
        (root / ".engine-lint.yaml").write_text("personal_data_permitted: true\n")
        assert config_main(["--root", str(root), "get", CITATION, "--member-uuid", MEMBER]) == 0
        assert capsys.readouterr().out == f"name-and-member-uuid\t{GROUP_CONFIGURATION_FILE} members.{MEMBER}\n"
        (root / ".engine-lint.yaml").write_text("personal_data_permitted: false\n")
        assert config_main(["--root", str(root), "get", CITATION, "--member-uuid", MEMBER]) == 0
        assert capsys.readouterr().out.startswith("member-uuid-only\tthis repository")

    def test_list_prints_every_option(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group", None)
        assert config_main(["--root", str(root), "list"]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert [line.split("\t")[0] for line in lines] == list(kernel_options())

    def test_an_unknown_key_or_a_malformed_member_is_refused(self, tmp_path: Path) -> None:
        root = group_workspace(tmp_path / "group", None)
        assert config_main(["--root", str(root), "get", "other.size"]) == 2
        assert config_main(["--root", str(root), "get", CITATION, "--member-uuid", "someone"]) == 2

    def test_setup_without_answers_and_no_terminal_asks_and_writes_nothing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = group_workspace(tmp_path / "group", None)
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        assert config_main(["--root", str(root), "setup"]) == 2
        assert RATIFICATION in capsys.readouterr().err
        assert not (root / GROUP_CONFIGURATION_FILE).exists()

    def test_setup_writes_the_answers_for_a_member(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = group_workspace(tmp_path / "group", None)
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        arguments = ["--root", str(root), "setup", "--member-uuid", MEMBER, "--set", f"{RATIFICATION}=state-to-an-agent"]
        assert config_main([*arguments, "--set", f"{BATTERY_COSTS}=true"]) == 0
        written = yaml.safe_load((root / GROUP_CONFIGURATION_FILE).read_text())
        assert written == {
            "members": {
                MEMBER: {
                    "set_at_initialization": {"ratification": "state-to-an-agent"},
                    "advanced": {"measurement": {"battery_costs": True}},
                }
            }
        }
        assert (root / GROUP_CONFIGURATION_FILE).read_text().startswith("# The group's settings")

    def test_setup_asks_on_a_terminal(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = group_workspace(tmp_path / "group", None)
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr("builtins.input", lambda _prompt: "")
        assert config_main(["--root", str(root), "setup"]) == 0
        assert yaml.safe_load((root / GROUP_CONFIGURATION_FILE).read_text()) == {
            "set_at_initialization": {"ratification": "read-the-record", "posture": "restrictive"}
        }

    def test_setup_runs_only_in_the_group_workspace(self, tmp_path: Path) -> None:
        engine = tmp_path / "engine"
        engine.mkdir()
        (engine / ".engine-lint.yaml").write_text(f"members_and_grants_workspace_uuid: {WORKSPACE}\n")
        assert config_main(["--root", str(engine), "setup", "--set", f"{RATIFICATION}=read-the-record"]) == 2
        assert not (engine / GROUP_CONFIGURATION_FILE).exists()


class TestLint:
    def test_a_valid_file_lints_clean(self, engine_repository: Path) -> None:
        (engine_repository / GROUP_CONFIGURATION_FILE).write_text("advanced:\n  measurement:\n    battery_costs: true\n")
        assert lint(engine_repository) == []

    def test_an_unknown_key_and_a_wrong_value_are_found(self, engine_repository: Path) -> None:
        (engine_repository / GROUP_CONFIGURATION_FILE).write_text("other:\n  decision_citation: by-name\n  colour: red\n")
        assert sorted(check_ids(lint(engine_repository))) == ["CONFIGURATION_DESCRIBED", "GROUP_CONFIGURATION"]

    def test_a_subdirectory_file_is_held_to_the_options_that_cascade(self, engine_repository: Path) -> None:
        (engine_repository / "policies").mkdir()
        (engine_repository / "policies" / GROUP_CONFIGURATION_FILE).write_text("other:\n  decision_citation: member-uuid-only\n")
        assert lint(engine_repository) == []
        (engine_repository / "policies" / GROUP_CONFIGURATION_FILE).write_text("advanced:\n  measurement:\n    battery_costs: true\n")
        findings = lint(engine_repository)
        assert check_ids(findings) == ["CONFIGURATION_DESCRIBED"] and findings[0].path == f"policies/{GROUP_CONFIGURATION_FILE}"

    def test_a_file_that_does_not_parse_is_found(self, engine_repository: Path) -> None:
        (engine_repository / GROUP_CONFIGURATION_FILE).write_text("other: [\n")
        assert check_ids(lint(engine_repository)) == ["GROUP_CONFIGURATION"]

    def test_personal_data_permitted_is_true_or_false(self, engine_repository: Path) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(config.read_text() + "personal_data_permitted: true\n")
        assert lint(engine_repository) == []
        config.write_text(config.read_text().replace("personal_data_permitted: true", "personal_data_permitted: yes please"))
        with pytest.raises(MalformedDocument, match="personal_data_permitted"):
            lint(engine_repository)

    def test_an_undescribed_selection_key_is_found(self, engine_repository: Path) -> None:
        (engine_repository / "selected-modules.yaml").write_text("sources: []\nmodules: []\nchannels: []\n")
        findings = [finding for finding in lint(engine_repository) if finding.check_id == "CONFIGURATION_DESCRIBED"]
        assert [finding.message for finding in findings] == ["`channels` is not described in `registry:configuration-keys`"]


class TestMeasurementOptIn:
    def test_the_cost_report_waits_for_the_members_opt_in(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = group_workspace(tmp_path / "group", {"members": {MEMBER: {"advanced": {"measurement": {"battery_costs": True}}}}})
        assert review_main(["--root", str(root), "report-costs", "--member-uuid", OTHER_MEMBER]) == 0
        out = capsys.readouterr().out
        assert "not measured" in out and BATTERY_COSTS in out and "cost:" not in out

    def test_an_opted_in_member_is_measured(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = group_workspace(tmp_path / "group", {"members": {MEMBER: {"advanced": {"measurement": {"battery_costs": True}}}}})
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "no-sessions"))
        # Measured, so it goes on to look for the session's transcripts.
        assert review_main(["--root", str(root), "report-costs", "--member-uuid", MEMBER]) == 1
        assert "not measured" not in capsys.readouterr().out
