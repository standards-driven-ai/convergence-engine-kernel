"""Moving an engine's kernel pin and refreshing the files the scaffold wrote (`engine-scaffold move-pin`, `refresh`).

Each file the engine repository templates and the record templates write is compared three ways: as the old kernel writes
it, as the engine has it, and as the new kernel writes it. Only a file the engine left as the old kernel wrote it is
rewritten; a file the kernel did not change is left as the engine has it; anything else has no clear path forward and is
listed as unresolved, never guessed (`guideline:shapes-and-migrations` § Moving the Kernel Pin).
"""

import io
import re
import subprocess
import tarfile
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.kernel_data import ENGINE_REPOSITORY_TEMPLATES, RECORD_TEMPLATES
from convergence_engine_kernel.migrations.template_guidance import with_kernel_guidance
from convergence_engine_kernel.record_kinds import ENGINE_IDENTITY_FILE
from convergence_engine_kernel.scaffold.plan import EngineIdentity, plan_engine_files
from convergence_engine_kernel.yaml_loading import load_yaml

# The kernel dependency's source line in an engine's pyproject.toml, as the scaffold writes it.
_PIN_LINE = re.compile(r'^(convergence-engine-kernel = \{ git = "[^"]+", rev = ")([0-9a-f]{40})(" \})$', re.MULTILINE)
_EXCLUDE_NEWER = re.compile(r'^exclude-newer = "([^"]+)"$', re.MULTILINE)
_KERNEL_REV = re.compile(r"^[0-9a-f]{40}$")
# Both renderings take this in place of a minted registry UUID, so they differ only where the templates do; a file written
# from a rendering gets a newly minted UUID in its place.
_UNMINTED = "00000000-0000-0000-0000-000000000000"
EXIT_UNRESOLVED = 4  # a file has no clear path forward; the pin move is not done


class RefreshAction(StrEnum):
    ADD = "add"  # the new kernel ships it and the engine has none
    REFRESH = "refresh"  # the engine has it as the old kernel wrote it: rewritten as the new kernel writes it
    REMOVE = "remove"  # the new kernel no longer ships it and the engine has it as the old kernel wrote it
    UNRESOLVED = "unresolved"  # no clear path forward: listed, never guessed


@dataclass(frozen=True)
class RefreshStep:
    path: PurePosixPath
    action: RefreshAction
    reason: str = ""


@dataclass(frozen=True)
class MergeProposal:
    """A three-way text merge of a file both the engine and the kernel changed, written beside the run, never applied."""

    path: PurePosixPath  # the engine's file
    proposal: PurePosixPath  # where the proposal is written, relative to the repository root
    conflicts: int  # git merge-file's count; 0 is a clean merge


FilesMatch = Callable[[str, str], bool]


def _equal(engine_text: str, kernel_text: str) -> bool:
    return engine_text == kernel_text


def _same_apart_from_guidance(engine_text: str, kernel_text: str) -> bool:
    """A copied record template's guidance follows the pinned kernel through `engine-migrate`, so it never counts as the engine's change."""
    return with_kernel_guidance(engine_text, kernel_text) == with_kernel_guidance(kernel_text, kernel_text)


def refresh_step(
    path: PurePosixPath, engine_text: str | None, old_text: str | None, new_text: str | None, same: FilesMatch = _equal
) -> RefreshStep | None:
    """What a pin move does to one file; None when nothing is to be done. Pure."""
    if old_text == new_text:
        return None  # the kernel did not change it: whatever the engine has stays
    if new_text is None:
        if engine_text is None:
            return None
        if old_text is not None and same(engine_text, old_text):
            return RefreshStep(path, RefreshAction.REMOVE)
        return RefreshStep(path, RefreshAction.UNRESOLVED, "the new kernel no longer ships it, and the engine changed it")
    if engine_text is None:
        if old_text is None:
            return RefreshStep(path, RefreshAction.ADD)
        return RefreshStep(path, RefreshAction.UNRESOLVED, "the engine removed it, and the new kernel changed it")
    if same(engine_text, new_text):
        return None
    if old_text is None:
        return RefreshStep(path, RefreshAction.UNRESOLVED, "the new kernel now ships it, and the engine already has its own")
    if same(engine_text, old_text):
        return RefreshStep(path, RefreshAction.REFRESH)
    return RefreshStep(path, RefreshAction.UNRESOLVED, "both the engine and the new kernel changed it")


