"""Context recipes: what one kind of work needs, gathered in one call for any number of subjects.

A recipe is data (`context-recipes.yaml`): ordered steps, each taking one answer about the subjects. The kernel's recipes
come with the kernel; a repository's own file adds recipes under new names. The answer is normalized (`bundles`): edges
from each subject to what it needs, and each item once, whatever number of subjects reach it. Every step reads all the
subjects in set-based queries, so the query count does not grow with the subjects.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from convergence_engine_kernel.change_trailers.assumption_trailers import never_rests
from convergence_engine_kernel.context_retrieval import call_log, made_by, store, text_budget
from convergence_engine_kernel.context_retrieval.answers import Answer, Member
from convergence_engine_kernel.context_retrieval.bundles import LISTED, WHOLE, Bundle, BundleEdge, Item
from convergence_engine_kernel.context_retrieval.relations import (
    Reader,
    cited_by_many,
    cites_many,
    faded_sources_note,
    governs_many,
    label,
    reach_many,
    resolve_subjects,
    subject_coverage_many,
)
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.versions.history import ASSUMPTION_TRAILER
from convergence_engine_kernel.versions.index import refresh as refresh_version_index
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

RECIPES_FILE = "context-recipes.yaml"
SUBJECT_STEP = "subject"
MADE_BY_STEP = "made-by"
COMMITTED_FILES_STEP = "committed-files"  # an Assumption subject's files: those committed under it, present, moved or gone
HISTORY_STEPS = frozenset({MADE_BY_STEP, COMMITTED_FILES_STEP})  # steps read from history alone, never the subject's text
ANSWERS: dict[str, Callable[[Reader, list[store.Document]], dict[int, Answer]]] = {
    "governs": governs_many,
    "cites": cites_many,
    "cited-by": cited_by_many,
    "reach": reach_many,
}
CONTENTS = frozenset({"whole", "listing"})
EXPANSIONS = frozenset({"change"})  # `expand: change` adds the bundle of each Change a step reaches
DOCUMENTS_FORM = "documents"  # a subject is a document ID, a former ID, a UUID or a path
PATHS_FORM = "paths"  # a subject is a path, a directory or a glob, which need not be a document or exist now
SUBJECT_FORMS = frozenset({DOCUMENTS_FORM, PATHS_FORM})
DECIDED = "decided"  # the work needs every text the steps take whole: given in the call, within the text budget
EXPLORATORY = "exploratory"  # the work chooses from what the steps list: the manifest first
ITEM_SETS = frozenset({DECIDED, EXPLORATORY})
RECORDS_LEFT_OUT = frozenset({made_by.CHANGE_KIND, made_by.ASSUMPTION_KIND})  # what never counts as resting on an Assumption


class RecipeError(ValueError):
    """A recipe file is malformed, or names a recipe that does not exist."""


@dataclass(frozen=True)
class Step:
    take: str
    tiers: tuple[str, ...]
    content: str
    why: str
    expand: str | None = None


@dataclass(frozen=True)
class Recipe:
    name: str
    description: str
    subject: str
    steps: tuple[Step, ...]
    item_set: str
    subject_form: str = DOCUMENTS_FORM


def _text(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RecipeError(f"{where} must be non-empty text")
    return value


def parse_step(raw: Any, recipe: str) -> Step:
    if not isinstance(raw, dict):
        raise RecipeError(f"a step of recipe {recipe} must be a mapping")
    take = _text(raw.get("take"), f"recipe {recipe}: take")
    if take not in (SUBJECT_STEP, MADE_BY_STEP, COMMITTED_FILES_STEP) and take not in ANSWERS:
        known = ", ".join([SUBJECT_STEP, MADE_BY_STEP, COMMITTED_FILES_STEP, *ANSWERS])
        raise RecipeError(f"recipe {recipe} takes unknown answer {take}; known: {known}")
    expand = raw.get("expand")
    if expand is not None and expand not in EXPANSIONS:
        raise RecipeError(f"recipe {recipe}: expand must be one of {', '.join(sorted(EXPANSIONS))}")
    content = raw.get("content", "whole")
    if content not in CONTENTS:
        raise RecipeError(f"recipe {recipe}: content must be one of {', '.join(sorted(CONTENTS))}")
    tiers = raw.get("tiers") or []
    if not isinstance(tiers, list) or not all(isinstance(tier, str) for tier in tiers):
        raise RecipeError(f"recipe {recipe}: tiers must be a list of tier names")
    return Step(take, tuple(tiers), str(content), _text(raw.get("why"), f"recipe {recipe}: why"), expand)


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
        form = raw.get("subject_form", DOCUMENTS_FORM)
        if form not in SUBJECT_FORMS:
            raise RecipeError(f"recipe {name}: subject_form must be one of {', '.join(sorted(SUBJECT_FORMS))}")
        if form == PATHS_FORM and any(step.take != MADE_BY_STEP for step in steps):
            raise RecipeError(f"recipe {name}: a recipe whose subjects are paths takes only {MADE_BY_STEP}")
        item_set = raw.get("item_set")
        if item_set not in ITEM_SETS:
            raise RecipeError(f"recipe {name}: item_set must be one of {', '.join(sorted(ITEM_SETS))}")
        recipes[str(name)] = Recipe(
            str(name),
            _text(raw.get("description"), f"recipe {name}: description"),
            _text(raw.get("subject"), f"recipe {name}: subject"),
            steps,
            str(item_set),
            str(form),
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


def select(
    reader: Reader, recipe: Recipe, subject: store.Document, answers: Mapping[str, dict[int, Answer]]
) -> list[tuple[Member, str, Step]]:
    """Each step's members for one subject with the step's content rule, a file taken whole never repeated, in step order.
    `answers` holds each answer the recipe takes, already read for every subject at once."""
    chosen: list[tuple[Member, str, Step]] = []
    for step in recipe.steps:
        if step.take in (MADE_BY_STEP, COMMITTED_FILES_STEP):
            continue
        if step.take == SUBJECT_STEP:
            members = [Member(subject.path, SUBJECT_STEP, step.why)]
        else:
            answer = answers[step.take][subject.file_id]
            members = [Member(m.path, m.tier, m.why, m.section) for m in answer.members if not step.tiers or m.tier in step.tiers]
        for member in members:
            whole_already = any(
                c.path == member.path and (c.section is None or c.section == member.section) and rule == "whole" for c, rule, _ in chosen
            )
            listed_already = any(c.path == member.path and c.section == member.section for c, _, _ in chosen)
            if not whole_already and not listed_already:
                chosen.append((member, step.content, step))
    return chosen


@dataclass
class GatherOptions:
    text: bool = False  # include the text of every item a step takes whole or by section
    budget_tokens: int | None = None  # without `text`: include the texts of the first tiers that fit this many tokens
    commits: bool = False  # include each Change's commits, folded under it
    diffs: bool = False  # include each commit's patch (and so its commits)
    migrations: bool = False  # include what only migrated a document: Changes that only migrated a subject, migrated documents
    known: Mapping[str, str] = field(default_factory=dict)  # items delivered earlier in the session: key -> text digest
    versions: made_by.CoveredVersions | None = None


@dataclass
class Gathered:
    bundle: Bundle
    missing: list[str]  # subjects that name nothing
    subjects: list[store.Document]  # the documents the subjects name (none for a recipe over paths)
    delivered: dict[str, str]  # each item whose text this answer holds: key -> text digest
    tiers: text_budget.TiersGiven | None = None  # which tiers' texts the budget gave, when one applied


def section_text(text: str, sections: list[store.SectionSpan], heading: str) -> str | None:
    match = next((s for s in sections if s.heading == heading), None)
    if match is None:
        return None
    lines = text.splitlines()
    end = next((s.start_line for s in sections if s.start_line > match.start_line and s.level <= match.level), len(lines) + 1)
    return "\n".join(lines[match.start_line - 1 : end - 1])


def _made_by_step(
    reader: Reader,
    root: Path,
    bundle: Bundle,
    step: Step,
    subject_paths: Mapping[str, set[str]],
    covered: Mapping[str, list[store.Document]],
    options: GatherOptions,
) -> None:
    found = made_by.made_by(reader, subject_paths, covered, options.migrations)
    for subject, makings in found.makings.items():
        for making in makings:
            key = made_by.change_key(making.change_uuid, found.changes)
            document = found.changes.get(making.change_uuid)
            if document is not None:
                reader.prime([document])
                bundle.add_item(made_by.document_item(reader, document))
            else:
                bundle.add_item(Item(key, f"change, {made_by.NOT_HELD}", "(no record here)"))
            bundle.add_edge(BundleEdge(subject, made_by.MADE_BY, key))
    made_by.add_before_changes(bundle, found, options.commits or options.diffs)
    made_by.add_committed_under(reader, bundle, found)
    every = [making.change_uuid for makings in found.makings.values() for making in makings]
    if step.expand == "change":
        made_by.add_change_bundles(reader, root, bundle, every, found.changes, _versions(root, options), options.migrations)
    _commits_on_request(reader, root, bundle, every, found.changes, options, found.asked_paths)
    bundle.add_coverage(made_by.history_coverage(reader, found))


def _commits_on_request(
    reader: Reader,
    root: Path,
    bundle: Bundle,
    change_uuids: list[str],
    changes: Mapping[str, store.Document],
    options: GatherOptions,
    asked_paths: Mapping[str, set[str]] | None = None,
) -> None:
    """The Changes' commits where the call asks for them (`--commits`, or `--diffs` for their patches); else a line saying
    how to ask, where there are any."""
    if not change_uuids:
        return
    if options.commits or options.diffs:
        made_by.add_change_commits(reader, root, bundle, change_uuids, changes, options.diffs, asked_paths)
    else:
        bundle.add_coverage([COMMITS_ON_REQUEST])


COMMITS_ON_REQUEST = "Commits are left out: --commits folds each Change's commits under it, --diffs adds their patches."


def _left_out(path: str, document: store.Document | None) -> bool:
    """A Change or Assumption record, held now or gone, never rests on an Assumption."""
    return never_rests(path) or (document is not None and document.kind in RECORDS_LEFT_OUT)


def _committed_files_step(reader: Reader, root: Path, bundle: Bundle, step: Step, documents: list[store.Document]) -> None:
    """For each Assumption subject, only the files committed under it, each by its path with its state (present, moved
    or gone) and its first commit; Change and Assumption records left out. Files committed in one commit and sharing a
    state are one row. Two queries for every subject."""
    assumptions = {str(d.document_uuid): d for d in documents if d.kind == made_by.ASSUMPTION_KIND and d.document_uuid}
    if not assumptions:
        return
    found = store.committed_files(reader.conn, root, assumptions)
    held = store.documents_by_paths(reader.conn, [row.current_path for row in found if row.state != store.GONE])
    kept = [row for row in found if not _left_out(row.path, held.get(row.current_path) if row.state != store.GONE else None)]
    for row in kept:
        state = f"moved to {row.current_path}" if row.state == store.MOVED else row.state
        note = f"{state}; since {row.commit_id[: made_by.COMMIT_KEY_LENGTH]}"
        bundle.add_edge(BundleEdge(label(assumptions[row.assumption_uuid]), made_by.COMMITTED_UNDER_IT, row.path, None, note))
    unnamed = len(set(assumptions) - {row.assumption_uuid for row in kept})
    bundle.add_coverage([COMMITTED_FILES_COVERAGE + (f" No commit names {unnamed} of them." if unnamed else "")])


COMMITTED_FILES_COVERAGE = (
    f"An Assumption's files are those committed under it ({ASSUMPTION_TRAILER} trailers; where squash merging is on, the "
    "paths a relying Change stores), not every file resting on it; `read <path…>` gives their texts."
)


def _versions(root: Path, options: GatherOptions) -> made_by.CoveredVersions:
    if options.versions is None:
        options.versions = made_by.CoveredVersions(lambda: refresh_version_index(root))
    return options.versions


def gather(reader: Reader, root: Path, recipe: Recipe, subjects: list[str], options: GatherOptions) -> Gathered:
    """The recipe's bundle for every subject at once: each step reads all of them in set-based queries."""
    bundle = Bundle(
        f"Context bundle: {recipe.name} for {len(subjects)} subject(s)"
        if len(subjects) != 1
        else f"Context bundle: {recipe.name} for `{subjects[0]}`",
        list(subjects),
    )
    if recipe.subject_form == PATHS_FORM:
        matched = store.paths_matching(reader.conn, subjects)
        missing = [subject for subject in subjects if not matched.get(subject)]
        held = store.documents_by_paths(reader.conn, [path for paths in matched.values() for path in paths])
        covered = {subject: [held[path] for path in paths if path in held] for subject, paths in matched.items()}
        for step in recipe.steps:
            _made_by_step(reader, root, bundle, step, {s: p for s, p in matched.items() if p}, covered, options)
        return Gathered(bundle, missing, [], *_fill_texts(reader, root, bundle, options, {}))
    resolved = resolve_subjects(reader, subjects)
    missing = [subject for subject in subjects if not resolved[subject]]
    documents = list({d.file_id: d for found in resolved.values() for d in found}.values())
    named = [document.path for document in documents]
    answers = {
        take: {file_id: reader.without_faded_sources(answer, named) for file_id, answer in ANSWERS[take](reader, documents).items()}
        for take in dict.fromkeys(step.take for step in recipe.steps)
        if take in ANSWERS
    }
    if reader.faded_left_out:
        bundle.add_coverage([faded_sources_note(len(reader.faded_left_out))])
    chosen = {document.file_id: select(reader, recipe, document, answers) for document in documents}
    held = store.documents_by_paths(reader.conn, [member.path for found in chosen.values() for member, _, _ in found])
    reader.prime(held.values())
    tier_of: dict[str, int] = {}  # each item taken whole or by section: the first step that takes it
    for document in documents:
        for member, content, step in chosen[document.file_id]:
            target = held.get(member.path)
            included = LISTED if content == "listing" else (f"§ {member.section}" if member.section else WHOLE)
            section = member.section
            if target is not None:
                item = made_by.document_item(reader, target, included, section)
            else:
                item = Item(
                    member.path + (f" § {section}" if section else ""),
                    "file",
                    member.path,
                    member.path,
                    section,
                    None,
                    None,
                    None,
                    None,
                    included,
                )
            bundle.add_item(item)
            if included != LISTED:
                tier_of[item.identity] = min(tier_of.get(item.identity, len(recipe.steps)), recipe.steps.index(step))
            if step.take != SUBJECT_STEP or item.key != label(document):
                bundle.add_edge(BundleEdge(label(document), step.why, item.key, None, None if step.take == SUBJECT_STEP else member.why))
    for step in recipe.steps:
        if step.take == COMMITTED_FILES_STEP:
            _committed_files_step(reader, root, bundle, step, documents)
    made_by_steps = [step for step in recipe.steps if step.take == MADE_BY_STEP]
    for step in made_by_steps:
        _made_by_step(reader, root, bundle, step, {label(d): {d.path} for d in documents}, {label(d): [d] for d in documents}, options)
    expanded = [
        d
        for step in recipe.steps
        if step.take == SUBJECT_STEP and step.expand == "change"
        for d in documents
        if d.kind == made_by.CHANGE_KIND and d.document_uuid
    ]
    if expanded:
        changes = {str(d.document_uuid): d for d in expanded}
        made_by.add_change_bundles(reader, root, bundle, list(changes), changes, _versions(root, options), options.migrations)
        _commits_on_request(reader, root, bundle, list(changes), changes, options)
    if any(step.take not in HISTORY_STEPS for step in recipe.steps):
        coverage = subject_coverage_many(reader, documents)
        for document in documents:
            bundle.add_coverage(coverage[document.file_id] if len(documents) == 1 else coverage[document.file_id][1:])
    if missing:
        bundle.add_coverage([f"Named nothing here ({len(missing)}): {', '.join(missing)}."])
    return Gathered(bundle, missing, documents, *_fill_texts(reader, root, bundle, options, tier_of))


