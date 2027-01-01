"""What the resolver knows about each setting: its layers, how layers combine, whether it governs a change, the grant
that turns it on and whether a member may hold an own value. Pure, apart from reading the kernel's registries.

A setting is named `{section}.{key}`; its section is the file that holds it (`guideline:configuration` § The Configuration
Directory). Each key's facts sit under its heading in `registry:configuration-keys`, beside what it means.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from convergence_engine_kernel.configuration.descriptions import (
    CONFIGURATION_KEYS_REGISTRY,
    facts_problems_and_sections,
    kernel_descriptions,
)
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.kernel_data import read_vocabulary, read_vocabulary_in_order

# The names the resolver's behaviour turns on. Each vocabulary is its registry's; the registries are read once, here, and
# a name missing from its registry stops the kernel loading rather than leaving a rule that can never apply.
KERNEL = "kernel"
ENGINE = "engine"
MODULE = "module"
GROUP_PRESET = "group-preset"
GROUP = "group"
MEMBER = "member"
PRESET = "preset"
REPOSITORY = "repository"
FOLDER = "folder"
LOCAL = "local"
MACHINE = "machine"
GROUP_WORKSPACE_LAYERS = frozenset({GROUP_PRESET, GROUP, MEMBER})

REPLACES = "replaces"
ADDS = "adds"
NEVER = "never"
ALWAYS = "always"
WHEN_GROUP_ALLOWS = "when-group-allows"
TURN_ON_ONLY = "turn-on-only"  # a member's own value turns the key on for them, and never turns off the group's

LAYERS_VOCABULARY = "configuration-layers"
COMBINING_RULES_VOCABULARY = "configuration-combining-rules"
MEMBER_CLASSES_VOCABULARY = "configuration-member-classes"


def _vocabulary_holding(registry_slug: str, named: tuple[str, ...]) -> tuple[str, ...]:
    values = read_vocabulary_in_order(registry_slug)
    missing = [name for name in named if name not in values]
    if missing:
        raise MalformedRecord(f"registry:{registry_slug} lists no {', '.join(missing)}, which the configuration resolver names")
    return values


LAYERS = _vocabulary_holding(
    LAYERS_VOCABULARY, (KERNEL, ENGINE, MODULE, GROUP_PRESET, GROUP, MEMBER, PRESET, REPOSITORY, FOLDER, LOCAL, MACHINE)
)
COMBINING_RULES = _vocabulary_holding(COMBINING_RULES_VOCABULARY, (REPLACES, ADDS))
MEMBER_VALUE_CLASSES = _vocabulary_holding(MEMBER_CLASSES_VOCABULARY, (NEVER, ALWAYS, WHEN_GROUP_ALLOWS, TURN_ON_ONLY))
TIERS_VOCABULARY = "configuration-option-tiers"
ADVANCED_TIER = "advanced"  # the tier of a key that names none; a value of registry:configuration-option-tiers

_FACT_NAMES = frozenset(
    {
        "set_in",
        "values",
        "values_from",
        "combines",
        "cascades",
        "governing",
        "strictest_last",
        "capability",
        "member_values",
        "tier",
        "children",
        "follows_member",
        "local_counts_only_in_official_repositories",
    }
)


@dataclass(frozen=True)
class ConfigurationKey:
    name: str  # `{section}.{key}`
    section: str
    key: str
    set_in: tuple[str, ...]  # the layers that may set it, lowest first; the kernel's default is always beneath them
    values: tuple[Any, ...] = ()  # the values it takes, when they are a fixed set
    combines: str = REPLACES
    cascades: bool = False
    governing: bool = False
    strictest_last: tuple[Any, ...] = ()  # its values from loosest to strictest, for a governing key
    capability: str | None = None  # turning it on needs a mark naming a grant that holds this capability
    member_values: str = NEVER
    tier: str = ADVANCED_TIER
    children: tuple[str, ...] = ()  # the fixed keys inside its mapping
    follows_member: bool = False  # the group workspace's value is read in an official repository too
    # A checkout's local value counts only where no members and grants govern; in a workspace the group's root decides
    local_counts_only_in_official_repositories: bool = False

    @property
    def group_may_override(self) -> bool:
        """Whether the group may set it for its own workspaces though its facts leave the group out: any key but one that
        describes a single checkout or machine."""
        return not set(self.set_in) <= {LOCAL, MACHINE}

    def stricter(self, first: Any, second: Any) -> Any:
        """The stricter of two values, by `strictest_last`; a value it does not list counts as the strictest."""
        order = {value: position for position, value in enumerate(self.strictest_last)}
        return first if order.get(first, len(order)) >= order.get(second, len(order)) else second


@dataclass(frozen=True)
class ConfigurationKeys:
    keys: Mapping[str, ConfigurationKey]
    renamed: Mapping[str, str] = field(default_factory=dict)  # an old name -> its name now

    def sections(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(setting.section for setting in self.keys.values()))

    def in_section(self, section: str) -> dict[str, ConfigurationKey]:
        return {setting.key: setting for setting in self.keys.values() if setting.section == section}

    def named(self, name: str) -> ConfigurationKey:
        """The setting called `name`; refused, naming the new name, for a name it had before the configuration directory."""
        found = self.keys.get(name)
        if found is not None:
            return found
        if name in self.renamed:
            raise InvalidArgument(f"`{name}` is now `{self.renamed[name]}` (registry:configuration-keys)")
        raise InvalidArgument(f"`{name}` is not a setting; `engine-config list` names every one")

    def with_keys(self, extra: Iterable[ConfigurationKey]) -> ConfigurationKeys:
        """These keys and an engine's own, which may not reuse a kernel section."""
        added = {setting.name: setting for setting in extra}
        taken = sorted({setting.section for setting in added.values()} & set(self.sections()))
        if taken:
            raise MalformedRecord(f"an engine's settings reuse the kernel's sections {', '.join(taken)}")
        return ConfigurationKeys({**self.keys, **added}, self.renamed)


