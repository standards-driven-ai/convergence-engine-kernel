"""Pure planning of a new engine repository: which files, with what content.

Engine repository templates live in the kernel's `templates/engine-repository/`. Each ends in `.tmpl`; a path part starting with `dot-`
becomes a dot-file or dot-directory (stored that way so the kernel's own git and build do not read them).
"""

import datetime
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath
from string import Template

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.front_matter import yaml_quoted
from convergence_engine_kernel.kernel_data import RECORD_TEMPLATES
from convergence_engine_kernel.record_kinds import ENGINE_IDENTITY_FILE, SLUG_PATTERN

KERNEL_GIT_URL = "https://github.com/standards-driven-ai/convergence-engine-kernel.git"
KERNEL_WEB_URL = "https://github.com/standards-driven-ai/convergence-engine-kernel"
MINIMUM_RELEASE_AGE_DAYS = 14
TEMPLATE_SUFFIX = ".tmpl"
_DOT_PREFIX = "dot-"
_EXECUTABLE_DIRECTORY = ".githooks"
_KERNEL_REV = re.compile(r"^[0-9a-f]{40}$")
# A path part named this becomes the engine's own Python package, `{engine slug with underscores}_guardrails`.
ENGINE_PACKAGE_PART = "ENGINE_PACKAGE"


@dataclass(frozen=True)
class EngineIdentity:
    engine_uuid: str
    engine_slug: str
    engine_name: str
    engine_purpose: str


@dataclass(frozen=True)
class PlannedFile:
    content: str
    executable: bool


def require_engine_inputs(engine_slug: str, engine_name: str, engine_purpose: str, kernel_rev: str) -> None:
    if not SLUG_PATTERN.match(engine_slug):
        raise InvalidArgument(f"--engine-slug `{engine_slug}` must be lowercase words joined by hyphens")
    for argument, text in (("--engine-name", engine_name), ("--engine-purpose", engine_purpose)):
        if not text.strip() or text != text.strip() or any(character in text for character in '\n|"\\$'):
            raise InvalidArgument(f'{argument} must be one line of text, without `|`, `"`, `\\`, `$` or surrounding spaces')
    if not engine_purpose.endswith("."):
        raise InvalidArgument("--engine-purpose is one sentence ending in a full stop")
    if not _KERNEL_REV.match(kernel_rev):
        raise InvalidArgument("--kernel-rev must be a full 40-character commit hash of the kernel")


def exclude_newer_for(today: datetime.date) -> str:
    """The resolver cut-off that enforces the 14-day minimum release age."""
    cutoff = today - datetime.timedelta(days=MINIMUM_RELEASE_AGE_DAYS)
    return f"{cutoff.isoformat()}T00:00:00Z"


def engine_package(engine_slug: str) -> str:
    """The engine's own Python package for its guardrails, named for the engine so no two engines' packages share a name."""
    return f"{engine_slug.replace('-', '_')}_guardrails"


def output_path(template_path: PurePosixPath, package: str = ENGINE_PACKAGE_PART) -> PurePosixPath:
    if not template_path.name.endswith(TEMPLATE_SUFFIX):
        raise MalformedRecord(f"engine repository template {template_path} does not end in {TEMPLATE_SUFFIX}")
    parts = list(template_path.parts)
    parts[-1] = parts[-1][: -len(TEMPLATE_SUFFIX)]
    parts = [package if part == ENGINE_PACKAGE_PART else part for part in parts]
    return PurePosixPath(*("." + part[len(_DOT_PREFIX) :] if part.startswith(_DOT_PREFIX) else part for part in parts))


def engine_identity_yaml(identity: EngineIdentity) -> str:
    return (
        "# This engine's identity (kernel: artifact-types/registry.md § Engine Identity).\n"
        "# engine_uuid was minted by engine-scaffold and never changes; a fork mints a new one.\n"
        f"engine_uuid: {identity.engine_uuid}\n"
        f"engine_slug: {identity.engine_slug}\n"
        f"engine_name: {yaml_quoted(identity.engine_name)}\n"
        f"engine_purpose: {yaml_quoted(identity.engine_purpose)}\n"
        'engine_version: "0.1.0"\n'
        "# The result kinds this engine rules, filled when a Decision names its first one.\n"
        "# A steward routes an ask here only for a kind listed.\n"
        "produced_result_kinds: []\n"
    )


def plan_engine_files(
    identity: EngineIdentity,
    kernel_rev: str,
    exclude_newer: str,
    repository_templates: dict[PurePosixPath, str],
    record_templates: dict[str, str],
    mint_registry_uuid: Callable[[], str],
) -> dict[PurePosixPath, PlannedFile]:
    planned: dict[PurePosixPath, PlannedFile] = {
        PurePosixPath(ENGINE_IDENTITY_FILE): PlannedFile(engine_identity_yaml(identity), executable=False)
    }
    for template_path, template_text in sorted(repository_templates.items()):
        target = output_path(template_path, engine_package(identity.engine_slug))
        values = {
            "engine_slug": identity.engine_slug,
            "engine_name": identity.engine_name,
            "engine_purpose": identity.engine_purpose,
            "engine_package": engine_package(identity.engine_slug),
            "kernel_rev": kernel_rev,
            "kernel_git_url": KERNEL_GIT_URL,
            "kernel_web_url": KERNEL_WEB_URL,
            "exclude_newer": exclude_newer,
            "registry_uuid": mint_registry_uuid(),
        }
        try:
            content = Template(template_text).substitute(values)
        except (KeyError, ValueError) as error:
            raise MalformedRecord(f"engine repository template {template_path} has an unknown placeholder: {error}") from error
        planned[target] = PlannedFile(content, executable=target.parts[0] == _EXECUTABLE_DIRECTORY)
    for template_name, template_text in sorted(record_templates.items()):
        planned[PurePosixPath(RECORD_TEMPLATES) / template_name] = PlannedFile(template_text, executable=False)
    return planned


def collisions(planned: dict[PurePosixPath, PlannedFile], existing: set[PurePosixPath], replace: set[PurePosixPath]) -> list[PurePosixPath]:
    unknown_replacements = sorted(replace - set(planned))
    if unknown_replacements:
        raise InvalidArgument(f"--replace names files the scaffold does not write: {', '.join(map(str, unknown_replacements))}")
    return sorted((existing & set(planned)) - replace)
