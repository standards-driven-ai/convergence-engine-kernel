"""The questions the index answers: what governs a file, what cites it, what a change to it reaches, what it leads to,
and what is written about a topic. Composed over the store; no I/O of its own beyond the index connection.

Relation names carry meaning here and only here: the governance relations a record or kind may state, and the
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
from convergence_engine_kernel.context_retrieval.catalog import KindCatalog, ModuleDeclarer
from convergence_engine_kernel.context_retrieval.considerations import (
    EARLIER_PASS_FIELD,
    PRIOR_WORK_FIELD,
    Consideration,
    StatedConsideration,
    considerations,
)
from convergence_engine_kernel.context_retrieval.extraction import FRONT_MATTER_SECTION, UUID, citation_pattern, is_literal_needle
from convergence_engine_kernel.context_retrieval.stems import query_words, stem_variants
from convergence_engine_kernel.record_kinds import BACKS_SECTION_FIELD, DECLARATION_FILE, RELATIONSHIP_FIELDS
from convergence_engine_kernel.standings import (
    Relationships,
    SealedRecord,
    StandingReport,
    compute_standings,
    living_standing,
    part_standings,
)
from convergence_engine_kernel.versions.change_records import front_matter_fields

# A record states what governs it (outbound), or a guardrail states what it enforces (inbound to the governed record).
GOVERNED_BY_RELATIONS = ("governed_by", "enforced_by")
GOVERNS_RELATIONS = ("enforces",)
MECHANISM_RELATION = "mechanism"
LATER_RELATIONS = RELATIONSHIP_FIELDS
DECISION_KIND = "decision"  # how a Decision is cited, as the index stores a record's kind
GOVERNING_KINDS = frozenset({"decision", "guardrail", "guideline", "pattern", "checklist", "registry", "procedure", "rule", "principle"})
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
    (NAMES_IT, "Names it: governing records that cite it (a guess; read to confirm)"),
)
IN_FRONT_MATTER = "in front matter"
IN_BODY = "in the body"
CITES_TIERS = (
    (IN_FRONT_MATTER, "In front matter: a record it cites in a field, as a reference object, an ID or a UUID"),
    (IN_BODY, "In the body: a record it cites in its text, as an ID or a UUID, placed with the content it bears on"),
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
        "Consideration: the seeds' working-paper folders, their other passes and prior work (stated by a record, or inferred from names)",
    ),
    ("stems", "Stems: match only an inflection of a query word"),
)


class SubjectNotFound(LookupError):
    """No record, UUID or path in the index matches the subject."""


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

    @cached_property
    def standings(self) -> dict[str, StandingReport]:
        relationships: dict[str, dict[str, list[str]]] = {}
        ratified: dict[str, bool] = {}
        for record_uuid, is_ratified, relation, cited in store.sealed_relationships(self.conn, LATER_RELATIONS):
            ratified[record_uuid] = is_ratified
            relationships.setdefault(record_uuid, {})
            if relation:
                relationships[record_uuid].setdefault(relation, []).append(cited)
        return compute_standings(
            SealedRecord(u, ratified[u], Relationships(**{k: tuple(v) for k, v in relationships[u].items()})) for u in ratified
        )

    @cached_property
    def considerations(self) -> dict[str, Consideration]:
        return considerations(store.consideration_folders(self.conn), self.stated_considerations())

    def stated_considerations(self) -> list[StatedConsideration]:
        """What each record of a folder-record kind states: the folder it sits in, its earlier pass and its prior work."""
        kinds = sorted(self.catalog.folder_record_kinds)
        if not kinds:
            return []
        records = store.documents_where(self.conn, f"d.kind IN ({', '.join('?' for _ in kinds)})", kinds)
        stated = []
        for record in records:
            edges = [edge for edge in store.outbound(self.conn, record.file_id) if edge.target is not None]
            targets = self.documents(edge.target for edge in edges if edge.target is not None)

            def folder_of(target: store.Document) -> str:
                return dirname(target.path) if target.kind in self.catalog.folder_record_kinds else target.path

            earlier = [folder_of(targets[e.target]) for e in edges if e.relation == EARLIER_PASS_FIELD and e.target is not None]
            prior = tuple(folder_of(targets[e.target]) for e in edges if e.relation == PRIOR_WORK_FIELD and e.target is not None)
            stated.append(StatedConsideration(dirname(record.path), earlier[0] if earlier else None, prior))
        return stated

    def standing(self, document: store.Document) -> str:
        if document.sealed and document.record_uuid in self.standings:
            report = self.standings[document.record_uuid]
            ended = f" by {', '.join(self.label_uuid(u) for u in report.ended_by)}" if report.ended_by else ""
            return f"{report.standing}{ended}"
        label = living_standing(document.status, self.backing_decisions_ratified(document)) if document.status else ""
        consideration = self.considerations.get(document.consideration or "")
        if consideration and consideration.later:
            later = ", ".join(basename(folder) for folder in consideration.later)
            label = f"{label}, earlier pass of {later}" if label else f"earlier pass of {later}"
        return label

    def part_standings(self, root: Path, document: store.Document) -> dict[str, str]:
        """Each part of a living standard that names its own backing Decisions (`backs_section`), with its standing."""
        if not document.status:
            return {}
        fields = front_matter_fields((root / document.path).read_text(encoding="utf-8")) or {}
        backing: dict[str, list[bool]] = {}
        for value in fields.values():
            for entry in value if isinstance(value, list) else [value]:
                if (
                    isinstance(entry, dict)
                    and entry.get("record_kind") == DECISION_KIND
                    and isinstance(entry.get(BACKS_SECTION_FIELD), str)
                ):
                    found = store.documents_where(self.conn, "d.record_uuid = ?", (str(entry.get("record_uuid")),))
                    backing.setdefault(entry[BACKS_SECTION_FIELD], []).append(bool(found) and found[0].ratified)
        return part_standings(document.status, backing)

    def backing_decisions_ratified(self, document: store.Document) -> list[bool]:
        """Whether each Decision a living record names is ratified, by the links it holds to them."""
        targets = self.documents(edge.target for edge in store.outbound(self.conn, document.file_id) if edge.target is not None)
        return [target.ratified for target in targets.values() if target.kind == DECISION_KIND]

    def label_uuid(self, record_uuid: str) -> str:
        found = store.documents_where(self.conn, "d.record_uuid = ?", (record_uuid,))
        return found[0].record_id or found[0].path if found else record_uuid

    def by_path(self, path: str) -> store.Document | None:
        found = store.documents_where(self.conn, "f.path = ?", (path,))
        return found[0] if found else None

    def documents(self, file_ids: Iterable[int]) -> dict[int, store.Document]:
        return store.documents_by_ids(self.conn, file_ids)


def resolved_section(reader: Reader, document: store.Document, hint: str | None) -> str | None:
    """The longest heading of the document the written hint starts with, ending on a word boundary; None when none does."""
    if not hint:
        return None
    headings = [s.heading for s in store.sections_of(reader.conn, document.file_id)]
    matches = [h for h in headings if hint == h or (hint.startswith(h) and not hint[len(h)].isalnum())]
    return max(matches, key=len) if matches else None


def label(document: store.Document) -> str:
    return document.record_id or document.path


def resolve_subject(reader: Reader, reference: str) -> list[store.Document]:
    """The documents a subject names: a path, a record ID, a former ID, a UUID, or a unique path ending."""
    reference = reference.strip().strip("`")
    reference, _, _ = reference.partition(DECLARATION_SECTION_SEPARATOR)
    reference = reference.strip()
    conn = reader.conn
    for condition in ("f.path = ?", "d.record_id = ?", "d.record_uuid = ?"):
        found = store.documents_where(conn, condition, (reference,))
        if found:
            return found
    former = [document for path in store.paths_of_former_id(conn, reference) if (document := reader.by_path(path))]
    if former:
        return former
    suffix = store.documents_where(
        conn, "f.path LIKE ? ESCAPE '\\'", ("%/" + reference.lstrip("./").replace("%", "\\%").replace("_", "\\_"),)
    )
    return suffix if len(suffix) == 1 else []


def require_subject(reader: Reader, reference: str) -> store.Document:
    found = resolve_subject(reader, reference)
    if not found:
        raise SubjectNotFound(f"no record, UUID or path in the index matches `{reference}`")
    return found[0]


# ---------- governs ----------


def later_records(reader: Reader, document: store.Document) -> list[tuple[store.Document, str]]:
    """Records that supersede, revise, extend, retire or carry forward the document, followed to the end."""
    found: list[tuple[store.Document, str]] = []
    seen = {document.file_id}
    frontier = [document]
    while frontier:
        current = frontier.pop(0)
        edges = [edge for edge in store.inbound(reader.conn, current) if edge.relation in LATER_RELATIONS and edge.source not in seen]
        sources = reader.documents(edge.source for edge in edges)
        for edge in edges:
            if edge.source in seen:
                continue
            seen.add(edge.source)
            later = sources[edge.source]
            found.append((later, f"{edge.relation} {label(current)}"))
            frontier.append(later)
    return found


def kind_declared_governors(reader: Reader, document: store.Document) -> tuple[list[Member], list[str]]:
    """What the record-kinds declaration says governs every record of the document's kind; and what it names that is not here."""
    kind = reader.catalog.by_cited_as(document.kind) if document.kind else None
    members, missing = [], []
    declarer = reader.declared_by_module.get(kind.name) if kind else None
    for item in kind.governed_by if kind else ():
        reference, _, section = item.partition(DECLARATION_SECTION_SEPARATOR)
        # A path a standard module's kind names is relative to that standard module; a record ID is found wherever it is held.
        in_module = store.documents_where(reader.conn, "f.path = ?", (f"{declarer.directory}/{reference.strip()}",)) if declarer else []
        found = in_module or resolve_subject(reader, reference)
        if found:
            members.append(
                Member(found[0].path, STATED, f"declared for every {kind.name if kind else ''} ({DECLARATION_FILE})", section or None)
            )
        else:
            missing.append(item)
    return members, missing


