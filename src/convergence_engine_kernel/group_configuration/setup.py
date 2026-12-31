"""Setup's answers: which options it asks, reading an answer, and placing answers in the file. Pure.

Setup asks only the first tier (`set-at-initialization`); every other option keeps its registry default until someone
sets it, and setup points to where they are listed (`guideline:configuration` § Presented or Advanced).
"""

import copy
from collections.abc import Mapping
from typing import Any

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.group_configuration.options import FIRST_TIER, MEMBERS_KEY, Option, OptionValue, describe_value

# Options only the group as a whole chooses, so setup for one member never asks them: the group's posture.
GROUP_ONLY_KEYS = frozenset({"set_at_initialization.posture"})


def first_tier(options: Mapping[str, Option], for_member: bool = False) -> list[Option]:
    """The options setup asks, in the registry's order; for one member, without those only the group chooses."""
    return [option for option in options.values() if option.tier == FIRST_TIER and not (for_member and option.key in GROUP_ONLY_KEYS)]


def question(option: Option) -> str:
    """One option as setup asks it: what it controls, and the values to choose from with the default marked."""
    choices = ", ".join(
        f"{describe_value(value)} (default)" if value == option.default else describe_value(value) for value in option.values
    )
    return f"{option.key}: {option.description}\n  Choose one of: {choices}"


def parse_answer(option: Option, answer: str) -> OptionValue:
    """An answer as the option's value; an empty answer takes the default."""
    text = answer.strip()
    if not text:
        return option.default
    for value in option.values:
        if describe_value(value) == text:
            return value
    if option.open_kind is not None and option.accepts(text):
        return text
    raise InvalidArgument(f"`{option.key}` is one of {', '.join(describe_value(value) for value in option.values)}, not `{text}`")


def parse_assignment(options: Mapping[str, Option], assignment: str) -> tuple[str, OptionValue]:
    """`KEY=VALUE`, as `--set` gives it."""
    key, separator, value = assignment.partition("=")
    if not separator or key not in options:
        raise InvalidArgument(f"--set takes KEY=VALUE for an option of registry:configuration-keys; `{key}` is none")
    return key, parse_answer(options[key], value)


def _set(scope: dict[str, Any], key: str, value: OptionValue) -> None:
    *parents, leaf = key.split(".")
    for parent in parents:
        child = scope.get(parent)
        if not isinstance(child, dict):
            child = scope[parent] = {}
        scope = child
    scope[leaf] = value


def with_answers(raw: Mapping[str, Any] | None, answers: Mapping[str, OptionValue], member_uuid: str | None) -> dict[str, Any]:
    """The file with each answer set: for the group, or under `members.{member_uuid}` for one member."""
    configuration: dict[str, Any] = copy.deepcopy(dict(raw or {}))
    scope = configuration
    if member_uuid is not None:
        members = configuration.setdefault(MEMBERS_KEY, {})
        scope = members.setdefault(member_uuid, {})
    for key, value in answers.items():
        _set(scope, key, value)
    return configuration
