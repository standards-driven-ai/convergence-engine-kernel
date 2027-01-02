"""The questions the index answers: what governs a file, what cites it, what a change to it reaches, what it leads to,
and what is written about a topic. Composed over the store; no I/O of its own beyond the index connection.

Relation names carry meaning here and only here: the governance relations a document or kind may state, and the
relationships a later sealed record writes about an earlier one (the kernel's `RELATIONSHIP_FIELDS`).
"""

import fnmatch
import re
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from posixpath import basename, dirname

from convergence_engine_kernel.context_retrieval import store
from convergence_engine_kernel.context_retrieval.answers import Answer, Member, collect
from convergence_engine_kernel.context_retrieval.catalog import KindCatalog, KindEntry, ModuleDeclarer
from convergence_engine_kernel.context_retrieval.considerations import (
    EARLIER_PASS_FIELD,
    PRIOR_WORK_FIELD,
    Consideration,
    StatedConsideration,
    considerations,
)
from convergence_engine_kernel.context_retrieval.extraction import FRONT_MATTER_SECTION, UUID, citation_pattern, is_literal_needle
from convergence_engine_kernel.context_retrieval.stems import query_words, stem_variants
from convergence_engine_kernel.document_kinds import BACKS_SECTION_FIELD, DECLARATION_FILE, RELATIONSHIP_FIELDS
from convergence_engine_kernel.document_scopes import GOVERNING_KINDS
from convergence_engine_kernel.documents.overturn import ASSUMPTION_KIND, OVERTURNED_FIELD
from convergence_engine_kernel.standings import (
    Relationships,
    SealedRecord,
    SourceStanding,
    StandingReport,
    compute_standings,
    living_standing,
    part_standings,
    source_standing,
)
from convergence_engine_kernel.versions.change_records import front_matter_fields

# A document states what governs it (outbound), or a guardrail states what it enforces (inbound to the governed document).
GOVERNED_BY_RELATIONS = ("governed_by", "enforced_by")
GOVERNS_RELATIONS = ("enforces",)
MECHANISM_RELATION = "mechanism"
LATER_RELATIONS = RELATIONSHIP_FIELDS
DECISION_KIND = "decision"  # how a Decision is cited, as the index stores a document's kind
SOURCE_KIND = "source"  # how a source is cited, as the index stores a document's kind
FADED_SOURCES_OPTION = "--with-faded-sources"
INDEX_FILE_NAMES = frozenset({"registry.md", "README.md", "CLAUDE.md"})
DECLARATION_SECTION_SEPARATOR = " § "
TOPIC_DEPTH = 200
TOPIC_SEEDS = 10
TITLE_PHRASE_MINIMUM_WORDS = 3

STATED = "stated"
BY_KIND = "by kind"
NAMES_IT = "names it"
GOVERNS_TIERS = (
    (STATED, "Stated: typed governance relations, the kind's declared governance, and later records that changed them (certain)"),
    (BY_KIND, "By kind: the kind's declaration, definition and template (found by name)"),
    (NAMES_IT, "Names it: governing documents that cite it (a guess; read to confirm)"),
)
IN_FRONT_MATTER = "in front matter"
IN_BODY = "in the body"
CITES_TIERS = (
    (IN_FRONT_MATTER, "In front matter: a document it cites in a field, as a reference object, an ID or a UUID"),
    (IN_BODY, "In the body: a document it cites in its text, as an ID or a UUID, placed with the content it bears on"),
)
LINKED = "link"
LITERAL = "literal"
CITED_BY_TIERS = ((LINKED, "Cites it: a resolved citation, field, UUID or path"), (LITERAL, "Literal: holds its ID, UUID, path or title"))
REACH_TIERS = (
    ("governs", "Governed by it"),
    ("checks it", "Checks it"),
    ("later record", "Later records"),
    *CITED_BY_TIERS,
)
TOPIC_TIERS = (
    ("lexical", "Lexical: BM25 over sections"),
    ("literal", "Literal: holds an ID, UUID or quoted phrase from the query"),
    ("linked", "Linked: one link in or out of the best seeds"),
    (
        "consideration",
        "Consideration: the seeds' working-paper folders, their other passes and prior work (stated by a document, or inferred from names)",
    ),
    ("stems", "Stems: match only an inflection of a query word"),
)


class SubjectNotFound(LookupError):
    """No document, UUID or path in the index matches the subject."""


class StoppingRuleMissing(ValueError):
    """`trace` follows citations only as far as the caller says."""


class UnknownLinkField(ValueError):
    """`trace --follow` names a field no kind in force declares as a link."""


