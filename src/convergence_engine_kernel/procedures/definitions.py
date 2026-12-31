"""A procedure as declared in one file, and resolved with the shared procedures it extends. Pure.

A declaration names its steps in order (each may wait on steps beside it with `after`), the states a step may end in,
each mapped to an outcome (`registry:procedure-step-outcomes`), and the reasons a step may be skipped. A step may hold
steps of its own: it branches (`branches`), repeats (`repeat`) or runs once per item (`for_each`), and these nest. An
extension names the procedure it pulls in (`extends_procedure_slug`) and adds steps, states and reasons of its own; it
never redeclares one, so every name keeps one meaning. A step's slug is unique in the whole procedure, nested or not.
"""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.document_kinds import SLUG_PATTERN, kernel_declared_kind
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.checks import is_text

_PROCEDURE = kernel_declared_kind("procedure")  # the kind's fields and home: document-kinds.yaml
PROCEDURE_DIRECTORY = str(PurePosixPath(_PROCEDURE.homes[0]).parent)
PROCEDURE_UUID_VERSION = _PROCEDURE.uuid_version
PENDING = "pending"
DONE = "done"
SKIPPED = "skipped"
PROCEDURE_FIELDS = _PROCEDURE.allowed_fields
PROCEDURE_REQUIRED_FIELDS = _PROCEDURE.required_fields
STRUCTURE_FIELDS = ("branches", "repeat", "for_each")
STEP_FIELDS = ("step_slug", "after", *STRUCTURE_FIELDS)
REPEAT_FIELDS = ("until", "at_most", "steps")
FOR_EACH_FIELDS = ("items", "steps")


@dataclass(frozen=True)
class Branches:
    """The run records which branch it took; only that branch's steps are then owed. A branch may hold no steps."""

    steps_by_branch: Mapping[str, tuple[ProcedureStep, ...]]


@dataclass(frozen=True)
class Repeat:
    """The steps are carried out again and again: until the run records that `until` holds, or `at_most` times."""

    steps: tuple[ProcedureStep, ...]
    until: str | None
    at_most: int | None


@dataclass(frozen=True)
class ForEach:
    """The steps are carried out once for each item of a list the run records; `items` says what the list holds."""

    items: str
    steps: tuple[ProcedureStep, ...]


type StepStructure = Branches | Repeat | ForEach


@dataclass(frozen=True)
class ProcedureStep:
    step_slug: str
    after: tuple[str, ...] = ()
    structure: StepStructure | None = None  # None for a step carried out whole


def inner_step_lists(step: ProcedureStep) -> list[tuple[ProcedureStep, ...]]:
    """The lists of steps a step holds: one per branch, or the one it repeats or runs per item."""
    if isinstance(step.structure, Branches):
        return list(step.structure.steps_by_branch.values())
    return [step.structure.steps] if step.structure is not None else []


def every_step(steps: tuple[ProcedureStep, ...]) -> Iterator[ProcedureStep]:
    """Every step, each followed by the steps nested in it."""
    for step in steps:
        yield step
        for inner in inner_step_lists(step):
            yield from every_step(inner)


@dataclass(frozen=True)
class ProcedureDeclaration:
    """One procedure file, as written."""

    path: str
    procedure_slug: str
    title: str
    extends_procedure_slug: str | None
    step_states: Mapping[str, str]  # state slug -> outcome
    skip_reasons: Mapping[str, str]  # reason slug -> meaning
    steps: tuple[ProcedureStep, ...]


@dataclass(frozen=True)
class Procedure:
    """A procedure with everything it inherits: the shared procedure's steps first, then each extension's."""

    procedure_slug: str
    title: str
    step_states: Mapping[str, str]
    skip_reasons: frozenset[str]
    steps: tuple[ProcedureStep, ...]

    def outcome_of(self, state: str) -> str | None:
        return PENDING if state == PENDING else self.step_states.get(state)


