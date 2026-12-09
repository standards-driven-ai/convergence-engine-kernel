"""engine-config: read the group's settings, list its options, and set up the group workspace's configuration.

`get` and `list` read the group workspace as merged on its default branch; `setup` writes `group-configuration.yaml` in
the group workspace's working tree, as a change like any other (`guideline:configuration` § Group Configuration).
"""

import argparse
import sys
from pathlib import Path

import yaml

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.group_configuration.options import GROUP_CONFIGURATION_FILE, OptionValue, describe_value
from convergence_engine_kernel.group_configuration.reading import (
    committed_reader,
    holds_its_own_members_and_grants,
    kernel_options,
    personal_data_permitted,
    read_group_settings,
)
from convergence_engine_kernel.group_configuration.settings import group_configuration_problems, within_repository_limits
from convergence_engine_kernel.group_configuration.setup import first_tier, parse_answer, parse_assignment, question, with_answers
from convergence_engine_kernel.identity import uuid_version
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
    if not holds_its_own_members_and_grants(root):
        raise InvalidArgument(f"{root} keeps its members and grants in another workspace; run setup in that workspace")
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
    arguments = parser.parse_args(argv)
    root = Path(arguments.root).resolve()
    try:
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