def refresh_steps(
    engine_files: dict[PurePosixPath, str | None], old: dict[PurePosixPath, str], new: dict[PurePosixPath, str]
) -> list[RefreshStep]:
    """Every file either kernel writes, in path order; record template copies compared apart from their guidance."""
    steps = []
    for path in sorted(set(old) | set(new)):
        same = _same_apart_from_guidance if path.parent == PurePosixPath(RECORD_TEMPLATES) else _equal
        step = refresh_step(path, engine_files.get(path), old.get(path), new.get(path), same)
        if step is not None:
            steps.append(step)
    return steps


def pinned_rev(pyproject_text: str) -> str:
    """The kernel commit an engine's pyproject.toml pins."""
    found = _PIN_LINE.findall(pyproject_text)
    if len(found) != 1:
        raise MalformedRecord(
            "pyproject.toml has no single `convergence-engine-kernel = { git = …, rev = … }` line under [tool.uv.sources]"
        )
    return str(found[0][1])


def moved_pin(pyproject_text: str, new_rev: str) -> tuple[str, str]:
    """The engine's pyproject.toml with the kernel pinned at `new_rev`, and the commit it was pinned at."""
    if not _KERNEL_REV.match(new_rev):
        raise InvalidArgument("--kernel-rev must be a full 40-character commit hash of the kernel")
    old_rev = pinned_rev(pyproject_text)
    return _PIN_LINE.sub(lambda match: f"{match.group(1)}{new_rev}{match.group(3)}", pyproject_text), old_rev


def engine_identity(engine_yaml_text: str) -> EngineIdentity:
    fields = load_yaml(engine_yaml_text)
    keys = ("engine_uuid", "engine_slug", "engine_name", "engine_purpose")
    if not isinstance(fields, dict) or any(not isinstance(fields.get(key), str) for key in keys):
        raise MalformedRecord(f"{ENGINE_IDENTITY_FILE} must hold {', '.join(keys)}")
    return EngineIdentity(*(fields[key] for key in keys))


def rendered_scaffold(
    identity: EngineIdentity,
    kernel_rev: str,
    exclude_newer: str,
    repository_templates: dict[PurePosixPath, str],
    record_templates: dict[str, str],
) -> dict[PurePosixPath, str]:
    """The files the scaffold writes from these templates, the engine's identity file left out: it is the engine's own."""
    planned = plan_engine_files(identity, kernel_rev, exclude_newer, repository_templates, record_templates, lambda: _UNMINTED)
    return {path: file.content for path, file in planned.items() if path != PurePosixPath(ENGINE_IDENTITY_FILE)}


def exclude_newer_of(pyproject_text: str, fallback: str) -> str:
    """The engine's own resolver cut-off, so a rendering's pyproject.toml differs from the engine's only where the template does."""
    found = _EXCLUDE_NEWER.search(pyproject_text)
    return found.group(1) if found else fallback


def kernel_templates_at(source: str, rev: str, skipped_record_templates: frozenset[str]) -> tuple[dict[PurePosixPath, str], dict[str, str]]:
    """The engine repository templates and record templates at one kernel commit, fetched from `source` (a URL or a clone)."""
    with tempfile.TemporaryDirectory() as directory:
        for command in (["init", "-q"], ["fetch", "-q", "--depth", "1", source, rev]):
            completed = subprocess.run(["git", "-C", directory, *command], capture_output=True, text=True, check=False)
            if completed.returncode != 0:
                raise InvalidArgument(f"cannot fetch kernel commit {rev[:12]} from {source}: {completed.stderr.strip()}")
        archive = subprocess.run(
            ["git", "-C", directory, "archive", "--format=tar", "FETCH_HEAD", ENGINE_REPOSITORY_TEMPLATES, RECORD_TEMPLATES],
            capture_output=True,
            check=False,
        )
        if archive.returncode != 0:
            raise InvalidArgument(f"kernel commit {rev[:12]} has no {ENGINE_REPOSITORY_TEMPLATES} or {RECORD_TEMPLATES}")
    repository: dict[PurePosixPath, str] = {}
    records: dict[str, str] = {}
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        for member in tar.getmembers():
            extracted = tar.extractfile(member) if member.isfile() else None
            if extracted is None:
                continue
            path, text = PurePosixPath(member.name), extracted.read().decode("utf-8")
            if path.is_relative_to(ENGINE_REPOSITORY_TEMPLATES):
                repository[path.relative_to(ENGINE_REPOSITORY_TEMPLATES)] = text
            elif path.parent == PurePosixPath(RECORD_TEMPLATES) and path.name not in skipped_record_templates:
                records[path.name] = text
    return repository, records


def engine_files(root: Path, paths: set[PurePosixPath]) -> dict[PurePosixPath, str | None]:
    return {path: (root / path).read_text(encoding="utf-8") if (root / path).is_file() else None for path in paths}