def _kind_titles(name: str, cited_as: str) -> set[str]:
    return {name.replace("_", " ").lower(), cited_as.replace("-", " ").lower()}


def kind_members(reader: Reader, document: store.Document) -> list[Member]:
    """The kind's declaration, its definition's section in an artifact-types file, and its template."""
    kind = reader.catalog.by_cited_as(document.kind) if document.kind else None
    if kind is None:
        return []
    titles = _kind_titles(kind.name, kind.cited_as)
    declarer = reader.declared_by_module.get(kind.name)
    module_directories = {module.directory for module in reader.declared_by_module.values()}
    if declarer is not None:
        declarations = store.documents_where(reader.conn, "f.path = ?", (declarer.declaration,))
    else:
        declarations = [
            found
            for found in store.documents_where(reader.conn, "f.path = ? OR f.path LIKE ?", (DECLARATION_FILE, f"%/{DECLARATION_FILE}"))
            if not any(found.path.startswith(f"{directory}/") for directory in module_directories)
        ]
    members = [Member(found.path, BY_KIND, f"declares the {kind.name} kind's fields") for found in declarations]
    rows = reader.conn.execute(
        "SELECT f.path, s.heading FROM sections s JOIN files f ON f.file_id = s.file_id "
        "WHERE f.path LIKE 'artifact-types/%' OR f.path LIKE '%/artifact-types/%'"
    )
    for path, heading in rows:
        words = str(heading).lower()
        if words in titles or any(words.startswith(f"{t} and ") or words.endswith(f" and {t}") for t in titles):
            members.append(Member(str(path), BY_KIND, f"defines the {kind.name} kind", str(heading)))
    names = {kind.name, kind.cited_as, kind.name.replace("_", "-")}
    for template in store.documents_where(reader.conn, "f.path LIKE 'templates/%' OR f.path LIKE '%/templates/%'"):
        declared_template = f"{declarer.directory}/{kind.template}" if declarer is not None else kind.template
        if template.path == declared_template or basename(template.path).split(".", 1)[0] in names:
            members.append(Member(template.path, BY_KIND, f"the {kind.name} kind's template"))
    return members


