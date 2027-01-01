"""The configuration files a repository held before `.engine-configuration/`, and the files of the new layout that say the same.
Pure: the caller reads the old files and writes or reads the new ones.

`engine-migrate` uses it to move a repository's own files in the pull request that moves its kernel pin, so a repository
and the reader of its files always change together. The resolver uses it for one thing only: a group workspace still in
the old layout, read from a repository whose pin has already moved, during the move (`guideline:configuration`
§ Moving to the Configuration Directory). Engine-managed values are written as the least that, over the kernel's defaults,
gives the value the old file held, so a repository names only what it changes.
"""

from collections.abc import Callable, Mapping
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.configuration.keys import MEMBER, ConfigurationKeys
from convergence_engine_kernel.configuration.merging import NOTHING, least_overlay, merged
from convergence_engine_kernel.configuration.resolution import (
    ENABLED_BY,
    ENGINE_MANAGED,
    GROUP_MANAGED,
    LOCAL_DIRECTORY,
    MEMBERS,
    VALUE,
    configuration_file,
)
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.identity import uuid_version

OLD_REVIEW = ".engine-review.yaml"
OLD_REVIEW_LOCAL = ".engine-review.local.yaml"
OLD_LINT = ".engine-lint.yaml"
OLD_STOP_GUARD = ".engine-stop-guard.yaml"
OLD_HARNESS = ".engine-harness.yaml"
OLD_HARNESS_LOCAL = ".engine-harness.local.yaml"
OLD_GROUP = "group-configuration.yaml"
OLD_FILE_NAMES = (OLD_REVIEW, OLD_REVIEW_LOCAL, OLD_LINT, OLD_STOP_GUARD, OLD_HARNESS, OLD_HARNESS_LOCAL, OLD_GROUP)
OLD_LOCAL_FILE_NAMES = (OLD_REVIEW_LOCAL, OLD_HARNESS_LOCAL)

# Where each key of an old file now lives: (directory, section); a key not listed keeps its name in that file's own section.
_REPOSITORY_KEYS = {"personal_data_permitted", "grants_required_from_on", "grant_expiry_required", "signing_trial"}
_OWNERS_REVIEW_KEYS = {"change_signer", "default_mode"}
_OLD_PERMISSION = "workspace_content_permitted_by"

# What today's readers take for a key the old file leaves out, so the move keeps it: absent means not set.
_OLD_ABSENT: dict[str, dict[str, Any]] = {
    "review": {"generated_files": [], "forbidden_strings": []},
    "lint": {
        "governed_dirs": [],
        "index_registries": {},
        "scanned_suffixes": [],
        "excluded_dirs": [],
        "forbidden_term_exempt_files": [],
        "prose_citation_exempt_dirs": [],
        "content_exempt_paths": [],
        "pending_citations": [],
        "extensions": [],
        "decisions_require_principles": False,
        "checks": {},
    },
    "stop-guard": {"conditions": []},
    "harness": {"models": {}},
}

Files = dict[str, dict[str, Any]]


def holds_old_layout(paths: list[str]) -> list[str]:
    """The paths among `paths` that are configuration files of the old layout, wherever they sit."""
    return sorted(path for path in paths if PurePosixPath(path).name in OLD_FILE_NAMES)


def _put(files: Files, relative: str, key: str, value: Any) -> None:
    files.setdefault(relative, {})[key] = value


def _engine_values(
    files: Files, section: str, raw: Mapping[str, Any], under: str, keys: ConfigurationKeys, beneath: Callable[[str], Mapping[str, Any]]
) -> None:
    """The least `engine-managed/{section}.yaml` writes to hold what the old file held, over what lies beneath it."""
    below = beneath(section)
    wanted = {**_OLD_ABSENT.get(section, {}), **raw}
    for key, setting in keys.in_section(section).items():
        if "engine" not in setting.set_in:
            continue
        overlay = least_overlay(setting, below.get(key), wanted.get(key))
        if overlay is not NOTHING:
            _put(files, configuration_file(ENGINE_MANAGED, section, under), key, overlay)


def _review(files: Files, raw: Mapping[str, Any], under: str, keys: ConfigurationKeys, beneath: Callable[[str], Mapping[str, Any]]) -> None:
    if under:  # a folder's copy holds only what cascades
        for key, value in raw.items():
            _put(files, configuration_file(GROUP_MANAGED, "review", under), key, value)
        return
    engine = {key: value for key, value in raw.items() if key not in _OWNERS_REVIEW_KEYS | _REPOSITORY_KEYS}
    closed_questions = dict(engine.get("closed_questions") or {})
    permission = closed_questions.pop(_OLD_PERMISSION, None)
    if "closed_questions" in engine:
        engine["closed_questions"] = closed_questions
        if not closed_questions and permission is not None:  # it held only the permission, which moves to the owners
            del engine["closed_questions"]
    _engine_values(files, "review", engine, under, keys, beneath)
    for key in sorted(_OWNERS_REVIEW_KEYS & set(raw)):
        if raw[key] != beneath("review").get(key):
            _put(files, configuration_file(GROUP_MANAGED, "review"), key, raw[key])
    if "signing_trial" in raw:
        _put(files, configuration_file(GROUP_MANAGED, "repository"), "signing_trial", raw["signing_trial"])
    if permission is not None:
        _put(files, configuration_file(GROUP_MANAGED, "repository"), "workspace_content_permitted", {VALUE: True, ENABLED_BY: permission})


