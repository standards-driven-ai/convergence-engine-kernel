"""Reading procedures and runs from a repository, and writing a run. The procedures a repository can use are the
kernel's, then those its selected standard modules ship, then those the standard modules it holds in its own tree ship (checked where
they are written), then its own (`procedures/`); a slug is declared once among them. Its
runs are in `procedure-runs/`. Runs are written whole, in one step
(`atomic_files`), so a reader never sees half of one."""

from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import create_atomically, exclusive_lock, replace_atomically
from convergence_engine_kernel.errors import KernelDataMissing
from convergence_engine_kernel.kernel_data import kernel_data_root, read_vocabulary
from convergence_engine_kernel.modules.held import HeldProcedures
from convergence_engine_kernel.modules.loading import LoadedModule, load_selected_modules
from convergence_engine_kernel.procedures.definitions import (
    PROCEDURE_DIRECTORY,
    ProcedureDeclaration,
    declaration_from,
    declaration_problems,
)
from convergence_engine_kernel.procedures.runs import (
    PROCEDURE_RUN_DIRECTORY,
    PROCEDURE_RUN_FIELDS,
    ProcedureRun,
    recorded_steps_document,
    run_from,
    run_shape_problems,
)
from convergence_engine_kernel.utc_times import UTCTimeDumper
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

PROCEDURE_RUN_CHECK = "PROCEDURE_RUN"  # the lint check a run file's own problems are reported under


@dataclass(frozen=True)
class Problem:
    check_id: str
    path: str
    message: str


@dataclass
class ProcedureSet:
    declarations: dict[str, ProcedureDeclaration] = field(default_factory=dict)  # the repository's and the kernel's, by slug
    origins: dict[str, str] = field(default_factory=dict)  # who declares each slug
    local_slugs: set[str] = field(default_factory=set)
    runs: list[ProcedureRun] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)  # about the repository's and its selected standard modules' files


def _kernel_procedures(root: Path) -> Path | None:
    try:
        directory = kernel_data_root() / PROCEDURE_DIRECTORY
    except KernelDataMissing:
        return None
    if not directory.is_dir() or directory.resolve() == (root / PROCEDURE_DIRECTORY).resolve():
        return None
    return directory


def _yaml_files(directory: Path) -> list[Path]:
    return sorted(directory.glob("*.yaml")) if directory.is_dir() else []


def _read(path: Path) -> tuple[Any, str | None]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return None, f"cannot be read: {error}"
    try:
        return load_yaml(text), None
    except YAMLError as error:
        return None, f"does not parse: {str(error).splitlines()[0]}"


@dataclass(frozen=True)
class ProcedureSource:
    """One place procedures are read from, in resolution order: the kernel, a selected standard module, or the repository."""

    origin: str  # who declares them, for messages: "the kernel", "standard module {slug}", "this repository"
    paths: tuple[Path, ...]
    label_of: Callable[[Path], str]  # the path a problem or a declaration is reported under
    reports_problems: bool  # the kernel's own are tested in the kernel; a standard module's and the repository's are reported here
    local: bool = False


def _load_declarations(procedure_set: ProcedureSet, source: ProcedureSource, step_outcomes: frozenset[str]) -> None:
    for path in source.paths:
        relative = source.label_of(path)
        raw, parse_problem = _read(path)
        problems = [parse_problem] if parse_problem else declaration_problems(path.stem, raw, step_outcomes)
        if problems:
            if source.reports_problems:
                procedure_set.problems += [Problem("PROCEDURE", relative, problem) for problem in problems]
            continue
        slug = raw["procedure_slug"]
        if slug in procedure_set.declarations:
            earlier = procedure_set.origins[slug]
            procedure_set.problems.append(Problem("PROCEDURE", relative, f"{earlier} already declares `{slug}`; extend it instead"))
            continue
        procedure_set.declarations[slug] = declaration_from(relative, raw)
        procedure_set.origins[slug] = source.origin
        if source.local:
            procedure_set.local_slugs.add(slug)


def _labelled_within(directory: Path, prefix: str) -> Callable[[Path], str]:
    return lambda path: prefix + path.relative_to(directory).as_posix()