def governs(reader: Reader, document: store.Document) -> Answer:
    conn = reader.conn
    members: list[Member] = []
    governors: list[store.Document] = []
    outbound = store.outbound(conn, document.file_id)
    inbound = store.inbound(conn, document)
    targets = reader.documents([e.target for e in outbound if e.target is not None] + [e.source for e in inbound])
    for edge in outbound:
        if edge.relation in (*GOVERNED_BY_RELATIONS, MECHANISM_RELATION) and edge.target is not None:
            governors.append(targets[edge.target])
            target = targets[edge.target]
            members.append(
                Member(target.path, STATED, f"{edge.relation}: {edge.raw}", resolved_section(reader, target, edge.target_section))
            )
    for edge in inbound:
        if edge.relation in GOVERNS_RELATIONS:
            governors.append(targets[edge.source])
            members.append(Member(targets[edge.source].path, STATED, f"its {edge.relation} names this"))
    declared, missing = kind_declared_governors(reader, document)
    members += declared
    governors += [found for member in declared if (found := reader.by_path(member.path))]
    later_count = 0
    for governor in [document, *governors]:
        for later, why in later_records(reader, governor):
            members.append(Member(later.path, STATED, why))
            later_count += 1
    members += kind_members(reader, document)
    for edge in inbound:
        citing = targets[edge.source]
        if citing.kind in GOVERNING_KINDS and edge.relation not in GOVERNS_RELATIONS:
            members.append(Member(citing.path, NAMES_IT, f"a {citing.kind} that cites it ({edge.relation}, § {edge.section or 'top'})"))
    answer = Answer(
        f"What governs {label(document)} ({document.path})", GOVERNS_TIERS, collect(members, document.path), empty_tiers_shown=(STATED,)
    )
    answer.coverage = [
        f"Stated is complete over what the files state: {len(governors)} governing relation(s) and the kind's declaration, "
        f"followed through {later_count} later record(s). By kind is found by name; Names it is a guess.",
        *([f"The kind's declaration names what is not in the index: {', '.join(missing)}."] if missing else []),
        *subject_coverage(reader, document),
    ]
    return answer


