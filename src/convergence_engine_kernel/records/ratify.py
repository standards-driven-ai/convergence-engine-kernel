"""Ratifying a record: the one call that checks the member's grant and writes the mark (guideline:members-and-grants).

The use-case reads the record and the members and grants it relies on, checks the grant chain, and writes the mark only
when nothing is wrong. Any error while checking refuses the mark: the check fails closed. A record holds one mark: until it
is merged to the default branch it is not sealed, so a later mark replaces the earlier one; once merged with a mark, it is
sealed and a new mark is refused.
"""

import datetime
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Any

from convergence_engine_kernel.discovery.manifest import STANDARD_MODULES_DIRECTORY
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import split_front_matter, yaml_quoted
from convergence_engine_kernel.grants.chain import GrantRecords, chain_problems, grant_problems, grant_records
from convergence_engine_kernel.grants.coverage import record_coverage
from convergence_engine_kernel.grants.model import BOOTSTRAP_BASIS, GRANT_CAPABILITY, UNNARROWED_COVERAGE, Coverage, Mark
from convergence_engine_kernel.grants.records import GrantVocabularies, fields_of, grant_from_fields, read_members_and_grants
from convergence_engine_kernel.grants.workspaces import WORKSPACE_IDENTITY_FILE, WorkspaceRecords
from convergence_engine_kernel.lint.checks import Vocabularies, mark_problems
from convergence_engine_kernel.lint.config import LintConfig
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE
from convergence_engine_kernel.record_kinds import GRANT_KIND, RELATIONSHIP_FIELDS, LocatedRecord, RecordKinds
from convergence_engine_kernel.review.git import default_branch, file_at
from convergence_engine_kernel.utc_times import as_aware_time, utc_text
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

# Slugs, kinds and UUIDs are written bare, as hand-written marks keep them; any other text is quoted.
_BARE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
# A mark is written before these fields, so it sits after the record's own facts and before what it relates to.
_FIELDS_AFTER_THE_MARK = (*RELATIONSHIP_FIELDS, "related_records", "related_paths")


@dataclass(frozen=True)
class Ratification:
    """What the member states when signing; the grant is the UUID of the grant the member signs under, if any."""

    member_uuid: str
    ratified_on: datetime.date
    source: str | None  # where the member signed; None for an approval stated to an agent, which records no session
    grant_uuid: str | None = None
    grant_workspace_uuid: str | None = None
    stated_at: str | None = None


@dataclass(frozen=True)
class RatifyResult:
    path: Path
    warnings: tuple[str, ...]


def _flow(mapping: dict[str, object]) -> str:
    """A YAML flow mapping on one line: strings quoted, lists and mappings inline."""

    def value(item: object) -> str:
        if item is None:
            return "null"
        if isinstance(item, dict):
            return _flow(item)
        if isinstance(item, list):
            return "[" + ", ".join(value(entry) for entry in item) + "]"
        if isinstance(item, datetime.date):
            return item.isoformat()
        text = str(item)
        return text if _BARE.match(text) else yaml_quoted(text)

    return "{" + ", ".join(f"{key}: {value(item)}" for key, item in mapping.items()) + "}"


def mark_line(ratification: Ratification, capability: str, grant_title: str | None, coverage: Coverage | None) -> str:
    """The `ratified:` line, its keys in the order every mark keeps."""
    mark: dict[str, object] = {"member_uuid": ratification.member_uuid, "capability": capability}
    if ratification.grant_uuid is not None:
        grant: dict[str, object] = {"record_kind": GRANT_KIND, "record_uuid": ratification.grant_uuid, "record_title": grant_title}
        if ratification.grant_workspace_uuid is not None:
            grant["workspace_uuid"] = ratification.grant_workspace_uuid
        mark["grant"] = grant
        mark["covered_as"] = coverage.as_mapping() if coverage is not None else None
    mark["ratified_on"] = ratification.ratified_on
    if ratification.source is not None:
        mark["source"] = ratification.source
    if ratification.stated_at is not None:
        stated_at = as_aware_time(ratification.stated_at)
        mark["stated_at"] = utc_text(stated_at) if stated_at is not None else ratification.stated_at
    return "ratified: " + _flow(mark) + "\n"


