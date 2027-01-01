"""Offers a tool makes a member once, each with three answers: on, off, or remind me later (`guideline:configuration`
§ Measurement Configuration). Making an offer puts it off for `REMIND_LATER_DAYS`, so a member who neither answers nor asks
to be reminded hears it once more after that; `remind me later` puts it off the same way, or for the days they choose.
When an offer is next made is a checkout's own git-ignored `local.offers_postponed_until`, which every worktree of the
checkout shares; it is never committed."""

import datetime
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.configuration.resolution import LOCAL_DIRECTORY, configuration_file
from convergence_engine_kernel.errors import KernelError, MalformedRecord
from convergence_engine_kernel.git_repository import main_checkout
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

REMIND_LATER_DAYS = 7
POSTPONED_KEY = "offers_postponed_until"
_HEADER = "# This checkout's own settings (registry:configuration-keys § local); git-ignored, never committed.\n"


def _local_file(root: Path) -> Path:
    try:
        checkout = main_checkout(root)
    except KernelError:
        checkout = root
    return checkout / configuration_file(LOCAL_DIRECTORY, "local")


def _local_values(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        values = load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedRecord(f"{path}: not valid YAML: {error}") from error
    if values is None:
        return {}
    if not isinstance(values, dict):
        raise MalformedRecord(f"{path}: the local section is a mapping")
    return values


def offer_is_due(postponed_until: Any, setting_name: str, today: datetime.date) -> bool:
    """Whether the offer for `setting_name` is made today, given the resolved `local.offers_postponed_until`."""
    if not isinstance(postponed_until, dict) or postponed_until.get(setting_name) is None:
        return True
    try:
        return today >= datetime.date.fromisoformat(str(postponed_until[setting_name]))
    except ValueError as error:
        raise MalformedRecord(f"local.{POSTPONED_KEY}.{setting_name} is a date, `YYYY-MM-DD`") from error


def postpone_offer(root: Path, setting_name: str, until: datetime.date) -> Path:
    """Put off the offer for `setting_name` until `until`, in the checkout's own local settings; the file written."""
    path = _local_file(root)
    values = _local_values(path)
    postponed = values.get(POSTPONED_KEY) or {}
    if not isinstance(postponed, dict):
        raise MalformedRecord(f"{path}: {POSTPONED_KEY} is a mapping from a setting's name to a date")
    values[POSTPONED_KEY] = postponed | {setting_name: until.isoformat()}
    path.parent.mkdir(parents=True, exist_ok=True)
    replace_atomically(path, _HEADER + yaml.safe_dump(values, sort_keys=False, allow_unicode=True))
    return path
