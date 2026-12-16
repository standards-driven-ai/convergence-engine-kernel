"""`.engine-migrate.yaml`: how `engine-migrate` runs in this repository (registry:configuration-keys § .engine-migrate.yaml).

A repository's own choice, committed in its configuration file, never read from an environment variable
(decision:2026-12-09-the-kernel-finds-the-group-workspace-from-a-machine-setting). The reader is strict: an unknown key or value
stops the tool, naming what it takes.
"""

from dataclasses import dataclass
from pathlib import Path

from yaml import YAMLError

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.yaml_loading import load_yaml

MIGRATE_CONFIG_FILE = ".engine-migrate.yaml"
EXISTING_RECORDS_FOLLOW_TEMPLATES = "existing_records_follow_templates"
JUST_IN_TIME = "just-in-time"  # a record is brought to its updated template when it is next edited
IN_THE_SAME_RUN = "in-the-same-run"  # the run that takes a template update lists every record it leaves to bring up to it
RECORDS_FOLLOW_TEMPLATES_VALUES = (JUST_IN_TIME, IN_THE_SAME_RUN)


@dataclass(frozen=True)
class MigrateSettings:
    existing_records_follow_templates: str = JUST_IN_TIME

    @property
    def records_follow_in_the_same_run(self) -> bool:
        return self.existing_records_follow_templates == IN_THE_SAME_RUN


def migrate_settings_from(raw: object) -> MigrateSettings:
    """The settings a parsed `.engine-migrate.yaml` holds; an empty file holds the defaults."""
    if raw is None:
        return MigrateSettings()
    if not isinstance(raw, dict) or set(raw) - {EXISTING_RECORDS_FOLLOW_TEMPLATES}:
        raise MalformedRecord(f"{MIGRATE_CONFIG_FILE} is a mapping holding only {EXISTING_RECORDS_FOLLOW_TEMPLATES}")
    value = raw.get(EXISTING_RECORDS_FOLLOW_TEMPLATES, JUST_IN_TIME)
    if value not in RECORDS_FOLLOW_TEMPLATES_VALUES:
        raise MalformedRecord(
            f"{MIGRATE_CONFIG_FILE}: {EXISTING_RECORDS_FOLLOW_TEMPLATES} is {' or '.join(RECORDS_FOLLOW_TEMPLATES_VALUES)}, not {value!r}"
        )
    return MigrateSettings(value)


def read_migrate_settings(root: Path) -> MigrateSettings:
    """The repository's `.engine-migrate.yaml` at `root`; the defaults when it has none."""
    path = root / MIGRATE_CONFIG_FILE
    if not path.is_file():
        return MigrateSettings()
    try:
        return migrate_settings_from(load_yaml(path.read_text(encoding="utf-8")))
    except YAMLError as error:
        raise MalformedRecord(f"{MIGRATE_CONFIG_FILE} does not parse: {str(error).splitlines()[0]}") from None
