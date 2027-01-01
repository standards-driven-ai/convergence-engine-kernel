"""How one layer's value combines with the layers beneath it, and the least a layer must write to reach a value. Pure.

A scalar or a list replaces the value beneath it. A mapping is merged child by child, so a layer names only the children
it changes; a child set to null is removed. A key that `adds` (a list of guards, such as forbidden strings) gains each
layer's entries and loses none (`guideline:configuration` § Layers).
"""

from collections.abc import Mapping
from typing import Any

from convergence_engine_kernel.configuration.keys import ADDS, ConfigurationKey


class _Nothing:
    """A layer that need not set the key at all."""

    def __repr__(self) -> str:
        return "NOTHING"


NOTHING: Any = _Nothing()


def _without_nulls(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {name: _without_nulls(child) for name, child in value.items() if child is not None}
    return value


def merged(lower: Any, upper: Any) -> Any:
    """`upper` over `lower`: mappings child by child, a null child removed; anything else replaced whole."""
    if isinstance(lower, Mapping) and isinstance(upper, Mapping):
        result = dict(lower)
        for name, child in upper.items():
            if child is None:
                result.pop(name, None)
            else:
                result[name] = merged(result[name], child) if name in result else _without_nulls(child)
        return result
    return _without_nulls(upper)


def _added(lower: Any, upper: Any) -> list[Any]:
    combined = list(lower or [])
    combined += [entry for entry in upper or [] if entry not in combined]
    return combined


def combined(setting: ConfigurationKey, lower: Any, upper: Any) -> Any:
    """One layer's value for `setting` over the value of the layers beneath it."""
    if setting.combines == ADDS:
        return _added(lower, upper)
    return merged(lower, upper)


def least_overlay(setting: ConfigurationKey, beneath: Any, wanted: Any) -> Any:
    """What a layer writes so that `setting` comes out as `wanted` over `beneath`; NOTHING when it already does. A key
    that adds cannot drop an entry beneath it, so only the entries `wanted` adds are written."""
    if setting.combines == ADDS:
        extra = [entry for entry in wanted or [] if entry not in (beneath or [])]
        return extra or NOTHING
    return _overlay(beneath, wanted)


def _overlay(beneath: Any, wanted: Any) -> Any:
    if beneath == wanted:
        return NOTHING
    if wanted is None:
        return None
    if isinstance(beneath, Mapping) and isinstance(wanted, Mapping):
        overlay: dict[str, Any] = {name: None for name in beneath if name not in wanted}
        for name, child in wanted.items():
            child_overlay = _overlay(beneath[name], child) if name in beneath else child
            if child_overlay is not NOTHING:
                overlay[name] = child_overlay
        return overlay
    return wanted
