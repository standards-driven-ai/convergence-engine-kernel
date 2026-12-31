"""Writing a citation's version: the form to cite now, and pending versions rewritten to their numbers once merged.

A pending version `v{base}+{tag}` becomes `v{n}` once the Change its tag names reaches the default branch
(guideline:versioning § Citations). The rewrite touches only the `version` of a citation, so the Change that carries it
covers each citing document as `migrated`, which makes a version of it but never makes a citation of it out of date.
Nothing here assumes a version has a Change: `v{n}` names any version the document has had, its first included.
"""

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.versions import history, queries, store
from convergence_engine_kernel.versions.change_records import MIGRATING_EFFECT, ChangeDeclaration, change_declaration, is_change_record_path
from convergence_engine_kernel.versions.index import VersionIndex, refresh
from convergence_engine_kernel.versions.version_form import MergedVersion, PendingVersion, change_tag, parsed_version

_DOCUMENT_UUID = re.compile(r"\bdocument_uuid:[ \t]*['\"]?(?P<uuid>[0-9a-f-]{36})['\"]?")
_VERSION = re.compile(r"(?P<key>\bversion:[ \t]*)(?P<quote>['\"]?)(?P<version>v[0-9]+\+[0-9a-f]+)(?P=quote)")
_ITEM_START = re.compile(r"^(?P<indent>[ \t]*)-[ \t]")

NumberOf = Callable[[str, PendingVersion], int | None]  # the number a document's pending version took once merged


@dataclass(frozen=True)
class Numbered:
    text: str
    rewritten: int


def _entry_document(lines: list[str], index: int) -> str | None:
    """The document a `version` line's reference object names: on its own line in flow style, else on a line of the same
    list item or mapping above it."""
    found = _DOCUMENT_UUID.search(lines[index])
    if found:
        return found.group("uuid")
    for line in reversed(lines[:index]):
        found = _DOCUMENT_UUID.search(line)
        if found:
            return found.group("uuid")
        if _ITEM_START.match(line) or not line.startswith((" ", "\t")):
            return None
    return None


def numbered_front_matter(front_matter: str, number_of: NumberOf) -> Numbered:
    """The front matter with each pending version whose Change has merged written as its number."""
    lines = front_matter.splitlines(keepends=True)
    rewritten = 0
    for position, line in enumerate(lines):
        document_uuid = _entry_document(lines, position) if _VERSION.search(line) else None
        if document_uuid is None:
            continue

        def numbered(match: re.Match[str], document_uuid: str = document_uuid) -> str:
            nonlocal rewritten
            version = parsed_version(match.group("version"))
            number = number_of(document_uuid, version) if isinstance(version, PendingVersion) else None
            if number is None:
                return match.group(0)
            rewritten += 1
            return f"{match.group('key')}{MergedVersion(number)}"

        lines[position] = _VERSION.sub(numbered, line)
    return Numbered("".join(lines), rewritten)


def numbered_text(text: str, number_of: NumberOf) -> Numbered:
    split = split_front_matter(text)
    if split.front_matter_text is None:
        return Numbered(text, 0)
    numbered = numbered_front_matter(split.front_matter_text, number_of)
    return Numbered("---\n" + numbered.text + "---\n" + split.body, numbered.rewritten) if numbered.rewritten else Numbered(text, 0)


def merged_number(index: VersionIndex) -> NumberOf:
    """A pending version's number from the version index: the document's number once its Change reached the line."""

    def number_of(document_uuid: str, version: PendingVersion) -> int | None:
        found = queries.pending_number(index, document_uuid, version)
        return found if isinstance(found, int) else None

    return number_of


def number_citations(root: Path, paths: Iterable[str], number_of: NumberOf, write: bool) -> dict[str, int]:
    """Each Markdown file among `paths` with pending versions now numbered, and how many; written only with `write`."""
    found = {}
    for relative in sorted(path for path in paths if path.endswith(".md")):
        text = (root / relative).read_text(encoding="utf-8")
        numbered = numbered_text(text, number_of)
        if numbered.rewritten:
            found[relative] = numbered.rewritten
            if write:
                replace_atomically(root / relative, numbered.text)
    return found


