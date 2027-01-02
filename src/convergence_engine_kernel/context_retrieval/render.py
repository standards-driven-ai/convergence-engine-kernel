"""Answers as text. Every member line reads `path | title | ID or kind | standing | why`, so a reader judges it unopened."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from convergence_engine_kernel.context_retrieval import call_log, store
from convergence_engine_kernel.context_retrieval.answers import Answer, Member, tier_counts
from convergence_engine_kernel.context_retrieval.bundles import LISTED, Bundle, BundleEdge, Item
from convergence_engine_kernel.context_retrieval.commit_sections import changes_by_section, sections_by_change
from convergence_engine_kernel.context_retrieval.made_by import document_item
from convergence_engine_kernel.context_retrieval.relations import Reader
from convergence_engine_kernel.context_retrieval.since_cited import VERSIONED, CitedView, SinceCited, SinceCitedMany, view_key

TITLE_WIDTH = 90
SNIPPET_WIDTH = 240
FIND_PAGE = 100
FIND_SNIPPETS = 10
FOLDER_FACETS = 5


def member_line(reader: Reader, member: Member, document: store.Document | None) -> str:
    where = member.path + (f" § {member.section}" if member.section else "")
    if document is None:
        return f"- {where} | {member.why}"
    parts = [where, document.title[:TITLE_WIDTH], document.document_id or document.kind or "-"]
    standing = reader.standing(document)
    if standing:
        parts.append(standing)
    return "- " + " | ".join(parts) + f" | {member.why}"


def render_answer(reader: Reader, answer: Answer) -> str:
    documents = store.documents_by_paths(reader.conn, answer.paths)
    reader.prime(documents.values())
    lines = [f"# {answer.heading}", *answer.notes]
    for tier, tier_label in answer.tiers:
        group = answer.in_tier(tier)
        if not group and tier not in answer.empty_tiers_shown:
            continue
        lines += ["", f"## {tier_label} ({len(group)})"]
        lines += [member_line(reader, m, documents.get(m.path)) for m in group] or ["- none: no file states this relation for the subject"]
    lines += ["", f"Coverage ({len(answer.members)} file(s): {tier_counts(answer)}):", *(f"- {line}" for line in answer.coverage)]
    return "\n".join(lines) + "\n"


def snippet(root: Path, document: store.Document, sections: list[store.SectionSpan], heading: str, words: list[str]) -> str:
    """The first line of the best section that holds a query word, read from the file."""
    try:
        lines = (root / document.path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    span = next((s for s in sections if s.heading == heading), None)
    window = lines[span.start_line - 1 : span.end_line - 1] if span else lines
    lowered = [w.lower() for w in words]
    hit = next((line for line in window if any(w in line.lower() for w in lowered)), "")
    return " ".join(hit.split())[:SNIPPET_WIDTH]


def render_find(
    reader: Reader, root: Path, query: str, words: list[str], found: list[tuple[store.Document, store.SearchHit]], page: int
) -> str:
    start = (page - 1) * FIND_PAGE
    shown = found[start : start + FIND_PAGE]
    lines = [f"# Find: {query}", f"Search words: {' '.join(words) or '(none)'}", ""]
    for rank, (document, hit) in enumerate(shown, start=start + 1):
        member = Member(document.path, "rank", f"rank {rank}" + (f", § {hit.heading}" if hit.heading else ""))
        lines.append(member_line(reader, member, document))
        if rank <= start + FIND_SNIPPETS:
            text = snippet(root, document, store.sections_of(reader.conn, document.file_id), hit.heading, words)
            if text:
                lines.append(f"    {text}")
    rest = found[start + FIND_PAGE :]
    lines += [
        "",
        f"{len(found)} file(s) hold a search word; showing ranks {start + 1} to {start + len(shown)}."
        if shown
        else f"{len(found)} file(s) hold a search word.",
    ]
    if rest:
        kinds = Counter(d.kind or "not a governed document" for d, _ in rest)
        folders = Counter(d.path.split("/", 1)[0] if "/" in d.path else "(root)" for d, _ in rest)
        top = folders.most_common(FOLDER_FACETS)
        more = len(folders) - len(top)
        lines.append(
            f"Not shown: {len(rest)}; by kind: {', '.join(f'{k} {n}' for k, n in kinds.most_common())}; by folder: "
            + ", ".join(f"{k} {n}" for k, n in top)
            + (f" and {more} more" if more else "")
            + f". Next page: add --page {page + 1}."
        )
    lines.append("For a question about a document, ask `governs`, `cited-by`, `reach` or `trace`; for a topic, `topic`.")
    return "\n".join(lines) + "\n"


def render_show(reader: Reader, document: store.Document, root: Path | None = None) -> str:
    return render_show_many(reader, [document], root)


def render_show_many(reader: Reader, documents: list[store.Document], root: Path | None = None) -> str:
    """Each file's identity, standing and links in and out, read for all of them in one set of queries."""
    conn = reader.conn
    outbound: dict[int, list[store.Edge]] = {}
    for edge in store.outbound_many(conn, [d.file_id for d in documents]):
        outbound.setdefault(edge.source, []).append(edge)
    inbound: dict[int, list[store.Edge]] = {}
    for edge in store.inbound_many(conn, documents):
        inbound.setdefault(edge.target or 0, []).append(edge)
    others = reader.documents(
        [e.target for edges in outbound.values() for e in edges if e.target is not None]
        + [e.source for edges in inbound.values() for e in edges]
    )
    reader.prime([*documents, *others.values()])
    former_ids = store.former_ids_of_paths(conn, [d.path for d in documents])
    parts_of = reader.part_standings_many(root, documents) if root is not None else {}
    altered_by_change = sections_by_change(conn, documents)
    changes_of_sections = changes_by_section(conn, documents)
    blocks = []
    for document in documents:
        lines = [
            f"{document.document_id or '-'}\t{document.path}",
            f"Title: {document.title}",
            f"Kind: {document.kind or '-'}\tStanding: {reader.standing(document) or '-'}\tUUID: {document.document_uuid or '-'}",
        ]
        parts = parts_of.get(document.file_id, {})
        if parts:
            lines.append("Parts backed by their own Decisions: " + "; ".join(f"§ {part}: {standing}" for part, standing in parts.items()))
        for path, labels in altered_by_change.get(document.file_id, {}).items():
            lines.append(f"Sections altered in {path}: {'; '.join(labels)}")
        sections = changes_of_sections.get(document.file_id, {})
        if sections:
            named = "; ".join(f"{section}: {', '.join(reader.label_uuid(u) for u in uuids)}" for section, uuids in sections.items())
            lines.append(f"Changes by section: {named}")
        former = former_ids.get(document.path, [])
        if former:
            lines.append(f"Former IDs: {', '.join(former)}")
        lines.append("Outgoing:")
        for edge in outbound.get(document.file_id, []):
            target = others.get(edge.target) if edge.target is not None else None
            named = (target.document_id or target.path) if target else f"{edge.raw} (unresolved)"
            detail = ", ".join(
                filter(None, [f"in § {edge.section}" if edge.section else "", f"to § {edge.target_section}" if edge.target_section else ""])
            )
            if target is not None or edge.cited_id is not None:
                lines.append(f"  {edge.relation}: {named}" + (f" ({detail})" if detail else ""))
        lines.append("Incoming:")
        for edge in inbound.get(document.file_id, []):
            source = others[edge.source]
            lines.append(f"  {edge.relation}: {source.document_id or source.path} (in § {edge.section or 'top'})")
        if not inbound.get(document.file_id):
            lines.append("  none")
        blocks.append("\n".join(lines) + "\n")
    return "\n".join(blocks)