def apply_steps(
    root: Path, steps: list[RefreshStep], new: dict[PurePosixPath, str], executable: frozenset[PurePosixPath], mint: Callable[[], str]
) -> None:
    """Write each added or refreshed file as the new kernel writes it, minting what the rendering left unminted; delete each removed one."""
    for step in steps:
        target = root / step.path
        if step.action is RefreshAction.REMOVE:
            target.unlink()
        elif step.action in (RefreshAction.ADD, RefreshAction.REFRESH):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(new[step.path].replace(_UNMINTED, mint()), encoding="utf-8")
            if step.path in executable:
                target.chmod(0o755)


PROPOSALS_DIRECTORY = PurePosixPath(".claude/guard-reports/kernel-version-proposals")  # git-ignored


def three_way_merge(engine_text: str, old_text: str, new_text: str) -> tuple[str, int]:
    """The engine's file with the kernel's change from `old_text` to `new_text` merged in, and how many conflicts remain,
    each marked between `engine` and `new kernel` (git merge-file)."""
    with tempfile.TemporaryDirectory() as directory:
        paths = [Path(directory) / name for name in ("engine", "old", "new")]
        for path, text in zip(paths, (engine_text, old_text, new_text), strict=True):
            path.write_text(text, encoding="utf-8")
        labels = ["-L", "engine", "-L", "old kernel", "-L", "new kernel"]
        merged = subprocess.run(["git", "merge-file", "-p", *labels, *map(str, paths)], capture_output=True, text=True, check=False)
    if merged.returncode < 0 or merged.returncode > 127:
        raise InvalidArgument(f"git merge-file failed: {merged.stderr.strip()}")
    return merged.stdout, merged.returncode


def write_merge_proposals(
    root: Path,
    steps: list[RefreshStep],
    engine: dict[PurePosixPath, str | None],
    old: dict[PurePosixPath, str],
    new: dict[PurePosixPath, str],
) -> list[MergeProposal]:
    """For each file both sides changed, a proposal under PROPOSALS_DIRECTORY for the agent delivering the move to check."""
    proposals = []
    for step in steps:
        engine_text, old_text, new_text = engine.get(step.path), old.get(step.path), new.get(step.path)
        if step.action is not RefreshAction.UNRESOLVED or engine_text is None or old_text is None or new_text is None:
            continue
        text, conflicts = three_way_merge(engine_text, old_text, new_text)
        relative = PROPOSALS_DIRECTORY / step.path
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(text, encoding="utf-8")
        proposals.append(MergeProposal(step.path, relative, conflicts))
    return proposals


def refresh_scaffold(
    root: Path,
    old_rev: str,
    source: str,
    new_repository_templates: dict[PurePosixPath, str],
    new_record_templates: dict[str, str],
    skipped_record_templates: frozenset[str],
    fallback_exclude_newer: str,
    check: bool,
    mint: Callable[[], str],
) -> tuple[list[RefreshStep], list[MergeProposal]]:
    """After the pin moved from `old_rev`: compare every scaffold file three ways and, unless `check`, apply each step with a
    clear path and write a merge proposal for each file both sides changed. Both renderings take the engine's pinned commit
    and resolver cut-off, so they differ only where the templates do."""
    if not _KERNEL_REV.match(old_rev):
        raise InvalidArgument("--from-kernel-rev must be a full 40-character commit hash of the kernel")
    identity_path = root / ENGINE_IDENTITY_FILE
    if not identity_path.is_file():
        raise InvalidArgument(f"{root} has no {ENGINE_IDENTITY_FILE}: refresh renders the engine scaffold, which only an engine has")
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    identity, rev, cutoff = (
        engine_identity(identity_path.read_text(encoding="utf-8")),
        pinned_rev(pyproject),
        exclude_newer_of(pyproject, fallback_exclude_newer),
    )
    if rev == old_rev:
        raise InvalidArgument(f"the kernel is still pinned at {old_rev[:12]}: move the pin first (engine-scaffold move-pin)")
    old_repository, old_records = kernel_templates_at(source, old_rev, skipped_record_templates)
    old = rendered_scaffold(identity, rev, cutoff, old_repository, old_records)
    new = rendered_scaffold(identity, rev, cutoff, new_repository_templates, new_record_templates)
    engine = engine_files(root, set(old) | set(new))
    steps = refresh_steps(engine, old, new)
    if check:
        return steps, []
    executable = frozenset(path for path in new if path.parts[0] == ".githooks")
    apply_steps(root, steps, new, executable, mint)
    return steps, write_merge_proposals(root, steps, engine, old, new)
