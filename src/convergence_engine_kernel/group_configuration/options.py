"""The options of `group-configuration.yaml`, read from the registry that describes them. Pure.

The registry is the options' one home (`registry:configuration-keys` § group-configuration.yaml): each row gives a key,
its values, its default, the record that rules it and a description. A key's first part is its tier's section, so the
tier is read from the key. A row whose key prefixes another row's is a parent mapping; every other row is an option, and
its values are the backticked words of its Values cell (`true` and `false` read as booleans, a whole number as an
integer, as YAML reads them), its default the first backticked word of its Default cell. An option whose values are not a
closed list names their kind in its Values cell, one of `OPEN_VALUE_KINDS`, and takes any value of that kind beside those
it lists. An option whose Values cell says it is on "only under a member's mark holding" a capability is turned on only
with that mark (`{value: true, enabled_by: MARK}`). The rows under `group-configuration.yaml in a subdirectory` are the
options that cascade. An engine describes its own options the same way, in its own registry, and they sit under
`engines.{engine_slug}` in the file.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from zoneinfo import available_timezones

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.markdown import lines_outside_fences, section_text

GROUP_CONFIGURATION_FILE = "group-configuration.yaml"
SUBDIRECTORY_HEADING = f"{GROUP_CONFIGURATION_FILE} in a subdirectory"
MEMBERS_KEY = "members"
ENGINES_KEY = "engines"
FIRST_TIER = "set-at-initialization"

type OptionValue = str | bool | int

_BACKTICKED = re.compile(r"`([^`]+)`")
_MARK_CAPABILITY = re.compile(r"only under a member's mark holding ([a-z]+(?:-[a-z]+)*)")


def is_time_zone_name(value: object) -> bool:
    """Whether `value` names a zone of the IANA time zone database this Python reads (`zoneinfo`)."""
    return isinstance(value, str) and value in available_timezones()


# The kinds of open value an option's Values cell may name, each with the test a value of it passes.
OPEN_VALUE_KINDS: dict[str, Callable[[object], bool]] = {"an IANA time zone name": is_time_zone_name}
_COLUMNS = ("key", "values", "default", "ruled_by", "description")


@dataclass(frozen=True)
class Option:
    key: str  # dotted, from the file's top level: `{tier section}.…`, or `engines.{engine_slug}.{tier section}.…`
    tier: str  # a value of registry:configuration-option-tiers
    values: tuple[OptionValue, ...]
    default: OptionValue
    ruled_by: str
    description: str
    cascades: bool
    enabled_by_capability: str | None = None  # turned on only under a member's mark holding this capability
    open_kind: str | None = None  # the kind of value it takes beside those it lists, one of OPEN_VALUE_KINDS

    def accepts(self, value: object) -> bool:
        """Whether `value` is one of its values, or of its open kind; a boolean only where its default is one."""
        if isinstance(value, bool) != isinstance(self.default, bool):
            return False
        return value in self.values or (self.open_kind is not None and OPEN_VALUE_KINDS[self.open_kind](value))


def tier_section(tier: str) -> str:
    """The file's section for a tier: the tier's value with underscores (`set-at-initialization` → `set_at_initialization`)."""
    return tier.replace("-", "_")


def _value(word: str) -> OptionValue:
    if word.isdigit():
        return int(word)
    return {"true": True, "false": False}.get(word, word)


def _rows(body: str, heading: str) -> list[dict[str, str]]:
    text = section_text(body, heading, 2)
    if text is None:
        return []
    rows = []
    for line in lines_outside_fences(text):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) == len(_COLUMNS) and len(cells[0]) > 2 and cells[0].startswith("`") and cells[0].endswith("`"):
            rows.append(dict(zip(_COLUMNS, [cells[0][1:-1], *cells[1:]], strict=True)))
    return rows


def parse_options(registry_text: str, tiers: frozenset[str], engine_slug: str | None = None) -> dict[str, Option]:
    """Every option the registry describes for `group-configuration.yaml`, by its dotted key; an engine's keys are
    prefixed `engines.{engine_slug}.`. MalformedRecord names a row that cannot be read as an option."""
    body = split_front_matter(registry_text).body
    rows = _rows(body, GROUP_CONFIGURATION_FILE)
    cascading = {row["key"] for row in _rows(body, SUBDIRECTORY_HEADING)}
    sections = {tier_section(tier): tier for tier in tiers}
    keys = [row["key"] for row in rows]
    prefix = f"{ENGINES_KEY}.{engine_slug}." if engine_slug else ""
    options: dict[str, Option] = {}
    for row in rows:
        key = row["key"]
        if key in (MEMBERS_KEY, ENGINES_KEY) or any(other.startswith(f"{key}.") for other in keys):
            continue  # a parent: its children are the options
        where = f"registry:configuration-keys § {GROUP_CONFIGURATION_FILE}: `{key}`"
        tier = sections.get(key.split(".", 1)[0])
        if tier is None or "." not in key:
            raise MalformedDocument(f"{where} starts with a tier's section ({', '.join(sorted(sections))})")
        values = tuple(_value(word) for word in _BACKTICKED.findall(row["values"]))
        capability = _MARK_CAPABILITY.search(row["values"])
        defaults = _BACKTICKED.findall(row["default"])
        open_kind = next((kind for kind in OPEN_VALUE_KINDS if kind.lower() in row["values"].lower()), None)
        if len(values) < (1 if open_kind else 2) or len(set(values)) != len(values):
            raise MalformedDocument(f"{where} lists at least two different values, each in backticks, or names an open kind of value")
        if not defaults or _value(defaults[0]) not in values:
            raise MalformedDocument(f"{where}: its default is one of its values, in backticks")
        if not row["description"]:
            raise MalformedDocument(f"{where} has no description")
        options[prefix + key] = Option(
            key=prefix + key,
            tier=tier,
            values=values,
            default=_value(defaults[0]),
            ruled_by=row["ruled_by"],
            description=row["description"],
            cascades=key in cascading,
            enabled_by_capability=capability.group(1) if capability else None,
            open_kind=open_kind,
        )
    unknown = sorted(cascading - set(keys))
    if unknown:
        raise MalformedDocument(f"registry:configuration-keys § {SUBDIRECTORY_HEADING}: {', '.join(unknown)} is not an option")
    return options


def describe_value(value: OptionValue) -> str:
    """A value as the file and the registry write it."""
    return str(value).lower() if isinstance(value, bool) else str(value)
