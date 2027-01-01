"""engine-config: read any setting, many at once; list and describe them; set up the group's first choices; set a
member's own setting, or the group's, at the member's request; say what a session should know as work starts; and keep
this machine's own settings.

`get` answers every key it is given in one call, so an agent asks once for all it needs; `--json` is for tools. Code
that needs a setting calls `convergence_engine_kernel.configuration.read_configuration` directly, with no agent involved
(`guideline:configuration` § Reading a Setting). `setup` writes the group's (or one member's) first choices in the
group workspace; `set` writes one member's own value, or the group's, there, within what the member's grants allow;
`remind-later` puts off an offer a tool made the member, in this checkout's own local settings; `notices` prints, only
when there is something to say, where the group workspace is laxer than the official repository
a session starts in; `machine` names the group workspace this machine acts for and mints its host UUID, beside the
machine's workspace directory, never in a repository.
"""

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.configuration.descriptions import kernel_descriptions
from convergence_engine_kernel.configuration.keys import (
    GROUP,
    MEMBER,
    NEVER,
    TURN_ON_ONLY,
    WHEN_GROUP_ALLOWS,
    ConfigurationKey,
    kernel_configuration_keys,
)
from convergence_engine_kernel.configuration.notices import starting_notices
from convergence_engine_kernel.configuration.offers import REMIND_LATER_DAYS, postpone_offer
from convergence_engine_kernel.configuration.resolution import (
    GROUP_MANAGED,
    MEMBERS,
    VALUE,
    ResolvedSetting,
    configuration_file,
    file_problems,
    override_warning,
    overrides_an_engine,
    value_problems,
)
from convergence_engine_kernel.configuration.sources import (
    group_workspace_checkout,
    kernel_defaults_by_section,
    read_configuration,
    workspace_directory_file,
)
from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.grants.workspaces import register_workspace, workspace_uuid_at
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.machine_settings import (
    locate_machine_group_workspace,
    machine_settings_file,
    mint_host_uuid,
    read_machine_settings_at,
    set_group_workspace,
)
from convergence_engine_kernel.yaml_loading import load_yaml

SET_AT_INITIALIZATION = "set-at-initialization"
FILE_HEADER = "# Written by `engine-config setup`; every key: registry:configuration-keys § {section}.\n"


def _shown(value: Any) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if value is None:
        return "not set"
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return ", ".join(value)
    return json.dumps(value, default=str, sort_keys=False)


def _json_ready(value: Any) -> Any:
    return json.loads(json.dumps(value, default=lambda item: item.isoformat() if isinstance(item, datetime.date) else str(item)))


def _print_resolved(resolved: dict[str, ResolvedSetting], as_json: bool, explain: bool, unresolved: str | None) -> None:
    if as_json:
        document = {
            "settings": {name: _json_ready(found.as_mapping(explain)) for name, found in resolved.items()},
            "unresolved": unresolved,
        }
        print(json.dumps(document, indent=2))
        return
    if unresolved:
        print(f"engine-config: the group workspace was not read, so its layers are empty: {unresolved}", file=sys.stderr)
    for found in resolved.values():
        for warning in found.warnings:
            print(f"engine-config: warning: {warning}", file=sys.stderr)
    for name, found in resolved.items():
        print(f"{name}\t{_shown(found.value)}\t{found.defined_in}")
        if explain:
            for source in found.sources:
                print(f"  {source.layer}\t{_shown(source.value)}\t{source.file}")
            for note in found.notes:
                print(f"  note\t{note}")


def _get(arguments: argparse.Namespace) -> int:
    settings = read_configuration(arguments.root, member_uuid=arguments.member_uuid)
    names = list(arguments.keys)
    for section in arguments.section:
        names += [name for name in settings.every([section]) if name not in names]
    if not names:
        raise InvalidArgument("name at least one KEY, or a --section")
    _print_resolved(settings.values(names, arguments.path), arguments.json, arguments.explain, settings.unresolved)
    return 0


def _list(arguments: argparse.Namespace) -> int:
    settings = read_configuration(arguments.root, member_uuid=arguments.member_uuid)
    every = settings.every(arguments.section)
    if not arguments.descriptions:
        _print_resolved(every, arguments.json, False, settings.unresolved)
        return 0
    descriptions = kernel_descriptions()
    if arguments.json:
        document = {
            name: {**_json_ready(found.as_mapping(False)), "description": _description(settings.keys.named(name), descriptions)}
            for name, found in every.items()
        }
        print(json.dumps({"settings": document, "unresolved": settings.unresolved}, indent=2))
        return 0
    for name, found in every.items():
        print(f"{name}\t{_shown(found.value)}\t{found.defined_in}\t{_description(settings.keys.named(name), descriptions)}")
    return 0


