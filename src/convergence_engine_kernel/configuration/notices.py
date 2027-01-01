"""What a session is told as work starts in an official repository: where the group workspace's own settings are laxer
than the repository's, which apply (`guideline:configuration` § Configuration in an Official Repository). Pure: it reads
through the `Configuration` it is given.
"""

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from convergence_engine_kernel.configuration.keys import ADDS, ConfigurationKey
from convergence_engine_kernel.configuration.resolution import Configuration, ConfigurationSources
from convergence_engine_kernel.errors import MalformedRecord


def _shown(value: Any) -> str:
    return str(value).lower() if isinstance(value, bool) else str(value)


def _left_out(here: Any, there: Any) -> list[str]:
    """What `there` leaves out of `here`: entries of a list, and keys of a mapping or entries of their lists."""
    if isinstance(here, list) and isinstance(there, list):
        return [_shown(entry) for entry in here if entry not in there]
    if isinstance(here, Mapping) and isinstance(there, Mapping):
        missing = [_shown(key) for key in here if key not in there]
        return missing + [f"{key}: {entry}" for key in here if key in there for entry in _left_out(here[key], there[key])]
    return []


def laxer(setting: ConfigurationKey, here: Any, there: Any) -> str | None:
    """How `there` is laxer than `here` for `setting`, or None: looser by the key's order, or leaving out a guard."""
    if setting.strictest_last:
        if here != there and setting.stricter(here, there) == here:
            return f"`{_shown(there)}` in the group workspace, `{_shown(here)}` here"
        return None
    left_out = _left_out(here, there)
    return f"the group workspace leaves out {', '.join(left_out)}" if left_out else None


def _group_workspace_settings(official: Configuration) -> Configuration | None:
    sources = official.sources
    if not sources.group_found_through_machine or sources.group is None:
        return None
    own = ConfigurationSources(
        kernel=sources.kernel,
        repository=sources.group,
        is_group_workspace=True,
        members_and_grants_govern=True,
        check_mark=lambda _setting, _mark: [],  # compared, never enforced: a value turned on there is laxer either way
    )
    return Configuration(own, official.keys)


def laxer_in_the_group_workspace(official: Configuration) -> list[str]:
    """Each governing key or guard list the group workspace this machine acts for sets more loosely than this official
    repository; empty anywhere else."""
    group = _group_workspace_settings(official)
    if group is None:
        return []
    # The repository's committed settings only: this checkout's local files hold private guard entries, never printed.
    committed = Configuration(replace(official.sources, local=(), machine=None), official.keys)
    found = []
    for name, setting in official.keys.keys.items():
        if not (setting.governing or setting.combines == ADDS):
            continue
        try:
            difference = laxer(setting, committed.get(name).value, group.get(name).value)
        except MalformedRecord as error:
            found.append(f"{name}: not compared, the group workspace's value does not read: {error}")
            continue
        if difference:
            found.append(f"{name}: {difference}")
    return found


def starting_notices(official: Configuration) -> list[str]:
    """The lines a session starts with; none when there is nothing to say."""
    differences = laxer_in_the_group_workspace(official)
    if not differences:
        return []
    return [
        "engine-config: this is an official repository, so its own settings apply here, not the group workspace's. "
        "The group workspace's are laxer in:",
        *(f"- {difference}" for difference in differences),
    ]