@dataclass
class Reader:
    """One open index and what every answer derives from it."""

    conn: sqlite3.Connection
    catalog: KindCatalog
    declared_by_module: Mapping[str, ModuleDeclarer] = field(default_factory=dict)  # each kind a selected standard module declares
    # What `standing` reads for many documents at once, filled by `prime`: each living document's backing Decisions, and
    # the label of each record that ended a sealed one.
    _backing: dict[int, list[bool]] = field(default_factory=dict)
    _labels: dict[str, str] = field(default_factory=dict)
    # Whether a usual answer keeps the sources that are not current (superseded or discarded), which it leaves out unless
    # asked, so a discarded reading never returns as guidance (artifact-types/registry.md § Source).
    faded_sources_shown: bool = False
    faded_left_out: set[str] = field(default_factory=set)  # the paths of faded sources left out of any answer so far
    # For a model-run check (--for-model-run-check): the workspace sources, left out of every answer, a subject named
    # included, since no model-run check reads one (artifact-types/registry.md § Source).
    withheld: frozenset[str] = frozenset()

    def prime(self, documents: Iterable[store.Document]) -> None:
        """Read what `standing` needs for every document at once (three queries), so naming many costs no query each."""
        documents = _unique(documents)
        wanted = [d for d in documents if d.status and d.file_id not in self._backing]
        if wanted:
            edges = store.outbound_many(self.conn, [d.file_id for d in wanted])
            targets = self.documents(edge.target for edge in edges if edge.target is not None)
            backing: dict[int, set[int]] = {d.file_id: set() for d in wanted}
            for edge in edges:
                if edge.target is not None and targets[edge.target].kind == DECISION_KIND:
                    backing[edge.source].add(edge.target)
            self._backing.update({file_id: [targets[t].ratified for t in found] for file_id, found in backing.items()})
        ended = {
            u
            for d in documents
            if d.sealed and d.document_uuid in self.standings
            for u in self.standings[d.document_uuid].ended_by
            if u not in self._labels
        }
        if ended:
            found = store.documents_by_uuids(self.conn, ended)
            self._labels.update({u: found[u][0].document_id or found[u][0].path if u in found else u for u in ended})

    @cached_property
    def standings(self) -> dict[str, StandingReport]:
        relationships: dict[str, dict[str, list[str]]] = {}
        ratified: dict[str, bool] = {}
        for document_uuid, is_ratified, relation, cited in store.sealed_relationships(self.conn, LATER_RELATIONS):
            ratified[document_uuid] = is_ratified
            relationships.setdefault(document_uuid, {})
            if relation:
                relationships[document_uuid].setdefault(relation, []).append(cited)
        return compute_standings(
            SealedRecord(u, ratified[u], Relationships(**{k: tuple(v) for k, v in relationships[u].items()})) for u in ratified
        )

    @cached_property
    def considerations(self) -> dict[str, Consideration]:
        return considerations(store.consideration_folders(self.conn), self.stated_considerations())

    def stated_considerations(self) -> list[StatedConsideration]:
        """What each document of a folder-document kind states: the folder it sits in, its earlier pass and its prior work."""
        kinds = sorted(self.catalog.folder_document_kinds)
        if not kinds:
            return []
        records = store.documents_where(self.conn, f"d.kind IN ({', '.join('?' for _ in kinds)})", kinds)
        stated = []
        for record in records:
            edges = [edge for edge in store.outbound(self.conn, record.file_id) if edge.target is not None]
            targets = self.documents(edge.target for edge in edges if edge.target is not None)

            def folder_of(target: store.Document) -> str:
                return dirname(target.path) if target.kind in self.catalog.folder_document_kinds else target.path

            earlier = [folder_of(targets[e.target]) for e in edges if e.relation == EARLIER_PASS_FIELD and e.target is not None]
            prior = tuple(folder_of(targets[e.target]) for e in edges if e.relation == PRIOR_WORK_FIELD and e.target is not None)
            stated.append(StatedConsideration(dirname(record.path), earlier[0] if earlier else None, prior))
        return stated

    @cached_property
    def overturned(self) -> frozenset[int]:
        """The files of Assumptions that carry an `overturned` mark, found by the link to the Change the mark names."""
        return store.files_with_relation(self.conn, OVERTURNED_FIELD)

    def standing(self, document: store.Document) -> str:
        """Where a document stands, with an Assumption's overturn beside it wherever it is listed; the mark changes no standing."""
        label = self._standing(document)
        if document.kind == ASSUMPTION_KIND and document.file_id in self.overturned:
            return f"{label}, overturned" if label else "overturned"
        return label

    def source_standing(self, document: store.Document) -> SourceStanding | None:
        """A source's standing, computed from the records in force that end it; None for any other document."""
        if document.kind != SOURCE_KIND or document.document_uuid not in self.standings:
            return None
        return source_standing(self.standings[document.document_uuid].standing)

    def faded(self, documents: Iterable[store.Document]) -> frozenset[str]:
        """The paths of the sources among `documents` that are not current; none when the caller asked to see them."""
        if self.faded_sources_shown:
            return frozenset()
        return frozenset(d.path for d in documents if self.source_standing(d) not in (None, SourceStanding.CURRENT))

    def without_withheld(self, paths: Iterable[str]) -> list[str]:
        """The paths, in order, without the workspace sources withheld from a model-run check."""
        return [path for path in paths if path not in self.withheld]

    def without_faded_sources(self, answer: Answer, kept: Iterable[str] = ()) -> Answer:
        """The answer without the sources that are not current, save those in `kept` (the subjects asked about), its coverage
        saying how many it left out and how to see them."""
        return self.without_faded_sources_many({0: answer}, kept)[0]

    def without_faded_sources_many[Key](self, answers: Mapping[Key, Answer], kept: Iterable[str] = ()) -> dict[Key, Answer]:
        """Each answer without its sources that are not current, as `without_faded_sources`, read in one query however many."""
        for answer in answers.values():
            withheld = {member.path for member in answer.members if member.path in self.withheld}
            if withheld:
                answer.members = [member for member in answer.members if member.path not in withheld]
                answer.coverage.append(withheld_sources_note(len(withheld)))
        if self.faded_sources_shown:
            return dict(answers)
        held = store.documents_by_paths(self.conn, {member.path for answer in answers.values() for member in answer.members})
        faded = self.faded(held.values()) - set(kept)
        for answer in answers.values():
            left_out = {member.path for member in answer.members if member.path in faded}
            if left_out:
                answer.members = [member for member in answer.members if member.path not in left_out]
                answer.coverage.append(faded_sources_note(len(left_out)))
                self.faded_left_out |= left_out
        return dict(answers)

    def _standing(self, document: store.Document) -> str:
        if document.sealed and document.document_uuid in self.standings:
            report = self.standings[document.document_uuid]
            ended = f" by {', '.join(self.label_uuid(u) for u in report.ended_by)}" if report.ended_by else ""
            if document.kind == SOURCE_KIND:
                return f"{source_standing(report.standing)}{ended}"
            pending = report.replacements_pending if document.kind == ASSUMPTION_KIND else ()
            waiting = f", replacement pending: {', '.join(self.label_uuid(u) for u in pending)}" if pending else ""
            return f"{report.standing}{ended}{waiting}"
        backing = self._backing.get(document.file_id)
        if document.status and backing is None:
            backing = self.backing_decisions_ratified(document)
        label = living_standing(document.status, backing or []) if document.status else ""
        consideration = self.considerations.get(document.consideration or "")
        if consideration and consideration.later:
            later = ", ".join(basename(folder) for folder in consideration.later)
            label = f"{label}, earlier pass of {later}" if label else f"earlier pass of {later}"
        return label

    def part_standings(self, root: Path, document: store.Document) -> dict[str, str]:
        """Each part of a living standard that names its own backing Decisions (`backs_section`), with its standing."""
        return self.part_standings_many(root, [document]).get(document.file_id, {})

    def part_standings_many(self, root: Path, documents: Iterable[store.Document]) -> dict[int, dict[str, str]]:
        """For each living standard, each part naming its own backing Decisions, with its standing: one query for all."""
        parts: dict[int, list[tuple[str, str]]] = {}
        for document in documents:
            if not document.status:
                continue
            fields = front_matter_fields((root / document.path).read_text(encoding="utf-8")) or {}
            for value in fields.values():
                for entry in value if isinstance(value, list) else [value]:
                    if (
                        isinstance(entry, dict)
                        and entry.get("document_kind") == DECISION_KIND
                        and isinstance(entry.get(BACKS_SECTION_FIELD), str)
                    ):
                        parts.setdefault(document.file_id, []).append((entry[BACKS_SECTION_FIELD], str(entry.get("document_uuid"))))
        held = store.documents_by_uuids(self.conn, {document_uuid for found in parts.values() for _, document_uuid in found})
        statuses = {document.file_id: document.status for document in documents}
        found_parts = {}
        for file_id, entries in parts.items():
            backing: dict[str, list[bool]] = {}
            for part, document_uuid in entries:
                backing.setdefault(part, []).append(document_uuid in held and held[document_uuid][0].ratified)
            found_parts[file_id] = part_standings(str(statuses[file_id]), backing)
        return found_parts

    def backing_decisions_ratified(self, document: store.Document) -> list[bool]:
        """Whether each Decision a living document names is ratified, by the links it holds to them."""
        targets = self.documents(edge.target for edge in store.outbound(self.conn, document.file_id) if edge.target is not None)
        return [target.ratified for target in targets.values() if target.kind == DECISION_KIND]

    def label_uuid(self, document_uuid: str) -> str:
        if document_uuid in self._labels:
            return self._labels[document_uuid]
        found = store.documents_where(self.conn, "d.document_uuid = ?", (document_uuid,))
        return found[0].document_id or found[0].path if found else document_uuid

    def by_path(self, path: str) -> store.Document | None:
        found = store.documents_where(self.conn, "f.path = ?", (path,))
        return found[0] if found else None

    def documents(self, file_ids: Iterable[int]) -> dict[int, store.Document]:
        return store.documents_by_ids(self.conn, file_ids)