def _description(setting: ConfigurationKey, descriptions: Any) -> str:
    row = descriptions.get(setting.section, {}).get(setting.key)
    return row.description if row is not None else ""


_NOT_SET = object()


def _facts(setting: ConfigurationKey) -> dict[str, Any]:
    descriptions = kernel_descriptions()
    row = descriptions.get(setting.section, {}).get(setting.key)
    facts: dict[str, Any] = {
        "name": setting.name,
        "description": row.description if row else "",
    }
    if setting.values:
        facts["values"] = list(setting.values)
    kernel_value = kernel_defaults_by_section()(setting.section).get(setting.key, _NOT_SET)
    facts["default"] = "not set" if kernel_value is _NOT_SET else kernel_value
    facts |= {
        "set_in": list(setting.set_in),
        "tier": setting.tier,
    }
    if setting.combines != "replaces":
        facts["combines"] = setting.combines
    if setting.cascades:
        facts["cascades"] = True
    if setting.governing:
        facts["governing"] = True
        if setting.strictest_last:
            facts["strictest_last"] = list(setting.strictest_last)
    if setting.capability:
        facts["turned_on_by_a_grant_holding"] = setting.capability
    if MEMBER in setting.set_in:
        facts["member_values"] = setting.member_values
    if setting.children:
        facts["children"] = list(setting.children)
    return facts


def _describe(arguments: argparse.Namespace) -> int:
    keys = kernel_configuration_keys()
    described = [_facts(keys.named(name)) for name in arguments.keys]
    if arguments.json:
        print(json.dumps({"settings": described}, indent=2))
        return 0
    for facts in described:
        print(facts["name"])
        for label, value in facts.items():
            if label != "name":
                print(f"  {label}: {_shown(value)}")
    return 0


def _question(setting: ConfigurationKey) -> str:
    row = kernel_descriptions().get(setting.section, {}).get(setting.key)
    choices = ", ".join(_shown(value) for value in setting.values)
    return f"{setting.name}: {row.description if row else ''}\n  Choose one of: {choices}"


def _answer(setting: ConfigurationKey, text: str) -> Any:
    for value in setting.values:
        if _shown(value) == text.strip():
            return value
    raise InvalidArgument(f"`{setting.name}` is one of {', '.join(_shown(value) for value in setting.values)}, not `{text.strip()}`")


def _setup(arguments: argparse.Namespace) -> int:
    root: Path = arguments.root
    settings = read_configuration(root)
    if not settings.sources.is_group_workspace:
        raise InvalidArgument(
            f"{root} is not the group workspace (a workspace holding workspace.yaml and naming no other); run setup there"
        )
    keys = kernel_configuration_keys()
    asked = [
        setting
        for setting in keys.keys.values()
        if setting.tier == SET_AT_INITIALIZATION and (arguments.member_uuid is None or MEMBER in setting.set_in)
    ]
    answers: dict[str, Any] = {}
    for assignment in arguments.set:
        name, separator, text = assignment.partition("=")
        setting = keys.named(name)
        if not separator or setting not in asked:
            raise InvalidArgument(f"--set takes KEY=VALUE for a setting setup asks: {', '.join(item.name for item in asked)}")
        answers[name] = _answer(setting, text)
    unanswered = [setting for setting in asked if setting.name not in answers]
    if unanswered and not sys.stdin.isatty():
        print("engine-config: setup asks these; answer each with --set KEY=VALUE:", file=sys.stderr)
        for setting in unanswered:
            print(_question(setting), file=sys.stderr)
        return 2
    for setting in unanswered:
        reply = input(f"{_question(setting)}\n> ")
        answers[setting.name] = _answer(setting, reply) if reply.strip() else settings.get(setting.name).value
    directory = GROUP_MANAGED if arguments.member_uuid is None else f"{MEMBERS}/{arguments.member_uuid}"
    for section in sorted({name.split(".", 1)[0] for name in answers}):
        path = root / configuration_file(directory, section)
        current = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else None
        values = dict(current or {})
        values.update({name.split(".", 1)[1]: value for name, value in answers.items() if name.startswith(f"{section}.")})
        path.parent.mkdir(parents=True, exist_ok=True)
        header = FILE_HEADER.format(section=section) if current is None else ""
        replace_atomically(path, header + yaml.safe_dump(values, sort_keys=False, allow_unicode=True))
        print(path)
    print("Every other setting keeps its default until it is set; review them with `engine-config list --descriptions`.")
    return 0


def _value(setting: ConfigurationKey, text: str) -> Any:
    return _answer(setting, text) if setting.values else load_yaml(text)


