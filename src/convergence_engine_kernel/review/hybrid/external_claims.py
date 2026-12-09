"""The hybrid guardrail for `guardrail:external-claims`: code finds each added sentence of prose and each added comment of a
YAML or TOML file, and settles whether it carries a citation or a marker; one closed question per remaining item asks
what kind of statement it is, whether a cited source owns the fact, and whether it claims an absence. The questions
restate `guideline:sourcing-and-citation`, which stays their owner; code recognizes a dated subset of
`pattern:citation-form` § A web source and the sourcing guideline's markers."""

import re
from collections.abc import Sequence

from convergence_engine_kernel.review.hybrid.closed_questions import ChoiceQuestion, YesNoQuestion
from convergence_engine_kernel.review.hybrid.findings import AnsweredProbe, Location, Outcome, Probe
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, GuardrailOutput, conclude_each, covered_files, quoted
from convergence_engine_kernel.review.hybrid.subjects import Subject
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet

SLUG = "external-claims"
MINIMUM_WORDS = 6  # shorter items are labels and fragments, which assert nothing worth a question
MAXIMUM_STATE_CHARACTERS = 6_000

PROSE_SUFFIXES = (".md",)
COMMENTED_SUFFIXES = (".yaml", ".yml", ".toml")

# A web source cited with a link or bare URL and its date read (a dated subset of `pattern:citation-form` § A web source), a
# `guideline:sourcing-and-citation` marker, or a reference to a record (which carries its own citation).
CITED = re.compile(
    r"(?:\]\(https?://[^)]+\)|https?://\S+|\bsame source\b)[^.]*?\bread\s+\d{4}-\d{2}-\d{2}|TODO\(verify\)|TODO\(owner:",
    re.IGNORECASE,
)
SECONDHAND = re.compile(r"secondhand|second-hand|third-party", re.IGNORECASE)
SEARCHED = re.compile(r"\bsearch(?:ed)?\b", re.IGNORECASE)

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z`*\"(\[])")
_LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")
_RUN_IN_LABEL = re.compile(r"^\*\*[^*]+[.:]\*\*\s*")  # "**Label.** text": the label introduces, it asserts nothing
_TABLE_DIVIDER = re.compile(r"^\|[\s|:-]+\|$")
_HEADING = re.compile(r"^#{1,6}\s")
_FENCE = re.compile(r"^\s*(```|~~~)")
_COMMENT = re.compile(r"^\s*#\s?(.*)$")

UNCITED = Outcome("violation", "Cite the owning source (title, owner, URL, and the date read where it may change), or mark it TODO(verify)")
UNOWNED = Outcome("violation", "Cite the party that owns the fact, or say the source is secondhand and mark it TODO(verify)")
UNSEARCHED = Outcome("violation", "An absence claim needs a cited search: what was searched, where and when, stated at that strength")


def statement_kind(sentence: str) -> ChoiceQuestion:
    """`guideline:sourcing-and-citation` § What Needs a Citation: only an external fact needs one."""
    return ChoiceQuestion(
        f"Consider this sentence from the added lines: «{sentence}». What kind of statement is it?",
        {
            "external_fact": {
                "covers": "A fact about the world outside this repository that could change or be wrong: a version, date, number, "
                "price, limit or current offering; a law, market or event; what a specific product includes, ships with or "
                "does by default; what a named party currently does, offers or allows; or a claim another party makes, "
                "quoted or reported.",
                "not_for": "What any practitioner of the field knows; the writer's own assessment.",
                "example": "Postgres 17 added incremental backups. The vendor says images are not production-ready.",
            },
            "general_knowledge": {
                "covers": "A fact any practitioner of its field knows, stated the same way by the field's standard references and "
                "depending on no version, date, number, price, limit or current offering: a word's meaning, a mathematical "
                "fact, a standard definition, what a well-known kind of technology is for.",
                "not_for": "Anything with a version, figure or date; what a specific product ships with or does by default.",
                "example": "Postgres supports recursive queries. Semantic versioning bumps the major version for incompatible changes.",
            },
            "own_claim": {
                "covers": "The writer's own assessment, comparison, judgment or recommendation, not attributed to another party.",
                "not_for": "A claim reported from another party; a plain fact.",
                "example": "This reviewer is the stronger one. Built for relationship queries at scale.",
            },
            "internal": "States something about this repository: its files, standards, decisions, tools, or the session's own work.",
            "instruction": "Tells the reader what to do, or defines a rule, term or procedure.",
            "other": "An example, a label, a question, or a fragment that asserts nothing.",
        },
    )


def owning_source(sentence: str) -> YesNoQuestion:
    """`guideline:sourcing-and-citation` § The Owning Source."""
    return YesNoQuestion(
        f"The sentence cites a source: «{sentence}». Is the cited source published by the party that controls the stated fact "
        "(for example, a vendor's own documentation about its own product)?",
        true="the source is the owner of the fact",
        false="the source is an aggregator, an article, a mirror or another party reporting the fact",
    )