def _section_in(spans: list[store.SectionSpan], hint: str | None) -> str | None:
    """The longest heading the written hint starts with, ending on a word boundary; None when none does."""
    if not hint:
        return None
    matches = [s.heading for s in spans if hint == s.heading or (hint.startswith(s.heading) and not hint[len(s.heading)].isalnum())]
    return max(matches, key=len) if matches else None


def resolved_section(reader: Reader, document: store.Document, hint: str | None) -> str | None:
    """The longest heading of the document the written hint starts with, ending on a word boundary; None when none does."""
    return _section_in(store.sections_of(reader.conn, document.file_id), hint) if hint else None


def label(document: store.Document) -> str:
    return document.document_id or document.path


def _cleaned(reference: str) -> str:
    reference = reference.strip().strip("`")
    return reference.partition(DECLARATION_SECTION_SEPARATOR)[0].strip()


def resolve_subjects(reader: Reader, references: Iterable[str]) -> dict[str, list[store.Document]]:
    """The documents each subject names: a path, a document ID, a former ID, a UUID, or a unique path ending. Six queries
    however many subjects, each form tried for all of them at once, and each subject takes the first form that names
    something."""
    conn = reader.conn
    wanted = {reference: _cleaned(reference) for reference in references}
    values = set(wanted.values())
    by_path = store.documents_by_paths(conn, values)
    by_id = store.documents_by_document_ids(conn, values)
    by_uuid = store.documents_by_uuids(conn, values)
    unnamed = {value for value in values if value not in by_path and value not in by_id and value not in by_uuid}
    former_paths = store.paths_of_former_ids(conn, unnamed)
    former_documents = store.documents_by_paths(conn, [path for paths in former_paths.values() for path in paths])
    by_former = {
        value: [former_documents[path] for path in paths if path in former_documents]
        for value, paths in former_paths.items()
        if any(path in former_documents for path in paths)
    }
    endings = store.documents_by_path_endings(conn, {value.lstrip("./") for value in unnamed - set(by_former)})
    found: dict[str, list[store.Document]] = {}
    for reference, value in wanted.items():
        if value in by_path:
            found[reference] = [by_path[value]]
        else:
            found[reference] = by_id.get(value) or by_uuid.get(value) or by_former.get(value) or []
            if not found[reference]:
                ending = endings.get(value.lstrip("./"), [])
                found[reference] = ending if len(ending) == 1 else []
    return found


def resolve_subject(reader: Reader, reference: str) -> list[store.Document]:
    """The documents a subject names: a path, a document ID, a former ID, a UUID, or a unique path ending."""
    return resolve_subjects(reader, [reference])[reference]


def require_subject(reader: Reader, reference: str) -> store.Document:
    found = resolve_subject(reader, reference)
    if not found:
        raise SubjectNotFound(f"no document, UUID or path in the index matches `{reference}`")
    return found[0]


def _by_source(edges: Iterable[store.Edge]) -> dict[int, list[store.Edge]]:
    grouped: dict[int, list[store.Edge]] = {}
    for edge in edges:
        grouped.setdefault(edge.source, []).append(edge)
    return grouped


def _by_target(edges: Iterable[store.Edge]) -> dict[int, list[store.Edge]]:
    grouped: dict[int, list[store.Edge]] = {}
    for edge in edges:
        if edge.target is not None:
            grouped.setdefault(edge.target, []).append(edge)
    return grouped


def _unique(documents: Iterable[store.Document]) -> list[store.Document]:
    return list({document.file_id: document for document in documents}.values())


# ---------- governs ----------


def later_documents_many(reader: Reader, documents: Iterable[store.Document]) -> dict[int, list[tuple[store.Document, str]]]:
    """For each document, the records that supersede, revise, extend, retire or carry forward it, followed to the end:
    one step of every chain at a time, two queries a step however many documents."""
    origins = _unique(documents)
    found: dict[int, list[tuple[store.Document, str]]] = {origin.file_id: [] for origin in origins}
    seen = {origin.file_id: {origin.file_id} for origin in origins}
    frontier = {origin.file_id: [origin] for origin in origins}
    while any(frontier.values()):
        current = _unique(document for documents_now in frontier.values() for document in documents_now)
        edges = [edge for edge in store.inbound_many(reader.conn, current) if edge.relation in LATER_RELATIONS]
        sources = reader.documents(edge.source for edge in edges)
        by_target = _by_target(edges)
        following: dict[int, list[store.Document]] = {}
        for origin, documents_now in frontier.items():
            for document in documents_now:
                for edge in by_target.get(document.file_id, []):
                    if edge.source in seen[origin]:
                        continue
                    seen[origin].add(edge.source)
                    later = sources[edge.source]
                    found[origin].append((later, f"{edge.relation} {label(document)}"))
                    following.setdefault(origin, []).append(later)
        frontier = following
    return found