def _may_change_root_signed(checkout: Path, member_uuid: str) -> bool:
    """Whether the member is the root, or holds a grant delegating governing configuration files, on the group workspace's
    default branch."""
    from convergence_engine_kernel.git_repository import default_branch
    from convergence_engine_kernel.grants.workspaces import records_at
    from convergence_engine_kernel.record_kinds import kernel_kinds
    from convergence_engine_kernel.statements.gate import members_from

    branch = default_branch(checkout)
    if branch is None:
        return False
    members = members_from(records_at(checkout, branch, "the group workspace"), kernel_kinds())
    return member_uuid in members.roots or member_uuid in members.settings_delegates


def _set(arguments: argparse.Namespace) -> int:
    from convergence_engine_kernel.statements.coverage import is_governing_configuration_file

    keys = kernel_configuration_keys()
    member_uuid: str | None = arguments.member_uuid
    if member_uuid is None:
        raise InvalidArgument("--member-uuid names the member asking; a setting is changed only at a member's request")
    layer = GROUP if arguments.for_group else MEMBER
    assignments: dict[ConfigurationKey, Any] = {}
    for assignment in arguments.assignments:
        name, separator, text = assignment.partition("=")
        if not separator:
            raise InvalidArgument(f"`{assignment}` is not KEY=VALUE")
        setting = keys.named(name)
        if layer == MEMBER and setting.member_values == NEVER:
            raise InvalidArgument(f"`{name}` takes no member's own value; the group sets it (--for-group)")
        value = _value(setting, text)
        if setting.capability and value != setting.strictest_last[-1]:
            raise InvalidArgument(f"`{name}` is turned on only with a mark naming a grant (guideline:configuration § Permissions)")
        assignments[setting] = value
    checkout = group_workspace_checkout(arguments.root)
    directory = GROUP_MANAGED if layer == GROUP else f"{MEMBERS}/{member_uuid}"
    for section in sorted({setting.section for setting in assignments}):
        relative = configuration_file(directory, section)
        if is_governing_configuration_file(relative) and not _may_change_root_signed(checkout, member_uuid):
            raise InvalidArgument(
                f"{relative} is root-signed: only the group's root, or a member it delegated `change-governing-configuration` to, "
                "changes it; ask them"
            )
        path = checkout / relative
        current = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else None
        values = dict(current or {})
        for setting, value in assignments.items():
            if setting.section == section:
                held = values.get(setting.key)  # a value's sub-properties, such as the group's precedence for members, are kept
                values[setting.key] = {**held, VALUE: value} if isinstance(held, dict) and VALUE in held else value
        problems = [problem.message for problem in file_problems(keys, values, section, layer)] + value_problems(keys, values, section)
        if problems:
            raise InvalidArgument(f"{relative}: " + "; ".join(problems))
        path.parent.mkdir(parents=True, exist_ok=True)
        header = FILE_HEADER.replace("engine-config setup", "engine-config").format(section=section) if current is None else ""
        replace_atomically(path, header + yaml.safe_dump(values, sort_keys=False, allow_unicode=True))
        print(path)
    for setting in assignments:
        if overrides_an_engine(setting, layer):
            print(f"engine-config: warning: {override_warning(setting, configuration_file(directory, setting.section))}", file=sys.stderr)
        if layer == MEMBER and setting.member_values == WHEN_GROUP_ALLOWS:
            print(f"engine-config: `{setting.name}` counts once the group's value lets members' own values take precedence")
        if layer == MEMBER and setting.member_values == TURN_ON_ONLY and value is False:
            print(f"engine-config: `{setting.name}` stays on for you wherever the group turns it on; false records your answer")
    print(f"Commit it in the group workspace ({checkout}); other repositories read it once it is merged there.")
    return 0


def _remind_later(arguments: argparse.Namespace) -> int:
    setting = kernel_configuration_keys().named(arguments.setting)
    if arguments.days < 1:
        raise InvalidArgument("--days is a whole number of days, at least 1")
    until = datetime.date.today() + datetime.timedelta(days=arguments.days)
    path = postpone_offer(arguments.root, setting.name, until)
    print(f"engine-config: the offer for {setting.name} is made again on or after {until.isoformat()} ({path}; not committed)")
    return 0


def _notices(arguments: argparse.Namespace) -> int:
    for line in starting_notices(read_configuration(arguments.root)):
        print(line)
    return 0


def _set_group_workspace(target: str, directory: Path) -> int:
    """Name the group workspace by its workspace_uuid, or by its checkout, which is listed in the workspace directory."""
    if uuid_version(target) == 4:
        workspace_uuid = target
    else:
        checkout = Path(target).expanduser().resolve()
        if not checkout.is_dir():
            raise InvalidArgument(f"`{target}` is neither a workspace_uuid nor a workspace's checkout")
        workspace_uuid = workspace_uuid_at(checkout)
        if register_workspace(workspace_uuid, checkout, directory):
            print(f"listed workspace {workspace_uuid} at {checkout} in this machine's workspace directory")
    settings = set_group_workspace(workspace_uuid, directory)
    print(f"{machine_settings_file(directory)}: group_workspace_uuid {settings.group_workspace_uuid}, host_uuid {settings.host_uuid}")
    return 0