# ---------- cited-by and reach ----------


def literal_needles(reader: Reader, document: store.Document) -> list[tuple[str, str]]:
    needles = [("ID", document.record_id), ("UUID", document.record_uuid), ("path", document.path)]
    needles += [("former ID", former) for former in store.former_ids_of(reader.conn, document.path)]
    return [(what, needle) for what, needle in needles if needle]


def title_phrase_files(conn: sqlite3.Connection, title: str) -> set[int]:
    words = re.findall(r"\w+", title)
    if len(words) < TITLE_PHRASE_MINIMUM_WORDS:
        return set()
    return {hit.file_id for hit in store.search(conn, [" ".join(words)])}


def cites(reader: Reader, document: store.Document) -> Answer:
    """Every record the document cites, in its front matter or in its body, with the section a citation names."""
    outbound = [edge for edge in store.outbound(reader.conn, document.file_id) if edge.target is not None]
    targets = reader.documents(edge.target for edge in outbound if edge.target is not None)
    members = []
    for edge in outbound:
        target = targets[edge.target] if edge.target is not None else None
        if target is None or target.record_uuid is None or target.file_id == document.file_id:
            continue
        tier = IN_FRONT_MATTER if edge.section == FRONT_MATTER_SECTION else IN_BODY
        where = edge.relation if tier == IN_FRONT_MATTER else f"§ {edge.section or 'top'}"
        members.append(Member(target.path, tier, f"{where}: {edge.raw}", resolved_section(reader, target, edge.target_section)))
    answer = Answer(f"Records {label(document)} ({document.path}) cites", CITES_TIERS, collect(members, document.path))
    answer.coverage = [
        "Complete over the citations that resolve to a record: every field, and every ID or UUID written in its text.",
        *subject_coverage(reader, document),
    ]
    return answer