def matching_sections(sections: list[store.SectionSpan], section: str) -> list[store.SectionSpan]:
    """The headings a written section names: the one equal to it, ignoring case, else every one holding it."""
    wanted = section.lower()
    return [s for s in sections if s.heading.lower() == wanted] or [s for s in sections if wanted in s.heading.lower()]


def render_read(
    root: Path,
    reader: Reader,
    document: store.Document,
    section: str | None,
    whole_limit: int,
    session_text: str | None = None,
    sections: list[store.SectionSpan] | None = None,
) -> tuple[str, bool]:
    """The text, or one section; a file over the limit gives its outline, unless its kind is read whole (a Decision).
    `session_text` is the document with its conditional parts in force appended, when any applies: read in place of the
    file, so a part's statements bind beside the core's. Returns (text, whether it was found)."""
    text = session_text if session_text is not None else (root / document.path).read_text(encoding="utf-8")
    identity = document.document_id or document.kind or "-"
    head = f"{document.path} | {document.title} | {identity} | {reader.standing(document) or '-'} | {len(text)} characters\n"
    if sections is None:
        sections = store.sections_of(reader.conn, document.file_id)
    lines = text.splitlines()
    if section is not None:
        matches = matching_sections(sections, section)
        if len(matches) != 1:
            listed = " | ".join(s.heading for s in (matches or sections))
            return head + ("several headings match" if matches else "no heading matches") + f" `{section}`; headings: {listed}\n", False
        chosen = matches[0]
        end = next((s.start_line for s in sections if s.start_line > chosen.start_line and s.level <= chosen.level), len(lines) + 1)
        return head + "\n".join(lines[chosen.start_line - 1 : end - 1]) + "\n", True
    kind = reader.catalog.by_cited_as(document.kind) if document.kind else None
    if len(text) <= whole_limit or not sections or (kind is not None and kind.read_whole):
        return head + text, True
    outline = [f"{'  ' * (s.level - 1)}{s.heading} (lines {s.start_line} to {s.end_line - 1})" for s in sections]
    if session_text is not None:
        outline.append("Conditional parts in force follow the last section; read the last one to see them.")
    return head + f"Over {whole_limit:,} characters: the outline. Ask for a section with --section.\n" + "\n".join(outline) + "\n", True


