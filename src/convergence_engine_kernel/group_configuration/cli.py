"""engine-config: read the group's settings, list its options, set up the group workspace's configuration, and keep
this machine's own settings.

`get` and `list` read the group workspace as merged on its default branch; `setup` writes `group-configuration.yaml` in
the group workspace's working tree, as a change like any other (`guideline:configuration` § Group Configuration).
`machine` names the group workspace this machine acts for and mints its host UUID, in `machine.yaml` beside the
machine's workspace directory, never in a repository (`guideline:configuration` § This Machine's Settings).
"""

import argparse
import sys
from pathlib import Path

import yaml

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.grants.workspaces import register_workspace, workspace_uuid_at
from convergence_engine_kernel.group_configuration.options import GROUP_CONFIGURATION_FILE, OptionValue, describe_value
from convergence_engine_kernel.group_configuration.reading import (
    committed_reader,
    is_its_own_group_workspace,
    kernel_options,
    personal_data_permitted,
    read_group_settings,
)
from convergence_engine_kernel.group_configuration.settings import group_configuration_problems, within_repository_limits
from convergence_engine_kernel.group_configuration.setup import first_tier, parse_answer, parse_assignment, question, with_answers
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.machine_settings import (
    locate_machine_group_workspace,
    machine_settings_file,
    mint_host_uuid,
    read_machine_settings,
    set_group_workspace,
)
from convergence_engine_kernel.review.git import WORKING_TREE

FILE_HEADER = (
    "# The group's settings and each member's own (guideline:configuration § Group Configuration). Every option, its\n"
    "# tier, values and default: registry:configuration-keys § group-configuration.yaml.\n"
)


def _member(value: str | None) -> str | None:
    if value is not None and uuid_version(value) != 4:
        raise InvalidArgument("--member-uuid is the member's lowercase version 4 UUID")
    return value


def _get(root: Path, key: str, member_uuid: str | None, path: str | None) -> int:
    settings = read_group_settings(root)
    if settings.unresolved:
        print(f"engine-config: the group's settings were not read, so defaults apply: {settings.unresolved}", file=sys.stderr)
    resolved = within_repository_limits(key, settings.configuration.setting(key, member_uuid, path), personal_data_permitted(root))
    print(f"{describe_value(resolved.value)}\t{resolved.defined_in}")
    return 0


def _list(root: Path, member_uuid: str | None) -> int:
    settings = read_group_settings(root)
    if settings.unresolved:
        print(f"engine-config: the group's settings were not read, so defaults apply: {settings.unresolved}", file=sys.stderr)
    for key, option in settings.configuration.options.items():
        resolved = within_repository_limits(key, settings.configuration.setting(key, member_uuid), personal_data_permitted(root))
        print(f"{key}\t{option.tier}\t{describe_value(resolved.value)}\t{resolved.defined_in}\t{option.description}")
    return 0


def _setup(root: Path, member_uuid: str | None, assignments: list[str]) -> int:
    if not is_its_own_group_workspace(root):
        raise InvalidArgument(
            f"{root} is not the group workspace (a workspace holding workspace.yaml and naming no other); run setup there"
        )
    options = kernel_options()
    answers: dict[str, OptionValue] = dict(parse_assignment(options, assignment) for assignment in assignments)
    unanswered = [option for option in first_tier(options, for_member=member_uuid is not None) if option.key not in answers]
    if unanswered and not sys.stdin.isatty():
        print("engine-config: setup asks these; answer each with --set KEY=VALUE:", file=sys.stderr)
        for option in unanswered:
            print(question(option), file=sys.stderr)
        return 2
    for option in unanswered:
        answers[option.key] = parse_answer(option, input(f"{question(option)}\n> "))
    path = root / GROUP_CONFIGURATION_FILE
    raw = committed_reader(root, WORKING_TREE)(GROUP_CONFIGURATION_FILE)
    configuration = with_answers(raw, answers, member_uuid)
    problems = group_configuration_problems(configuration, options, GROUP_CONFIGURATION_FILE, at_root=True)
    if problems:
        raise InvalidArgument("; ".join(problem.message for problem in problems))
    text = yaml.safe_dump(configuration, sort_keys=False, allow_unicode=True)
    replace_atomically(path, (FILE_HEADER if raw is None else "") + text)
    print(path)
    print(
        "Every other option keeps its default until it is set; review them with `engine-config list`, "
        "or in registry:configuration-keys § group-configuration.yaml."
    )
    return 0


