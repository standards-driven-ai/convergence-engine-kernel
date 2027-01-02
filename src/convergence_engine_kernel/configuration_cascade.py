"""Configuration that cascades by directory (`guideline:configuration` § Configuration Cascades by Directory).

A configuration file at the repository root sets a key for every path. A file of the same name in a subdirectory sets it
for that subdirectory and everything beneath it, until a deeper file sets it again for its own subtree. Only the keys a
reader declares as cascading take part, and a subdirectory file holding any other key is refused, never ignored.
A deeper value replaces a shallower one whole: mappings are never merged key by key.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.errors import MalformedDocument

# Reads one repository-relative configuration file: its parsed mapping, or None when the file does not exist.
ReadConfiguration = Callable[[str], Mapping[str, Any] | None]


@dataclass(frozen=True)
class ResolvedSetting:
    value: Any
    defined_in: str  # the repository-relative file whose value governs the path


def governing_files(file_name: str, path: str) -> list[str]:
    """Every file that may govern `path`, from the repository root's down to the one in the path's own directory."""
    directories = path.strip("/").split("/")[:-1]
    return [file_name] + ["/".join(directories[: depth + 1]) + "/" + file_name for depth in range(len(directories))]


def _cascading_values(file_path: str, configuration: Mapping[str, Any], cascading_keys: frozenset[str], at_root: bool) -> dict[str, Any]:
    if not isinstance(configuration, Mapping):
        raise MalformedDocument(f"{file_path} must be a mapping")
    if not at_root:
        others = sorted(str(key) for key in configuration if key not in cascading_keys)
        if others:
            raise MalformedDocument(
                f"{file_path}: a subdirectory's file holds only keys that cascade ({', '.join(sorted(cascading_keys))}); "
                f"it holds {', '.join(others)}"
            )
    return {key: configuration[key] for key in cascading_keys if key in configuration}


class CascadingConfiguration:
    """The cascading keys of one configuration file, resolved for any path; each file is read once."""

    def __init__(self, file_name: str, cascading_keys: Iterable[str], read: ReadConfiguration) -> None:
        self.file_name = file_name
        self.cascading_keys = frozenset(cascading_keys)
        self._read = read
        self._values: dict[str, dict[str, Any]] = {}

    def _values_in(self, file_path: str) -> dict[str, Any]:
        if file_path not in self._values:
            configuration = self._read(file_path)
            self._values[file_path] = (
                {}
                if configuration is None
                else _cascading_values(file_path, configuration, self.cascading_keys, at_root=file_path == self.file_name)
            )
        return self._values[file_path]

    def resolve(self, path: str) -> dict[str, ResolvedSetting]:
        """Each cascading key set for `path`, with the file that set it; a key no governing file sets is absent."""
        resolved: dict[str, ResolvedSetting] = {}
        for file_path in governing_files(self.file_name, path):
            for key, value in self._values_in(file_path).items():
                resolved[key] = ResolvedSetting(value, file_path)
        return resolved

    def resolve_key(self, key: str, paths: Iterable[str], default: Any) -> dict[str, ResolvedSetting]:
        """`key` for each path, `default` (defined in no file) where no governing file sets it."""
        if key not in self.cascading_keys:
            raise ValueError(f"`{key}` is not a cascading key of {self.file_name}")
        return {path: self.resolve(path).get(key, ResolvedSetting(default, "")) for path in paths}