def _show_machine(directory: Path) -> int:
    settings = read_machine_settings_at(directory)
    located = locate_machine_group_workspace(directory)
    print(f"settings\t{machine_settings_file(directory)}")
    where = str(located.root) if located.root is not None else f"not found: {located.unresolved}"
    print(f"group_workspace_uuid\t{settings.group_workspace_uuid or 'not set'}\t{where}")
    print(f"host_uuid\t{settings.host_uuid or 'not set'}")
    return 0


def _machine(arguments: argparse.Namespace) -> int:
    directory = workspace_directory_file(arguments.root)
    if arguments.machine_command == "set-group-workspace":
        return _set_group_workspace(arguments.target, directory)
    if arguments.machine_command == "mint-host-uuid":
        print(mint_host_uuid(directory))
        return 0
    return _show_machine(directory)


def _member(value: str | None) -> str | None:
    if value is not None and uuid_version(value) != 4:
        raise InvalidArgument("--member-uuid is the member's lowercase version 4 UUID")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine-config", description="Read the settings; set up the group's first choices.")
    parser.add_argument("--root", default=".", type=lambda text: Path(text).resolve(), help="the repository root (default: here)")
    commands = parser.add_subparsers(dest="command", required=True)
    get = commands.add_parser("get", help="print each setting named, and where its value was set, in one call")
    get.add_argument("keys", nargs="*", help="settings, each `{section}.{key}`, as registry:configuration-keys lists them")
    get.add_argument("--section", action="append", default=[], help="every setting of a section, too (repeat)")
    get.add_argument("--member-uuid", help="the member whose own values apply, where a key allows one")
    get.add_argument("--path", help="a path in the repository, for a key that cascades by folder")
    get.add_argument("--explain", action="store_true", help="also print every layer that set each one, lowest first")
    get.add_argument("--json", action="store_true", help="print JSON, for tools")
    listing = commands.add_parser("list", help="print every setting, its value and where it was set; descriptions on request")
    listing.add_argument("--section", action="append", default=[], help="only this section's settings (repeat)")
    listing.add_argument("--member-uuid", help="the member whose own values apply, where a key allows one")
    listing.add_argument("--descriptions", action="store_true", help="add each setting's description (long)")
    listing.add_argument("--json", action="store_true", help="print JSON, for tools")
    describe = commands.add_parser("describe", help="what a setting means, its values, default, layers and rules")
    describe.add_argument("keys", nargs="+", help="settings, each `{section}.{key}`")
    describe.add_argument("--json", action="store_true", help="print JSON, for tools")
    setup = commands.add_parser("setup", help="ask the first choices and write them in the group workspace")
    setup.add_argument("--member-uuid", help="write the answers as this member's own (default: the group's)")
    setup.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="an answer, given instead of asked (repeat)")
    change = commands.add_parser("set", help="at a member's request, set their own value, or the group's, in the group workspace")
    change.add_argument("assignments", nargs="+", metavar="KEY=VALUE", help="each setting and its value")
    change.add_argument("--member-uuid", help="the member asking; their own value unless --for-group")
    change.add_argument("--for-group", action="store_true", help="set the group's value, within what the member's grants allow")
    later = commands.add_parser("remind-later", help="put off an offer a tool made, to be made again after some days")
    later.add_argument("setting", help="the setting the offer was for, `{section}.{key}`")
    later.add_argument("--days", type=int, default=REMIND_LATER_DAYS, help=f"days until it is made again (default: {REMIND_LATER_DAYS})")
    commands.add_parser("notices", help="what a session should know as work starts; prints nothing when there is nothing to say")
    machine = commands.add_parser("machine", help="this machine's own settings: the group workspace it acts for, and its host UUID")
    machine_commands = machine.add_subparsers(dest="machine_command", required=True)
    set_group = machine_commands.add_parser(
        "set-group-workspace", help="name the group workspace this machine acts for (mints the host UUID when there is none)"
    )
    set_group.add_argument("target", help="the workspace's workspace_uuid, or its checkout (listed in the workspace directory if absent)")
    machine_commands.add_parser("mint-host-uuid", help="print this machine's host UUID, minting it the first time")
    machine_commands.add_parser("show", help="print this machine's settings and where the group workspace was found")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    commands = {
        "get": _get,
        "list": _list,
        "describe": _describe,
        "setup": _setup,
        "set": _set,
        "remind-later": _remind_later,
        "notices": _notices,
        "machine": _machine,
    }
    try:
        if hasattr(arguments, "member_uuid"):
            arguments.member_uuid = _member(arguments.member_uuid)
        return commands[arguments.command](arguments)
    except KernelError as error:
        print(f"engine-config: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
