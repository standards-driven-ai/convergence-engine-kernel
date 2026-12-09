"""Checking `group-configuration.yaml` against its options, and resolving one setting in a fixed order. Pure.

The file at the group workspace's root holds the group's settings under each tier's section, each member's own under
`members.{member_uuid}` and each engine's under `engines.{engine_slug}`. A copy in a subdirectory holds only the
options that cascade. A key no option describes is refused, naming the migrate command, never ignored.

A setting resolves, lowest first: the registry's default; the group's setting at the root; the member's own; the
deepest subdirectory file that sets it for the path, when the option cascades (`guideline:configuration`
§ Group Configuration). A subdirectory's file speaks for the work that lives there, so it binds every member there.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.configuration_cascade import CascadingConfiguration, ReadConfiguration
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.group_configuration.options import (
    ENGINES_KEY,
    GROUP_CONFIGURATION_FILE,
    MEMBERS_KEY,
    Option,
    OptionValue,
    describe_value,
)
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.migrations.steps import OLDER_SHAPE_HINT

REGISTRY_DEFAULT = "the registry's default"
DECISION_CITATION = "other.decision_citation"
MEMBER_UUID_ONLY = "member-uuid-only"


@dataclass(frozen=True)
class Problem:
    check_id: str  # CONFIGURATION_DESCRIBED for a key no option describes; GROUP_CONFIGURATION for anything else
    message: str


@dataclass(frozen=True)
class ResolvedOption:
    value: OptionValue
    defined_in: str  # REGISTRY_DEFAULT, the file that set it, or `{file} members.{member_uuid}`


def _engine_slugs(options: Mapping[str, Option]) -> frozenset[str]:
    return frozenset(key.split(".")[1] for key in options if key.startswith(f"{ENGINES_KEY}."))


def _setting_problems(value: Any, options: Mapping[str, Option], allowed: frozenset[str], prefix: str, source: str) -> list[Problem]:
    if not isinstance(value, Mapping):
        return [Problem("GROUP_CONFIGURATION", f"{source}: `{prefix.rstrip('.') or 'the file'}` is a mapping")]
    problems: list[Problem] = []
    for name, child in value.items():
        key = f"{prefix}{name}"
        if key in allowed:
            option = options[key]
            if child not in option.values or isinstance(child, bool) != isinstance(option.default, bool):
                choices = ", ".join(f"`{describe_value(choice)}`" for choice in option.values)
                problems.append(Problem("GROUP_CONFIGURATION", f"{source}: `{key}` is one of {choices}, not `{child}`"))
        elif any(option_key.startswith(f"{key}.") for option_key in allowed):
            problems.extend(_setting_problems(child, options, allowed, f"{key}.", source))
        else:
            problems.append(
                Problem(
                    "CONFIGURATION_DESCRIBED",
                    f"{source}: `{key}` is not a setting of {GROUP_CONFIGURATION_FILE} here (registry:configuration-keys);"
                    f"{OLDER_SHAPE_HINT}",
                )
            )
    return problems


def _scope_problems(value: Any, options: Mapping[str, Option], allowed: frozenset[str], source: str) -> list[Problem]:
    """A scope's settings: the tier sections, and `engines` for the engines whose options are known."""
    if not isinstance(value, Mapping):
        return [Problem("GROUP_CONFIGURATION", f"{source}: is a mapping")]
    known_engines = _engine_slugs(options)
    tiers = {name: child for name, child in value.items() if name != ENGINES_KEY}
    problems = _setting_problems(tiers, options, allowed, "", source)
    engines = value.get(ENGINES_KEY)
    if engines is not None:
        if not isinstance(engines, Mapping):
            return [*problems, Problem("GROUP_CONFIGURATION", f"{source}: `{ENGINES_KEY}` maps an engine's slug to its settings")]
        for slug, settings in engines.items():
            if slug in known_engines:  # another engine's settings are checked by that engine, from its own registry
                problems.extend(_setting_problems(settings, options, allowed, f"{ENGINES_KEY}.{slug}.", source))
    return problems


