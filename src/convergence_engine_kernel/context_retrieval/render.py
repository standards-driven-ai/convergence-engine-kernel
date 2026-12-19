"""Answers as text. Every member line reads `path | title | ID or kind | standing | why`, so a reader judges it unopened."""

from collections import Counter
from pathlib import Path

from convergence_engine_kernel.context_retrieval import store
from convergence_engine_kernel.context_retrieval.answers import Answer, Member, tier_counts
from convergence_engine_kernel.context_retrieval.relations import Reader
from convergence_engine_kernel.context_retrieval.since_cited import VERSIONED, CitedView, SinceCited

TITLE_WIDTH = 90
SNIPPET_WIDTH = 240
FIND_PAGE = 100
FIND_SNIPPETS = 10
FOLDER_FACETS = 5


def member_line(reader: Reader, member: Member, document: store.Document | None) -> str:
    where = member.path + (f" § {member.section}" if member.section else "")
    if document is None:
        return f"- {where} | {member.why}"
    parts = [where, document.title[:TITLE_WIDTH], document.record_id or document.kind or "-"]
    standing = reader.standing(document)
    if standing:
        parts.append(standing)
    return "- " + " | ".join(parts) + f" | {member.why}"


def render_answer(reader: Reader, answer: Answer) -> str:
    documents = store.documents_by_paths(reader.conn, answer.paths)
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
        kinds = Counter(d.kind or "not a record" for d, _ in rest)
        folders = Counter(d.path.split("/", 1)[0] if "/" in d.path else "(root)" for d, _ in rest)
        top = folders.most_common(FOLDER_FACETS)
        more = len(folders) - len(top)
        lines.append(
            f"Not shown: {len(rest)}; by kind: {', '.join(f'{k} {n}' for k, n in kinds.most_common())}; by folder: "
            + ", ".join(f"{k} {n}" for k, n in top)
            + (f" and {more} more" if more else "")
            + f". Next page: add --page {page + 1}."
        )
    lines.append("For a question about a record, ask `governs`, `cited-by`, `reach` or `trace`; for a topic, `topic`.")
    return "\n".join(lines) + "\n"


def render_show(reader: Reader, document: store.Document, root: Path | None = None) -> str:
    conn = reader.conn
    outbound = store.outbound(conn, document.file_id)
    inbound = store.inbound(conn, document)
    others = reader.documents([e.target for e in outbound if e.target is not None] + [e.source for e in inbound])
    lines = [
        f"{document.record_id or '-'}\t{document.path}",
        f"Title: {document.title}",
        f"Kind: {document.kind or '-'}\tStanding: {reader.standing(document) or '-'}\tUUID: {document.record_uuid or '-'}",
    ]
    parts = reader.part_standings(root, document) if root is not None else {}
    if parts:
        lines.append("Parts backed by their own Decisions: " + "; ".join(f"§ {part}: {standing}" for part, standing in parts.items()))
    former = store.former_ids_of(conn, document.path)
    if former:
        lines.append(f"Former IDs: {', '.join(former)}")
    lines.append("Outgoing:")
    for edge in outbound:
        target = others.get(edge.target) if edge.target is not None else None
        named = (target.record_id or target.path) if target else f"{edge.raw} (unresolved)"
        detail = ", ".join(
            filter(None, [f"in § {edge.section}" if edge.section else "", f"to § {edge.target_section}" if edge.target_section else ""])
        )
        if target is not None or edge.cited_id is not None:
            lines.append(f"  {edge.relation}: {named}" + (f" ({detail})" if detail else ""))
    lines.append("Incoming:")
    for edge in inbound:
        source = others[edge.source]
        lines.append(f"  {edge.relation}: {source.record_id or source.path} (in § {edge.section or 'top'})")
    if not inbound:
        lines.append("  none")
    return "\n".join(lines) + "\n"


def render_read(
    root: Path, reader: Reader, document: store.Document, section: str | None, whole_limit: int, session_text: str | None = None
) -> tuple[str, bool]:
    """The text, or one section; a file over the limit gives its outline, unless its kind is read whole (a Decision).
    `session_text` is the record with its conditional parts in force appended, when any applies: read in place of the
    file, so a part's statements bind beside the core's. Returns (text, whether it was found)."""
    text = session_text if session_text is not None else (root / document.path).read_text(encoding="utf-8")
    identity = document.record_id or document.kind or "-"
    head = f"{document.path} | {document.title} | {identity} | {reader.standing(document) or '-'} | {len(text)} characters\n"
    sections = store.sections_of(reader.conn, document.file_id)
    lines = text.splitlines()
    if section is not None:
        wanted = section.lower()
        matches = [s for s in sections if s.heading.lower() == wanted] or [s for s in sections if wanted in s.heading.lower()]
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


def _view_lines(view: CitedView) -> list[str]:
    citation = view.citation
    target = view.target
    named = (
        f"{target.record_id or target.path} | {target.title} | {target.path}"
        if target
        else f"{citation.record_title} ({citation.record_uuid})"
    )
    lines = ["", f"## {citation.field}: {named}"]
    if view.status != VERSIONED:
        lines.append(f"{view.status}: {view.detail}.")
        if view.current_text is not None:
            lines += _fenced("Current text (no cited text to compare it with):", view.current_text)
        return lines
    marks = [change.mark for change in view.changes]
    counted = ", ".join(f"{marks.count(mark)} {mark}" for mark in dict.fromkeys(marks))
    lines.append(f"Cited at {view.cited_commit}. Changes since: {len(view.changes)}" + (f" ({counted})" if counted else "") + ".")
    lines += [
        f"- {change.change_uuid} | {change.title or '(title not readable)'} | {change.mark} | reached the default branch at "
        f"{change.commit} on {change.committed_on.isoformat()}"
        for change in view.changes
    ]
    lines += (
        _fenced("Diff, cited to current:", view.diff, "diff") if view.diff else ["Diff, cited to current: none, the text is unchanged."]
    )
    lines += _fenced(f"Text at {view.cited_commit}:", view.cited_text or "")
    lines += _fenced("Current text:", view.current_text or "")
    return lines


def render_since_cited(reader: Reader, document: store.Document, found: SinceCited, fields: tuple[str, ...]) -> str:
    """Each citation of the record, with the versioned view of each living record it cites."""
    where = f" in {', '.join(fields)}" if fields else ""
    lines = [f"# Since cited: what {document.record_id or document.path} cites{where}, and what changed since"]
    for view in found.views:
        lines += _view_lines(view)
    if not found.views:
        lines += ["", f"- none: its front matter holds no reference object{where}"]
    versioned = sum(view.status == VERSIONED for view in found.views)
    lines += ["", f"Coverage ({len(found.views)} citation(s), {versioned} with a versioned view):"]
    lines.append(
        f"- Every reference object in its front matter{where}"
        + ("." if fields else "; and each living record its body cites as a plain ID, which names no version, without its text.")
    )
    if found.branch:
        lines.append(
            f"- Changes are those that reached {found.branch} up to {found.tip}. The current text is this checkout's file,"
            " so an edit not yet merged shows in the diff with no Change listed."
        )
    if found.kernel_tip:
        lines.append(
            f"- A record of the pinned kernel is read in the kernel's history: its Changes up to the pinned commit {found.kernel_tip},"
            " and its current text the pinned one."
        )
    return "\n".join(lines) + "\n"
