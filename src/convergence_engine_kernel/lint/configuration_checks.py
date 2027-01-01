"""Pure checks that every key a repository's configuration files set is described in the kernel's registry.

The registry (`registry:configuration-keys`) holds a section per configuration file or settings section, and a heading per
key beneath it (`settings.descriptions`); `parent.child` is a key inside `parent`'s mapping, and a parent with such keys
takes only those children.
"""

from collections.abc import Mapping
from typing import Any

from convergence_engine_kernel.configuration.descriptions import CONFIGURATION_KEYS_REGISTRY as CONFIGURATION_KEYS_REGISTRY
from convergence_engine_kernel.configuration.descriptions import parse_descriptions
from convergence_engine_kernel.lint.findings import Finding

KeyDescriptions = Mapping[str, Mapping[str, str]]  # configuration file -> key -> description


def parse_key_descriptions(registry_text: str) -> dict[str, dict[str, str]]:
    """Each configuration file's described keys, by the registry's second-level headings."""
    return {section: {key: entry.description for key, entry in keys.items()} for section, keys in parse_descriptions(registry_text).items()}


def check_registry_descriptions(described: KeyDescriptions, registry_path: str) -> list[Finding]:
    """Every row in the registry carries a description."""
    return [
        Finding("CONFIGURATION_DESCRIBED", registry_path, f"{file_name}: `{key}` has no description")
        for file_name, keys in described.items()
        for key, description in keys.items()
        if not description
    ]


def _undescribed(keys: Mapping[str, str], value: Mapping[Any, Any], prefix: str) -> list[str]:
    missing: list[str] = []
    for name, child in value.items():
        key = f"{prefix}{name}"
        if not keys.get(key):
            missing.append(key)
            continue
        has_listed_children = any(listed.startswith(f"{key}.") for listed in keys)
        if has_listed_children and isinstance(child, Mapping):
            missing.extend(_undescribed(keys, child, f"{key}."))
    return missing


def check_configuration_described(file_name: str, configuration: Any, described: KeyDescriptions, path: str | None = None) -> list[Finding]:
    """Every key the file sets, and every child of a parent whose children are listed, has a described row.

    `file_name` is the registry heading the keys are read from; `path`, where the file sits when that differs.
    """
    where = path or file_name
    under = f" under {file_name}" if path else ""
    if not isinstance(configuration, Mapping):
        return []
    keys = described.get(file_name)
    if keys is None:
        return [Finding("CONFIGURATION_DESCRIBED", where, f"`registry:configuration-keys` describes no keys for {file_name}")]
    return [
        Finding("CONFIGURATION_DESCRIBED", where, f"`{key}` is not described in `registry:configuration-keys`{under}")
        for key in _undescribed(keys, configuration, "")
    ]
