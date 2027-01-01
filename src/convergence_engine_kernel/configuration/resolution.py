"""Resolving a setting through its layers, lowest first (`guideline:configuration` § Layers). Pure: every file is read
through the callables a `ConfigurationSources` holds, so the same rules apply to the working tree, a commit, the group
workspace's default branch and a test's dictionary.

The layers, lowest first, are `registry:configuration-layers`: the repository's presets and its `group-managed/` are
skipped in the group workspace, where it is the group's, and each folder's `group-managed/` counts for a key that cascades.
Each key is set only in the layers its facts list; a value anywhere else is refused, never ignored. The group may also
set, for its own workspaces, a key its facts leave to the engines, and may take an entry out of a guard list; each such
value carries a warning, since it can break an engine. Taking a guard out loosens it only on an engine's output in the
group's own workspaces, where members and grants govern, never on work on an engine or the kernel itself. An official
repository reads the group workspace only for a key that follows the member.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from convergence_engine_kernel.configuration.keys import (
    ADDS,
    ALWAYS,
    ENGINE,
    FOLDER,
    GROUP,
    GROUP_PRESET,
    GROUP_WORKSPACE_LAYERS,
    KERNEL,
    LOCAL,
    MACHINE,
    MEMBER,
    MODULE,
    PRESET,
    REPOSITORY,
    TURN_ON_ONLY,
    WHEN_GROUP_ALLOWS,
    ConfigurationKey,
    ConfigurationKeys,
)
from convergence_engine_kernel.configuration.merging import combined
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.identity import uuid_version

CONFIGURATION_DIRECTORY = ".engine-configuration"
ENGINE_MANAGED = "engine-managed"
GROUP_MANAGED = "group-managed"
MEMBERS = "members"
PRESETS = "presets"
LOCAL_DIRECTORY = "local"
KERNEL_DEFAULTS = "the kernel's default"
VALUE = "value"
ENABLED_BY = "enabled_by"
MEMBER_SETTINGS_TAKE_PRECEDENCE = "member_settings_take_precedence"
REMOVES = "removes"
# A repository that holds no personal data cites a member by member_uuid alone, whatever the member chose.
DECISION_CITATION, PERSONAL_DATA_PERMITTED, MEMBER_UUID_ONLY = (
    "records.decision_citation",
    "repository.personal_data_permitted",
    "member-uuid-only",
)

# A file's parsed mapping by its path, or None when it does not exist.
ReadFile = Callable[[str], Mapping[str, Any] | None]
# What is wrong with the mark that turns a key on, read against the grants where the setting sits; empty when it entitles it.
CheckMark = Callable[[ConfigurationKey, Any], list[str]]


def configuration_file(directory: str, section: str, under: str = "") -> str:
    """`{under}/.engine-configuration/{directory}/{section}.yaml`, relative to the repository's root."""
    prefix = f"{under.strip('/')}/" if under.strip("/") else ""
    return f"{prefix}{CONFIGURATION_DIRECTORY}/{directory}/{section}.yaml"


@dataclass(frozen=True)
class Place:
    """A repository as read at one revision: its files, and the presets it holds."""

    label: str  # how messages name it: `this repository`, `the group workspace`
    read: ReadFile
    presets: tuple[str, ...] = ()


@dataclass(frozen=True)
class ConfigurationSources:
    """Everything a resolution reads; built by `settings.sources`, or by hand in a test."""

    kernel: ReadFile  # the kernel's defaults, by section: `{section}.yaml`
    repository: Place
    is_group_workspace: bool = False  # the repository is the group workspace, so its group-managed/ is the group's
    group: Place | None = None  # the group workspace as merged on its default branch, when found (this repository's own included)
    # The repository is an official one and the group workspace is the one this machine acts for: only a key that follows
    # the member takes its value
    group_found_through_machine: bool = False
    unresolved: str | None = None  # why the group workspace could not be read
    project: str | None = None  # a project's root, whose engine-managed/ follows the repository's
    modules: tuple[tuple[str, ReadFile], ...] = ()  # each selected standard module's label and files
    local: tuple[tuple[str, ReadFile], ...] = ()  # the main checkout's local files, then a linked worktree's
    machine: Mapping[str, Any] | None = None
    members_and_grants_govern: bool = False  # a workspace, or naming one; an official repository is neither
    is_official_repository: bool = False  # declares itself the kernel, an engine or a standards repository, and is not governed
    check_mark: CheckMark | None = None