def _lint(files: Files, raw: Mapping[str, Any], under: str, keys: ConfigurationKeys, beneath: Callable[[str], Mapping[str, Any]]) -> None:
    _engine_values(files, "lint", {key: value for key, value in raw.items() if key not in _REPOSITORY_KEYS}, under, keys, beneath)
    for key in sorted(_REPOSITORY_KEYS & set(raw)):
        _put(files, configuration_file(GROUP_MANAGED, "repository", under), key, raw[key])


def _flattened(value: Any, prefix: str = "") -> dict[str, Any]:
    if not isinstance(value, Mapping):
        return {prefix.rstrip("."): value}
    flat: dict[str, Any] = {}
    for name, child in value.items():
        flat.update(_flattened(child, f"{prefix}{name}."))
    return flat


def _group_scope(
    files: Files, scope: Mapping[str, Any], directory: str, under: str, keys: ConfigurationKeys, member: str | None, drop_refused: bool
) -> None:
    for old_name, value in _flattened({name: child for name, child in scope.items() if name != "engines"}).items():
        new_name = keys.renamed.get(old_name)
        if new_name is None:
            raise MalformedRecord(
                f"{OLD_GROUP}: `{old_name}` has no name in the configuration directory (renamed_from in registry:configuration-keys)"
            )
        if member is not None and MEMBER not in keys.named(new_name).set_in:
            if drop_refused:
                continue  # read through the move: the group's value applies, as the new layout says
            raise MalformedRecord(
                f"{OLD_GROUP}: `members.{member}.{old_name}` is a member's own value, which `{new_name}` no longer takes; "
                f"set it for the group or remove it, then move the file"
            )
        section, key = new_name.split(".", 1)
        _put(files, configuration_file(directory, section, under), key, value)
    for engine_slug, settings in (scope.get("engines") or {}).items():
        for old_name, value in _flattened(settings).items():
            key = old_name.split(".", 1)[1] if "." in old_name else old_name  # the tier leaves the key
            _put(files, configuration_file(directory, str(engine_slug), under), key, value)


def _group(files: Files, raw: Mapping[str, Any], under: str, keys: ConfigurationKeys, drop_refused: bool) -> None:
    group = {name: value for name, value in raw.items() if name != "members"}
    _group_scope(files, group, GROUP_MANAGED, under, keys, None, drop_refused)
    for member_uuid, scope in (raw.get("members") or {}).items():
        if uuid_version(member_uuid) != 4:
            raise MalformedRecord(f"{OLD_GROUP}: `members.{member_uuid}` is not a member's version 4 UUID")
        _group_scope(files, scope or {}, f"{MEMBERS}/{member_uuid}", under, keys, member_uuid, drop_refused)


def new_layout(
    old_files: Mapping[str, Any],
    keys: ConfigurationKeys,
    kernel_defaults: Callable[[str], Mapping[str, Any]],
    drop_refused_member_values: bool = False,
) -> Files:
    """The new layout's files, by path, holding what the old files at `old_files` (their paths, and parsed mappings) held.

    Engine-managed values are written over the kernel's defaults, or, in a project's own file, over the repository's
    resolved values, so each names only what it changes. A member's own value for a setting that no longer takes one
    (such as `initialization.posture`) is refused, so its owner decides; read through the move, it is dropped and the
    group's applies. A member's measurement switch moves to their own `members/{uuid}/measurement.yaml`."""
    files: Files = {}
    ordered = sorted(old_files, key=lambda path: path.count("/"))
    for path in ordered:
        raw = old_files[path] or {}
        if not isinstance(raw, Mapping):
            raise MalformedRecord(f"{path} is a mapping")
        name = PurePosixPath(path).name
        under = str(PurePosixPath(path).parent) if "/" in path else ""

        def beneath(section: str, under: str = under) -> Mapping[str, Any]:
            values = dict(kernel_defaults(section))
            if under:  # a project's own file lies over the repository's
                values = merged(values, files.get(configuration_file(ENGINE_MANAGED, section), {}))
            return values

        if name == OLD_REVIEW:
            _review(files, raw, under, keys, beneath)
        elif name == OLD_LINT:
            _lint(files, raw, under, keys, beneath)
        elif name == OLD_STOP_GUARD:
            _engine_values(files, "stop-guard", raw, under, keys, beneath)
        elif name == OLD_HARNESS:
            _engine_values(files, "harness", raw, under, keys, beneath)
        elif name == OLD_REVIEW_LOCAL:
            _put(files, configuration_file(LOCAL_DIRECTORY, "review", under), "forbidden_strings", raw.get("forbidden_strings", []))
        elif name == OLD_HARNESS_LOCAL:
            _put(files, configuration_file(LOCAL_DIRECTORY, "harness", under), "unavailable_models", raw.get("unavailable_models", {}))
        elif name == OLD_GROUP:
            _group(files, raw, under, keys, drop_refused_member_values)
    return files