def later_documents(reader: Reader, document: store.Document) -> list[tuple[store.Document, str]]:
    """Records that supersede, revise, extend, retire or carry forward the document, followed to the end."""
    return later_documents_many(reader, [document])[document.file_id]


@dataclass(frozen=True)
class KindGovernance:
    """What the document-kinds declaration says governs every document of one kind, and what it names that is not here."""

    members: list[Member]
    missing: list[str]
    governors: list[store.Document]


def kind_declared_governors_many(reader: Reader, kinds: Iterable[str]) -> dict[str, KindGovernance]:
    """For each kind (as cited), what its declaration says governs its documents: three queries for every kind at once."""
    entries = []
    for cited_as in sorted(set(kinds)):
        kind = reader.catalog.by_cited_as(cited_as)
        declarer = reader.declared_by_module.get(kind.name) if kind else None
        for item in kind.governed_by if kind else ():
            reference, _, section = item.partition(DECLARATION_SECTION_SEPARATOR)
            in_module = f"{declarer.directory}/{reference.strip()}" if declarer else None
            entries.append((cited_as, kind, item, reference, section, in_module))
    # A path a standard module's kind names is relative to that standard module; a document ID is found wherever it is held.
    module_documents = store.documents_by_paths(reader.conn, [entry[5] for entry in entries if entry[5]])
    resolved = resolve_subjects(reader, [entry[3] for entry in entries])
    found: dict[str, KindGovernance] = {cited_as: KindGovernance([], [], []) for cited_as in set(kinds)}
    for cited_as, kind, item, reference, section, in_module in entries:
        matched = ([module_documents[in_module]] if in_module and in_module in module_documents else []) or resolved[reference]
        governance = found[cited_as]
        if matched:
            name = kind.name if kind else ""
            governance.members.append(Member(matched[0].path, STATED, f"declared for every {name} ({DECLARATION_FILE})", section or None))
            governance.governors.append(matched[0])
        else:
            governance.missing.append(item)
    return found


def kind_declared_governors(reader: Reader, document: store.Document) -> tuple[list[Member], list[str]]:
    """What the document-kinds declaration says governs every document of the document's kind; and what it names that is not here."""
    if not document.kind:
        return [], []
    governance = kind_declared_governors_many(reader, [document.kind])[document.kind]
    return governance.members, governance.missing


def _kind_titles(name: str, cited_as: str) -> set[str]:
    return {name.replace("_", " ").lower(), cited_as.replace("-", " ").lower()}


def kind_members_many(reader: Reader, kinds: Iterable[str]) -> dict[str, list[Member]]:
    """For each kind (as cited): its declaration, its definition's section in an artifact-types file, and its template.
    Four queries for every kind at once."""
    conn = reader.conn
    wanted = [kind for cited_as in sorted(set(kinds)) if (kind := reader.catalog.by_cited_as(cited_as)) is not None]
    module_directories = {module.directory for module in reader.declared_by_module.values()}
    declarers = {kind.name: reader.declared_by_module.get(kind.name) for kind in wanted}
    module_declarations = store.documents_by_paths(conn, [d.declaration for d in declarers.values() if d is not None])
    own_declarations = [
        found
        for found in store.documents_where(conn, "f.path = ? OR f.path LIKE ?", (DECLARATION_FILE, f"%/{DECLARATION_FILE}"))
        if not any(found.path.startswith(f"{directory}/") for directory in module_directories)
    ]
    definitions = [
        (str(path), str(heading))
        for path, heading in conn.execute(
            "SELECT f.path, s.heading FROM sections s JOIN files f ON f.file_id = s.file_id "
            "WHERE f.path LIKE 'artifact-types/%' OR f.path LIKE '%/artifact-types/%'"
        )
    ]
    templates = store.documents_where(conn, "f.path LIKE 'templates/%' OR f.path LIKE '%/templates/%'")
    found: dict[str, list[Member]] = {cited_as: [] for cited_as in set(kinds)}
    for kind in wanted:
        declarer = declarers[kind.name]
        declarations = (
            ([module_declarations[declarer.declaration]] if declarer and declarer.declaration in module_declarations else [])
            if declarer is not None
            else own_declarations
        )
        members = [Member(document.path, BY_KIND, f"declares the {kind.name} kind's fields") for document in declarations]
        titles = _kind_titles(kind.name, kind.cited_as)
        for path, heading in definitions:
            words = heading.lower()
            if words in titles or any(words.startswith(f"{t} and ") or words.endswith(f" and {t}") for t in titles):
                members.append(Member(path, BY_KIND, f"defines the {kind.name} kind", heading))
        names = {kind.name, kind.cited_as, kind.name.replace("_", "-")}
        declared_template = f"{declarer.directory}/{kind.template}" if declarer is not None else kind.template
        for template in templates:
            if template.path == declared_template or basename(template.path).split(".", 1)[0] in names:
                members.append(Member(template.path, BY_KIND, f"the {kind.name} kind's template"))
        found[kind.cited_as] = members
    return found


def kind_members(reader: Reader, document: store.Document) -> list[Member]:
    """The kind's declaration, its definition's section in an artifact-types file, and its template."""
    return kind_members_many(reader, [document.kind])[document.kind] if document.kind else []