@dataclass(frozen=True)
class SettingSource:
    layer: str
    file: str
    value: Any


@dataclass(frozen=True)
class ResolvedSetting:
    name: str
    value: Any
    defined_in: str  # the file whose value applies, or KERNEL_DEFAULTS
    sources: tuple[SettingSource, ...] = ()  # every layer that set it, lowest first
    notes: tuple[str, ...] = ()  # a value passed over, and why
    enabled_by: Any = None  # the mark that turned it on, for a key that needs a grant
    warnings: tuple[str, ...] = ()  # a group's value that could break an engine

    def as_mapping(self, explain: bool) -> dict[str, Any]:
        shown: dict[str, Any] = {"value": self.value, "defined_in": self.defined_in}
        if self.warnings:
            shown["warnings"] = list(self.warnings)
        if explain:
            shown["layers"] = [{"layer": source.layer, "file": source.file, "value": source.value} for source in self.sources]
            shown["notes"] = list(self.notes)
        return shown


# The group workspace's own root files are the group's and, for itself, its owners': a key its repository or its presets set
# sits there too, and counts only when the group workspace itself is read.
_ALSO_SET_AT_THE_GROUP_WORKSPACES_ROOT = {GROUP: REPOSITORY, GROUP_PRESET: PRESET}


def sets_here(setting: ConfigurationKey, layer: str) -> bool:
    """Whether a file of `layer` may hold `setting` by its facts."""
    return layer in setting.set_in or _ALSO_SET_AT_THE_GROUP_WORKSPACES_ROOT.get(layer) in setting.set_in


def overrides_an_engine(setting: ConfigurationKey, layer: str) -> bool:
    """Whether a value of `setting` in a file of `layer` is the group's own choice for its workspaces of a key its facts
    leave to the engines: allowed, and always warned of (`guideline:configuration` § A Group's Own Choices)."""
    return layer in (GROUP, GROUP_PRESET) and not sets_here(setting, layer) and setting.group_may_override


def group_override_warnings(keys: ConfigurationKeys, raw: Any, section: str, layer: str, where: str) -> list[str]:
    """Each value in one configuration file that could break an engine: the group's own choice of a key the engines set, and an
    entry it takes out of a guard list."""
    if layer not in (GROUP, GROUP_PRESET) or not isinstance(raw, Mapping):
        return []
    known = keys.in_section(section)
    warnings = []
    for name, value in raw.items():
        setting = known.get(str(name))
        if setting is None:
            continue
        if overrides_an_engine(setting, layer):
            warnings.append(override_warning(setting, where))
        elif setting.combines == ADDS and isinstance(value, Mapping) and value.get(REMOVES):
            warnings.append(f"{where}: the group takes entries out of `{setting.name}`, a guard the engines set; it could break an engine")
    return warnings


def override_warning(setting: ConfigurationKey, where: str) -> str:
    return (
        f"{where}: the group sets `{setting.name}`, which the engines set; it changes how their tools work in the group's "
        "workspaces and could break an engine"
    )


@dataclass(frozen=True)
class FileProblem:
    """One thing wrong with a configuration file; `undescribed_key` when it names a key the section does not describe."""

    message: str
    undescribed_key: bool = False


def file_problems(keys: ConfigurationKeys, raw: Any, section: str, layer: str) -> list[FileProblem]:
    """What is wrong with one configuration file of `section` read in `layer`: a key the section lacks (naming its new name when
    it was renamed), a key that layer may not set, or a key a folder sets that does not cascade."""
    if not isinstance(raw, Mapping):
        return [FileProblem(f"is a mapping of the {section} section's keys")]
    known = keys.in_section(section)
    problems = []
    for name in raw:
        setting = known.get(str(name))
        if setting is None:
            renamed = keys.renamed.get(f"{section}.{name}")
            message = f"`{name}` is not a key of the {section} section" + (f"; it is now `{renamed}`" if renamed else "")
            problems.append(FileProblem(message, undescribed_key=True))
        elif layer != KERNEL and not sets_here(setting, layer) and not overrides_an_engine(setting, layer):
            problems.append(FileProblem(f"`{name}` is not set here; it is set in: {', '.join(setting.set_in)}"))
        elif layer == FOLDER and not setting.cascades:
            problems.append(FileProblem(f"`{name}` does not cascade, so a folder does not set it"))
    return problems


