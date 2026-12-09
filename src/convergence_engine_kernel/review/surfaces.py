"""Which surfaces a path belongs to, and which changed paths a guardrail's surfaces cover."""

from collections.abc import Mapping
from fnmatch import fnmatchcase

from convergence_engine_kernel.review.config import EVERY_PATH_SURFACE


def glob_matches(pattern: str, path: str) -> bool:
    """`dir/**` matches everything under `dir`; a pattern without a slash names a file at the root only."""
    if pattern == "**":
        return True
    if pattern.endswith("/**"):
        return path.startswith(pattern[:-2])
    return fnmatchcase(path, pattern) and ("/" in pattern or "/" not in path)


def matches_any(globs: tuple[str, ...], path: str) -> bool:
    return any(glob_matches(pattern, path) for pattern in globs)


def path_surfaces(path: str, surfaces: Mapping[str, tuple[str, ...]]) -> list[str]:
    return sorted(name for name, globs in surfaces.items() if matches_any(globs, path))


def covered_paths(paths: list[str], applies_to: tuple[str, ...], surfaces: Mapping[str, tuple[str, ...]]) -> list[str]:
    if EVERY_PATH_SURFACE in applies_to:
        return list(paths)
    return [path for path in paths if set(path_surfaces(path, surfaces)) & set(applies_to)]