def _sources(root: Path, modules: Sequence[LoadedModule], held: Sequence[HeldProcedures]) -> list[ProcedureSource]:
    sources = []
    kernel_directory = _kernel_procedures(root)
    if kernel_directory is not None:
        sources.append(
            ProcedureSource(
                "the kernel", tuple(_yaml_files(kernel_directory)), lambda path: f"kernel:{PROCEDURE_DIRECTORY}/{path.name}", False
            )
        )
    for module in modules:
        slug = module.manifest.module_slug
        paths = tuple(module.file(relative) for relative in module.manifest.procedures)
        directory = module.directory
        sources.append(
            ProcedureSource(
                f"standard module {slug}",
                paths,
                _labelled_within(directory, f"standard module {slug}:"),
                True,
            )
        )
    for module_held in held:
        existing = tuple(
            path for path in (module_held.module_directory / relative for relative in module_held.procedure_paths) if path.is_file()
        )  # a listed file that is missing is MODULE_MANIFEST's finding
        sources.append(
            ProcedureSource(f"standard module {module_held.module_slug}", existing, _labelled_within(root, ""), True, local=True)
        )
    sources.append(
        ProcedureSource(
            "this repository",
            tuple(_yaml_files(root / PROCEDURE_DIRECTORY)),
            _labelled_within(root, ""),
            True,
            local=True,
        )
    )
    return sources


def load_procedures(root: Path, modules: Sequence[LoadedModule] | None = None, held: Sequence[HeldProcedures] = ()) -> ProcedureSet:
    """The procedures the repository can use, without its runs: the kernel's, its selected standard modules' (`modules`, the
    standard modules in force at `root`, loaded from its selection when not given), those of the standard modules it holds (`held`),
    then its own."""
    procedure_set = ProcedureSet()
    step_outcomes = read_vocabulary("procedure-step-outcomes")
    in_force = load_selected_modules(root).modules if modules is None else modules
    for source in _sources(root, in_force, held):
        _load_declarations(procedure_set, source, step_outcomes)
    return procedure_set


def is_run_path(run_path: str) -> bool:
    """Whether `run_path` names a YAML file directly inside the runs' directory, relative to the root."""
    parts = PurePosixPath(run_path).parts
    return len(parts) == 2 and parts[0] == PROCEDURE_RUN_DIRECTORY and parts[1].endswith(".yaml") and not parts[1].startswith(".")


def load_run(root: Path, run_path: str) -> tuple[ProcedureRun | None, list[str]]:
    """One run, read on its own from `run_path` (which `is_run_path` accepts), or what keeps it from being read."""
    raw, parse_problem = _read(root / run_path)
    problems = [parse_problem] if parse_problem else run_shape_problems(PurePosixPath(run_path).name, raw)
    return (None, problems) if problems else (run_from(run_path, raw), [])


def load_procedure_set(root: Path, modules: Sequence[LoadedModule] | None = None, held: Sequence[HeldProcedures] = ()) -> ProcedureSet:
    procedure_set = load_procedures(root, modules, held)
    for path in _yaml_files(root / PROCEDURE_RUN_DIRECTORY):
        relative = path.relative_to(root).as_posix()
        run, problems = load_run(root, relative)
        if run is None:
            procedure_set.problems += [Problem(PROCEDURE_RUN_CHECK, relative, problem) for problem in problems]
            continue
        procedure_set.runs.append(run)
    return procedure_set


def render_run(run: ProcedureRun) -> str:
    recorded_steps = recorded_steps_document(run.recorded_steps)
    document = dict(
        zip(
            PROCEDURE_RUN_FIELDS,
            (run.procedure_run_uuid, run.procedure_slug, run.started_at, run.started_in_session_id, recorded_steps),
            strict=True,
        )
    )
    return yaml.dump(document, Dumper=UTCTimeDumper, sort_keys=False, default_flow_style=None, allow_unicode=True, width=1000)


def runs_locked(root: Path) -> AbstractContextManager[None]:
    """Held around every read-modify-write of a run, so concurrent writers take turns and none loses another's change."""
    return exclusive_lock(root / PROCEDURE_RUN_DIRECTORY)


def create_run(root: Path, run: ProcedureRun) -> Path:
    """Write a new run; raises FileExistsError, writing nothing, when its file already exists."""
    path = root / run.path
    create_atomically(path, render_run(run))
    return path


def write_run(root: Path, run: ProcedureRun) -> Path:
    path = root / run.path
    replace_atomically(path, render_run(run))
    return path
