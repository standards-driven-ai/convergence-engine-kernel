"""Which measures a member has turned on: each measure's switch under `advanced.measurement` in the group's
configuration, off by default (`guideline:configuration` § Measurement Settings; `registry:measures`)."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.group_configuration.reading import read_group_settings

SWITCH_SECTION = "advanced.measurement"
# The measure each recorded event feeds.
MEASURE_OF_EVENT: Mapping[str, str] = {
    "intake": "intake-attestations",
    "request": "requests-and-outcomes",
    "question": "questions-standards-answered",
    "blind-readers": "blind-reader-agreement",
}


def switch_key(measure_slug: str) -> str:
    """The option that turns a measure on: `advanced.measurement.{slug with underscores}`."""
    return f"{SWITCH_SECTION}.{measure_slug.replace('-', '_')}"


@dataclass(frozen=True)
class MeasureSwitches:
    on: frozenset[str]  # the measure slugs turned on
    unresolved: str | None  # why the group's settings could not be read, so defaults (off) apply


def switches_on(measure_slugs: Iterable[str], setting: Callable[[str], object]) -> frozenset[str]:
    """The measures whose switch is exactly `true`. Pure."""
    return frozenset(slug for slug in measure_slugs if setting(switch_key(slug)) is True)


def read_switches(root: Path, measure_slugs: Iterable[str], member_uuid: str | None) -> MeasureSwitches:
    """The member's switches (the group's where no member is named), read through the group's configuration."""
    settings = read_group_settings(root)
    on = switches_on(measure_slugs, lambda key: settings.configuration.setting(key, member_uuid).value)
    return MeasureSwitches(on, settings.unresolved or None)