def fixed_value_problem(setting: ConfigurationKey, value: Any) -> str | None:
    """Why `value` is not one of a key's fixed values (`true` is never `1`), or None when it is or the key fixes none."""
    if value is None or not setting.values:
        return None
    if value in setting.values and not any(
        isinstance(value, bool) != isinstance(choice, bool) for choice in setting.values if choice == value
    ):
        return None
    choices = ", ".join(f"`{str(choice).lower() if isinstance(choice, bool) else choice}`" for choice in setting.values)
    return f"`{setting.name}` is one of {choices}, not `{value}`"


@dataclass
class _Layered:
    value: Any = None
    defined_in: str = KERNEL_DEFAULTS
    sources: list[SettingSource] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    enabled_by: Any = None
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _LayerValue:
    value: Any
    members_take_precedence: bool = False  # the group lets members' own values win, for this key
    removes: tuple[Any, ...] = ()  # entries the group takes out of a guard list


def _matches(entry: Any, removal: Any) -> bool:
    """Whether a guard list's entry is the one a removal names: equal, or a mapping holding every pair the removal gives,
    so `{term: …}` names a forbidden term's whole entry."""
    if isinstance(entry, Mapping) and isinstance(removal, Mapping):
        return all(entry.get(key) == value for key, value in removal.items())
    return bool(entry == removal)


def _folders(path: str | None) -> list[str]:
    if not path:
        return []
    parts = path.strip("/").split("/")[:-1]
    return ["/".join(parts[: depth + 1]) for depth in range(len(parts))]


