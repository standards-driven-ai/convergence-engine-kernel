"""Context recipes: what one kind of work needs, gathered in one call as a bundle of texts and listings.

A recipe is data (`context-recipes.yaml`): ordered steps, each taking one answer about the subject. The kernel's recipes
come with the kernel; a repository's own file adds recipes under new names.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.context_retrieval import store
from convergence_engine_kernel.context_retrieval.answers import Answer, Member
from convergence_engine_kernel.context_retrieval.relations import Reader, cited_by, cites, governs, label, reach
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

RECIPES_FILE = "context-recipes.yaml"
SUBJECT_STEP = "subject"
ANSWERS: dict[str, Callable[[Reader, store.Document], Answer]] = {"governs": governs, "cites": cites, "cited-by": cited_by, "reach": reach}
CONTENTS = frozenset({"whole", "listing"})
CHARACTERS_PER_TOKEN = 4  # a rough English average; sizes are labelled approximate


class RecipeError(ValueError):
    """A recipe file is malformed, or names a recipe that does not exist."""


@dataclass(frozen=True)
class Step:
    take: str
    tiers: tuple[str, ...]
    content: str
    why: str


@dataclass(frozen=True)
class Recipe:
    name: str
    description: str
    subject: str
    steps: tuple[Step, ...]


@dataclass(frozen=True)
class BundleEntry:
    member: Member
    content: str | None  # None for a listing


def _text(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RecipeError(f"{where} must be non-empty text")
    return value


def parse_step(raw: Any, recipe: str) -> Step:
    if not isinstance(raw, dict):
        raise RecipeError(f"a step of recipe {recipe} must be a mapping")
    take = _text(raw.get("take"), f"recipe {recipe}: take")
    if take != SUBJECT_STEP and take not in ANSWERS:
        raise RecipeError(f"recipe {recipe} takes unknown answer {take}; known: {', '.join([SUBJECT_STEP, *ANSWERS])}")
    content = raw.get("content", "whole")
    if content not in CONTENTS:
        raise RecipeError(f"recipe {recipe}: content must be one of {', '.join(sorted(CONTENTS))}")
    tiers = raw.get("tiers") or []
    if not isinstance(tiers, list) or not all(isinstance(tier, str) for tier in tiers):
        raise RecipeError(f"recipe {recipe}: tiers must be a list of tier names")
    return Step(take, tuple(tiers), str(content), _text(raw.get("why"), f"recipe {recipe}: why"))


def parse_recipes(text: str, source: str) -> dict[str, Recipe]:
    try:
        data = load_yaml(text)
    except YAMLError as error:
        raise RecipeError(f"{source} does not parse: {str(error).splitlines()[0]}") from error
    raw_recipes = data.get("recipes") if isinstance(data, dict) else None
    if not isinstance(raw_recipes, dict):
        raise RecipeError(f"{source} needs a `recipes` mapping")
    recipes = {}
    for name, raw in raw_recipes.items():
        if not isinstance(raw, dict) or not isinstance(raw.get("steps"), list) or not raw["steps"]:
            raise RecipeError(f"recipe {name} needs at least one step")
        steps = tuple(parse_step(step, str(name)) for step in raw["steps"])
        recipes[str(name)] = Recipe(
            str(name),
            _text(raw.get("description"), f"recipe {name}: description"),
            _text(raw.get("subject"), f"recipe {name}: subject"),
            steps,
        )
    return recipes


def load_recipes(root: Path) -> dict[str, Recipe]:
    """The kernel's recipes, then the repository's own; a repository may not reuse a kernel recipe's name."""
    kernel_file = kernel_data_root().resolve() / RECIPES_FILE
    recipes = parse_recipes(kernel_file.read_text(encoding="utf-8"), RECIPES_FILE) if kernel_file.is_file() else {}
    own = root / RECIPES_FILE
    if own.is_file() and own.resolve() != kernel_file:
        added = parse_recipes(own.read_text(encoding="utf-8"), str(own))
        clashes = sorted(set(added) & set(recipes))
        if clashes:
            raise RecipeError(f"{own} reuses kernel recipe names: {', '.join(clashes)}")
        recipes |= added
    return recipes


