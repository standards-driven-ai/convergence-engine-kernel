"""This machine's settings: the group workspace it acts for and its host UUID, how the configuration reader finds the group
workspace through them, and the `engine-config machine` commands that write them."""

import subprocess
from pathlib import Path

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.grants.workspaces import WorkspaceRecords, read_workspace_directory, register_workspace, workspace_uuid_at
from convergence_engine_kernel.group_configuration.cli import main as config_main
from convergence_engine_kernel.group_configuration.options import GROUP_CONFIGURATION_FILE
from convergence_engine_kernel.group_configuration.reading import is_its_own_group_workspace, locate_group_workspace, read_group_settings
from convergence_engine_kernel.group_configuration.settings import REGISTRY_DEFAULT
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.machine_settings import (
    MachineSettingMissing,
    MachineSettings,
    host_uuid,
    locate_machine_group_workspace,
    machine_group_records,
    machine_group_workspace,
    machine_settings_file,
    mint_host_uuid,
    parse_machine_settings,
    read_machine_settings,
    set_group_workspace,
)
from tests.conftest import fixed_uuid

GROUP = fixed_uuid(51, 4)
OTHER_GROUP = fixed_uuid(52, 4)
CITATION = "other.decision_citation"
MEMBER = fixed_uuid(53, 4)


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)


def workspace(root: Path, workspace_uuid: str, citation: str | None = None, battery_costs: bool | None = None) -> Path:
    """A workspace with its identity, and optionally a member's citation choice or the group's cost report, committed on main."""
    root.mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    (root / "workspace.yaml").write_text(f"workspace_uuid: {workspace_uuid}\nworkspace_slug: group\nworkspace_name: Group\n")
    configuration: dict[str, object] = {}
    if citation is not None:
        configuration["members"] = {MEMBER: {"other": {"decision_citation": citation}}}
    if battery_costs is not None:
        configuration["advanced"] = {"measurement": {"battery_costs": battery_costs}}
    if configuration:
        (root / GROUP_CONFIGURATION_FILE).write_text(yaml.safe_dump(configuration))
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "workspace")
    return root


def listed(
    tmp_path: Path, workspace_uuid: str, citation: str | None = None, name: str = "group", battery_costs: bool | None = None
) -> Path:
    """A workspace listed in this machine's workspace directory."""
    root = workspace(tmp_path / name, workspace_uuid, citation, battery_costs)
    register_workspace(workspace_uuid, root)
    return root


def engine(tmp_path: Path) -> Path:
    """An official repository: no workspace identity and no workspace named."""
    root = tmp_path / "engine"
    root.mkdir()
    return root