def cited_by(reader: Reader, document: store.Document) -> Answer:
    conn = reader.conn
    inbound = store.inbound(conn, document)
    sources = reader.documents(edge.source for edge in inbound)
    members = [Member(sources[e.source].path, LINKED, f"{e.relation} in § {e.section or 'top'}", None) for e in inbound]
    approximate = []
    literal_hits: dict[int, list[str]] = {}
    for what, needle in literal_needles(reader, document):
        if not is_literal_needle(needle):
            approximate.append(what)
            continue
        for file_id in store.literal_files(conn, needle):
            literal_hits.setdefault(file_id, []).append(f"holds the {what}")
    for file_id in title_phrase_files(conn, document.title):
        literal_hits.setdefault(file_id, []).append("holds the title (phrase search)")
    holders = reader.documents(literal_hits)
    members += [Member(holders[file_id].path, LITERAL, ", ".join(reasons)) for file_id, reasons in literal_hits.items()]
    answer = Answer(f"Files that cite {label(document)} ({document.path})", CITED_BY_TIERS, collect(members, document.path))
    exact = "ID, UUID and path" if not approximate else f"ID, UUID and path, except the {', '.join(approximate)}"
    answer.coverage = [
        f"Complete: holds every file a `grep -F` for its {exact} finds, by construction (an index of literal tokens), "
        "and every resolved link to it; the title is matched as a phrase, ignoring case and punctuation.",
        *subject_coverage(reader, document),
    ]
    return answer


def cited_by_id(reader: Reader, cited_id: str) -> Answer:
    """For an ID no file declares: the links that name it, and every file holding it."""
    conn = reader.conn
    edges = store.links_naming(conn, cited_id)
    holders = reader.documents([e.source for e in edges] + list(store.literal_files(conn, cited_id)))
    members = [Member(holders[e.source].path, LINKED, f"{e.relation} in § {e.section or 'top'} (unresolved)") for e in edges]
    members += [Member(holders[i].path, LITERAL, "holds the ID") for i in store.literal_files(conn, cited_id)]
    answer = Answer(f"Files that cite {cited_id}: no file declares this ID", CITED_BY_TIERS, collect(members))
    answer.coverage = ["Complete: every link naming the ID and every file a `grep -F` for it finds.", index_coverage(conn)]
    return answer


def records_of_kinds_governed_by(reader: Reader, document: store.Document) -> list[Member]:
    """Every record of each kind whose declaration names the document as governing it."""
    members = []
    for kind in reader.catalog.kinds:
        for item in kind.governed_by:
            reference = item.partition(DECLARATION_SECTION_SEPARATOR)[0].strip()
            if document in resolve_subject(reader, reference):
                for record in store.documents_where(reader.conn, "d.kind = ?", (kind.cited_as,)):
                    members.append(Member(record.path, "governs", f"governs every {kind.name} ({DECLARATION_FILE})"))
    return members


def reach(reader: Reader, document: store.Document) -> Answer:
    conn = reader.conn
    inbound = store.inbound(conn, document)
    outbound = store.outbound(conn, document.file_id)
    found = reader.documents([e.source for e in inbound] + [e.target for e in outbound if e.target is not None])
    members = [Member(found[e.source].path, "governs", f"names it in {e.relation}") for e in inbound if e.relation in GOVERNED_BY_RELATIONS]
    members += [
        Member(found[e.target].path, "governs", "it enforces this" if e.relation in GOVERNS_RELATIONS else "its mechanism")
        for e in outbound
        if e.target is not None and e.relation in (*GOVERNS_RELATIONS, MECHANISM_RELATION)
    ]
    members += records_of_kinds_governed_by(reader, document)
    members += [Member(found[e.source].path, "checks it", e.relation) for e in inbound if e.relation in GOVERNS_RELATIONS]
    members += [
        Member(found[e.target].path, "checks it", e.relation) for e in outbound if e.target is not None and e.relation == "enforced_by"
    ]
    members += [Member(later.path, "later record", why) for later, why in later_records(reader, document)]
    citing = cited_by(reader, document)
    answer = Answer(
        f"What a change to {label(document)} ({document.path}) may reach", REACH_TIERS, collect(members + citing.members, document.path)
    )
    answer.coverage = ["Complete over the stated relations, the kinds' declared governance and every file that cites it.", *citing.coverage]
    return answer


# ---------- trace ----------


def require_link_fields(reader: Reader, fields: Iterable[str]) -> None:
    """Refuse a field no kind in force declares as a link."""
    unknown = sorted(set(fields) - reader.catalog.followable_fields)
    if unknown:
        names = ", ".join(unknown)
        raise UnknownLinkField(f"no kind in force declares a link field named {names}; `show <subject>` lists a record's links")


