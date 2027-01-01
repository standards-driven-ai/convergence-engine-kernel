"""Capability grades: which models each harness runs at each grade, for each discipline, and the fallback when a model
is not available. Pure.

A role names a capability grade (`registry:capability-grades`) or `standard`, never a model. The kernel ships, for
each discipline (`default` stands for every discipline not named), each harness's models at each grade, several
allowed, in order of preference, and the grade that is standard for that discipline (`configuration-defaults/harness.yaml`).
A repository replaces any list, and any discipline's standard grade, in its `engine-managed/harness.yaml`; a person lists
the models their plan or provider lacks in the git-ignored `local/harness.yaml`. A grade offers every pinned model
not listed unavailable, the first being the default and the lead free to choose another; a grade with none falls to
each more capable grade in turn, then each less capable one (or the reverse, as the group's `harness.grade_fallback_order`
sets), and every step of that is reported, so it is recorded wherever the model is used (`guideline:model-pinning`).
"""

import re
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.harness.installations import CLAUDE_CODE, HARNESSES, OPENCODE
from convergence_engine_kernel.record_kinds import SLUG_PATTERN
from convergence_engine_kernel.review.config import FULL_MODEL_ID

MODEL_GRADES_KEY = "model_grades"
STANDARD_GRADE_KEY = "standard_grade"
UNAVAILABLE_MODELS_KEY = "unavailable_models"
DEFAULT_DISCIPLINE = "default"
STANDARD = "standard"  # names whichever grade is standard for the discipline
# The group's option naming the direction a grade with nothing available falls first, and its values
# (registry:configuration-keys § harness).
GRADE_FALLBACK_ORDER_KEY = "harness.grade_fallback_order"
MORE_CAPABLE_FIRST = "more-capable-first"
LESS_CAPABLE_FIRST = "less-capable-first"
GRADE_FALLBACK_ORDERS = (MORE_CAPABLE_FIRST, LESS_CAPABLE_FIRST)
# OpenCode names a model `provider/model` (opencode.ai/docs/models, read 2026-12-05 for the stop guard's renderer).
_OPENCODE_MODEL = re.compile(r"^[a-z0-9][a-z0-9._-]*/\S+$")

type GradePins = dict[str, dict[str, dict[str, tuple[str, ...]]]]  # discipline -> harness -> grade -> models, preferred first


def is_pinned_name(harness: str, model: str) -> bool:
    """A full, versioned name the harness runs: a Claude model ID in Claude Code, `provider/model` in OpenCode."""
    if harness == CLAUDE_CODE:
        return FULL_MODEL_ID.match(model) is not None
    return harness == OPENCODE and _OPENCODE_MODEL.match(model) is not None