def governs_many(reader: Reader, documents: Iterable[store.Document]) -> dict[int, Answer]:
    """What governs each document, from set-based queries: their count grows with the longest chain of later records,
    never with the number of documents."""
    conn = reader.conn
    subjects = _unique(documents)
    outbound = _by_source(store.outbound_many(conn, [d.file_id for d in subjects]))
    inbound = _by_target(store.inbound_many(conn, subjects))
    targets = reader.documents(
        [e.target for edges in outbound.values() for e in edges if e.target is not None]
        + [e.source for edges in inbound.values() for e in edges]
    )
    sections = store.sections_of_many(conn, targets)
    kinds = {d.kind for d in subjects if d.kind}
    declared = kind_declared_governors_many(reader, kinds)
    by_kind = kind_members_many(reader, kinds)
    governors_of: dict[int, list[store.Document]] = {}
    for document in subjects:
        governors = [
            targets[e.target]
            for e in outbound.get(document.file_id, [])
            if e.relation in (*GOVERNED_BY_RELATIONS, MECHANISM_RELATION) and e.target is not None
        ]
        governors += [targets[e.source] for e in inbound.get(document.file_id, []) if e.relation in GOVERNS_RELATIONS]
        governors += declared[document.kind].governors if document.kind else []
        governors_of[document.file_id] = governors
    later = later_documents_many(reader, [*subjects, *(g for governors in governors_of.values() for g in governors)])
    coverage = _coverage_many(reader, subjects, outbound)
    answers = {}
    for document in subjects:
        members: list[Member] = []
        for edge in outbound.get(document.file_id, []):
            if edge.relation in (*GOVERNED_BY_RELATIONS, MECHANISM_RELATION) and edge.target is not None:
                target = targets[edge.target]
                section = _section_in(sections.get(target.file_id, []), edge.target_section)
                members.append(Member(target.path, STATED, f"{edge.relation}: {edge.raw}", section))
        for edge in inbound.get(document.file_id, []):
            if edge.relation in GOVERNS_RELATIONS:
                members.append(Member(targets[edge.source].path, STATED, f"its {edge.relation} names this"))
        governance = declared[document.kind] if document.kind else KindGovernance([], [], [])
        members += governance.members
        later_count = 0
        for governor in [document, *governors_of[document.file_id]]:
            for record, why in later[governor.file_id]:
                members.append(Member(record.path, STATED, why))
                later_count += 1
        members += by_kind.get(document.kind, []) if document.kind else []
        for edge in inbound.get(document.file_id, []):
            citing = targets[edge.source]
            if citing.kind in GOVERNING_KINDS and edge.relation not in GOVERNS_RELATIONS:
                members.append(Member(citing.path, NAMES_IT, f"a {citing.kind} that cites it ({edge.relation}, § {edge.section or 'top'})"))
        answer = Answer(
            f"What governs {label(document)} ({document.path})", GOVERNS_TIERS, collect(members, document.path), empty_tiers_shown=(STATED,)
        )
        governing = len(governors_of[document.file_id])
        answer.coverage = [
            f"Stated is complete over what the files state: {governing} governing relation(s) and the kind's declaration, "
            f"followed through {later_count} later record(s). By kind is found by name; Names it is a guess.",
            *([f"The kind's declaration names what is not in the index: {', '.join(governance.missing)}."] if governance.missing else []),
            *coverage[document.file_id],
        ]
        answers[document.file_id] = answer
    return answers


def governs(reader: Reader, document: store.Document) -> Answer:
    return governs_many(reader, [document])[document.file_id]


# ---------- cites, cited-by and reach ----------


def literal_needles(reader: Reader, document: store.Document, former_ids: Iterable[str] | None = None) -> list[tuple[str, str]]:
    needles = [("ID", document.document_id), ("UUID", document.document_uuid), ("path", document.path)]
    former = store.former_ids_of(reader.conn, document.path) if former_ids is None else former_ids
    needles += [("former ID", identifier) for identifier in former]
    return [(what, needle) for what, needle in needles if needle]


def title_phrase(title: str) -> str | None:
    """The title as a phrase to search for; None when it is too short to tell one file from another."""
    words = re.findall(r"\w+", title)
    return " ".join(words) if len(words) >= TITLE_PHRASE_MINIMUM_WORDS else None


def title_phrase_files(conn: sqlite3.Connection, title: str) -> set[int]:
    phrase = title_phrase(title)
    return store.phrase_files_many(conn, [phrase])[phrase] if phrase else set()


def cites_many(reader: Reader, documents: Iterable[store.Document]) -> dict[int, Answer]:
    """Every document that each document cites, in its front matter or in its body, with the section a citation names."""
    conn = reader.conn
    subjects = _unique(documents)
    outbound = _by_source(store.outbound_many(conn, [d.file_id for d in subjects]))
    targets = reader.documents(e.target for edges in outbound.values() for e in edges if e.target is not None)
    sections = store.sections_of_many(conn, targets)
    coverage = _coverage_many(reader, subjects, outbound)
    answers = {}
    for document in subjects:
        members = []
        for edge in outbound.get(document.file_id, []):
            target = targets.get(edge.target) if edge.target is not None else None
            if target is None or target.document_uuid is None or target.file_id == document.file_id:
                continue
            tier = IN_FRONT_MATTER if edge.section == FRONT_MATTER_SECTION else IN_BODY
            where = edge.relation if tier == IN_FRONT_MATTER else f"§ {edge.section or 'top'}"
            section = _section_in(sections.get(target.file_id, []), edge.target_section)
            members.append(Member(target.path, tier, f"{where}: {edge.raw}", section))
        answer = Answer(f"Documents {label(document)} ({document.path}) cites", CITES_TIERS, collect(members, document.path))
        answer.coverage = [
            "Complete over the citations that resolve to a document: every field, and every ID or UUID written in its text.",
            *coverage[document.file_id],
        ]
        answers[document.file_id] = answer
    return answers


def cites(reader: Reader, document: store.Document) -> Answer:
    """Every document the document cites, in its front matter or in its body, with the section a citation names."""
    return cites_many(reader, [document])[document.file_id]


