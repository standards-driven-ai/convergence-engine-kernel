"""Pure checks that every key a repository's configuration files set is described in the kernel's registry.

The registry (`registry:configuration-keys`) holds one table per configuration file, under a heading naming the file.
A row's first cell is the key, backticked; `parent.child` is a key inside `parent`'s mapping, and a parent with such
rows takes only those children. Its last cell is the description.
"""

from collections.abc import Mapping
from typing import Any

from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.markdown import headings, section_text

CONFIGURATION_KEYS_REGISTRY = "registries/configuration-keys.md"
# A heading `{file} in a subdirectory` lists the keys a copy of `{file}` below the root may set: the keys that cascade.
SUBDIRECTORY_HEADING_SUFFIX = " in a subdirectory"

KeyDescriptions = Mapping[str, Mapping[str, str]]  # configuration file -> key -> description


def _table_rows(text: str) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) < 2:
            continue
        key = cells[0]
        if len(key) > 2 and key.startswith("`") and key.endswith("`"):
            rows[key[1:-1]] = cells[-1]
    return rows


def parse_key_descriptions(registry_text: str) -> dict[str, dict[str, str]]:
    """Each configuration file's described keys, by the registry's second-level headings."""
    body = split_front_matter(registry_text).body
    return {file_name: _table_rows(section_text(body, file_name, 2) or "") for file_name in headings(body, 2)}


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


def subdirectory_heading(path: str, described: KeyDescriptions) -> str | None:
    """The registry heading describing `path` when it is a copy, below the root, of a file whose keys cascade."""
    if "/" not in path:
        return None
    heading = path.rsplit("/", 1)[1] + SUBDIRECTORY_HEADING_SUFFIX
    return heading if heading in described else None