class Configuration:
    """Every setting for one repository, one member and one path, resolved on request; each file is read and checked once."""

    def __init__(self, sources: ConfigurationSources, keys: ConfigurationKeys, member_uuid: str | None = None) -> None:
        if member_uuid is not None and uuid_version(member_uuid) != 4:
            raise InvalidArgument("a member is named by their lowercase version 4 member_uuid")
        self.sources = sources
        self.keys = keys
        self.member_uuid = member_uuid
        self._files: dict[tuple[str, str], Mapping[str, Any]] = {}

    @property
    def unresolved(self) -> str | None:
        return self.sources.unresolved

    # Reading and checking one file

    def _file(self, label: str, read: ReadFile, relative: str, section: str, layer: str) -> Mapping[str, Any]:
        cache_key = (label, relative)
        if cache_key not in self._files:
            raw = read(relative)
            self._files[cache_key] = self._checked(raw, f"{relative} in {label}" if label else relative, section, layer)
        return self._files[cache_key]

    def _checked(self, raw: Any, where: str, section: str, layer: str) -> Mapping[str, Any]:
        if raw is None:
            return {}
        if layer == KERNEL:  # the kernel's own defaults, checked against its facts by its tests
            kernel: Mapping[str, Any] = raw
            return kernel
        problems = file_problems(self.keys, raw, section, layer)
        if problems:
            raise MalformedRecord(f"{where}: " + "; ".join(problem.message for problem in problems) + " (registry:configuration-keys)")
        checked: Mapping[str, Any] = raw
        return checked

    # The layers that may hold a section's file, lowest first

    def _layer_files(self, section: str, path: str | None) -> list[tuple[str, str, ReadFile, str]]:
        """(layer, label, reader, relative path) for every file that may set a key of `section`, lowest first."""
        sources = self.sources
        repository = sources.repository
        files: list[tuple[str, str, ReadFile, str]] = [(KERNEL, "the kernel", sources.kernel, f"{section}.yaml")]
        files.append((ENGINE, repository.label, repository.read, configuration_file(ENGINE_MANAGED, section)))
        if sources.project:
            files.append((ENGINE, repository.label, repository.read, configuration_file(ENGINE_MANAGED, section, sources.project)))
        files += [(MODULE, label, read, f"{section}.yaml") for label, read in sources.modules]
        group = sources.group if sources.group is not None or not sources.is_group_workspace else repository
        if sources.group_found_through_machine and not any(setting.follows_member for setting in self.keys.in_section(section).values()):
            group = None  # an official repository reads the group workspace only for a key that follows the member
        if group is not None:
            files += [(GROUP_PRESET, group.label, group.read, configuration_file(f"{PRESETS}/{slug}", section)) for slug in group.presets]
            files.append((GROUP, group.label, group.read, configuration_file(GROUP_MANAGED, section)))
            if self.member_uuid is not None:
                files.append((MEMBER, group.label, group.read, configuration_file(f"{MEMBERS}/{self.member_uuid}", section)))
        if not sources.is_group_workspace:
            files += [
                (PRESET, repository.label, repository.read, configuration_file(f"{PRESETS}/{slug}", section)) for slug in repository.presets
            ]
            files.append((REPOSITORY, repository.label, repository.read, configuration_file(GROUP_MANAGED, section)))
        files += [
            (FOLDER, repository.label, repository.read, configuration_file(GROUP_MANAGED, section, folder)) for folder in _folders(path)
        ]
        files += [(LOCAL, label, read, configuration_file(LOCAL_DIRECTORY, section)) for label, read in sources.local]
        return files

    # Resolving one key

    def _raw_values(self, setting: ConfigurationKey, path: str | None) -> list[tuple[str, str, Any]]:
        found: list[tuple[str, str, Any]] = []
        presets_holding: dict[str, list[str]] = {}
        for layer, label, read, relative in self._layer_files(setting.section, path):
            # Every file that may hold the section is read and checked whole, so a key set where it may not be is refused
            # whichever key is asked for, never passed over.
            values = self._file(label, read, relative, setting.section, layer)
            if values and layer in (PRESET, GROUP_PRESET):
                presets_holding.setdefault(layer, []).append(relative)
            if setting.key not in values:
                continue
            if layer != KERNEL and layer not in setting.set_in and not overrides_an_engine(setting, layer):
                if not self.sources.is_group_workspace:
                    continue  # the group workspace's own choices, which bind only the group workspace itself
                layer = _ALSO_SET_AT_THE_GROUP_WORKSPACES_ROOT[layer]
            found.append((layer, relative if layer != KERNEL else f"configuration-defaults/{relative}", values[setting.key]))
        for holders in presets_holding.values():
            if len(holders) > 1:
                raise MalformedRecord(f"two presets hold the {setting.section} section: {', '.join(holders)}; keep one")
        if MACHINE in setting.set_in and self.sources.machine is not None and setting.key in self.sources.machine:
            found.append((MACHINE, "machine.yaml", self.sources.machine[setting.key]))
        return found

    def _unwrapped(self, setting: ConfigurationKey, layer: str, where: str, raw: Any, layered: _Layered) -> _LayerValue:
        """A layer's value with its sub-properties read."""
        group_removes = setting.combines == ADDS and layer in (GROUP, GROUP_PRESET)
        if not isinstance(raw, Mapping) or not (VALUE in raw or (group_removes and REMOVES in raw)):
            if setting.capability and raw is not None and raw != setting.strictest_last[-1] and layer != KERNEL:
                raise MalformedRecord(
                    f"{where}: `{setting.name}` is turned on only with `{ENABLED_BY}`, a mark naming a grant that holds "
                    f"`{setting.capability}` (guideline:configuration § Permissions)"
                )
            return _LayerValue(raw)
        allowed = {VALUE}
        if setting.capability:
            allowed.add(ENABLED_BY)
        if setting.member_values == WHEN_GROUP_ALLOWS and layer == GROUP:
            allowed.add(MEMBER_SETTINGS_TAKE_PRECEDENCE)
        if group_removes:
            allowed.add(REMOVES)
        if set(raw) - allowed:
            raise MalformedRecord(f"{where}: `{setting.name}` holds only {', '.join(sorted(allowed))} here")
        value = raw.get(VALUE, [] if group_removes else None)
        if ENABLED_BY in raw:
            self._check_enabled(setting, where, raw[ENABLED_BY], layered)
            layered.enabled_by = raw[ENABLED_BY]
        elif setting.capability and value != setting.strictest_last[-1]:
            raise MalformedRecord(f"{where}: `{setting.name}` is turned on only with `{ENABLED_BY}`, a mark naming a grant")
        precedence = raw.get(MEMBER_SETTINGS_TAKE_PRECEDENCE, False)
        if not isinstance(precedence, bool):
            raise MalformedRecord(f"{where}: `{setting.name}.{MEMBER_SETTINGS_TAKE_PRECEDENCE}` is true or false")
        removes = raw.get(REMOVES, [])
        if not isinstance(removes, list):
            raise MalformedRecord(f"{where}: `{setting.name}.{REMOVES}` lists the entries the group takes out")
        return _LayerValue(value, precedence, tuple(removes))

    def _check_enabled(self, setting: ConfigurationKey, where: str, mark: Any, layered: _Layered) -> None:
        if not self.sources.members_and_grants_govern:
            raise MalformedRecord(f"{where}: `{setting.name}` cannot be turned on here: no members or grants govern this repository")
        if self.sources.check_mark is None:
            raise MalformedRecord(f"{where}: `{setting.name}`'s mark cannot be checked here, so it stays off")
        problems = self.sources.check_mark(setting, mark)
        if problems:
            raise MalformedRecord(f"{where}: `{setting.name}`'s mark does not entitle it: " + "; ".join(problems))
        layered.notes.append(f"{where}: turned on by a mark checked against its grant")

    def _checked_value(self, setting: ConfigurationKey, where: str, value: Any) -> None:
        if (problem := fixed_value_problem(setting, value)) is not None:
            raise MalformedRecord(f"{where}: {problem}")

    def get(self, name: str, path: str | None = None) -> ResolvedSetting:
        """One setting for this member and, for a key that cascades, for `path`."""
        setting = self.keys.named(name)
        layered = _Layered()
        members_may = setting.member_values in (ALWAYS, TURN_ON_ONLY)
        for layer, where, raw in self._raw_values(setting, path):
            if layer in GROUP_WORKSPACE_LAYERS and self.sources.group_found_through_machine and not setting.follows_member:
                layered.notes.append(f"{where}: passed over; in an official repository only its own settings apply")
                continue
            found = self._unwrapped(setting, layer, where, raw, layered)
            value = found.value
            self._checked_value(setting, where, value)
            if layer == GROUP:
                members_may = members_may or found.members_take_precedence
            if layer == MEMBER and not members_may:
                layered.notes.append(f"{where}: passed over; the group's value does not let members' own values take precedence")
                continue
            if layer == MEMBER and setting.member_values == TURN_ON_ONLY and value is False and layered.value is True:
                layered.notes.append(f"{where}: passed over; a member turns this on for themselves, never off for the group")
                continue
            if layer == LOCAL and setting.local_counts_only_in_official_repositories and not self.sources.is_official_repository:
                reason = "the group's root decides this" if self.sources.members_and_grants_govern else "the repository's own value holds"
                layered.notes.append(f"{where}: passed over; a checkout's own value counts only in an official repository, and {reason}")
                continue
            if overrides_an_engine(setting, layer):
                layered.warnings.append(override_warning(setting, where))
            if found.removes and not self.sources.members_and_grants_govern:
                layered.notes.append(
                    f"{where}: its `{REMOVES}` passed over; the group loosens a guard only on an engine's output in its own"
                    " workspaces, never on work on an engine or the kernel itself"
                )
            elif found.removes:
                layered.value = [entry for entry in layered.value or [] if not any(_matches(entry, out) for out in found.removes)]
                layered.warnings.append(
                    f"{where}: the group takes {', '.join(f'`{entry}`' for entry in found.removes)} out of `{setting.name}`, "
                    "a guard the engines set; this could break an engine"
                )
            layered.value = combined(setting, layered.value, value) if layer != KERNEL else value
            layered.defined_in = KERNEL_DEFAULTS if layer == KERNEL else where
            layered.sources.append(SettingSource(layer, where, value))
        enabled_by = layered.enabled_by if layered.value != (setting.strictest_last or (None,))[-1] else None
        resolved = ResolvedSetting(
            setting.name,
            layered.value,
            layered.defined_in,
            tuple(layered.sources),
            tuple(layered.notes),
            enabled_by,
            tuple(layered.warnings),
        )
        if setting.name == DECISION_CITATION:
            return within_repository_limits(resolved, self.get(PERSONAL_DATA_PERMITTED).value is True)
        return resolved

    def values(self, names: Sequence[str], path: str | None = None) -> dict[str, ResolvedSetting]:
        """Many settings at once: what an agent or a tool asks for in one call."""
        return {name: self.get(name, path) for name in names}

    def section(self, section: str, path: str | None = None) -> dict[str, Any]:
        """Every key of a section that has a value, as one mapping: the shape a tool's typed reader takes."""
        keys = self.keys.in_section(section)
        if not keys:
            raise InvalidArgument(f"`{section}` is not a settings section ({', '.join(self.keys.sections())})")
        resolved = {key: self.get(setting.name, path).value for key, setting in keys.items()}
        return {key: value for key, value in resolved.items() if value is not None}

    def every(self, sections: Sequence[str] = ()) -> dict[str, ResolvedSetting]:
        """Every setting, or every setting of the sections named, in the order the facts list them."""
        wanted = set(sections) or set(self.keys.sections())
        unknown = sorted(wanted - set(self.keys.sections()))
        if unknown:
            raise InvalidArgument(f"no settings section {', '.join(unknown)}; the sections: {', '.join(self.keys.sections())}")
        return {name: self.get(name) for name, setting in self.keys.keys.items() if setting.section in wanted}