def _model_list(value: Any, harness: str, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value or not all(isinstance(model, str) for model in value):
        raise MalformedRecord(f"{where} is a non-empty list of {harness}'s model names, most preferred first")
    unpinned = [model for model in value if not is_pinned_name(harness, model)]
    if unpinned:
        shape = "a full model ID ending in its version, never an alias" if harness == CLAUDE_CODE else "provider/model"
        raise MalformedRecord(f"{where}: {', '.join(unpinned)} is not {shape}")
    if len(set(value)) != len(value):
        raise MalformedRecord(f"{where} names a model twice")
    return tuple(value)


def _discipline(name: Any, where: str) -> str:
    if not isinstance(name, str) or not SLUG_PATTERN.match(name):
        raise MalformedRecord(f"{where}: `{name}` is not a discipline's slug (or `{DEFAULT_DISCIPLINE}`)")
    return name


def grade_pins_from(raw: Any, where: str, grades: tuple[str, ...]) -> GradePins:
    """`model_grades` as a file sets it: for some disciplines, each harness's models at some of the grades."""
    if raw is None:
        return {}
    if not isinstance(raw, dict) or not raw:
        raise MalformedRecord(f"{where} maps a discipline (or `{DEFAULT_DISCIPLINE}`) to each harness's models at each grade")
    pins: GradePins = {}
    for discipline, by_harness in raw.items():
        name = _discipline(discipline, where)
        if not isinstance(by_harness, dict) or not by_harness or set(by_harness) - set(HARNESSES):
            raise MalformedRecord(f"{where}.{name} maps a harness ({', '.join(HARNESSES)}) to its models at each grade")
        pins[name] = {}
        for harness, by_grade in by_harness.items():
            if not isinstance(by_grade, dict) or not by_grade:
                raise MalformedRecord(f"{where}.{name}.{harness} maps capability grades to lists of models")
            unknown = sorted(str(grade) for grade in set(by_grade) - set(grades))
            if unknown:
                raise MalformedRecord(f"{where}.{name}.{harness}: {', '.join(unknown)} is not in registry:capability-grades")
            pins[name][harness] = {
                grade: _model_list(models, harness, f"{where}.{name}.{harness}.{grade}") for grade, models in by_grade.items()
            }
    return pins


def standard_grades_from(raw: Any, where: str, grades: tuple[str, ...]) -> dict[str, str]:
    """`standard_grade` as a file sets it: the grade that is standard for each discipline it names."""
    if raw is None:
        return {}
    if not isinstance(raw, dict) or not raw:
        raise MalformedRecord(f"{where} maps a discipline (or `{DEFAULT_DISCIPLINE}`) to the grade that is standard for it")
    standards = {}
    for discipline, grade in raw.items():
        name = _discipline(discipline, where)
        if grade not in grades:
            raise MalformedRecord(f"{where}.{name}: `{grade}` is not in registry:capability-grades")
        standards[name] = str(grade)
    return standards


def unavailable_models_from(raw: Any, where: str) -> dict[str, frozenset[str]]:
    """`unavailable_models` as a person's local file sets it: for each harness, the models their plan or provider lacks."""
    if raw is None:
        return {}
    if not isinstance(raw, dict) or set(raw) - set(HARNESSES):
        raise MalformedRecord(f"{where} maps a harness ({', '.join(HARNESSES)}) to the models it cannot run")
    unavailable: dict[str, frozenset[str]] = {}
    for harness, models in raw.items():
        if not isinstance(models, list) or not all(isinstance(model, str) and model for model in models):
            raise MalformedRecord(f"{where}.{harness} is a list of {harness}'s model names")
        unavailable[harness] = frozenset(models)
    return unavailable


def merged_pins(kernel: GradePins, repository: GradePins) -> GradePins:
    """The kernel's pins, each list the repository sets replacing the kernel's for that discipline, harness and grade."""
    merged = {
        discipline: {harness: dict(by_grade) for harness, by_grade in by_harness.items()} for discipline, by_harness in kernel.items()
    }
    for discipline, by_harness in repository.items():
        for harness, by_grade in by_harness.items():
            merged.setdefault(discipline, {}).setdefault(harness, {}).update(by_grade)
    return merged


def fallback_grades(grades: tuple[str, ...], grade: str, fallback_order: str) -> list[str]:
    """`grade`, then the grades tried when it offers nothing: with `more-capable-first`, each more capable grade nearest
    first and then each less capable one; with `less-capable-first`, the reverse. `grades` is most capable first."""
    if fallback_order not in GRADE_FALLBACK_ORDERS:
        raise MalformedRecord(
            f"`{fallback_order}` is not a grade fallback order; {GRADE_FALLBACK_ORDER_KEY} takes {' or '.join(GRADE_FALLBACK_ORDERS)}"
        )
    position = grades.index(grade)
    more_capable = list(reversed(grades[:position]))
    less_capable = list(grades[position + 1 :])
    return [grade, *(more_capable + less_capable if fallback_order == MORE_CAPABLE_FIRST else less_capable + more_capable)]


@dataclass(frozen=True)
class ResolvedGrade:
    """What one requested grade resolved to in one harness, for one discipline."""

    harness: str
    discipline: str
    requested: str  # a grade, or `standard`
    grade: str  # the grade whose models are offered
    models: tuple[str, ...]  # the grade's available models, the default first; the lead may choose any
    passed_over: tuple[str, ...]  # pinned models listed unavailable on the way
    fell_through: tuple[str, ...]  # grades tried before `grade` that offered nothing

    @property
    def model(self) -> str:
        """The default choice: the grade's first available model."""
        return self.models[0]

    @property
    def fell_back(self) -> bool:
        return bool(self.passed_over or self.fell_through)

    def describe(self) -> str:
        """One line a run or a rendered file records: what was asked, the grade used, its models, and any fallback."""
        asked = f"{self.requested} ({self.grade})" if self.requested == STANDARD else self.requested
        line = f"{self.harness} {self.discipline} {asked}: {', '.join(self.models)}"
        notes = []
        if self.fell_through:
            notes.append(f"nothing available at {', '.join(self.fell_through)}, so {self.grade}")
        if self.passed_over:
            notes.append(f"passed over {', '.join(self.passed_over)}, listed under harness.unavailable_models in the local settings")
        return line + (f" ({'; '.join(notes)})" if notes else "")


@dataclass(frozen=True)
class GradeModels:
    """The pins in force for a repository, the standard grade of each discipline, and the models its person lacks."""

    pins: GradePins
    standard_grades: dict[str, str]
    unavailable: dict[str, frozenset[str]]
    grades: tuple[str, ...]  # registry:capability-grades, most capable first
    fallback_order: str = MORE_CAPABLE_FIRST  # the group's harness.grade_fallback_order

    def standard_grade(self, discipline: str) -> str:
        grade = self.standard_grades.get(discipline, self.standard_grades.get(DEFAULT_DISCIPLINE))
        if grade is None:
            raise MalformedRecord(
                f"no grade is standard for {discipline}; "
                f"set harness.{STANDARD_GRADE_KEY}.{DEFAULT_DISCIPLINE} in the engine-managed settings"
            )
        return grade

    def _pinned(self, harness: str, discipline: str, grade: str) -> tuple[str, ...]:
        for name in (discipline, DEFAULT_DISCIPLINE):
            models = self.pins.get(name, {}).get(harness, {}).get(grade)
            if models is not None:
                return models
        return ()

    def resolve(self, harness: str, requested: str, discipline: str = DEFAULT_DISCIPLINE) -> ResolvedGrade:
        """The models a grade (or `standard`) offers in a harness for a discipline. A grade with nothing available falls
        in the group's fallback order: each more capable grade in turn, then each less capable one, or the reverse."""
        if requested != STANDARD and requested not in self.grades:
            raise MalformedRecord(f"`{requested}` is not a capability grade; registry:capability-grades holds {', '.join(self.grades)}")
        grade = self.standard_grade(discipline) if requested == STANDARD else requested
        order = fallback_grades(self.grades, grade, self.fallback_order)
        lacking = self.unavailable.get(harness, frozenset())
        passed_over: list[str] = []
        for tried, candidate in enumerate(order):
            pinned = self._pinned(harness, discipline, candidate)
            available = tuple(model for model in pinned if model not in lacking)
            passed_over += [model for model in pinned if model in lacking]
            if available:
                return ResolvedGrade(harness, discipline, requested, candidate, available, tuple(passed_over), tuple(order[:tried]))
        raise MalformedRecord(
            f"no model is available at any grade in {harness} for {discipline}; "
            f"pin one under harness.{MODEL_GRADES_KEY} in the engine-managed settings"
            + (f", or remove one of {', '.join(passed_over)} from harness.unavailable_models in the local settings" if passed_over else "")
        )

    def resolve_every_grade(self, harness: str, discipline: str = DEFAULT_DISCIPLINE) -> list[ResolvedGrade]:
        """Every grade, most capable first, then `standard`."""
        return [self.resolve(harness, grade, discipline) for grade in (*self.grades, STANDARD)]