def version_to_cite(
    index: VersionIndex,
    document_uuid: str,
    open_changes: Mapping[str, frozenset[str]],
    change_uuid: str | None,
    migrating: Mapping[str, frozenset[str]] | None = None,
) -> str:
    """The version to write when citing a document now: `v{n}` for what has merged, or `v{n}+{tag}` for the version an open
    Change of this request makes. `open_changes` maps each Change in the working tree, not yet merged, to the documents it
    covers; `migrating`, to those it covers only as `migrated`. Every open Change here lands in the same merge, so any of
    their tags names the same version: where several cover the document, the one that does more than migrate it is named
    where there is exactly one, else the earliest. The tag is unique among every Change covering the document. A backlog
    item takes no version, so is refused, whatever Changes cover it."""
    if queries.is_backlog_item(index, document_uuid):
        raise InvalidArgument(f"{document_uuid}: {queries.BACKLOG_ITEM_UNVERSIONED}")
    current = queries.document_number(index, document_uuid)
    covering = sorted(change for change, documents in open_changes.items() if document_uuid in documents)
    if change_uuid is not None:
        if change_uuid not in covering:
            raise InvalidArgument(f"Change {change_uuid} is not open here covering {document_uuid}")
        covering = [change_uuid]
    elif len(covering) > 1 and migrating:
        version_making = [change for change in covering if document_uuid not in migrating.get(change, frozenset())]
        if len(version_making) == 1:
            covering = version_making
    if not covering:
        return str(MergedVersion(current))
    merged = [row.change_uuid for row in queries.document_history(index, document_uuid).rows]
    others = [*merged, *(change for change, documents in open_changes.items() if document_uuid in documents)]
    return str(PendingVersion(current, change_tag(covering[0], others)))


# ---------- renumbering at a pin move that changes what a number counts ----------

_ANY_VERSION = re.compile(r"(?P<key>\bversion:[ \t]*)(?P<quote>['\"]?)(?P<version>v[0-9]+(?:\+[0-9a-f]+)?)(?P=quote)")
NumberNow = Callable[[str], int | None]  # a document's number now; None for one to leave as it is
CHANGES_MERGED = (
    "a Change record has reached the default branch here, so a version cited under the old count could name any state: "
    "renumber those citations by hand"
)


def renumbered_front_matter(front_matter: str, number_now: NumberNow) -> Numbered:
    """The front matter with each citation's version moved from the count of altering Changes to the count of states.
    With no Change merged, a merged version cited under the old count is `v1`, the document's state at the tip, so it
    becomes the document's number now. A pending version is left: its base is a hint, and its tag alone resolves it."""
    lines = front_matter.splitlines(keepends=True)
    rewritten = 0
    for position, line in enumerate(lines):
        document_uuid = _entry_document(lines, position) if _ANY_VERSION.search(line) else None
        number = None if document_uuid is None else number_now(document_uuid)
        if number is None:
            continue

        def renumbered(match: re.Match[str], number: int = number) -> str:
            nonlocal rewritten
            version = parsed_version(match.group("version"))
            if isinstance(version, MergedVersion) and version.number == 1 and number != 1:
                new = str(MergedVersion(number))
            else:
                return match.group(0)
            rewritten += 1
            return f"{match.group('key')}{match.group('quote')}{new}{match.group('quote')}"

        lines[position] = _ANY_VERSION.sub(renumbered, line)
    return Numbered("".join(lines), rewritten)


def renumbered_text(text: str, number_now: NumberNow) -> Numbered:
    split = split_front_matter(text)
    if split.front_matter_text is None:
        return Numbered(text, 0)
    found = renumbered_front_matter(split.front_matter_text, number_now)
    return Numbered("---\n" + found.text + "---\n" + split.body, found.rewritten) if found.rewritten else Numbered(text, 0)