def find_recipe(recipes: dict[str, Recipe], name: str) -> Recipe:
    if name not in recipes:
        raise RecipeError(f"no recipe named {name}; known recipes: {', '.join(sorted(recipes))}")
    return recipes[name]


def select(reader: Reader, recipe: Recipe, subject: store.Document) -> list[tuple[Member, str]]:
    """Each step's members with the step's content rule, a file taken whole never repeated, in step order."""
    chosen: list[tuple[Member, str]] = []
    answers: dict[str, Answer] = {}
    for step in recipe.steps:
        if step.take == SUBJECT_STEP:
            members = [Member(subject.path, SUBJECT_STEP, step.why)]
        else:
            answer = answers.setdefault(step.take, ANSWERS[step.take](reader, subject))
            members = [
                Member(m.path, m.tier, f"{step.why}: {m.why}", m.section) for m in answer.members if not step.tiers or m.tier in step.tiers
            ]
        for member in members:
            whole_already = any(
                c.path == member.path and (c.section is None or c.section == member.section) and rule == "whole" for c, rule in chosen
            )
            listed_already = any(c.path == member.path and c.section == member.section for c, _ in chosen)
            if not whole_already and not listed_already:
                chosen.append((member, step.content))
    return chosen


def section_text(root: Path, reader: Reader, document: store.Document, heading: str) -> str | None:
    sections = store.sections_of(reader.conn, document.file_id)
    match = next((s for s in sections if s.heading == heading), None)
    if match is None:
        return None
    lines = (root / document.path).read_text(encoding="utf-8").splitlines()
    end = next((s.start_line for s in sections if s.start_line > match.start_line and s.level <= match.level), len(lines) + 1)
    return "\n".join(lines[match.start_line - 1 : end - 1])


def materialize(root: Path, reader: Reader, chosen: list[tuple[Member, str]]) -> list[BundleEntry]:
    documents = store.documents_by_paths(reader.conn, [m.path for m, _ in chosen])
    entries = []
    for member, content in chosen:
        if content == "listing" or member.path not in documents:
            entries.append(BundleEntry(member, None))
            continue
        document = documents[member.path]
        text = section_text(root, reader, document, member.section) if member.section else None
        if text is None:
            member = Member(member.path, member.tier, member.why, None)
            text = (root / document.path).read_text(encoding="utf-8")
        entries.append(BundleEntry(member, text))
    return entries


def render_bundle(reader: Reader, recipe: Recipe, subject: store.Document, entries: list[BundleEntry], coverage: list[str]) -> str:
    characters = sum(len(entry.content) for entry in entries if entry.content is not None)
    documents = store.documents_by_paths(reader.conn, [entry.member.path for entry in entries])
    lines = [
        f"# Context bundle: {recipe.name} for `{label(subject)}`",
        "",
        f"{len(entries)} item(s); about {characters} characters (about {characters // CHARACTERS_PER_TOKEN} tokens). "
        "Pass it on whole: it is complete over what the files state.",
        "",
        "| # | Item | Included | Why |",
        "| --- | --- | --- | --- |",
    ]
    for number, entry in enumerate(entries, start=1):
        document = documents.get(entry.member.path)
        name = f"`{document.record_id}` (`{entry.member.path}`)" if document and document.record_id else f"`{entry.member.path}`"
        included = "listed" if entry.content is None else (f"§ {entry.member.section}" if entry.member.section else "whole")
        lines.append(f"| {number} | {name} | {included} | {entry.member.why.replace('|', '/')} |")
    lines += ["", "Coverage:", *(f"- {line}" for line in coverage), ""]
    for number, entry in enumerate(entries, start=1):
        if entry.content is not None:
            section = f' section="{entry.member.section}"' if entry.member.section else ""
            lines += [f'<context-item n="{number}" path="{entry.member.path}"{section}>', entry.content.rstrip(), "</context-item>", ""]
    return "\n".join(lines)
