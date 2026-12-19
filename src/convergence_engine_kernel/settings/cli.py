"""engine-config: read any setting, many at once; list and describe them; set up the group's first choices; and keep
this machine's own settings.

`get` answers every key it is given in one call, so an agent asks once for all it needs; `--json` is for tools. Code
that needs a setting calls `convergence_engine_kernel.settings.read_settings` directly, with no agent involved
(`guideline:configuration` § Reading a Setting). `setup` writes the group's (or one member's) first choices in the
group workspace; `machine` names the group workspace this machine acts for and mints its host UUID, beside the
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
from convergence_engine_kernel.settings.descriptions import kernel_descriptions
from convergence_engine_kernel.settings.keys import MEMBER, SettingKey, kernel_settings_keys
from convergence_engine_kernel.settings.resolution import GROUP_MANAGED, MEMBERS, ResolvedSetting, settings_file
from convergence_engine_kernel.settings.sources import read_settings, workspace_directory_file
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
    for name, found in resolved.items():
        print(f"{name}\t{_shown(found.value)}\t{found.defined_in}")
        if explain:
            for source in found.sources:
                print(f"  {source.layer}\t{_shown(source.value)}\t{source.file}")
            for note in found.notes:
                print(f"  note\t{note}")


def _get(arguments: argparse.Namespace) -> int:
    settings = read_settings(arguments.root, member_uuid=arguments.member_uuid)
    names = list(arguments.keys)
    for section in arguments.section:
        names += [name for name in settings.every([section]) if name not in names]
    if not names:
        raise InvalidArgument("name at least one KEY, or a --section")
    _print_resolved(settings.values(names, arguments.path), arguments.json, arguments.explain, settings.unresolved)
    return 0


def _list(arguments: argparse.Namespace) -> int:
    settings = read_settings(arguments.root, member_uuid=arguments.member_uuid)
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


def _description(setting: SettingKey, descriptions: Any) -> str:
    row = descriptions.get(setting.section, {}).get(setting.key)
    return row.description if row is not None else ""


def _facts(setting: SettingKey) -> dict[str, Any]:
    descriptions = kernel_descriptions()
    row = descriptions.get(setting.section, {}).get(setting.key)
    facts: dict[str, Any] = {
        "name": setting.name,
        "description": row.description if row else "",
        "values": row.values if row else "",
        "default": row.default if row else "",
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
    keys = kernel_settings_keys()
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


def _question(setting: SettingKey) -> str:
    row = kernel_descriptions().get(setting.section, {}).get(setting.key)
    choices = ", ".join(_shown(value) for value in setting.values)
    return f"{setting.name}: {row.description if row else ''}\n  Choose one of: {choices}"


def _answer(setting: SettingKey, text: str) -> Any:
    for value in setting.values:
        if _shown(value) == text.strip():
            return value
    raise InvalidArgument(f"`{setting.name}` is one of {', '.join(_shown(value) for value in setting.values)}, not `{text.strip()}`")


def _setup(arguments: argparse.Namespace) -> int:
    root: Path = arguments.root
    settings = read_settings(root)
    if not settings.sources.is_group_workspace:
        raise InvalidArgument(
            f"{root} is not the group workspace (a workspace holding workspace.yaml and naming no other); run setup there"
        )
    keys = kernel_settings_keys()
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
        path = root / settings_file(directory, section)
        current = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else None
        values = dict(current or {})
        values.update({name.split(".", 1)[1]: value for name, value in answers.items() if name.startswith(f"{section}.")})
        path.parent.mkdir(parents=True, exist_ok=True)
        header = FILE_HEADER.format(section=section) if current is None else ""
        replace_atomically(path, header + yaml.safe_dump(values, sort_keys=False, allow_unicode=True))
        print(path)
    print("Every other setting keeps its default until it is set; review them with `engine-config list --descriptions`.")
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
    commands = {"get": _get, "list": _list, "describe": _describe, "setup": _setup, "machine": _machine}
    try:
        if hasattr(arguments, "member_uuid"):
            arguments.member_uuid = _member(arguments.member_uuid)
        return commands[arguments.command](arguments)
    except KernelError as error:
        print(f"engine-config: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