def absence_claim(sentence: str) -> YesNoQuestion:
    """`guideline:sourcing-and-citation` § Absence Claims Need a Cited Search."""
    return YesNoQuestion(
        "Does this sentence claim that something outside this repository does not exist, is not published or is not "
        f"supported? «{sentence}»",
        true="it claims an absence in the outside world",
        false="it claims no absence, or only that this repository lacks something",
    )


def sentences(line: str) -> list[str]:
    """The sentences of one line of Markdown prose: a table row counts as one sentence; a heading, a divider or a fence none."""
    stripped = line.strip()
    if not stripped or _TABLE_DIVIDER.match(stripped) or _HEADING.match(stripped) or stripped.startswith(("```", "~~~", "<!--")):
        return []
    if stripped.startswith("|"):
        return [stripped]
    prose = _RUN_IN_LABEL.sub("", _LIST_MARKER.sub("", stripped))
    return [sentence.strip() for sentence in _SENTENCE_END.split(prose) if sentence.strip()]


def prose_line_numbers(text: str) -> frozenset[int]:
    """The 1-based numbers of lines in a Markdown file that are prose: after its front matter and outside fenced code."""
    lines = text.splitlines()
    first = 1
    if lines and lines[0].strip() == "---":
        closing = next((number for number, line in enumerate(lines[1:], start=2) if line.strip() == "---"), None)
        first = (closing or len(lines)) + 1
    prose: set[int] = set()
    in_fence = False
    for number, line in enumerate(lines, start=1):
        if number < first:
            continue
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            prose.add(number)
    return frozenset(prose)


def added_lines_outside_fences(added: Sequence[tuple[int, str]]) -> frozenset[int]:
    """Without the file's text (a fixture holds only its diff), the added lines outside the fences the added lines open."""
    outside: set[int] = set()
    in_fence = False
    for number, text in added:
        if _FENCE.match(text):
            in_fence = not in_fence
        elif not in_fence:
            outside.add(number)
    return frozenset(outside)


def added_prose(changed: ChangedFile) -> list[tuple[int, str]]:
    """Each added sentence of a Markdown file, with its line."""
    added = changed.change.added
    prose = prose_line_numbers(changed.after_text) if changed.after_text is not None else added_lines_outside_fences(added)
    return [(number, sentence) for number, text in added if number in prose for sentence in sentences(text)]


def added_comments(changed: ChangedFile) -> list[tuple[int, str]]:
    """Added comment lines of a YAML or TOML file; comments on consecutive lines are one, at its first line, since a
    sentence and its citation often span lines."""
    comments: list[tuple[int, str]] = []
    previous: int | None = None
    for number, text in changed.change.added:
        match = _COMMENT.match(text)
        if not match or not match.group(1).strip():
            continue
        if comments and previous is not None and number == previous + 1:
            comments[-1] = (comments[-1][0], f"{comments[-1][1]} {match.group(1).strip()}")
        else:
            comments.append((number, match.group(1).strip()))
        previous = number
    return comments


def reviewed_items(changed: ChangedFile) -> list[tuple[int, str]]:
    if changed.path.endswith(PROSE_SUFFIXES):
        return added_prose(changed)
    if changed.path.endswith(COMMENTED_SUFFIXES):
        return added_comments(changed)
    return []  # programming-language files and anything else are exempt


def probes_for(path: str, line: int, sentence: str) -> list[Probe]:
    where = Location(path, line)
    probes: list[Probe] = []
    cited = bool(CITED.search(sentence))
    if cited:
        if not SECONDHAND.search(sentence) and "TODO(" not in sentence:
            probes.append(Probe(SLUG, "owning source", where, sentence, owning_source(sentence), {"false": UNOWNED}))
    else:
        probes.append(Probe(SLUG, "cited or marked", where, sentence, statement_kind(sentence), {"external_fact": UNCITED}))
    if not SEARCHED.search(sentence):
        probes.append(Probe(SLUG, "absence claim", where, sentence, absence_claim(sentence), {"true": UNSEARCHED}))
    return probes


class ExternalClaimsGuardrail:
    slug = SLUG

    def plan(self, change_set: ChangeSet, context: GuardrailContext) -> GuardrailOutput:
        out = GuardrailOutput()
        for changed in covered_files(change_set, context):
            items = [(line, sentence) for line, sentence in reviewed_items(changed) if len(sentence.split()) >= MINIMUM_WORDS]
            if not items:
                continue
            probes = tuple(probe for line, sentence in items for probe in probes_for(changed.path, line, sentence))
            added = "\n".join(text for _, text in changed.change.added)
            state = {"file": changed.path, "added_lines": quoted(added, MAXIMUM_STATE_CHARACTERS)}
            out.subjects.append(Subject(f"{SLUG}:{changed.path}", state, probes))
        return out

    def conclude(self, answered: Sequence[AnsweredProbe], threshold: float, change_set: ChangeSet) -> GuardrailOutput:
        return conclude_each(answered, threshold)