def cited_by_many(reader: Reader, documents: Iterable[store.Document]) -> dict[int, Answer]:
    """Every file that cites each document, by link and by literal: one query per index for every needle at once."""
    conn = reader.conn
    subjects = _unique(documents)
    inbound = _by_target(store.inbound_many(conn, subjects))
    former = store.former_ids_of_paths(conn, [d.path for d in subjects])
    needles = {d.file_id: literal_needles(reader, d, former.get(d.path, [])) for d in subjects}
    literal = store.literal_files_many(conn, [n for found in needles.values() for _, n in found if is_literal_needle(n)])
    phrases = {d.file_id: phrase for d in subjects if (phrase := title_phrase(d.title))}
    by_phrase = store.phrase_files_many(conn, phrases.values())
    holders = reader.documents(
        [e.source for edges in inbound.values() for e in edges]
        + [i for files in literal.values() for i in files]
        + [i for files in by_phrase.values() for i in files]
    )
    outbound = _by_source(store.outbound_many(conn, [d.file_id for d in subjects]))
    coverage = _coverage_many(reader, subjects, outbound)
    answers = {}
    for document in subjects:
        members = [
            Member(holders[e.source].path, LINKED, f"{e.relation} in § {e.section or 'top'}", None)
            for e in inbound.get(document.file_id, [])
        ]
        approximate = []
        literal_hits: dict[int, list[str]] = {}
        for what, needle in needles[document.file_id]:
            if not is_literal_needle(needle):
                approximate.append(what)
                continue
            for file_id in sorted(literal[needle]):
                literal_hits.setdefault(file_id, []).append(f"holds the {what}")
        phrase = phrases.get(document.file_id)
        for file_id in sorted(by_phrase.get(phrase, set()) if phrase else set()):
            literal_hits.setdefault(file_id, []).append("holds the title (phrase search)")
        members += [
            Member(holders[file_id].path, LITERAL, ", ".join(reasons)) for file_id, reasons in literal_hits.items() if file_id in holders
        ]
        answer = Answer(f"Files that cite {label(document)} ({document.path})", CITED_BY_TIERS, collect(members, document.path))
        exact = "ID, UUID and path" if not approximate else f"ID, UUID and path, except the {', '.join(approximate)}"
        answer.coverage = [
            f"Complete: holds every file a `grep -F` for its {exact} finds, by construction (an index of literal tokens), "
            "and every resolved link to it; the title is matched as a phrase, ignoring case and punctuation.",
            *coverage[document.file_id],
        ]
        answers[document.file_id] = answer
    return answers


def cited_by(reader: Reader, document: store.Document) -> Answer:
    return cited_by_many(reader, [document])[document.file_id]


def cited_by_ids(reader: Reader, cited_ids: Iterable[str]) -> dict[str, Answer]:
    """For IDs no file declares: the links that name each, and every file holding it, in two queries for them all."""
    conn = reader.conn
    wanted = sorted(set(cited_ids))
    edges = store.links_naming_many(conn, wanted)
    literal = store.literal_files_many(conn, wanted)
    holders = reader.documents([e.source for e in edges] + [i for files in literal.values() for i in files])
    coverage = index_coverage(conn)
    answers = {}
    for cited_id in wanted:
        members = [
            Member(holders[e.source].path, LINKED, f"{e.relation} in § {e.section or 'top'} (unresolved)")
            for e in edges
            if e.cited_id == cited_id
        ]
        members += [Member(holders[i].path, LITERAL, "holds the ID") for i in sorted(literal[cited_id]) if i in holders]
        answer = Answer(f"Files that cite {cited_id}: no file declares this ID", CITED_BY_TIERS, collect(members))
        answer.coverage = ["Complete: every link naming the ID and every file a `grep -F` for it finds.", coverage]
        answers[cited_id] = answer
    return answers


def cited_by_id(reader: Reader, cited_id: str) -> Answer:
    """For an ID no file declares: the links that name it, and every file holding it."""
    return cited_by_ids(reader, [cited_id])[cited_id]


def documents_of_kinds_governed_by_many(reader: Reader, documents: Iterable[store.Document]) -> dict[int, list[Member]]:
    """For each document, every document of each kind whose declaration names it as governing it: two queries in all."""
    subjects = {document.file_id for document in documents}
    entries = [
        (kind, item.partition(DECLARATION_SECTION_SEPARATOR)[0].strip()) for kind in reader.catalog.kinds for item in kind.governed_by
    ]
    resolved = resolve_subjects(reader, [reference for _, reference in entries])
    governed: dict[int, list[KindEntry]] = {}
    for kind, reference in entries:
        for found in resolved[reference]:
            if found.file_id in subjects and kind not in governed.setdefault(found.file_id, []):
                governed[found.file_id].append(kind)
    wanted = sorted({kind.cited_as for kinds in governed.values() for kind in kinds})
    records: dict[str, list[store.Document]] = {}
    for record in store.documents_where(reader.conn, f"d.kind {store.IN_SET}", (store.json_set(wanted),)) if wanted else []:
        records.setdefault(str(record.kind), []).append(record)
    return {
        file_id: [
            Member(record.path, "governs", f"governs every {kind.name} ({DECLARATION_FILE})")
            for kind in governed.get(file_id, [])
            for record in records.get(kind.cited_as, [])
        ]
        for file_id in subjects
    }


def documents_of_kinds_governed_by(reader: Reader, document: store.Document) -> list[Member]:
    """Every document of each kind whose declaration names the document as governing it."""
    return documents_of_kinds_governed_by_many(reader, [document])[document.file_id]


def reach_many(reader: Reader, documents: Iterable[store.Document]) -> dict[int, Answer]:
    conn = reader.conn
    subjects = _unique(documents)
    inbound = _by_target(store.inbound_many(conn, subjects))
    outbound = _by_source(store.outbound_many(conn, [d.file_id for d in subjects]))
    found = reader.documents(
        [e.source for edges in inbound.values() for e in edges]
        + [e.target for edges in outbound.values() for e in edges if e.target is not None]
    )
    governed_kinds = documents_of_kinds_governed_by_many(reader, subjects)
    later = later_documents_many(reader, subjects)
    citing = cited_by_many(reader, subjects)
    answers = {}
    for document in subjects:
        into, out = inbound.get(document.file_id, []), outbound.get(document.file_id, [])
        members = [
            Member(found[e.source].path, "governs", f"names it in {e.relation}") for e in into if e.relation in GOVERNED_BY_RELATIONS
        ]
        members += [
            Member(found[e.target].path, "governs", "it enforces this" if e.relation in GOVERNS_RELATIONS else "its mechanism")
            for e in out
            if e.target is not None and e.relation in (*GOVERNS_RELATIONS, MECHANISM_RELATION)
        ]
        members += governed_kinds[document.file_id]
        members += [Member(found[e.source].path, "checks it", e.relation) for e in into if e.relation in GOVERNS_RELATIONS]
        members += [
            Member(found[e.target].path, "checks it", e.relation) for e in out if e.target is not None and e.relation == "enforced_by"
        ]
        members += [Member(record.path, "later record", why) for record, why in later[document.file_id]]
        cited = citing[document.file_id]
        answer = Answer(
            f"What a change to {label(document)} ({document.path}) may reach", REACH_TIERS, collect(members + cited.members, document.path)
        )
        answer.coverage = [
            "Complete over the stated relations, the kinds' declared governance and every file that cites it.",
            *cited.coverage,
        ]
        answers[document.file_id] = answer
    return answers