def numbers_now(index: VersionIndex) -> NumberNow:
    """A document's number now, from the version index; None for a document its history does not hold or a backlog item.
    Refused where a Change record has reached the default branch (`CHANGES_MERGED`)."""
    if store.all_changes(index.conn):
        raise InvalidArgument(CHANGES_MERGED)

    def number_now(document_uuid: str) -> int | None:
        if not store.document_is_known(index.conn, document_uuid) or queries.is_backlog_item(index, document_uuid):
            return None
        return queries.document_number(index, document_uuid)

    return number_now


# A repository whose default branch has no commit yet has no Change that altered any document, so each is at its first version.
FIRST_VERSION = str(MergedVersion(1))


def versions_to_cite(root: Path) -> Callable[[str], str]:
    """The version to write when citing a document now, as `engine-versions cite` prints it with no `--change`: from the
    version index of the default branch, with the tag of the one open Change here that covers it. Where the repository's
    default branch has no commit yet, every document is at its first version; a shallow clone is refused, since it would
    give a wrong number."""
    try:
        index = refresh(root)
    except history.HistoryUnavailable:
        if history.is_shallow(root):
            raise
        return lambda document_uuid: FIRST_VERSION
    change_paths = history.tracked_paths(root, "changes")
    open_changes = open_change_coverage(root, change_paths, index)
    migrating = open_change_migrations(root, change_paths, index)
    return lambda document_uuid: version_to_cite(index, document_uuid, open_changes, None, migrating)


def _open_declarations(root: Path, paths: Iterable[str], index: VersionIndex) -> list[ChangeDeclaration]:
    """Each Change record in the working tree that has not reached the default branch."""
    found = []
    for relative in sorted(path for path in paths if is_change_record_path(path)):
        declaration = change_declaration((root / relative).read_text(encoding="utf-8"))
        if declaration is not None and store.change_seq(index.conn, declaration.change_uuid) is None:
            found.append(declaration)
    return found


def open_change_coverage(root: Path, paths: Iterable[str], index: VersionIndex) -> dict[str, frozenset[str]]:
    """Each Change record in the working tree that has not reached the default branch, to the documents it covers."""
    return {d.change_uuid: frozenset(item.document_uuid for item in d.covered) for d in _open_declarations(root, paths, index)}


def open_change_migrations(root: Path, paths: Iterable[str], index: VersionIndex) -> dict[str, frozenset[str]]:
    """Each such Change that covers a document as `migrated`, to those documents."""
    found = {}
    for declaration in _open_declarations(root, paths, index):
        migrated = frozenset(item.document_uuid for item in declaration.covered if item.effect == MIGRATING_EFFECT)
        if migrated:
            found[declaration.change_uuid] = migrated
    return found


# ---------- the retired read point ----------

NumberAt = Callable[[str, str], int | None]  # a document's number at a commit on the line; None where it cannot be told
_RESULT_READ_AT = re.compile(r"^read_at_commit:[ \t]*['\"]?(?P<commit>[0-9a-f]{40}|[0-9a-f]{64})['\"]?[ \t]*\n", re.MULTILINE)
_OWN_READ_AT = re.compile(r"(?P<key>\bread_at_commit:[ \t]*)['\"]?(?P<commit>[0-9a-f]{40}|[0-9a-f]{64})['\"]?")
_FLOW_OBJECT = re.compile(r"\{[^{}]*\bdocument_uuid:[^{}]*\}")
_HAS_VERSION = re.compile(r"\bversion:")
_WORKSPACE = re.compile(r"\bworkspace_uuid:")


@dataclass(frozen=True)
class Versioned:
    text: str
    rewritten: int
    unresolved: int  # read points left in place: a document held elsewhere, or a commit off the line


def _versioned_flow(entry: str, result_commit: str | None, number_at: NumberAt) -> tuple[str, int, int]:
    document = _DOCUMENT_UUID.search(entry)
    if document is None or _WORKSPACE.search(entry):
        return entry, 0, int(bool(_OWN_READ_AT.search(entry)) or result_commit is not None)
    own = _OWN_READ_AT.search(entry)
    commit = own.group("commit") if own else None if _HAS_VERSION.search(entry) else result_commit
    if commit is None:
        return entry, 0, 0
    number = number_at(document.group("uuid"), commit)
    if number is None:
        return entry, 0, 1
    if own:
        return _OWN_READ_AT.sub(f"version: {MergedVersion(number)}", entry, count=1), 1, 0
    return entry[:-1].rstrip() + f", version: {MergedVersion(number)}}}", 1, 0