def trace(
    reader: Reader,
    document: store.Document,
    depth: int | None,
    within: tuple[str, ...],
    through_indexes: bool = False,
    follow: tuple[str, ...] = (),
) -> Answer:
    """Every file reachable by following citations outward, as far as the caller's stopping rule allows. `follow` keeps
    only the links held in those typed fields, such as an endpoint specification's `serves_screens`, followed to their end."""
    if depth is None and not within and not follow:
        raise StoppingRuleMissing("trace needs a stopping rule: --depth N, --within GLOB, --follow FIELD, or a combination")
    require_link_fields(reader, follow)
    conn = reader.conn
    seen = {document.file_id}
    frontier = [document]
    members: list[Member] = []
    outside: set[int] = set()
    held: list[str] = []
    level = 0
    while frontier and (depth is None or level < depth):
        level += 1
        following = []
        for current in frontier:
            if current is not document and not through_indexes and basename(current.path) in INDEX_FILE_NAMES:
                held.append(current.path)
                continue
            edges = [
                edge
                for edge in store.outbound(conn, current.file_id)
                if edge.target is not None and edge.target not in seen and (not follow or edge.relation in follow)
            ]
            targets = reader.documents(edge.target for edge in edges if edge.target is not None)
            for edge in edges:
                if edge.target is None or edge.target in seen:
                    continue
                target = targets[edge.target]
                if within and not any(fnmatch.fnmatch(target.path, pattern) for pattern in within):
                    outside.add(edge.target)
                    continue
                seen.add(edge.target)
                members.append(Member(target.path, f"depth {level}", f"{edge.relation} from {label(current)}"))
                following.append(target)
        frontier = following
    tiers = tuple((f"depth {n}", f"Depth {n}") for n in range(1, level + 1))
    followed = f"its {', '.join(follow)} links" if follow else "citations"
    answer = Answer(f"Reachable from {label(document)} ({document.path}) by following {followed} outward", tiers, members)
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
    answer.coverage = [f"Complete within the stopping rule ({rule}): {len(members)} file(s)."]
    if frontier and depth is not None:
        answer.coverage.append(f"Stopped at depth {depth} with {len(frontier)} file(s) not followed further; raise --depth to follow them.")
    if outside:
        answer.coverage.append(f"Not followed: {len(outside)} cited file(s) outside --within.")
    if held:
        answer.coverage.append(
            f"Index files listed but not followed ({len(held)}): {', '.join(held)}; add --through-indexes to follow them."
        )
    living = living_members(reader, members) if follow else []
    if living:
        answer.coverage.append(
            f"Living records reached ({len(living)}): their text may have changed since it was cited; "
            f"`since-cited <record> --field <field>` on the record citing one gives the cited text, the current text, the diff "
            "and the Changes between."
        )
    answer.coverage += subject_coverage(reader, document)
    return answer


def living_members(reader: Reader, members: list[Member]) -> list[str]:
    """The paths of the members whose kind is living: edited in place, so a citation of one names a version."""
    documents = store.documents_by_paths(reader.conn, [member.path for member in members])
    living = []
    for member in members:
        found = documents.get(member.path)
        kind = reader.catalog.by_cited_as(found.kind) if found and found.kind else None
        if kind is not None and kind.living:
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
        how = "stated by its record" if consideration.stated else "inferred from folder names"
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


# ---------- coverage ----------


def index_coverage(conn: sqlite3.Connection) -> str:
    skipped = store.skipped_files(conn)
    reasons: dict[str, int] = {}
    for _, reason in skipped:
        reasons[reason] = reasons.get(reason, 0) + 1
    not_read = ", ".join(f"{count} {reason}" for reason, count in sorted(reasons.items())) or "none"
    unresolved = store.unresolved_count(conn)
    read = store.file_count(conn)
    return f"Index: {read} text file(s) read; not read: {not_read}; {unresolved} record citation(s) in the repository name no record."


def subject_coverage(reader: Reader, document: store.Document) -> list[str]:
    unresolved = sorted({edge.raw for edge in store.unresolved_from(reader.conn, document.file_id)})
    lines = [f"Unresolved record citations in the subject: {len(unresolved)}" + (f" ({', '.join(unresolved)})." if unresolved else ".")]
    return [*lines, index_coverage(reader.conn)]