def with_mark(text: str, line: str) -> str:
    """The record with its mark inserted into the front matter, before the fields that relate it to other records."""
    split = split_front_matter(text)
    if split.front_matter_text is None:
        raise InvalidArgument("the record has no front matter to write the mark into")
    lines = split.front_matter_text.splitlines(keepends=True)
    position = next((index for index, entry in enumerate(lines) if entry.split(":", 1)[0] in _FIELDS_AFTER_THE_MARK), len(lines))
    return "---\n" + "".join([*lines[:position], line, *lines[position:]]) + "---\n" + split.body


def without_mark(text: str) -> str:
    """The record with its `ratified` mark, flow or block style, taken out of the front matter."""
    split = split_front_matter(text)
    if split.front_matter_text is None:
        return text
    kept: list[str] = []
    in_mark = False
    for entry in split.front_matter_text.splitlines(keepends=True):
        if entry.startswith("ratified:"):
            in_mark = True
            continue
        if in_mark and entry[:1] in (" ", "\t"):
            continue
        in_mark = False
        kept.append(entry)
    return "---\n" + "".join(kept) + "---\n" + split.body


def is_sealed(root: Path, record_path: str) -> bool:
    """Whether the record is on the default branch with a mark: merged and in force, so its mark is never replaced."""
    branch = default_branch(root)
    if branch is None:
        return False
    merged = file_at(root, branch, record_path)
    if merged is None:
        return False
    merged_fields = fields_of(merged)
    return merged_fields is not None and "ratified" in merged_fields


def _engine_uuid(root: Path, config: LintConfig) -> str | None:
    if config.engine_identity_file is None:
        return None
    try:
        identity = load_yaml((root / config.engine_identity_file).read_text(encoding="utf-8"))
    except (OSError, YAMLError) as error:
        raise InvalidArgument(f"the engine identity file cannot be read, so no grant can be checked: {error}") from error
    engine_uuid = identity.get("engine_uuid") if isinstance(identity, dict) else None
    if not isinstance(engine_uuid, str):
        raise InvalidArgument("the engine identity file names no engine_uuid, so no grant can be checked")
    return engine_uuid


