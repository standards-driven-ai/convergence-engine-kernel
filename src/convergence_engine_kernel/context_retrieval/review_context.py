"""What the review context tells reviewers about the files a change touches, answered by the index in one pass.

Every reviewer would otherwise search for the same owners: what governs each changed file, what each newly cited document
is, and what cites a document the change renames or removes. The answers are complete over what the files state, so they
go to the reviewers whole.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.context_retrieval import relations, store
from convergence_engine_kernel.context_retrieval.extraction import UUID, citation_pattern
from convergence_engine_kernel.context_retrieval.index import former_id, open_current_index
from convergence_engine_kernel.tool_commands import runnable

GOVERNANCE_TIERS = (relations.STATED, relations.BY_KIND)
KIND_NAMED = re.compile(r"declared for every \w+")  # one reason serves files of several kinds
TYPED_FIELD_MARK = "§ front matter"  # a governing document names the file in a typed field, not only in prose
CITED_BY_LISTED = 15
# Files whose text cites documents; in code and tests an ID is data (a fixture, a message), not a citation.
CITING_SUFFIXES = (
    ".md",
    ".yaml",
    ".yml",
    ".tmpl",
)  # past this, a changed document's citing files are counted and the command that lists them is given


@dataclass(frozen=True)
class ChangedPath:
    path: str
    old_path: str | None
    deleted: bool
    added_lines: tuple[str, ...]
    removed_lines: tuple[str, ...]


def _short(path: str) -> str:
    return f"`{path}`"


def _governing(reader: relations.Reader, changed: Iterable[ChangedPath]) -> list[str]:
    governed_by: dict[tuple[str, str | None], tuple[str, list[str]]] = {}
    for change in changed:
        document = None if change.deleted else reader.by_path(change.path)
        if document is None:
            continue
        for member in relations.governs(reader, document).members:
            if member.tier in GOVERNANCE_TIERS or (member.tier == relations.NAMES_IT and TYPED_FIELD_MARK in member.why):
                reason = KIND_NAMED.sub("declared for every document of its kind", member.why)
                why, files = governed_by.setdefault((member.path, member.section), (f"{member.tier}: {reason}", []))
                files.append(change.path)
    lines = []
    # A path may govern one changed file whole and another by a section: the whole file sorts first, then its sections.
    for (path, section), (why, files) in sorted(
        governed_by.items(), key=lambda item: (item[0][0], item[0][1] is not None, item[0][1] or "")
    ):
        where = _short(path) + (f" § {section}" if section else "")
        listed = ", ".join(_short(f) for f in files) if len(files) <= 3 else f"{len(files)} changed files"
        lines.append(f"- {where} governs {listed} ({why})")
    return lines


def _newly_cited(reader: relations.Reader, changed: Iterable[ChangedPath]) -> list[str]:
    pattern = citation_pattern(reader.catalog.cited_as)
    lines = []
    seen: set[str] = set()
    for change in changed:
        if not change.path.endswith(CITING_SUFFIXES):
            continue
        before = {m.group(0) for line in change.removed_lines for m in pattern.finditer(line)} | {
            u for line in change.removed_lines for u in UUID.findall(line)
        }
        cited = [m.group(0) for line in change.added_lines for m in pattern.finditer(line)]
        cited += [u for line in change.added_lines for u in UUID.findall(line)]
        for reference in dict.fromkeys(cited):
            if reference in before or reference in seen:
                continue
            seen.add(reference)
            found = relations.resolve_subject(reader, reference)
            if found and found[0].path == change.path:
                continue
            if found:
                document = found[0]
                standing = reader.standing(document)
                lines.append(
                    f"- {reference} is {_short(document.path)}"
                    + (f" ({standing})" if standing else "")
                    + f", added in {_short(change.path)}"
                )
            elif not UUID.fullmatch(reference):
                lines.append(f"- {reference} names no document here, added in {_short(change.path)}")
    return lines


def _citing_changed_documents(reader: relations.Reader, changed: Iterable[ChangedPath], command: str) -> list[str]:
    lines = []
    for change in changed:
        if change.deleted or change.old_path:
            gone = change.old_path or change.path
            gone_id = former_id(reader.catalog, gone)
            answer = relations.cited_by_id(reader, gone_id) if gone_id else None
            if answer and answer.members:
                verb = "renamed" if change.old_path else "deleted"
                lines.append(f"- {gone_id} ({verb}) is still cited by: " + ", ".join(_short(p) for p in answer.paths))
            continue
        document = reader.by_path(change.path)
        if document is None or document.document_id is None:
            continue
        citing = relations.cited_by(reader, document).paths
        if not citing:
            continue
        if len(citing) <= CITED_BY_LISTED:
            lines.append(f"- {document.document_id} is cited by: " + ", ".join(_short(p) for p in citing))
        else:
            lines.append(
                f"- {document.document_id} is cited by {len(citing)} files: `{command} cited-by {document.document_id}` lists them"
            )
    return lines


def reviewer_context_lines(root: Path, changed: list[ChangedPath]) -> list[str]:
    """The review context's section on what the change touches; a short notice when the index cannot run."""
    command = runnable("engine-context-retrieval")
    try:
        index = open_current_index(root)
    except (store.SQLiteTooOld, OSError) as error:
        return [f"The index could not run ({error}); search for the owners your checklist needs."]
    try:
        reader = relations.Reader(index.conn, index.catalog, index.declared_by_module)
        governing = _governing(reader, changed)
        cited = _newly_cited(reader, changed)
        citing = _citing_changed_documents(reader, changed, command)
    finally:
        index.conn.close()
    return [
        f"Answered by `engine-context-retrieval` over the files on disk, complete over what they state. Read these files "
        f"directly; ask the tool before searching for anything else (`{command} governs|cited-by|reach|read <ID or path>`).",
        "",
        "### What Governs the Changed Files",
        "",
        *(governing or ["Nothing the files state."]),
        "",
        "### Documents the Change Newly Cites",
        "",
        *(cited or ["None."]),
        "",
        "### What Cites the Changed Documents",
        "",
        *(citing or ["Nothing cites a changed document."]),
    ]