def _is_slug(value: Any) -> bool:
    return isinstance(value, str) and bool(SLUG_PATTERN.match(value))


def _slug_mapping_problem(name: str, value: Any, allowed_values: tuple[str, ...] | None) -> str | None:
    if not isinstance(value, dict) or not value or not all(map(_is_slug, value)):
        return f"{name} maps slugs to values"
    if allowed_values is not None:
        wrong = sorted(key for key, outcome in value.items() if outcome not in allowed_values)
        return f"{name}: {', '.join(wrong)} must map to one of {', '.join(allowed_values)}" if wrong else None
    wrong = sorted(key for key, meaning in value.items() if not is_text(meaning))
    return f"{name}: {', '.join(wrong)} must map to a one-line meaning" if wrong else None


def _is_whole_number(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _at(where: str, problem: str) -> str:
    return f"{where}: {problem}" if where else problem


def _structure_problems(slug: str, name: str, value: Any, seen: set[str]) -> list[str]:
    where = f"step `{slug}`"
    if name == "branches":
        if not isinstance(value, dict) or len(value) < 2 or not all(map(_is_slug, value)):
            return [f"{where}: branches maps two or more branches, each by its slug, to its steps"]
        problems = []
        for branch, steps in value.items():
            if not isinstance(steps, list):
                problems.append(f"{where}: branch `{branch}` lists its steps; [] for none")
            else:
                problems += _steps_problems(steps, f"{where}, branch `{branch}`", seen, may_be_empty=True)
        return problems
    if name == "repeat":
        if not isinstance(value, dict) or "steps" not in value or not set(value) <= set(REPEAT_FIELDS):
            return [f"{where}: repeat holds steps and until, at_most or both"]
        problems = []
        if "until" not in value and "at_most" not in value:
            problems.append(f"{where}: repeat holds until, at_most or both, so it can end")
        if "until" in value and not is_text(value["until"]):
            problems.append(f"{where}: until states, on one line, the condition that ends the repeat")
        if "at_most" in value and not _is_whole_number(value["at_most"]):
            problems.append(f"{where}: at_most is a whole number of repetitions, 1 or more")
        return problems + _steps_problems(value["steps"], f"{where}, repeated", seen)
    if not isinstance(value, dict) or set(value) != set(FOR_EACH_FIELDS):
        return [f"{where}: for_each holds items and steps"]
    problems = [] if is_text(value["items"]) else [f"{where}: items states, on one line, what the list of items holds"]
    return problems + _steps_problems(value["steps"], f"{where}, per item", seen)


def _steps_problems(steps: Any, where: str, seen: set[str], may_be_empty: bool = False) -> list[str]:
    """What is wrong with a list of steps and the steps nested in them; `seen` gathers every slug in the procedure."""
    if not isinstance(steps, list) or (not steps and not may_be_empty):
        return [_at(where, "steps lists one or more steps, in order")]
    problems = []
    for position, step in enumerate(steps, start=1):
        if not isinstance(step, dict) or "step_slug" not in step or not set(step) <= set(STEP_FIELDS):
            problems.append(_at(where, f"step {position} holds step_slug and, optionally, after and one of {', '.join(STRUCTURE_FIELDS)}"))
            continue
        if not _is_slug(step["step_slug"]):
            problems.append(_at(where, f"step {position}: step_slug is a slug"))
        elif step["step_slug"] in seen:
            problems.append(f"step `{step['step_slug']}` is declared twice")
        seen.add(str(step["step_slug"]))
        after = step.get("after", [])
        if not isinstance(after, list) or not all(map(_is_slug, after)) or len(set(after)) != len(after):
            problems.append(_at(where, f"step {position}: after lists distinct step slugs"))
        structures = [name for name in STRUCTURE_FIELDS if name in step]
        if len(structures) > 1:
            problems.append(f"step `{step['step_slug']}` holds only one of {', '.join(STRUCTURE_FIELDS)}")
        elif structures:
            problems += _structure_problems(str(step["step_slug"]), structures[0], step[structures[0]], seen)
    return problems


def declaration_problems(file_slug: str, raw: Any, step_outcomes: frozenset[str]) -> list[str]:
    """What is wrong with one procedure file on its own; its file is `procedures/{file_slug}.yaml`. `step_outcomes` is
    `registry:procedure-step-outcomes`; a state maps to any of them but `pending`, every procedure's own state."""
    if not isinstance(raw, dict):
        return ["a procedure is a YAML mapping"]
    keys = list(raw)
    missing = [name for name in PROCEDURE_REQUIRED_FIELDS if name not in raw]
    unknown = [name for name in keys if name not in PROCEDURE_FIELDS]
    if keys[:3] != list(PROCEDURE_REQUIRED_FIELDS) or missing or unknown:
        return [
            f"starts {', '.join(PROCEDURE_REQUIRED_FIELDS)}; missing {missing or 'none'}; fields not on its allow-list {unknown or 'none'}"
        ]
    problems = []
    if uuid_version(raw["procedure_uuid"]) != PROCEDURE_UUID_VERSION:
        problems.append(f"procedure_uuid is a lowercase version {PROCEDURE_UUID_VERSION} UUID")
    if raw["procedure_slug"] != file_slug or not _is_slug(file_slug):
        problems.append("procedure_slug is a slug equal to the file's name")
    if not is_text(raw["title"]):
        problems.append("title is one line")
    extends = raw.get("extends_procedure_slug")
    if extends is not None and (not _is_slug(extends) or extends == raw["procedure_slug"]):
        problems.append("extends_procedure_slug names another procedure by its slug")
    if "step_states" in raw:
        states_problem = _slug_mapping_problem("step_states", raw["step_states"], tuple(sorted(step_outcomes - {PENDING})))
        if states_problem:
            problems.append(states_problem)
        elif PENDING in raw["step_states"]:
            problems.append(f"step_states never declares `{PENDING}`, every procedure's own state")
    if "skip_reasons" in raw:
        reasons_problem = _slug_mapping_problem("skip_reasons", raw["skip_reasons"], None)
        if reasons_problem:
            problems.append(reasons_problem)
    if "steps" in raw:
        problems.extend(_steps_problems(raw["steps"], "", set()))
    return problems


def declaration_from(path: str, raw: dict[str, Any]) -> ProcedureDeclaration:
    """The declaration as a value; call only on one `declaration_problems` found nothing wrong with."""
    return ProcedureDeclaration(
        path=path,
        procedure_slug=raw["procedure_slug"],
        title=raw["title"],
        extends_procedure_slug=raw.get("extends_procedure_slug"),
        step_states=dict(raw.get("step_states", {})),
        skip_reasons=dict(raw.get("skip_reasons", {})),
        steps=_steps_from(raw.get("steps", [])),
    )


def _steps_from(raw_steps: list[dict[str, Any]]) -> tuple[ProcedureStep, ...]:
    return tuple(ProcedureStep(step["step_slug"], tuple(step.get("after", [])), _structure_from(step)) for step in raw_steps)


def _structure_from(step: dict[str, Any]) -> StepStructure | None:
    if "branches" in step:
        return Branches({branch: _steps_from(steps) for branch, steps in step["branches"].items()})
    if "repeat" in step:
        repeat = step["repeat"]
        return Repeat(_steps_from(repeat["steps"]), repeat.get("until"), repeat.get("at_most"))
    if "for_each" in step:
        return ForEach(step["for_each"]["items"], _steps_from(step["for_each"]["steps"]))
    return None


def _chain(procedure_slug: str, declarations: Mapping[str, ProcedureDeclaration]) -> tuple[list[ProcedureDeclaration], str | None]:
    """The declarations from the shared procedure down to this one, or the problem that breaks the chain."""
    chain: list[ProcedureDeclaration] = []
    current: str | None = procedure_slug
    while current is not None:
        if any(declaration.procedure_slug == current for declaration in chain):
            return [], f"extends itself through {' -> '.join(declaration.procedure_slug for declaration in chain)}"
        declaration = declarations.get(current)
        if declaration is None:
            return [], f"extends `{current}`, which no procedure here or in the kernel declares"
        chain.append(declaration)
        current = declaration.extends_procedure_slug
    return list(reversed(chain)), None


def _names(declaration: ProcedureDeclaration) -> dict[str, list[str]]:
    return {
        "step": [step.step_slug for step in every_step(declaration.steps)],
        "state": list(declaration.step_states),
        "skip reason": list(declaration.skip_reasons),
    }


def _duplicates(chain: list[ProcedureDeclaration]) -> list[str]:
    problems = []
    owners: dict[tuple[str, str], str] = {}
    for declaration in chain:
        for label, names in _names(declaration).items():
            for name in names:
                owner = owners.setdefault((label, name), declaration.procedure_slug)
                if owner != declaration.procedure_slug:
                    problems.append(f"{declaration.procedure_slug} redeclares {label} `{name}` from {owner}")
    return problems


def _ordering_problems(steps: tuple[ProcedureStep, ...]) -> list[str]:
    """Each list of steps, the nested ones included, waits only on steps beside it, without a cycle."""
    known = {step.step_slug for step in steps}
    problems = [
        f"step `{step.step_slug}` waits on `{waited}`, which is not a step beside it"
        for step in steps
        for waited in step.after
        if waited not in known or waited == step.step_slug
    ]
    if not problems and len(steps_in_order(steps)) != len(steps):
        problems.append("the steps' after lists form a cycle")
    return problems + [problem for step in steps for inner in inner_step_lists(step) for problem in _ordering_problems(inner)]


def _completeness_problems(step_states: Mapping[str, str], skip_reasons: frozenset[str], steps: tuple[ProcedureStep, ...]) -> list[str]:
    # Every step can be closed: by a state that ends it as done, or by a skipped state with a reason.
    problems = []
    if not steps:
        problems.append("declares no steps, itself or through what it extends")
    if DONE not in step_states.values():
        problems.append(f"declares no state whose outcome is `{DONE}`")
    if SKIPPED not in step_states.values() or not skip_reasons:
        problems.append(f"declares no state whose outcome is `{SKIPPED}`, or no skip reason")
    return problems


def resolve_procedure(procedure_slug: str, declarations: Mapping[str, ProcedureDeclaration]) -> tuple[Procedure | None, list[str]]:
    """The procedure with everything it extends merged in, or the problems that prevent it."""
    chain, chain_problem = _chain(procedure_slug, declarations)
    if chain_problem:
        return None, [chain_problem]
    problems = _duplicates(chain)
    if problems:
        return None, problems
    step_states = {state: outcome for declaration in chain for state, outcome in declaration.step_states.items()}
    skip_reasons = frozenset(reason for declaration in chain for reason in declaration.skip_reasons)
    steps = tuple(step for declaration in chain for step in declaration.steps)
    problems = _ordering_problems(steps) + _completeness_problems(step_states, skip_reasons, steps)
    if problems:
        return None, problems
    return Procedure(procedure_slug, chain[-1].title, step_states, skip_reasons, steps), []


def steps_in_order(steps: tuple[ProcedureStep, ...]) -> list[ProcedureStep]:
    """Every step after the steps it waits on, otherwise in declared order; fewer than all when `after` forms a cycle."""
    placed: list[ProcedureStep] = []
    placed_slugs: set[str] = set()
    remaining = list(steps)
    while remaining:
        ready = next((step for step in remaining if set(step.after) <= placed_slugs), None)
        if ready is None:
            return placed
        placed.append(ready)
        placed_slugs.add(ready.step_slug)
        remaining.remove(ready)
    return placed