class TestTheFile:
    def test_it_sits_beside_the_workspace_directory(self, isolated_machine_configuration: Path) -> None:
        assert machine_settings_file() == isolated_machine_configuration / "machine.yaml"

    def test_absent_or_empty_it_sets_nothing(self) -> None:
        assert read_machine_settings() == MachineSettings(None, None)
        machine_settings_file().write_text("")
        assert read_machine_settings() == MachineSettings(None, None)

    def test_both_keys_are_read(self) -> None:
        machine_settings_file().write_text(f"group_workspace_uuid: {GROUP}\nhost_uuid: {OTHER_GROUP}\n")
        assert read_machine_settings() == MachineSettings(GROUP, OTHER_GROUP)

    @pytest.mark.parametrize(
        ("raw", "message"),
        [
            (["a list"], "holds a mapping"),
            ({"group_workspace_uuid": GROUP, "colour": "red"}, "`colour` is not a machine setting"),
            ({"group_workspace_uuid": "not-a-uuid"}, "group_workspace_uuid is a lowercase version 4 UUID"),
            ({"host_uuid": fixed_uuid(1, 7)}, "host_uuid is a lowercase version 4 UUID"),
        ],
    )
    def test_a_malformed_setting_is_refused(self, raw: object, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            parse_machine_settings(raw, "machine.yaml")

    def test_a_file_that_does_not_parse_is_refused(self) -> None:
        machine_settings_file().write_text("group_workspace_uuid: [unclosed\n")
        with pytest.raises(MalformedRecord, match="does not parse"):
            read_machine_settings()


class TestTheGroupWorkspace:
    def test_with_no_setting_it_is_refused_naming_the_command(self) -> None:
        assert "engine-config machine set-group-workspace" in str(locate_machine_group_workspace().unresolved)
        with pytest.raises(MachineSettingMissing, match="engine-config machine set-group-workspace"):
            machine_group_workspace()

    def test_set_it_is_found_through_the_workspace_directory(self, tmp_path: Path) -> None:
        root = listed(tmp_path, GROUP)
        set_group_workspace(GROUP)
        located = machine_group_workspace()
        assert (located.root, located.branch) == (root, "main")

    def test_an_unknown_uuid_is_refused_and_nothing_is_written(self) -> None:
        with pytest.raises(InvalidArgument, match="not in this machine's workspace directory"):
            set_group_workspace(GROUP)
        assert not machine_settings_file().exists()

    def test_a_value_that_is_not_a_workspace_uuid_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="not a workspace_uuid"):
            set_group_workspace("group")

    def test_a_named_workspace_that_has_gone_is_refused_when_read(self, tmp_path: Path) -> None:
        listed(tmp_path, GROUP)
        set_group_workspace(GROUP)
        machine_settings_file().with_name("workspaces.yaml").write_text("workspaces: []\n")
        with pytest.raises(
            MachineSettingMissing, match=r"not in this machine's workspace directory.*engine-config machine set-group-workspace"
        ):
            machine_group_workspace()

    def test_its_member_and_grant_files_are_read_from_its_default_branch(self, tmp_path: Path) -> None:
        root = listed(tmp_path, GROUP)
        (root / "members").mkdir()
        (root / "members/founder.md").write_text("committed\n")
        git(root, "add", "-A")
        git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "a member")
        (root / "members/founder.md").write_text("on disk only\n")
        set_group_workspace(GROUP)
        assert machine_group_records() == WorkspaceRecords(texts=(("members/founder.md", "committed\n"),))

    def test_its_records_are_unresolved_naming_the_command_when_none_is_named(self) -> None:
        records = machine_group_records()
        assert records.texts == ()
        assert records.unresolved is not None and "names no group workspace" in records.unresolved
        assert "engine-config machine set-group-workspace" in records.unresolved

    def test_its_records_are_unresolved_naming_the_command_when_git_cannot_read_them(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        listed(tmp_path, GROUP)
        set_group_workspace(GROUP)
        unreadable = WorkspaceRecords(unresolved="git ls-tree failed")
        monkeypatch.setattr("convergence_engine_kernel.machine_settings.records_at", lambda _root, _revision, _label: unreadable)
        records = machine_group_records()
        assert records.unresolved is not None and records.unresolved.startswith("git ls-tree failed: ")
        assert "engine-config machine set-group-workspace" in records.unresolved

    def test_naming_another_keeps_the_host_uuid(self, tmp_path: Path) -> None:
        listed(tmp_path, GROUP)
        listed(tmp_path, OTHER_GROUP, name="other")
        first = set_group_workspace(GROUP)
        second = set_group_workspace(OTHER_GROUP)
        assert uuid_version(first.host_uuid) == 4
        assert second == MachineSettings(OTHER_GROUP, first.host_uuid)
        assert read_machine_settings() == second


class TestTheHostUuid:
    def test_none_minted_is_refused_naming_the_command(self) -> None:
        with pytest.raises(MachineSettingMissing, match="engine-config machine mint-host-uuid"):
            host_uuid()

    def test_it_is_minted_once_as_version_4_and_kept(self) -> None:
        minted = mint_host_uuid()
        assert uuid_version(minted) == 4
        assert mint_host_uuid() == minted
        assert host_uuid() == minted

    def test_minting_keeps_the_group_workspace(self, tmp_path: Path) -> None:
        machine_settings_file().write_text(f"group_workspace_uuid: {GROUP}\n")
        minted = mint_host_uuid()
        assert read_machine_settings() == MachineSettings(GROUP, minted)


class TestTheConfigurationReader:
    def test_an_official_repository_reads_the_group_this_machine_acts_for(self, tmp_path: Path) -> None:
        group = listed(tmp_path, GROUP, citation="name-and-member-uuid")
        set_group_workspace(GROUP)
        official = engine(tmp_path)
        assert locate_group_workspace(official).root == group
        assert read_group_settings(official).configuration.setting(CITATION, MEMBER).value == "name-and-member-uuid"

    def test_with_no_setting_the_defaults_apply_and_it_says_what_to_run(self, tmp_path: Path) -> None:
        settings = read_group_settings(engine(tmp_path))
        assert settings.unresolved is not None and "engine-config machine set-group-workspace" in settings.unresolved
        assert settings.configuration.setting(CITATION, MEMBER).defined_in == REGISTRY_DEFAULT

    def test_a_malformed_machine_setting_is_refused(self, tmp_path: Path) -> None:
        machine_settings_file().write_text("group_workspace_uuid: 1\n")
        with pytest.raises(MalformedRecord):
            read_group_settings(engine(tmp_path))

    def test_a_workspace_reads_itself_whatever_the_machine_names(self, tmp_path: Path) -> None:
        listed(tmp_path, GROUP, citation="name-and-member-uuid")
        set_group_workspace(GROUP)
        own = workspace(tmp_path / "own", OTHER_GROUP, citation="member-uuid-only")
        assert is_its_own_group_workspace(own)
        assert locate_group_workspace(own).root == own

    def test_a_workspace_naming_another_reads_that_one_whatever_the_machine_names(self, tmp_path: Path) -> None:
        named = listed(tmp_path, OTHER_GROUP, name="named")
        listed(tmp_path, GROUP)
        set_group_workspace(GROUP)
        delegating = workspace(tmp_path / "delegating", fixed_uuid(54, 4))
        (delegating / ".engine-lint.yaml").write_text(f"members_and_grants_workspace_uuid: {OTHER_GROUP}\n")
        assert not is_its_own_group_workspace(delegating)
        assert locate_group_workspace(delegating).root == named

    def test_an_official_repository_is_not_its_own_group_workspace(self, tmp_path: Path) -> None:
        assert not is_its_own_group_workspace(engine(tmp_path))


class TestTheWorkspaceDirectory:
    def test_a_checkout_names_its_uuid(self, tmp_path: Path) -> None:
        assert workspace_uuid_at(workspace(tmp_path / "group", GROUP)) == GROUP

    def test_a_checkout_without_an_identity_is_refused(self, tmp_path: Path) -> None:
        root = tmp_path / "plain"
        root.mkdir()
        git(root, "init", "-q", "-b", "main")
        git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "x")
        with pytest.raises(InvalidArgument, match=r"holds no valid workspace\.yaml"):
            workspace_uuid_at(root)

    def test_registering_keeps_the_header_and_refuses_a_second_path(self, tmp_path: Path) -> None:
        directory = machine_settings_file().with_name("workspaces.yaml")
        directory.write_text("# this machine's workspaces\nworkspaces: []\n")
        root = workspace(tmp_path / "group", GROUP)
        assert register_workspace(GROUP, root) is True
        assert register_workspace(GROUP, root) is False
        assert directory.read_text().startswith("# this machine's workspaces\n")
        assert read_workspace_directory(directory) == {GROUP: root}
        with pytest.raises(InvalidArgument, match="is listed in"):
            register_workspace(GROUP, tmp_path / "elsewhere")