TEXT_FENCE = "````"


def _fenced(label: str, text: str, language: str = "") -> list[str]:
    return [label, TEXT_FENCE + language, text.rstrip("\n"), TEXT_FENCE]


@dataclass
class CurrentTexts:
    """Which current texts a since-cited answer gives whole: each document's once, and none the session already holds
    unchanged (`known`, item identity -> text digest, from `--known`). What it gives is kept in `delivered`."""

    known: Mapping[str, str] = field(default_factory=dict)
    session: str | None = None
    delivered: dict[str, str] = field(default_factory=dict)

    def lines(self, view: CitedView, label: str) -> list[str]:
        text = view.current_text
        if text is None:
            return []
        identity = view.target.document_uuid if view.target and view.target.document_uuid else view.citation.document_uuid
        digest = call_log.text_digest(text)
        if self.delivered.get(identity) == digest:
            return [f"{label} given above in this answer."]
        if self.known.get(identity) == digest:
            return [f"{label} held by session {self.session}, unchanged; not repeated."]
        self.delivered[identity] = digest
        return _fenced(f"{label}", text)


def _view_lines(view: CitedView, current: CurrentTexts) -> list[str]:
    citation = view.citation
    target = view.target
    named = (
        f"{target.document_id or target.path} | {target.title} | {target.path}"
        if target
        else f"{citation.document_title} ({citation.document_uuid})"
    )
    lines = ["", f"## {citation.field}: {named}"]
    if view.status != VERSIONED:
        lines.append(f"{view.status}: {view.detail}.")
        return lines + current.lines(view, "Current text (no cited text to compare it with):")
    marks = [change.mark for change in view.changes]
    counted = ", ".join(f"{marks.count(mark)} {mark}" for mark in dict.fromkeys(marks))
    left_out = f"; {view.migrations_left_out} migration(s) left out (--migrations)" if view.migrations_left_out else ""
    lines.append(
        f"Cited at {view.cited_commit}. Changes since: {len(view.changes)}" + (f" ({counted})" if counted else "") + left_out + "."
    )
    lines += [
        f"- {change.change_uuid} | {change.title or '(title not readable)'} | {change.mark} | reached the default branch at "
        f"{change.commit} on {change.committed_on.isoformat()}"
        for change in view.changes
    ]
    hunks = f"{view.hunks_left_out} hunk(s) only migrations made left out (--migrations)" if view.hunks_left_out else ""
    if not view.diff:
        unchanged = f"none beyond what migrations did: {hunks}." if hunks else "none, the text is unchanged."
        return [*lines, f"Diff, cited to current: {unchanged}", *current.lines(view, "Current text:")]
    lines += _fenced(f"Diff, cited to current{'; ' + hunks if hunks else ''}:", view.diff, "diff")
    if target and target.document_id and citation.version:
        lines.append(f"The cited text whole: `read {target.document_id}@{citation.version}`.")
    return lines + current.lines(view, "Current text:")


CURRENT_TEXT_COVERAGE = (
    "- Each living document's current text is given whole once, with the diff from the cited text; with --known, one the session"
    " already holds unchanged is named, not repeated, and the diff alone is given."
)