def reach(reader: Reader, document: store.Document) -> Answer:
    return reach_many(reader, [document])[document.file_id]


# ---------- trace ----------


def require_link_fields(reader: Reader, fields: Iterable[str]) -> None:
    """Refuse a field no kind in force declares as a link."""
    unknown = sorted(set(fields) - reader.catalog.followable_fields)
    if unknown:
        names = ", ".join(unknown)
        raise UnknownLinkField(f"no kind in force declares a link field named {names}; `show <subject>` lists a document's links")


@dataclass
class _Walk:
    """One subject's trace in progress."""

    origin: store.Document
    seen: set[int]
    frontier: list[store.Document]
    members: list[Member] = field(default_factory=list)
    outside: set[int] = field(default_factory=set)
    held: list[str] = field(default_factory=list)
    level: int = 0


def trace_many(
    reader: Reader,
    documents: Iterable[store.Document],
    depth: int | None,
    within: tuple[str, ...],
    through_indexes: bool = False,
    follow: tuple[str, ...] = (),
) -> dict[int, Answer]:
    """Every file reachable from each document by following citations outward, as far as the caller's stopping rule
    allows: one step of every walk at a time, two queries a step however many documents. `follow` keeps only the links
    held in those typed fields, such as an endpoint specification's `serves_screens`, followed to their end."""
    if depth is None and not within and not follow:
        raise StoppingRuleMissing("trace needs a stopping rule: --depth N, --within GLOB, --follow FIELD, or a combination")
    require_link_fields(reader, follow)
    walks = [_Walk(origin, {origin.file_id}, [origin]) for origin in _unique(documents)]
    while True:
        active = [walk for walk in walks if walk.frontier and (depth is None or walk.level < depth)]
        if not active:
            break
        expanding: dict[int, list[store.Document]] = {}
        for walk in active:
            walk.level += 1
            for current in walk.frontier:
                if current is not walk.origin and not through_indexes and basename(current.path) in INDEX_FILE_NAMES:
                    walk.held.append(current.path)
                else:
                    expanding.setdefault(id(walk), []).append(current)
        edges = [
            edge
            for edge in store.outbound_many(reader.conn, [d.file_id for docs in expanding.values() for d in docs])
            if edge.target is not None and (not follow or edge.relation in follow)
        ]
        targets = reader.documents(edge.target for edge in edges if edge.target is not None)
        by_source = _by_source(edges)
        for walk in active:
            following = []
            for current in expanding.get(id(walk), []):
                for edge in by_source.get(current.file_id, []):
                    if edge.target is None or edge.target in walk.seen:
                        continue
                    target = targets[edge.target]
                    if within and not any(fnmatch.fnmatch(target.path, pattern) for pattern in within):
                        walk.outside.add(edge.target)
                        continue
                    walk.seen.add(edge.target)
                    walk.members.append(Member(target.path, f"depth {walk.level}", f"{edge.relation} from {label(current)}"))
                    following.append(target)
            walk.frontier = following
    living = living_members(reader, [member for walk in walks for member in walk.members]) if follow else []
    coverage = _coverage_many(reader, [walk.origin for walk in walks])
    answers = {}
    for walk in walks:
        document = walk.origin
        tiers = tuple((f"depth {n}", f"Depth {n}") for n in range(1, walk.level + 1))
        followed = f"its {', '.join(follow)} links" if follow else "citations"
        answer = Answer(f"Reachable from {label(document)} ({document.path}) by following {followed} outward", tiers, walk.members)
        rule = " and ".join(
            filter(
                None,
                [
                    f"depth {depth}" if depth is not None else "",
                    f"within {', '.join(within)}" if within else "",
                    f"following only {', '.join(follow)}" if follow else "",
                ],
            )
        )
        answer.coverage = [f"Complete within the stopping rule ({rule}): {len(walk.members)} file(s)."]
        if walk.frontier and depth is not None:
            answer.coverage.append(
                f"Stopped at depth {depth} with {len(walk.frontier)} file(s) not followed further; raise --depth to follow them."
            )
        if walk.outside:
            answer.coverage.append(f"Not followed: {len(walk.outside)} cited file(s) outside --within.")
        if walk.held:
            answer.coverage.append(
                f"Index files listed but not followed ({len(walk.held)}): {', '.join(walk.held)}; add --through-indexes to follow them."
            )
        reached_living = [path for path in living if path in {member.path for member in walk.members}]
        if reached_living:
            answer.coverage.append(
                f"Living documents reached ({len(reached_living)}): their text may have changed since it was cited; "
                f"`since-cited <document> --field <field>` on the document citing one gives the cited text, the current text, the diff "
                "and the Changes between."
            )
        answer.coverage += coverage[document.file_id]
        answers[document.file_id] = answer
    return answers


def trace(
    reader: Reader,
    document: store.Document,
    depth: int | None,
    within: tuple[str, ...],
    through_indexes: bool = False,
    follow: tuple[str, ...] = (),
) -> Answer:
    """Every file reachable by following citations outward, as far as the caller's stopping rule allows."""
    return trace_many(reader, [document], depth, within, through_indexes, follow)[document.file_id]


def living_members(reader: Reader, members: list[Member]) -> list[str]:
    """The paths of the members whose kind is living: edited in place, so a citation of one names a version."""
    documents = store.documents_by_paths(reader.conn, [member.path for member in members])
    living = []
    for member in members:
        found = documents.get(member.path)
        kind = reader.catalog.by_cited_as(found.kind) if found and found.kind else None
        if kind is not None and kind.living and member.path not in living:
            living.append(member.path)
    return living


# ---------- topic and find ----------


@dataclass(frozen=True)
class TopicSet:
    answer: Answer
    ranked: list[store.SearchHit]
    words: list[str]