def _local_records(root: Path, kinds: RecordKinds, vocabularies: GrantVocabularies) -> GrantRecords:
    texts = [
        (path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
        for directory in ("members", "grants")
        for path in sorted((root / directory).glob("*.md"))
    ]
    return grant_records(*read_members_and_grants(texts, kinds, vocabularies))


def _locate_record(root: Path, record_path: PurePosixPath, kinds: RecordKinds, project: str | None) -> LocatedRecord | None:
    """The record at a path: read relative to its project when it sits in one, else relative to the standard module it sits in,
    when it sits in one under `standard-modules/`."""
    if project is not None:
        return kinds.locate(record_path.relative_to(project))
    if record_path.parts[:1] == (STANDARD_MODULES_DIRECTORY,):
        module_root = next((parent for parent in record_path.parents if (root / parent / MANIFEST_FILE).is_file()), None)
        if module_root is not None and module_root != PurePosixPath("."):
            return kinds.locate(record_path.relative_to(module_root), expected_scope=module_root.name)
    return kinds.locate(record_path)


def _members_and_grants_govern(root: Path, config: LintConfig) -> bool:
    """Whether members and grants govern the repository: it is a workspace, or names the workspace that holds them. The
    kernel, the standards repository, the engines and the steward are neither."""
    return config.is_workspace or config.members_and_grants_workspace_uuid is not None or (root / WORKSPACE_IDENTITY_FILE).is_file()


def ratify_record(
    root: Path,
    record_path: str,
    ratification: Ratification,
    config: LintConfig,
    kinds: RecordKinds,
    vocabularies: Vocabularies,
    read_workspace: Callable[[str], WorkspaceRecords],
    module_slug_by_signed_kind: Mapping[str, str],
    project: str | None,
) -> RatifyResult:
    """Check the grant and write the mark; InvalidArgument, naming every problem, when the mark cannot be written. `kinds` and
    `vocabularies` are those in force where the record sits, the selected standard modules' included: in `project` when it sits
    in one, else at `root`. `module_slug_by_signed_kind` maps each signed kind a selected standard module declares to that
    module's slug, which the mark records in its coverage so a grant may name the module's capability qualified by it."""
    path = root / record_path
    located = _locate_record(root, PurePosixPath(record_path), kinds, project)
    if located is None or not path.is_file():
        raise InvalidArgument(f"{record_path} is not a record in this repository")
    kind = located.kind
    if kind.signed_by is None:
        raise InvalidArgument(f"a {kind.name} is not signed into force")
    text = path.read_text(encoding="utf-8")
    fields = fields_of(text)
    if fields is None:
        raise InvalidArgument(f"{record_path}'s front matter does not parse")
    if "ratified" in fields:
        if is_sealed(root, record_path):
            raise InvalidArgument(f"{record_path} is already ratified on the default branch, so it is sealed; a later record changes it")
        text = without_mark(text)
    grant_vocabularies = GrantVocabularies.of(vocabularies)
    if kind.signed_by not in grant_vocabularies.capabilities:
        raise InvalidArgument(f"`{kind.signed_by}` is not in registry:capabilities, nor signs a kind of a standard module selected here")
    is_root = kind.name == GRANT_KIND and fields.get("basis") == BOOTSTRAP_BASIS

    warnings: list[str] = []
    grant_title: str | None = None
    coverage: Coverage | None = None
    if ratification.grant_uuid is None:
        if is_root and fields.get("member_uuid") != ratification.member_uuid:
            raise InvalidArgument("a root grant is signed by its own holder")
        cutoff = config.grants_required_from_on
        if not is_root and cutoff is not None and ratification.ratified_on >= cutoff:
            warnings.append(f"this mark names no grant, on or after {cutoff} (GRANT_MISSING)")
    else:
        if is_root:
            raise InvalidArgument("a root grant's mark names no grant")
        if not _members_and_grants_govern(root, config):
            raise InvalidArgument(
                "an official repository's marks name no grant and no workspace: members and grants do not govern here, so"
                " ratify without --grant-uuid (guideline:members-and-grants § Where Members and Grants Are Read, 1)"
            )
        workspace_uuid = ratification.grant_workspace_uuid
        if workspace_uuid is None:
            records = _local_records(root, kinds, grant_vocabularies)
        else:
            found = read_workspace(workspace_uuid)
            if found.unresolved is not None:
                raise InvalidArgument(f"the grant cannot be checked: {found.unresolved}")
            records = grant_records(*read_members_and_grants(found.texts, kinds, grant_vocabularies))
        grant = records.grants.get(ratification.grant_uuid)
        if grant is None:
            raise InvalidArgument(f"grant {ratification.grant_uuid} is not a grant where members and grants are held")
        grant_title = grant.title
        mark = Mark(
            member_uuid=ratification.member_uuid,
            capability=kind.signed_by,
            grant_uuid=grant.grant_uuid,
            grant_workspace_uuid=workspace_uuid,
            ratified_on=ratification.ratified_on,
            covered_as=None,
        )
        if kind.name == GRANT_KIND:
            coverage = UNNARROWED_COVERAGE
            problems = _signing_a_grant_problems(record_path, fields, replace(mark, covered_as=coverage), records, grant_vocabularies)
        else:
            computed = record_coverage(
                kind.name, fields, _engine_uuid(root, config), kind.signed_by, module_slug_by_signed_kind.get(kind.name)
            )
            if isinstance(computed, str):
                raise InvalidArgument(f"the grant cannot be checked: {computed}")
            coverage = computed
            problems = chain_problems(replace(mark, covered_as=coverage), records)
        if problems:
            raise InvalidArgument("the grant does not entitle this mark: " + "; ".join(problems))

    line = mark_line(ratification, kind.signed_by, grant_title, coverage)
    written = load_yaml(line)["ratified"]
    problems = mark_problems(written, kind.signed_by)
    if problems:
        raise InvalidArgument("the mark would be malformed: " + "; ".join(problems))
    path.write_text(with_mark(text, line), encoding="utf-8")
    return RatifyResult(path=path, warnings=tuple(warnings))


def _signing_a_grant_problems(
    record_path: str, fields: dict[str, Any], mark: Mark, records: GrantRecords, vocabularies: GrantVocabularies
) -> list[str]:
    """A grant being signed is checked as the newest link of its chain: its holder is a member, and the signer gives only
    what the signer's own grant holds."""
    granted = grant_from_fields(record_path, fields, vocabularies, GRANT_CAPABILITY)
    if granted is None:
        return ["the grant being signed cannot be read; lint names what is wrong with it"]
    signed = replace(granted, mark=mark)
    return grant_problems(signed, grant_records([*records.grants.values(), signed], records.members.values()))
