"""Times in UTC: every time a document holds is written in UTC, ISO 8601 ending `Z` (`guideline:writing-documents`). Pure."""

import datetime
from collections.abc import Mapping
from typing import Any

import yaml

UTC_TIME_EXAMPLE = "2026-12-04T11:36:00Z"


def as_aware_time(value: Any) -> datetime.datetime | None:
    """A date and time with an offset, from YAML's parsed value or an ISO 8601 string; None for anything else."""
    if isinstance(value, datetime.datetime):
        moment = value
    elif isinstance(value, str) and "T" in value:
        try:
            moment = datetime.datetime.fromisoformat(value)
        except ValueError:
            return None
    else:
        return None
    return moment if moment.tzinfo is not None else None


def is_utc(moment: datetime.datetime) -> bool:
    return moment.utcoffset() == datetime.timedelta(0)


def utc_text(moment: datetime.datetime) -> str:
    """`moment` in UTC, ISO 8601 ending `Z`."""
    return moment.astimezone(datetime.UTC).isoformat().replace("+00:00", "Z")


def times_not_in_utc(value: Any, where: str = "") -> list[str]:
    """Where each time in `value`, nested mappings and lists included, carries an offset other than UTC's."""
    if isinstance(value, Mapping):
        return [found for key, inner in value.items() for found in times_not_in_utc(inner, f"{where}.{key}" if where else str(key))]
    if isinstance(value, list):
        return [found for position, inner in enumerate(value, start=1) for found in times_not_in_utc(inner, f"{where}[{position}]")]
    moment = as_aware_time(value)
    return [where] if moment is not None and not is_utc(moment) else []


def not_in_utc_message(where: str) -> str:
    return f"{where} is a time in UTC, written with Z ({UTC_TIME_EXAMPLE})"


class UTCTimeDumper(yaml.SafeDumper):
    """A safe dumper that writes every time in UTC, ending `Z`, as a plain YAML timestamp. A mapping holding a time is
    written in block style, since a flow mapping cannot hold a plain scalar with colons."""


def _represent_time(dumper: yaml.SafeDumper, moment: datetime.datetime) -> yaml.ScalarNode:
    return dumper.represent_scalar("tag:yaml.org,2002:timestamp", utc_text(moment))


def _represent_mapping(dumper: yaml.SafeDumper, mapping: dict[Any, Any]) -> yaml.MappingNode:
    holds_time = any(isinstance(value, datetime.datetime) for value in mapping.values())
    return dumper.represent_mapping("tag:yaml.org,2002:map", mapping, flow_style=False if holds_time else None)


UTCTimeDumper.add_representer(datetime.datetime, _represent_time)
UTCTimeDumper.add_representer(dict, _represent_mapping)
