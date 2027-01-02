"""Whether a commit's change to another open Change's own record is only a reshape, the one change a commit naming a
migrating Change may make to it (guideline:changes-and-commits § Which Change a Commit Belongs To): what the migration
chain writes from the record's text in the parent, with citations of the documents and headings the same commit renames
rewritten to their new names.

The renames come from the commit itself. A document is renamed where a path the commit removes and a path it adds hold
the same UUID: its citation `{kind}:{former slug}` becomes `{kind}:{new slug}`. A heading is renamed where a document
the commit changes has, in place of one heading in the parent, another in the commit: its citation `§ {former}`, or a
reference's `section` naming it, becomes the new heading.
"""

import difflib
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from convergence_engine_kernel.markdown import heading_level, lines_outside_fences
from convergence_engine_kernel.migrations.steps import migrated

_HEADER_UUID = re.compile(r"\A---\n[a-z][a-z0-9_]*_uuid:[ \t]*(?P<uuid>[0-9a-f-]{36})[ \t]*$", re.MULTILINE)
_SLUG_CHARACTER = r"[A-Za-z0-9_-]"
_HEADING_END = r"(?![\w'])"
_HEADING_LEADS = ("§ ", 'section: "', "section: '", "section: ")


@dataclass(frozen=True, slots=True)
class CommitRenames:
    """The document slugs and headings one commit renames, each former name to its new one."""

    slugs: Mapping[str, str] = field(default_factory=dict)
    headings: Mapping[str, str] = field(default_factory=dict)


def _header_uuid(text: str) -> str | None:
    match = _HEADER_UUID.match(text)
    return match["uuid"] if match else None


def _slug_of(path: str) -> str:
    return PurePosixPath(path).stem


def _renamed_slugs(removed: Mapping[str, str], added: Mapping[str, str]) -> dict[str, str]:
    """Each removed document's slug to the slug of the added one holding its UUID, where the slug changed."""
    added_by_uuid = {uuid: path for path, text in added.items() if (uuid := _header_uuid(text)) is not None}
    slugs: dict[str, str] = {}
    for path, text in removed.items():
        uuid = _header_uuid(text)
        current = added_by_uuid.get(uuid) if uuid is not None else None
        if current is not None and _slug_of(current) != _slug_of(path):
            slugs[_slug_of(path)] = _slug_of(current)
    return slugs


def _headings(text: str) -> list[str]:
    return [line.lstrip("#").strip() for line in lines_outside_fences(text) if heading_level(line)]


def _renamed_headings(before: str, after: str) -> dict[str, str]:
    """Each heading of `before` that `after` holds another in place of, paired one for one where a run of headings is
    replaced by a run as long."""
    old, new = _headings(before), _headings(after)
    renamed: dict[str, str] = {}
    for operation, old_start, old_end, new_start, new_end in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if operation == "replace" and old_end - old_start == new_end - new_start:
            renamed.update(zip(old[old_start:old_end], new[new_start:new_end], strict=True))
    return renamed


def commit_renames(before: Mapping[str, str], after: Mapping[str, str]) -> CommitRenames:
    """The renames of a commit, from the text of each Markdown file it changes in its parent (`before`) and in the commit
    (`after`); a file absent from one side was added or removed."""
    removed = {path: text for path, text in before.items() if path not in after}
    added = {path: text for path, text in after.items() if path not in before}
    headings: dict[str, str] = {}
    for path in sorted(before.keys() & after.keys()):
        headings.update(_renamed_headings(before[path], after[path]))
    added_by_uuid = {uuid: text for text in added.values() if (uuid := _header_uuid(text)) is not None}
    for text in removed.values():
        moved = added_by_uuid.get(_header_uuid(text) or "")
        if moved is not None:
            headings.update(_renamed_headings(text, moved))
    return CommitRenames(_renamed_slugs(removed, added), headings)


def _citation_pattern(renames: CommitRenames) -> re.Pattern[str] | None:
    slugs = sorted({*renames.slugs, *renames.slugs.values()}, key=len, reverse=True)
    headings = sorted({*renames.headings, *renames.headings.values()}, key=len, reverse=True)
    alternatives = []
    if slugs:
        named = "|".join(re.escape(slug) for slug in slugs)
        alternatives.append(rf"(?<!{_SLUG_CHARACTER})(?P<kind>[a-z][a-z-]*):(?P<slug>{named})(?!{_SLUG_CHARACTER})")
    if headings:
        leads = "|".join(f"(?<={re.escape(lead)})" for lead in _HEADING_LEADS)
        named = "|".join(re.escape(heading) for heading in headings)
        alternatives.append(rf"(?:{leads})(?P<heading>{named}){_HEADING_END}")
    return re.compile("|".join(alternatives)) if alternatives else None


def _citations(pattern: re.Pattern[str], text: str) -> tuple[list[str], list[re.Match[str]]]:
    """The text between citations, and the citations, in order."""
    literals, citations, start = [], [], 0
    for match in pattern.finditer(text):
        literals.append(text[start : match.start()])
        citations.append(match)
        start = match.end()
    literals.append(text[start:])
    return literals, citations


def _renamed_to(former: re.Match[str], current: re.Match[str], renames: CommitRenames) -> bool:
    if former.group(0) == current.group(0):
        return True
    if former["heading"] is not None:
        return current["heading"] is not None and renames.headings.get(former["heading"]) == current["heading"]
    return current["slug"] is not None and former["kind"] == current["kind"] and renames.slugs.get(former["slug"]) == current["slug"]


def _differs_only_by_renamed_citations(migrated_text: str, after: str, renames: CommitRenames) -> bool:
    pattern = _citation_pattern(renames)
    if pattern is None:
        return False
    migrated_literals, migrated_citations = _citations(pattern, migrated_text)
    after_literals, after_citations = _citations(pattern, after)
    return (
        migrated_literals == after_literals
        and len(migrated_citations) == len(after_citations)
        and all(_renamed_to(former, current, renames) for former, current in zip(migrated_citations, after_citations, strict=True))
    )


def is_migration_reshape(path: str, before: str, after: str, renames: CommitRenames | None = None) -> bool:
    """Whether `after` differs from `before` and is what the migration chain writes from it, apart from citations of
    what the commit renames (`renames`) rewritten to their new names."""
    if before == after:
        return False
    migrated_text = migrated(path, before)
    return migrated_text == after or (renames is not None and _differs_only_by_renamed_citations(migrated_text, after, renames))