def group_configuration_problems(raw: Any, options: Mapping[str, Option], source: str, at_root: bool) -> list[Problem]:
    """What is wrong with one `group-configuration.yaml`: at the root, or in a subdirectory (cascading options only)."""
    if raw is None:
        return []
    if not isinstance(raw, Mapping):
        return [Problem("GROUP_CONFIGURATION", f"{source}: is a mapping")]
    if not at_root:
        cascading = frozenset(key for key, option in options.items() if option.cascades)
        return _setting_problems(raw, options, cascading, "", source)
    allowed = frozenset(options)
    problems = _scope_problems({name: value for name, value in raw.items() if name != MEMBERS_KEY}, options, allowed, source)
    members = raw.get(MEMBERS_KEY)
    if members is None:
        return problems
    if not isinstance(members, Mapping):
        return [*problems, Problem("GROUP_CONFIGURATION", f"{source}: `{MEMBERS_KEY}` maps a member_uuid to that member's settings")]
    for member_uuid, settings in members.items():
        if uuid_version(member_uuid) != 4:
            problems.append(Problem("GROUP_CONFIGURATION", f"{source}: `{MEMBERS_KEY}.{member_uuid}` is not a member's version 4 UUID"))
            continue
        problems.extend(_scope_problems(settings, options, allowed, f"{source} {MEMBERS_KEY}.{member_uuid}"))
    return problems


def _flattened(value: Any, options: Mapping[str, Option], prefix: str) -> dict[str, OptionValue]:
    settings: dict[str, OptionValue] = {}
    for name, child in value.items() if isinstance(value, Mapping) else ():
        key = f"{prefix}{name}"
        if key in options:
            settings[key] = child
        elif isinstance(child, Mapping) and key != MEMBERS_KEY:
            settings.update(_flattened(child, options, f"{key}."))
    return settings


def settings_in(scope: Any, options: Mapping[str, Option]) -> dict[str, OptionValue]:
    """The options a checked scope sets (the root's, a member's or a subdirectory's), by dotted key."""
    return _flattened(scope, options, "")


class GroupConfiguration:
    """The group's settings, read through `read` (a file's parsed mapping by its workspace-relative path, or None)."""

    def __init__(self, options: Mapping[str, Option], read: ReadConfiguration) -> None:
        self.options = dict(options)
        self._read = read
        self._root = self._checked(GROUP_CONFIGURATION_FILE) or {}
        cascading = [key for key, option in self.options.items() if option.cascades]
        self._cascade = CascadingConfiguration(GROUP_CONFIGURATION_FILE, cascading, self._settings_of)

    def _checked(self, relative: str) -> Mapping[str, Any] | None:
        raw = self._read(relative)
        problems = group_configuration_problems(raw, self.options, relative, at_root=relative == GROUP_CONFIGURATION_FILE)
        if problems:
            raise MalformedRecord("; ".join(problem.message for problem in problems))
        return raw

    def _settings_of(self, relative: str) -> Mapping[str, Any] | None:
        raw = self._root if relative == GROUP_CONFIGURATION_FILE else self._checked(relative)
        return None if raw is None else settings_in(raw, self.options)

    def setting(self, key: str, member_uuid: str | None = None, path: str | None = None) -> ResolvedOption:
        """`key` for `member_uuid` (the group's alone when None) and, for an option that cascades, for `path` in the
        group workspace."""
        option = self.options.get(key)
        if option is None:
            raise InvalidArgument(f"`{key}` is not an option of {GROUP_CONFIGURATION_FILE} (registry:configuration-keys)")
        resolved = ResolvedOption(option.default, REGISTRY_DEFAULT)
        group = settings_in(self._root, self.options)
        if key in group:
            resolved = ResolvedOption(group[key], GROUP_CONFIGURATION_FILE)
        members = self._root.get(MEMBERS_KEY) or {}
        if member_uuid is not None and member_uuid in members:
            own = settings_in(members[member_uuid], self.options)
            if key in own:
                resolved = ResolvedOption(own[key], f"{GROUP_CONFIGURATION_FILE} {MEMBERS_KEY}.{member_uuid}")
        if path is not None and option.cascades:
            cascaded = self._cascade.resolve(path).get(key)
            if cascaded is not None and cascaded.defined_in != GROUP_CONFIGURATION_FILE:
                resolved = ResolvedOption(cascaded.value, cascaded.defined_in)
        return resolved


def within_repository_limits(key: str, resolved: ResolvedOption, personal_data_permitted: bool) -> ResolvedOption:
    """A setting as the repository it is applied in allows it: a repository that holds no personal data cites a member
    by `member_uuid` alone, whatever the member chose."""
    if key == DECISION_CITATION and not personal_data_permitted and resolved.value != MEMBER_UUID_ONLY:
        return ResolvedOption(MEMBER_UUID_ONLY, "this repository, which holds no personal data")
    return resolved