def _block_items(lines: list[str]) -> list[tuple[int, int]]:
    """Each block-style list item holding a `document_uuid:` line: its first line and the line after its last."""
    items = []
    for start, line in enumerate(lines):
        item = _ITEM_START.match(line)
        if item is None or "{" in line:
            continue
        indent = len(item.group("indent"))
        end = start + 1
        while (
            end < len(lines)
            and lines[end].strip()
            and len(lines[end]) - len(lines[end].lstrip()) > indent
            and not lines[end].lstrip().startswith("- ")
        ):
            end += 1
        if any(_DOCUMENT_UUID.search(lines[n]) for n in range(start, end)):
            items.append((start, end))
    return items


def versioned_read_points(front_matter: str, number_at: NumberAt) -> Versioned:
    """The front matter with each retired read-at commit turned into the version it named: a citation's own becomes its
    `version`, and the result's is written into each citation that names neither, then removed. A read point that
    cannot be told (a document held elsewhere, a commit off the line) is left, and counted."""
    result = _RESULT_READ_AT.search(front_matter)
    result_commit = result.group("commit") if result else None
    rewritten = unresolved = 0
    lines = front_matter.splitlines(keepends=True)
    for position, line in enumerate(lines):

        def flow(match: re.Match[str]) -> str:
            nonlocal rewritten, unresolved
            text, done, left = _versioned_flow(match.group(0), result_commit, number_at)
            rewritten, unresolved = rewritten + done, unresolved + left
            return text

        lines[position] = _FLOW_OBJECT.sub(flow, line)
    for start, end in reversed(_block_items(lines)):
        block = "".join(lines[start:end])
        document = _DOCUMENT_UUID.search(block)
        own = _OWN_READ_AT.search(block)
        if document is None or (own is None and (_HAS_VERSION.search(block) or result_commit is None)):
            continue
        number = None if _WORKSPACE.search(block) else number_at(document.group("uuid"), own.group("commit") if own else str(result_commit))
        if number is None:
            unresolved += 1
            continue
        rewritten += 1
        if own:
            lines[start:end] = _OWN_READ_AT.sub(f"version: {MergedVersion(number)}", block, count=1).splitlines(keepends=True)
        else:
            indent = " " * (len(lines[start]) - len(lines[start].lstrip()) + 2)
            lines.insert(end, f"{indent}version: {MergedVersion(number)}\n")
    text = "".join(lines)
    if result is not None and not unresolved:
        text = _RESULT_READ_AT.sub("", text, count=1)
    return Versioned(text, rewritten, unresolved)


def has_read_points(text: str) -> bool:
    split = split_front_matter(text)
    return split.front_matter_text is not None and "read_at_commit:" in split.front_matter_text


def versioned_text(text: str, number_at: NumberAt) -> Versioned:
    split = split_front_matter(text)
    if split.front_matter_text is None or "read_at_commit:" not in split.front_matter_text:
        return Versioned(text, 0, 0)
    found = versioned_read_points(split.front_matter_text, number_at)
    changed = found.text != split.front_matter_text
    return Versioned("---\n" + found.text + "---\n" + split.body if changed else text, found.rewritten, found.unresolved)


def number_at_commit(index: VersionIndex, root: Path) -> NumberAt:
    """A document's number at a commit, from the version index: None for a document this repository's history does not
    hold, or a commit off the default branch's first-parent line."""

    def number_at(document_uuid: str, commit: str) -> int | None:
        if not store.document_is_known(index.conn, document_uuid):
            return None
        try:
            return queries.document_number(index, document_uuid, queries.line_position(index, root, commit))
        except queries.NotOnLine:
            return None

    return number_at