class TestTheCommands:
    def test_set_group_workspace_by_checkout_lists_and_names_it(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = workspace(tmp_path / "group", GROUP)
        assert config_main(["machine", "set-group-workspace", str(root)]) == 0
        assert read_machine_settings().group_workspace_uuid == GROUP
        assert read_workspace_directory(machine_settings_file().with_name("workspaces.yaml")) == {GROUP: root}
        assert "listed workspace" in capsys.readouterr().out

    def test_set_group_workspace_by_uuid(self, tmp_path: Path) -> None:
        listed(tmp_path, GROUP)
        assert config_main(["machine", "set-group-workspace", GROUP]) == 0
        assert read_machine_settings().group_workspace_uuid == GROUP

    def test_set_group_workspace_refuses_an_unknown_uuid_or_a_missing_path(self, tmp_path: Path) -> None:
        assert config_main(["machine", "set-group-workspace", GROUP]) == 2
        assert config_main(["machine", "set-group-workspace", str(tmp_path / "absent")]) == 2
        assert not machine_settings_file().exists()

    def test_mint_host_uuid_prints_the_same_uuid_each_time(self, capsys: pytest.CaptureFixture[str]) -> None:
        assert config_main(["machine", "mint-host-uuid"]) == 0
        assert config_main(["machine", "mint-host-uuid"]) == 0
        first, second = capsys.readouterr().out.split()
        assert first == second and uuid_version(first) == 4

    def test_show_prints_the_settings_and_where_the_workspace_is(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert config_main(["machine", "show"]) == 0
        assert "group_workspace_uuid\tnot set\tnot found" in capsys.readouterr().out
        root = listed(tmp_path, GROUP)
        set_group_workspace(GROUP)
        assert config_main(["machine", "show"]) == 0
        assert f"group_workspace_uuid\t{GROUP}\t{root}" in capsys.readouterr().out

    def test_show_refuses_a_malformed_file(self) -> None:
        machine_settings_file().write_text("- a list\n")
        assert config_main(["machine", "show"]) == 2

    def test_get_in_an_official_repository_reads_the_machines_group(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        listed(tmp_path, GROUP, battery_costs=True)
        set_group_workspace(GROUP)
        assert config_main(["--root", str(engine(tmp_path)), "get", "advanced.measurement.battery_costs"]) == 0
        assert capsys.readouterr().out == f"true\t{GROUP_CONFIGURATION_FILE}\n"

    def test_setup_refuses_in_an_official_repository(self, tmp_path: Path) -> None:
        official = engine(tmp_path)
        assert config_main(["--root", str(official), "setup", "--set", "set_at_initialization.ratification=read-the-record"]) == 2
        assert not (official / GROUP_CONFIGURATION_FILE).exists()
