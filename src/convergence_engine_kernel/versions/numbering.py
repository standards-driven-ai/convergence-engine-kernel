"""Writing a citation's version: the form to cite now, and pending versions rewritten to their numbers once merged.

A pending version `v{base}+{tag}` becomes `v{n}` once the Change its tag names reaches the default branch
(guideline:versioning § Citations). The rewrite touches only the `version` of a citation, so the Change that carries it
covers each citing record as `migrated`, which raises no number. Nothing here assumes a version has a Change: `v{n}`
names any version the record has had, its first included.
"""

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.versions import queries, store
from convergence_engine_kernel.versions.change_records import change_declaration, is_change_record_path
from convergence_engine_kernel.versions.index import VersionIndex
from convergence_engine_kernel.versions.version_form import MergedVersion, PendingVersion, change_tag, parsed_version

_RECORD_UUID = re.compile(r"\brecord_uuid:[ \t]*['\"]?(?P<uuid>[0-9a-f-]{36})['\"]?")
_VERSION = re.compile(r"(?P<key>\bversion:[ \t]*)(?P<quote>['\"]?)(?P<version>v[0-9]+\+[0-9a-f]+)(?P=quote)")
_ITEM_START = re.compile(r"^(?P<indent>[ \t]*)-[ \t]")

NumberOf = Callable[[str, PendingVersion], int | None]  # the number a record's pending version took once merged


@dataclass(frozen=True)
class Numbered:
    text: str
    rewritten: int


def _entry_record(lines: list[str], index: int) -> str | None:
    """The record a `version` line's reference object names: on its own line in flow style, else on a line of the same
    list item or mapping above it."""
    found = _RECORD_UUID.search(lines[index])
    if found:
        return found.group("uuid")
    for line in reversed(lines[:index]):
        found = _RECORD_UUID.search(line)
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
        record_uuid = _entry_record(lines, position) if _VERSION.search(line) else None
        if record_uuid is None:
            continue

        def numbered(match: re.Match[str], record_uuid: str = record_uuid) -> str:
            nonlocal rewritten
            version = parsed_version(match.group("version"))
            number = number_of(record_uuid, version) if isinstance(version, PendingVersion) else None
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
    """A pending version's number from the version index: the record's number once its Change reached the line."""

    def number_of(record_uuid: str, version: PendingVersion) -> int | None:
        found = queries.pending_number(index, record_uuid, version)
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


def version_to_cite(index: VersionIndex, record_uuid: str, open_changes: Mapping[str, frozenset[str]], change_uuid: str | None) -> str:
    """The version to write when citing a record now: `v{n}` for what has merged, or `v{n}+{tag}` for the version an open
    Change of this request makes. `open_changes` maps each Change in the working tree, not yet merged, to the records it
    covers. The tag is unique among every Change covering the record."""
    current = queries.record_number(index, record_uuid)
    covering = sorted(change for change, records in open_changes.items() if record_uuid in records)
    if change_uuid is not None:
        if change_uuid not in covering:
            raise InvalidArgument(f"Change {change_uuid} is not open here covering {record_uuid}")
        covering = [change_uuid]
    if not covering:
        return str(MergedVersion(current))
    if len(covering) > 1:
        raise InvalidArgument(f"several open Changes cover {record_uuid} ({', '.join(covering)}): name one with --change")
    merged = [row.change_uuid for row in store.record_versions(index.conn, record_uuid)]
    others = [*merged, *(change for change, records in open_changes.items() if record_uuid in records)]
    return str(PendingVersion(current, change_tag(covering[0], others)))


def open_change_coverage(root: Path, paths: Iterable[str], index: VersionIndex) -> dict[str, frozenset[str]]:
    """Each Change record in the working tree that has not reached the default branch, to the records it covers."""
    found = {}
    for relative in sorted(path for path in paths if is_change_record_path(path)):
        declaration = change_declaration((root / relative).read_text(encoding="utf-8"))
        if declaration is not None and store.change_seq(index.conn, declaration.change_uuid) is None:
            found[declaration.change_uuid] = frozenset(item.record_uuid for item in declaration.covered)
    return found