def query_literals(reader: Reader, query: str) -> list[str]:
    ids = [f"{m.group(1)}:{m.group(2)}" for m in citation_pattern(reader.catalog.cited_as).finditer(query)]
    quoted = [a or b for a, b in re.findall(r"\"([^\"]{3,})\"|'([^']{3,})'", query)]
    return ids + UUID.findall(query) + quoted


def topic(reader: Reader, query: str, depth: int = TOPIC_DEPTH, seeds: int = TOPIC_SEEDS, deeper_siblings: bool = False) -> TopicSet:
    conn = reader.conn
    words = query_words(query)
    ranked = store.search(conn, words)
    documents = reader.documents(hit.file_id for hit in ranked[: max(depth, seeds)])
    members = [
        Member(documents[hit.file_id].path, "lexical", f"BM25 rank {rank}" + (f", § {hit.heading}" if hit.heading else ""))
        for rank, hit in enumerate(ranked[:depth], start=1)
    ]
    for literal in query_literals(reader, query):
        files = store.literal_files(conn, literal) if is_literal_needle(literal) else {h.file_id for h in store.search(conn, [literal])}
        members += [Member(found.path, "literal", f"holds {literal}") for found in reader.documents(files).values()]
    seed_documents = [documents[hit.file_id] for hit in ranked[:seeds]]
    for seed in seed_documents:
        outbound = [e for e in store.outbound(conn, seed.file_id) if e.target is not None]
        inbound = store.inbound(conn, seed)
        found = reader.documents([e.target for e in outbound if e.target is not None] + [e.source for e in inbound])
        members += [
            Member(found[e.target].path, "linked", f"{label(seed)} cites it ({e.relation})") for e in outbound if e.target is not None
        ]
        members += [Member(found[e.source].path, "linked", f"cites {label(seed)} ({e.relation})") for e in inbound]
    deeper = 0
    for seed in seed_documents:
        consideration = reader.considerations.get(seed.consideration or "")
        if consideration is None:
            continue
        how = "stated by its document" if consideration.stated else "inferred from folder names"
        related = [
            (consideration.folder, "same consideration"),
            *((f, "another pass") for f in (*consideration.earlier, *consideration.later)),
        ]
        for folder, relation in [*related, *((f, "prior work") for f in consideration.prior)]:
            if folder in reader.considerations or folder == consideration.folder:
                relation = f"{relation}, {how}"
            else:
                members.append(Member(folder, "consideration", f"prior work of {seed.path}, {how}"))
                continue
            for sibling in store.documents_where(conn, "d.consideration = ?", (folder,)):
                top_level = "/" not in sibling.path[len(folder) + 1 :]
                if top_level or deeper_siblings:
                    members.append(Member(sibling.path, "consideration", f"{relation} as {seed.path}"))
                else:
                    deeper += 1
    variants = stem_variants(words)
    stemmed = store.search(conn, variants)
    stem_documents = reader.documents(hit.file_id for hit in stemmed)
    members += [Member(stem_documents[hit.file_id].path, "stems", "matches an inflection of a query word") for hit in stemmed]
    answer = Answer(f"Topic: {query}", TOPIC_TIERS, collect(members))
    answer.notes = [f"Search words: {' '.join(words) or '(none)'}" + (f"; inflections: {' '.join(variants)}" if variants else "")]
    below = max(len(ranked) - depth, 0)
    answer.coverage = [
        "A candidate set for a topic, not a complete answer: read the files that bear on the work, and say what you did not read.",
        f"{len(ranked)} file(s) hold a search word; the best {min(depth, len(ranked))} are listed as lexical"
        + (f", and {below} below rank {depth} are not listed: add --depth {len(ranked)} to list them." if below else "."),
        *([f"{deeper} file(s) in subfolders of the seeds' considerations are not listed: add --deeper-siblings."] if deeper else []),
        index_coverage(conn),
    ]
    return TopicSet(answer, ranked, words)


def find(reader: Reader, query: str) -> list[tuple[store.Document, store.SearchHit]]:
    """Every file holding a query word, best first."""
    words = query_words(query)
    ranked = store.search(reader.conn, words)
    documents = reader.documents(hit.file_id for hit in ranked)
    return [(documents[hit.file_id], hit) for hit in ranked]


def faded_sources_note(count: int) -> str:
    """What an answer says of the sources it left out because they are not current."""
    return (
        f"Left out {count} source(s) that are not current (superseded by a later source, or discarded by a record in force); "
        f"{FADED_SOURCES_OPTION} gives them."
    )


def withheld_sources_note(count: int) -> str:
    """What an answer for a model-run check says of the workspace sources it left out."""
    return f"Left out {count} workspace source(s): no model-run check reads one (artifact-types/registry.md § Source)."


# ---------- coverage ----------


def index_coverage(conn: sqlite3.Connection) -> str:
    skipped = store.skipped_files(conn)
    reasons: dict[str, int] = {}
    for _, reason in skipped:
        reasons[reason] = reasons.get(reason, 0) + 1
    not_read = ", ".join(f"{count} {reason}" for reason, count in sorted(reasons.items())) or "none"
    unresolved = store.unresolved_count(conn)
    read = store.file_count(conn)
    return f"Index: {read} text file(s) read; not read: {not_read}; {unresolved} document citation(s) in the repository name no document."


def _coverage_many(
    reader: Reader, documents: list[store.Document], outbound: dict[int, list[store.Edge]] | None = None
) -> dict[int, list[str]]:
    """Each subject's unresolved document citations, and the index's coverage, from one read of their links."""
    edges = outbound if outbound is not None else _by_source(store.outbound_many(reader.conn, [d.file_id for d in documents]))
    index = index_coverage(reader.conn)
    found = {}
    for document in documents:
        unresolved = sorted({e.raw for e in edges.get(document.file_id, []) if e.target is None and e.cited_id is not None})
        line = f"Unresolved document citations in the subject: {len(unresolved)}" + (f" ({', '.join(unresolved)})." if unresolved else ".")
        found[document.file_id] = [line, index]
    return found


def subject_coverage_many(reader: Reader, documents: Iterable[store.Document]) -> dict[int, list[str]]:
    return _coverage_many(reader, _unique(documents))


def subject_coverage(reader: Reader, document: store.Document) -> list[str]:
    return _coverage_many(reader, [document])[document.file_id]
