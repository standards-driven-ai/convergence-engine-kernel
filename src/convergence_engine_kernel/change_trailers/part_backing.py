"""CHANGED_PART_BACKED: a part of a standard a range adds or changes is named, in `backs_section`, by a Decision the range
adds (decision:2026-12-28-a-change-shows-the-sections-it-altered-and-a-new-decision-names-them).

A standard and its parts are what `STANDARD_BACKED` reads: a record of a standard kind (a registry that is not an index
included), whose parts are its headings below the title; a heading under a named part takes that part's backing. What
the range did to each standard is the diff from the base (where it meets the head) to the head, mapped to headings
(`section_alterations`). The check reads only a standard whose header, at the head, names a Decision the range adds; a
standard changed with no new Decision behind it is outside this check.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.repository_checks import STANDARD_RECORD_KINDS
from convergence_engine_kernel.markdown import headings
from convergence_engine_kernel.record_kinds import BACKS_SECTION_FIELD
from convergence_engine_kernel.section_alterations import (
    ADDED,
    REMOVED,
    FileAlteration,
    SectionAlteration,
    parse_patch,
    section_label,
    sections_altered,
)
from convergence_engine_kernel.versions.change_records import front_matter_fields, is_change_record_path

CHECK_ID = "CHANGED_PART_BACKED"
DECISION_KIND = "decision"
REGISTRY_KIND = "registry"  # a standard unless it is an index, as STANDARD_BACKED reads it
UUID_SUFFIX = "_uuid"


@dataclass(frozen=True)
class NewBacking:
    """What the Decisions a range adds back in one standard: the headings they name, and whether one backs it whole."""

    named: frozenset[str]
    whole: bool

    @property
    def any(self) -> bool:
        return self.whole or bool(self.named)


def record_kind_of(fields: Mapping[str, Any] | None) -> str | None:
    """A record's kind, read from its first header field (`{kind}_uuid`) when that holds a UUID; a template's placeholder
    is no record."""
    if not fields:
        return None
    first, value = next(iter(fields.items()))
    return first[: -len(UUID_SUFFIX)] if first.endswith(UUID_SUFFIX) and uuid_version(value) is not None else None


def new_backing(fields: Mapping[str, Any], new_decisions: frozenset[str]) -> NewBacking:
    named: set[str] = set()
    whole = False
    for value in fields.values():
        for entry in value if isinstance(value, list) else [value]:
            if not isinstance(entry, dict) or entry.get("record_kind") != DECISION_KIND or entry.get("record_uuid") not in new_decisions:
                continue
            part = entry.get(BACKS_SECTION_FIELD)
            if isinstance(part, str):
                named.add(part)
            else:
                whole = True
    return NewBacking(frozenset(named), whole)


def _needs(alteration: SectionAlteration) -> tuple[str, ...]:
    """The headings, any one of which a new Decision may name to back this alteration; none means only a Decision backing
    the whole standard does. A removed section's own heading is gone, so its parent answers for it."""
    return alteration.trail[:-1] if alteration.effect == REMOVED else alteration.trail


def unbacked_parts(altered: FileAlteration, backing: NewBacking, top_parts: Iterable[str]) -> list[str]:
    """What the range did to one standard that no new Decision names: a message for each.

    A standard the range adds is backed whole by a new Decision, or part by part. The header is never a part."""
    if altered.whole == ADDED:
        missing = [part for part in top_parts if part not in backing.named]
        if backing.whole or not missing:
            return []
        return [f"§ {part} is added and no Decision this range adds backs it: name one in backs_section" for part in missing]
    problems = []
    for alteration in altered.sections:
        needs = _needs(alteration)
        if any(heading in backing.named for heading in needs) or (not needs and backing.whole):
            continue
        if needs:
            above = f" or a heading above it ({', '.join(f'§ {h}' for h in needs[:-1])})" if len(needs) > 1 else ""
            remedy = f"no Decision this range adds names § {needs[-1]}{above} in backs_section"
        else:
            remedy = "no Decision this range adds backs the standard whole"
        problems.append(f"{section_label(alteration)} is changed in this range, but {remedy}")
    return problems


def _uuid_kind_and_fields(text: str | None) -> tuple[str | None, Mapping[str, Any]]:
    fields = front_matter_fields(text) if text is not None else None
    return record_kind_of(fields), fields or {}


def changed_part_findings(root: Path, base: str, head: str, index_registries: frozenset[str]) -> list[Finding]:
    """CHANGED_PART_BACKED over a range: two `git cat-file` reads and one `git diff`, however many standards it touches."""
    start = git.merge_base(root, base, head) or base
    changed = sorted(path for path in git.tree_differences(root, start, head) if path.endswith(".md") and not is_change_record_path(path))
    if not changed:
        return []
    texts = git.read_objects(root, [f"{revision}:{path}" for revision in (start, head) for path in changed])
    added = git.tree_differences(root, start, head, added_only=True)
    new_decisions: set[str] = set()
    for path in changed:
        kind, fields = _uuid_kind_and_fields(texts.get(f"{head}:{path}"))
        if path in added and kind == DECISION_KIND:
            new_decisions.add(str(fields.get(f"{DECISION_KIND}{UUID_SUFFIX}")))
    standards: dict[str, NewBacking] = {}
    for path in changed:
        kind, fields = _uuid_kind_and_fields(texts.get(f"{head}:{path}"))
        if (kind in STANDARD_RECORD_KINDS or kind == REGISTRY_KIND) and path not in index_registries:
            backing = new_backing(fields, frozenset(new_decisions))
            if backing.any:
                standards[path] = backing
    if not standards:
        return []
    patches = {
        patch.path: patch
        for patch in parse_patch(
            git.run(root, "diff", "-U0", "--full-index", "--no-renames", "--no-color", "--no-ext-diff", start, head, "--", *standards)
        )
    }
    findings = []
    for path, backing in standards.items():
        old_text, new_text = texts.get(f"{start}:{path}"), texts[f"{head}:{path}"]
        patch = patches.get(path)
        altered = sections_altered(old_text, new_text, patch.hunks if patch else ())
        top_parts = headings(split_front_matter(new_text).body, 2)
        findings += [Finding(CHECK_ID, path, message) for message in unbacked_parts(altered, backing, top_parts)]
    return findings
