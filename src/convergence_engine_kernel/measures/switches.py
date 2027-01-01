"""Which measures are on: each measure's switch in the measurement section, off by default; the group turns one on for
everyone, a member for themselves, an official repository for every contribution (`guideline:configuration`
§ Measurement Configuration; `registry:measures`)."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.configuration import read_configuration

SWITCH_SECTION = "measurement"
# The measure each recorded event feeds.
MEASURE_OF_EVENT: Mapping[str, str] = {
    "intake": "intake-attestations",
    "request": "requests-and-outcomes",
    "question": "questions-standards-answered",
    "blind-readers": "blind-reader-agreement",
}


def switch_key(measure_slug: str) -> str:
    """The setting that turns a measure on: `measurement.{slug with underscores}`."""
    return f"{SWITCH_SECTION}.{measure_slug.replace('-', '_')}"


@dataclass(frozen=True)
class MeasureSwitches:
    on: frozenset[str]  # the measure slugs turned on
    unresolved: str | None  # why the group's settings could not be read, so defaults (off) apply


def switches_on(measure_slugs: Iterable[str], setting: Callable[[str], object]) -> frozenset[str]:
    """The measures whose switch is exactly `true`. Pure."""
    return frozenset(slug for slug in measure_slugs if setting(switch_key(slug)) is True)


def read_switches(root: Path, measure_slugs: Iterable[str], member_uuid: str | None) -> MeasureSwitches:
    """The switches, read through the settings; a member's own value turns one on for them, never off."""
    settings = read_configuration(root, member_uuid=member_uuid)
    on = switches_on(measure_slugs, lambda key: settings.get(key).value)
    return MeasureSwitches(on, settings.unresolved or None)