def _key_problems(name: str, facts: Any, vocabularies: Mapping[str, frozenset[str]]) -> list[str]:
    if not isinstance(facts, dict) or not set(facts) <= _FACT_NAMES:
        return [f"{name}: holds only {', '.join(sorted(_FACT_NAMES))}"]
    problems = []
    set_in = facts.get("set_in")
    if not isinstance(set_in, list) or not set_in or any(layer not in LAYERS or layer == KERNEL for layer in set_in):
        problems.append(f"{name}: set_in lists layers among {', '.join(layer for layer in LAYERS if layer != KERNEL)}")
    elif [layer for layer in LAYERS if layer in set_in] != set_in:
        problems.append(f"{name}: set_in lists its layers lowest first")
    if facts.get("combines", REPLACES) not in COMBINING_RULES:
        problems.append(f"{name}: combines is one of {', '.join(COMBINING_RULES)} (registry:{COMBINING_RULES_VOCABULARY})")
    if facts.get("member_values", NEVER) not in MEMBER_VALUE_CLASSES:
        problems.append(f"{name}: member_values is one of {', '.join(MEMBER_VALUE_CLASSES)} (registry:{MEMBER_CLASSES_VOCABULARY})")
    if (facts.get("member_values", NEVER) != NEVER) != (isinstance(set_in, list) and MEMBER in set_in):
        problems.append(f"{name}: a key takes a member's value exactly when set_in lists `{MEMBER}`")
    tiers = vocabularies.get(TIERS_VOCABULARY)
    if tiers is not None and facts.get("tier", ADVANCED_TIER) not in tiers:
        problems.append(f"{name}: tier is one of {', '.join(sorted(tiers))} (registry:{TIERS_VOCABULARY})")
    if "values_from" in facts and facts["values_from"] not in vocabularies:
        problems.append(f"{name}: values_from names a kernel vocabulary")
    if facts.get("governing") and isinstance(set_in, list) and MEMBER in set_in:
        problems.append(
            f"{name}: a governing key takes no member's value until the grants decide whose value applies"
            " (guideline:configuration § A Member's Own Value)"
        )
    if facts.get("strictest_last") and not facts.get("governing"):
        problems.append(f"{name}: strictest_last is given only for a governing key")
    if facts.get("follows_member") and (facts.get("governing") or not (isinstance(set_in, list) and GROUP in set_in)):
        problems.append(f"{name}: a key that follows the member is set by the group and governs nothing")
    if facts.get("member_values") == TURN_ON_ONLY and facts.get("values") != [False, True]:
        problems.append(f"{name}: a key a member may only turn on takes the values [false, true]")
    if facts.get("local_counts_only_in_official_repositories") and not (isinstance(set_in, list) and LOCAL in set_in):
        problems.append(f"{name}: local_counts_only_in_official_repositories is given only for a key set in `{LOCAL}`")
    if facts.get("capability") and not facts.get("strictest_last"):
        problems.append(f"{name}: a key turned on by a grant lists its values strictest_last, so its strictest is known")
    return problems