def _fill_texts(
    reader: Reader, root: Path, bundle: Bundle, options: GatherOptions, tier_of: Mapping[str, int]
) -> tuple[dict[str, str], text_budget.TiersGiven | None]:
    """Each item's size from its text; its text where the call asks for every text (`text`) or for the tiers within the
    budget (`budget_tokens`, by `tier_of`); none for an item the session already holds unchanged. A text a step put in
    already (a patch asked for with --diffs) is always given. Returns what this answer delivers, and the tiers given."""
    sectioned = [item for item in bundle.items.values() if item.path and item.section]
    held = store.documents_by_paths(reader.conn, [item.path for item in sectioned if item.path])
    spans = store.sections_of_many(reader.conn, [d.file_id for d in held.values()])
    delivered: dict[str, str] = {}
    candidates: dict[str, str] = {}  # texts the call may give, not yet held by the session
    for key, item in list(bundle.items.items()):
        text = bundle.texts.get(key)
        asked = text is not None
        if text is None and item.path and item.included != LISTED:
            try:
                whole = (root / item.path).read_text(encoding="utf-8")
            except OSError:
                continue
            text = whole
            if item.section and item.path in held:
                text = section_text(whole, spans.get(held[item.path].file_id, []), item.section) or whole
            bundle.items[key] = _sized(item, len(text))
        if text is None:
            continue
        digest = call_log.text_digest(text)
        if options.known.get(key) == digest:
            bundle.known[key] = "this session"
            bundle.texts.pop(key, None)
        elif asked:
            delivered[key] = digest
        else:
            candidates[key] = text
    tiers = None
    if options.text:
        wanted = set(candidates)
    elif options.budget_tokens is not None:
        by_tier: dict[int, int] = {}
        for key, text in candidates.items():
            tier = tier_of.get(key)
            if tier is not None:
                by_tier[tier] = by_tier.get(tier, 0) + len(text)
        tiers = text_budget.tiers_within(by_tier, options.budget_tokens)
        wanted = {key for key in candidates if tier_of.get(key) in tiers.tiers}
    else:
        wanted = set()
    for key in wanted:
        bundle.texts[key] = candidates[key]
        delivered[key] = call_log.text_digest(candidates[key])
    return delivered, tiers


def _sized(item: Item, characters: int) -> Item:
    return replace(item, characters=characters)