def _set_group_workspace(target: str) -> int:
    """Name the group workspace by its workspace_uuid, or by its checkout, which is listed in the workspace directory."""
    if uuid_version(target) == 4:
        workspace_uuid = target
    else:
        checkout = Path(target).expanduser().resolve()
        if not checkout.is_dir():
            raise InvalidArgument(f"`{target}` is neither a workspace_uuid nor a workspace's checkout")
        workspace_uuid = workspace_uuid_at(checkout)
        if register_workspace(workspace_uuid, checkout):
            print(f"listed workspace {workspace_uuid} at {checkout} in this machine's workspace directory")
    settings = set_group_workspace(workspace_uuid)
    print(f"{machine_settings_file()}: group_workspace_uuid {settings.group_workspace_uuid}, host_uuid {settings.host_uuid}")
    return 0


def _show_machine() -> int:
    settings = read_machine_settings()
    located = locate_machine_group_workspace()
    print(f"settings\t{machine_settings_file()}")
    where = str(located.root) if located.root is not None else f"not found: {located.unresolved}"
    print(f"group_workspace_uuid\t{settings.group_workspace_uuid or 'not set'}\t{where}")
    print(f"host_uuid\t{settings.host_uuid or 'not set'}")
    return 0


def _machine(arguments: argparse.Namespace) -> int:
    if arguments.machine_command == "set-group-workspace":
        return _set_group_workspace(arguments.target)
    if arguments.machine_command == "mint-host-uuid":
        print(mint_host_uuid())
        return 0
    return _show_machine()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="engine-config", description="Read and set up the group's configuration.")
    parser.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    commands = parser.add_subparsers(dest="command", required=True)
    get = commands.add_parser("get", help="print one setting and where it was set, as the group workspace's default branch holds it")
    get.add_argument("key", help="the option's dotted key, as registry:configuration-keys lists it")
    get.add_argument("--member-uuid", help="the member whose own setting applies (default: the group's alone)")
    get.add_argument("--path", help="a path in the group workspace, for an option that cascades by directory")
    listing = commands.add_parser("list", help="print every option: key, tier, value, where it was set, description")
    listing.add_argument("--member-uuid", help="the member whose own settings apply (default: the group's alone)")
    setup = commands.add_parser("setup", help="ask the first tier and write group-configuration.yaml in the group workspace")
    setup.add_argument("--member-uuid", help="write the answers as this member's own settings (default: the group's)")
    setup.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="an answer, given instead of asked (repeat)")
    machine = commands.add_parser("machine", help="this machine's own settings: the group workspace it acts for, and its host UUID")
    machine_commands = machine.add_subparsers(dest="machine_command", required=True)
    set_group = machine_commands.add_parser(
        "set-group-workspace", help="name the group workspace this machine acts for (mints the host UUID when there is none)"
    )
    set_group.add_argument("target", help="the workspace's workspace_uuid, or its checkout (listed in the workspace directory if absent)")
    machine_commands.add_parser("mint-host-uuid", help="print this machine's host UUID, minting it the first time")
    machine_commands.add_parser("show", help="print this machine's settings and where the group workspace was found")
    arguments = parser.parse_args(argv)
    root = Path(arguments.root).resolve()
    try:
        if arguments.command == "machine":
            return _machine(arguments)
        member_uuid = _member(arguments.member_uuid)
        if arguments.command == "get":
            return _get(root, arguments.key, member_uuid, arguments.path)
        if arguments.command == "list":
            return _list(root, member_uuid)
        return _setup(root, member_uuid, arguments.set)
    except KernelError as error:
        print(f"engine-config: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