def within_repository_limits(citation: ResolvedSetting, personal_data_permitted: bool) -> ResolvedSetting:
    """`records.decision_citation` as the repository it is applied in allows it: member_uuid alone where the repository
    holds no personal data."""
    if personal_data_permitted or citation.value == MEMBER_UUID_ONLY:
        return citation
    note = f"`{citation.value}` ({citation.defined_in}) passed over: this repository holds no personal data"
    return ResolvedSetting(
        citation.name, MEMBER_UUID_ONLY, "this repository, which holds no personal data", citation.sources, (*citation.notes, note)
    )


def stricter_of(before: ResolvedSetting, within: ResolvedSetting, setting: ConfigurationKey) -> ResolvedSetting:
    """For a governing key, the stricter of its value before a change and its value within it, so a change never loosens
    the rules that apply to it (`guideline:configuration` § A Change Cannot Loosen Its Own Rules)."""
    return before if setting.stricter(before.value, within.value) == before.value else within


def configuration_file_place(path: str, is_group_workspace: bool) -> tuple[str, str] | str | None:
    """The layer and section a repository's file under `.engine-configuration/` is read in; a problem, when it sits where no
    layer reads; None for a file outside every configuration directory."""
    parts = path.split("/")
    if CONFIGURATION_DIRECTORY not in parts:
        return None
    index = parts.index(CONFIGURATION_DIRECTORY)
    under, inside = parts[:index], parts[index + 1 :]
    if not inside[-1].endswith(".yaml"):
        return f"a configuration file is `{{section}}.yaml`, not {inside[-1]}"
    section = inside[-1][: -len(".yaml")]
    where = "/".join(inside[:-1])
    if where == ENGINE_MANAGED:
        return ENGINE, section
    if where == GROUP_MANAGED:
        return (FOLDER if under else GROUP if is_group_workspace else REPOSITORY), section
    if not under and where == LOCAL_DIRECTORY:
        return LOCAL, section
    if not under and len(inside) == 3 and inside[0] == PRESETS:
        return (GROUP_PRESET if is_group_workspace else PRESET), section
    if not under and len(inside) == 3 and inside[0] == MEMBERS:
        if not is_group_workspace:
            return "members' own settings are kept only in the group workspace"
        if uuid_version(inside[1]) != 4:
            return f"`{inside[1]}` is not a member's version 4 UUID"
        return MEMBER, section
    return (
        f"no layer reads {CONFIGURATION_DIRECTORY}/{where}/: configuration sits in {ENGINE_MANAGED}/, {GROUP_MANAGED}/, "
        f"{MEMBERS}/{{member_uuid}}/, "
        f"{PRESETS}/{{preset_slug}}/ or {LOCAL_DIRECTORY}/"
    )


def value_problems(keys: ConfigurationKeys, raw: Any, section: str) -> list[str]:
    """A value outside a key's fixed values, read through its sub-properties; marks are checked where the key is read."""
    if not isinstance(raw, Mapping):
        return []
    known = keys.in_section(section)
    problems = []
    for name, value in raw.items():
        setting = known.get(str(name))
        if setting is None:
            continue
        plain = value.get(VALUE) if isinstance(value, Mapping) else value
        if (problem := fixed_value_problem(setting, plain)) is not None:
            problems.append(problem)
    return problems