def render_since_cited(
    reader: Reader, document: store.Document, found: SinceCited, fields: tuple[str, ...], current: CurrentTexts | None = None
) -> str:
    """Each citation of the document, with the versioned view of each living document it cites."""
    current = current if current is not None else CurrentTexts()
    where = f" in {', '.join(fields)}" if fields else ""
    lines = [f"# Since cited: what {document.document_id or document.path} cites{where}, and what changed since"]
    for view in found.views:
        lines += _view_lines(view, current)
    if not found.views:
        lines += ["", f"- none: its front matter holds no reference object{where}"]
    versioned = sum(view.status == VERSIONED for view in found.views)
    lines += ["", f"Coverage ({len(found.views)} citation(s), {versioned} with a versioned view):"]
    lines.append(
        f"- Every reference object in its front matter{where}"
        + ("." if fields else "; and each living document its body cites as a plain ID, which names no version, without its text.")
    )
    lines.append(CURRENT_TEXT_COVERAGE)
    if found.branch:
        lines.append(
            f"- Changes are those that reached {found.branch} up to {found.tip}. The current text is this checkout's file,"
            " so an edit not yet merged shows in the diff with no Change listed."
        )
    if found.kernel_tip:
        lines.append(
            f"- A document of the pinned kernel is read in the kernel's history: its Changes up to the pinned commit {found.kernel_tip},"
            " and its current text the pinned one."
        )
    return "\n".join(lines) + "\n"


def answers_bundle(reader: Reader, heading: str, answers: list[tuple[str, Answer]]) -> Bundle:
    """Several subjects' answers as one normalized answer: an edge from each subject to each member, with its tier and
    reason, and each member once. Coverage every answer shares is said once; the rest names its subject."""
    bundle = Bundle(heading, [subject for subject, _ in answers])
    documents = store.documents_by_paths(reader.conn, [path for _, answer in answers for path in answer.paths])
    reader.prime(documents.values())
    for subject, answer in answers:
        labels = dict(answer.tiers)
        for member in answer.members:
            found = documents.get(member.path)
            item = (
                document_item(reader, found, LISTED, member.section)
                if found
                else Item(
                    member.path + (f" § {member.section}" if member.section else ""), "file", member.path, member.path, member.section
                )
            )
            bundle.add_item(item)
            tier = labels.get(member.tier, member.tier).split(":")[0]
            bundle.add_edge(BundleEdge(subject, tier, item.key, None, member.why))
    shared = [line for line in answers[0][1].coverage if all(line in answer.coverage for _, answer in answers)] if answers else []
    bundle.add_coverage(shared)
    for subject, answer in answers:
        bundle.add_coverage([f"`{subject}`: {line}" for line in answer.coverage if line not in shared])
    return bundle


def render_since_cited_many(
    reader: Reader,
    documents: list[store.Document],
    found: SinceCitedMany,
    fields: tuple[str, ...],
    current: CurrentTexts | None = None,
) -> str:
    """Every subject's citations of living documents, each document at each cited version shown once with the subjects and
    fields that cite it, and each document's current text once."""
    current = current if current is not None else CurrentTexts()
    where = f" in {', '.join(fields)}" if fields else ""
    groups: dict[tuple[str, str | None, str | None, str], tuple[CitedView, list[str]]] = {}
    for document in documents:
        for view in found.by_subject.get(document.file_id, []):
            key = view_key(view)
            cited_by = f"`{document.document_id or document.path}` ({view.citation.field})"
            if key in groups:
                groups[key][1].append(cited_by)
            else:
                groups[key] = (view, [cited_by])
    lines = [f"# Since cited: what {len(documents)} subject(s) cite{where}, each cited document and version once, and what changed since"]
    for view, citing in groups.values():
        block = _view_lines(view, current)
        block.insert(2, f"Cited by: {', '.join(citing)}.")
        lines += block
    if not groups:
        lines += ["", f"- none: no subject's front matter holds a reference object{where}"]
    every = [view for views in found.by_subject.values() for view in views]
    versioned = sum(view.status == VERSIONED for view, _ in groups.values())
    lines += [
        "",
        f"Coverage ({len(every)} citation(s), {len(groups)} distinct document and version(s), {versioned} with a versioned view):",
    ]
    lines.append(f"- Every reference object in each subject's front matter{where}.")
    lines.append(CURRENT_TEXT_COVERAGE)
    if found.branch:
        lines.append(
            f"- Changes are those that reached {found.branch} up to {found.tip}. The current text is this checkout's file,"
            " so an edit not yet merged shows in the diff with no Change listed."
        )
    if found.kernel_tip:
        lines.append(f"- A document of the pinned kernel is read in the kernel's history, up to the pinned commit {found.kernel_tip}.")
    return "\n".join(lines) + "\n"
