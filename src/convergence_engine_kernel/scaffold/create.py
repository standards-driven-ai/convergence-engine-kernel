"""Creating a new engine repository from the kernel's engine repository templates."""

import datetime
import subprocess
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.errors import InvalidArgument, KernelError, TargetCollision
from convergence_engine_kernel.harness.installations import CLAUDE_CODE_SETTINGS, merged_claude_code_settings, settings_text
from convergence_engine_kernel.identity import MINTER_OF_CLASS, IdentityClass, mint_standing_uuid
from convergence_engine_kernel.kernel_data import DOCUMENT_TEMPLATES, ENGINE_REPOSITORY_TEMPLATES, kernel_data_root
from convergence_engine_kernel.review.battery import reviewer_files_for_new_engine
from convergence_engine_kernel.review.config import CONFIG_FILE as REVIEW_CONFIG_FILE
from convergence_engine_kernel.scaffold.plan import (
    EngineIdentity,
    PlannedFile,
    collisions,
    exclude_newer_for,
    plan_engine_files,
    require_engine_inputs,
)

Locker = Callable[[Path], None]


def read_engine_repository_templates() -> dict[PurePosixPath, str]:
    base = kernel_data_root() / ENGINE_REPOSITORY_TEMPLATES
    return {
        PurePosixPath(path.relative_to(base).as_posix()): path.read_text(encoding="utf-8")
        for path in sorted(base.rglob("*"))
        if path.is_file()
    }


WORKSPACE_REPOSITORY = "workspace"


def workspace_only_templates() -> frozenset[str]:
    """The templates of the kinds whose documents live in a workspace, never in an engine (members, grants,
    considerations), read from the declaration, so an engine carries none of them."""
    return frozenset(f"{kind.cited_as}.template.md" for kind in kernel_kinds().kinds if kind.repository == WORKSPACE_REPOSITORY)


def read_document_templates() -> dict[str, str]:
    """Every document template but a workspace kind's, by its path under the templates directory: a kind's template parts,
    in a directory beside it (a source's, one per form), come with it."""
    base = kernel_data_root() / DOCUMENT_TEMPLATES
    skipped = workspace_only_templates()
    return {
        path.relative_to(base).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(base.rglob("*"))
        if path.is_file() and path.relative_to(base).parts[0] not in skipped
    }


def write_planned_files(into: Path, planned: dict[PurePosixPath, PlannedFile]) -> None:
    for relative, planned_file in planned.items():
        path = into / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(planned_file.content, encoding="utf-8")
        if planned_file.executable:
            path.chmod(0o755)


def lock_environment(into: Path) -> None:
    """Resolve and write uv.lock, which pins the kernel's commit and every package exactly."""
    completed = subprocess.run(["uv", "lock"], cwd=into, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise KernelError(
            f"uv lock failed in {into}; the files are written, so fix the cause and run `uv lock` there:\n{completed.stderr.strip()}"
        )


def create_engine_repository(
    into: Path,
    engine_slug: str,
    engine_name: str,
    engine_purpose: str,
    kernel_rev: str,
    replace: set[PurePosixPath],
    today: datetime.date,
    lock: Locker | None = lock_environment,
    mint_engine_uuid: Callable[[], str] = mint_standing_uuid,
    mint_registry_uuid: Callable[[], str] = MINTER_OF_CLASS[IdentityClass.STANDING],
) -> list[PurePosixPath]:
    require_engine_inputs(engine_slug, engine_name, engine_purpose, kernel_rev)
    if not into.is_dir():
        raise InvalidArgument(f"--into {into} is not a directory")

    identity = EngineIdentity(mint_engine_uuid(), engine_slug, engine_name, engine_purpose)
    planned = plan_engine_files(
        identity, kernel_rev, exclude_newer_for(today), read_engine_repository_templates(), read_document_templates(), mint_registry_uuid
    )
    # The installer's own settings, so a new engine has every Claude Code hook, the one that keeps them current included.
    planned[PurePosixPath(CLAUDE_CODE_SETTINGS)] = PlannedFile(settings_text(merged_claude_code_settings({})), executable=False)
    review_config = planned[PurePosixPath(REVIEW_CONFIG_FILE)].content
    planned |= {PurePosixPath(file.path): PlannedFile(file.text, executable=False) for file in reviewer_files_for_new_engine(review_config)}
    existing = {relative for relative in planned if (into / relative).exists()}
    clashing = collisions(planned, existing, replace)
    if clashing:
        raise TargetCollision(
            f"these files already exist in {into}: {', '.join(map(str, clashing))}; name each with --replace to overwrite it"
        )

    write_planned_files(into, planned)
    use_repository_hooks(into)
    if lock is not None:
        lock(into)
    return sorted(planned)


HOOKS_DIRECTORY = ".githooks"


def use_repository_hooks(into: Path) -> bool:
    """Point git at the repository's own hooks (pre-commit, commit-msg, pre-push) when `into` is a git working tree, as `task install`
    does; whether it did. Outside git, `task install` does it once the repository is initialized."""
    inside = subprocess.run(["git", "-C", str(into), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True, check=False)
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return False
    subprocess.run(["git", "-C", str(into), "config", "core.hooksPath", HOOKS_DIRECTORY], capture_output=True, check=True)
    return True