def parse_configuration_keys(raw: Any, vocabularies: Mapping[str, frozenset[str]]) -> ConfigurationKeys:
    """The facts `registry:configuration-keys` holds, as `{sections, renamed}`, checked as the resolver's facts;
    MalformedRecord naming every problem."""
    if not isinstance(raw, dict) or not isinstance(raw.get("sections"), dict):
        raise MalformedRecord(f"{CONFIGURATION_KEYS_REGISTRY}: the facts are read as `sections` and `renamed`")
    problems: list[str] = []
    keys: dict[str, ConfigurationKey] = {}
    for section, entries in raw["sections"].items():
        if not isinstance(entries, dict):
            problems.append(f"{section}: maps each key to its facts")
            continue
        for key, facts in entries.items():
            name = f"{section}.{key}"
            found = _key_problems(name, facts, vocabularies)
            problems += found
            if found:
                continue
            values = tuple(facts.get("values", ())) or tuple(sorted(vocabularies.get(facts.get("values_from", ""), ())))
            keys[name] = ConfigurationKey(
                name=name,
                section=section,
                key=key,
                set_in=tuple(facts["set_in"]),
                values=values,
                combines=facts.get("combines", REPLACES),
                cascades=bool(facts.get("cascades", False)),
                governing=bool(facts.get("governing", False)),
                strictest_last=tuple(facts.get("strictest_last", ())),
                capability=facts.get("capability"),
                member_values=facts.get("member_values", NEVER),
                tier=facts.get("tier", ADVANCED_TIER),
                children=tuple(facts.get("children", ())),
                follows_member=bool(facts.get("follows_member", False)),
                local_counts_only_in_official_repositories=bool(facts.get("local_counts_only_in_official_repositories", False)),
            )
    renamed = raw.get("renamed") or {}
    problems += [f"renamed: `{old}` becomes `{new}`, which is no setting" for old, new in renamed.items() if new not in keys]
    if problems:
        raise MalformedRecord(f"{CONFIGURATION_KEYS_REGISTRY}: " + "; ".join(problems))
    return ConfigurationKeys(keys, dict(renamed))


def kernel_fact_vocabularies() -> dict[str, frozenset[str]]:
    """The kernel vocabularies a key's facts name: `values_from` and `tier`."""
    return {"battery-modes": read_vocabulary("battery-modes"), TIERS_VOCABULARY: read_vocabulary(TIERS_VOCABULARY)}


_KERNEL_KEYS: ConfigurationKeys | None = None


def kernel_configuration_keys() -> ConfigurationKeys:
    """The kernel's settings, read once from the facts in its `registry:configuration-keys`."""
    global _KERNEL_KEYS
    if _KERNEL_KEYS is None:
        problems, raw = facts_problems_and_sections(kernel_descriptions())
        if problems:
            raise MalformedRecord(f"{CONFIGURATION_KEYS_REGISTRY}: " + "; ".join(problems))
        _KERNEL_KEYS = parse_configuration_keys(raw, kernel_fact_vocabularies())
    return _KERNEL_KEYS
