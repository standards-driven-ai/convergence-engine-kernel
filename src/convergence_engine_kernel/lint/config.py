"""Reading and validating `.engine-lint.yaml`."""

import datetime
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.checks import ForbiddenTerm
from convergence_engine_kernel.lint.code_hosts import (
    CODE_HOST_ACKNOWLEDGEMENT_KEY,
    DEFAULT_CODE_HOST,
    is_code_host,
    untested_code_host_explanation,
)
from convergence_engine_kernel.lint.findings import CHECK_IDS, DEFAULT_SEVERITIES, FAIL_CLOSED_CHECK_IDS, NOTICE_CHECK_IDS, SEVERITIES
from convergence_engine_kernel.lint.text_checks import CITATION_TOKEN
from convergence_engine_kernel.record_kinds import RecordKinds
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

CONFIG_FILE = ".engine-lint.yaml"
MERGE_POLICY_KEYS = ("changes_required", "squash_merge_allowed")  # guideline:changes-and-commits § Merge Policy
_KEYS = (
    "governed_dirs",
    "index_registries",
    "engine_identity_file",
    "forbidden_terms",
    "scanned_suffixes",
    "excluded_dirs",
    "forbidden_term_exempt_files",
    "prose_citation_exempt_dirs",
    "content_exempt_paths",
    "pending_citations",
    "members_and_grants_workspace_uuid",
    "grants_required_from_on",
    "grant_expiry_required",
    "workspace_identity_file",
    "checks",
    "extensions",
    "decisions_require_principles",
    "module_placement_root",
    "personal_data_permitted",
    "changes_required",
    "squash_merge_allowed",
    "code_host",
    "code_host_untested_acknowledged",
)


@dataclass(frozen=True)
class LintConfig:
    governed_dirs: tuple[str, ...]
    index_registries: dict[str, str]
    engine_identity_file: str | None
    forbidden_terms: list[ForbiddenTerm]
    scanned_suffixes: tuple[str, ...]
    excluded_dirs: tuple[str, ...]
    forbidden_term_exempt_files: tuple[str, ...]
    prose_citation_exempt_dirs: tuple[str, ...]
    pending_citations: frozenset[tuple[str, str]]
    severities: dict[str, str]
    members_and_grants_workspace_uuid: str | None = None
    grants_required_from_on: datetime.date | None = None
    grant_expiry_required: bool = False
    workspace_identity_file: str | None = None
    extensions: tuple[str, ...] = ()  # the selected standard modules' check providers to run, by provider slug
    content_exempt_paths: tuple[str, ...] = ()  # files or directories whose Markdown is not content (CONTENT_OUTSIDE_KINDS)
    decisions_require_principles: bool = False  # every Decision names the principles that ground it (DECISION_PRINCIPLES)
    personal_data_permitted: bool = False  # the repository may hold personal data, such as a member cited by name
    module_placement_root: str | None = (
        None  # where the classified standard modules sit; checks their values and places (MODULE_CLASSIFICATION)
    )
    changes_required: bool = True  # every commit names its Change; one with none is refused (guideline:changes-and-commits)
    squash_merge_allowed: bool = False  # a squash commit may carry several Changes, each storing its changed_paths
    code_host: str = DEFAULT_CODE_HOST  # the host serving our own repositories, whose file links OWN_FILE_BY_PATH refuses

    @property
    def is_workspace(self) -> bool:
        """A workspace names its identity file; the kernel, the standards repository, an engine and the steward do not."""
        return self.workspace_identity_file is not None


def _string_list(raw: dict[str, Any], key: str) -> tuple[str, ...]:
    value = raw.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise MalformedRecord(f"{CONFIG_FILE}: {key} must be a list of strings")
    return tuple(value)


def _pending_citations(raw: dict[str, Any]) -> frozenset[tuple[str, str]]:
    """Citations of records named before they exist, each listed until its record is created."""
    cited: list[tuple[str, str]] = []
    for value in _string_list(raw, "pending_citations"):
        match = CITATION_TOKEN.match(value)
        if not match:
            raise MalformedRecord(f"{CONFIG_FILE}: pending_citations entries are `kind:slug`, not {value}")
        cited.append((match.group(1), match.group(2)))
    return frozenset(cited)


def _code_host(raw: dict[str, Any]) -> str:
    """`code_host`, any host name; one other than GitHub's only once a member has acknowledged what is untested there."""
    code_host = raw.get("code_host", DEFAULT_CODE_HOST)
    if not is_code_host(code_host):
        raise MalformedRecord(f"{CONFIG_FILE}: code_host is a lowercase host name, such as {DEFAULT_CODE_HOST}")
    acknowledged = raw.get(CODE_HOST_ACKNOWLEDGEMENT_KEY)
    if code_host != DEFAULT_CODE_HOST and acknowledged != code_host:
        raise MalformedRecord(f"{CONFIG_FILE}: {untested_code_host_explanation(code_host)}")
    if acknowledged is not None and acknowledged != code_host:
        raise MalformedRecord(f"{CONFIG_FILE}: {CODE_HOST_ACKNOWLEDGEMENT_KEY} names {acknowledged}, which code_host does not")
    return str(code_host)


def config_from_mapping(raw: Any, kinds: RecordKinds, provider_check_ids: frozenset[str] = frozenset()) -> LintConfig:
    """`provider_check_ids` are the check IDs that the providers of the selected standard modules, and of the standard modules the
    repository holds, declare; `checks` may also set them."""
    if not isinstance(raw, dict):
        raise MalformedRecord(f"{CONFIG_FILE} must be a YAML mapping")
    unknown = sorted(set(raw) - set(_KEYS))
    if unknown:
        raise MalformedRecord(f"{CONFIG_FILE}: unknown keys {', '.join(unknown)}")

    index_registries = raw.get("index_registries", {})
    if not isinstance(index_registries, dict) or not all(
        isinstance(path, str) and kind in kinds.names for path, kind in index_registries.items()
    ):
        raise MalformedRecord(f"{CONFIG_FILE}: index_registries maps a registry path to a record kind ({', '.join(kinds.names)})")

    identity_file = raw.get("engine_identity_file")
    if identity_file is not None and (not isinstance(identity_file, str) or not identity_file):
        raise MalformedRecord(f"{CONFIG_FILE}: engine_identity_file must be a path")

    terms_raw = raw.get("forbidden_terms", [])
    if not isinstance(terms_raw, list) or not all(
        isinstance(entry, dict) and set(entry) == {"term", "say_instead"} and all(isinstance(v, str) and v for v in entry.values())
        for entry in terms_raw
    ):
        raise MalformedRecord(f"{CONFIG_FILE}: forbidden_terms entries hold exactly term and say_instead")

    checks_raw = raw.get("checks", {})
    if not isinstance(checks_raw, dict):
        raise MalformedRecord(f"{CONFIG_FILE}: checks maps a check ID to a severity")
    known_check_ids = (*CHECK_IDS, *sorted(provider_check_ids))
    for check_id, severity in checks_raw.items():
        if check_id not in known_check_ids or severity not in SEVERITIES:
            raise MalformedRecord(f"{CONFIG_FILE}: checks.{check_id} must be a known check set to {', '.join(SEVERITIES)}")
        if check_id in FAIL_CLOSED_CHECK_IDS and severity != "blocking":
            raise MalformedRecord(f"{CONFIG_FILE}: checks.{check_id} fails closed and is always blocking")
    defaults = {
        check_id: DEFAULT_SEVERITIES.get(check_id, "notice" if check_id in NOTICE_CHECK_IDS else "blocking") for check_id in known_check_ids
    }
    personal_data = raw.get("personal_data_permitted", False)
    if not isinstance(personal_data, bool):
        raise MalformedRecord(f"{CONFIG_FILE}: personal_data_permitted is true or false")
    require_principles = raw.get("decisions_require_principles", False)
    if not isinstance(require_principles, bool):
        raise MalformedRecord(f"{CONFIG_FILE}: decisions_require_principles is true or false")
    placement_root = raw.get("module_placement_root")
    if placement_root is not None and (not isinstance(placement_root, str) or not placement_root or placement_root.startswith("/")):
        raise MalformedRecord(
            f"{CONFIG_FILE}: module_placement_root is the directory, relative to the root, where classified standard modules sit"
        )
    merge_policy = {key: raw.get(key, False) for key in MERGE_POLICY_KEYS}
    for key, value in merge_policy.items():
        if not isinstance(value, bool):
            raise MalformedRecord(f"{CONFIG_FILE}: {key} is true or false")
    code_host = _code_host(raw)
    if require_principles:
        defaults["DECISION_PRINCIPLES"] = "blocking"  # required here, so a Decision without them fails
    severities = defaults | dict(checks_raw)
    extensions = _string_list(raw, "extensions")
    if len(set(extensions)) != len(extensions):
        raise MalformedRecord(f"{CONFIG_FILE}: extensions lists each check provider once")

    return LintConfig(
        governed_dirs=_string_list(raw, "governed_dirs"),
        index_registries=dict(index_registries),
        engine_identity_file=identity_file,
        forbidden_terms=[ForbiddenTerm(term=entry["term"], say_instead=entry["say_instead"]) for entry in terms_raw],
        scanned_suffixes=_string_list(raw, "scanned_suffixes"),
        excluded_dirs=_string_list(raw, "excluded_dirs"),
        forbidden_term_exempt_files=(CONFIG_FILE, *_string_list(raw, "forbidden_term_exempt_files")),
        prose_citation_exempt_dirs=_string_list(raw, "prose_citation_exempt_dirs"),
        pending_citations=_pending_citations(raw),
        severities=severities,
        extensions=extensions,
        content_exempt_paths=_string_list(raw, "content_exempt_paths"),
        decisions_require_principles=require_principles,
        personal_data_permitted=personal_data,
        module_placement_root=placement_root.rstrip("/") if placement_root else None,
        code_host=code_host,
        **merge_policy,
        **_grant_settings(raw),
    )


def _grant_settings(raw: dict[str, Any]) -> dict[str, Any]:
    """Where a repository's members and grants live, and when its marks must name a grant (guideline:members-and-grants)."""
    workspace_uuid = raw.get("members_and_grants_workspace_uuid")
    if workspace_uuid is not None and uuid_version(workspace_uuid) != 4:
        raise MalformedRecord(f"{CONFIG_FILE}: members_and_grants_workspace_uuid must be the workspace's version 4 UUID")
    required_from = raw.get("grants_required_from_on")
    if required_from is not None and (not isinstance(required_from, datetime.date) or isinstance(required_from, datetime.datetime)):
        raise MalformedRecord(f"{CONFIG_FILE}: grants_required_from_on must be a date (YYYY-MM-DD)")
    expiry_required = raw.get("grant_expiry_required", False)
    if not isinstance(expiry_required, bool):
        raise MalformedRecord(f"{CONFIG_FILE}: grant_expiry_required must be true or false")
    identity_file = raw.get("workspace_identity_file")
    if identity_file is not None and (not isinstance(identity_file, str) or not identity_file):
        raise MalformedRecord(f"{CONFIG_FILE}: workspace_identity_file must be a path")
    return {
        "members_and_grants_workspace_uuid": workspace_uuid,
        "grants_required_from_on": required_from,
        "grant_expiry_required": expiry_required,
        "workspace_identity_file": identity_file,
    }


def members_and_grants_workspace_uuid_in(text: str | None, source: str) -> str | None:
    """The members_and_grants_workspace_uuid a `.engine-lint.yaml`'s text names; None when the file is absent or names
    none. MalformedRecord, naming `source`, when it does not parse or the value is not a workspace's UUID."""
    if text is None:
        return None
    try:
        raw = load_yaml(text)
    except YAMLError as error:
        raise MalformedRecord(f"{CONFIG_FILE} {source} does not parse: {str(error).splitlines()[0]}") from error
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise MalformedRecord(f"{CONFIG_FILE} {source} must be a mapping")
    workspace_uuid: str | None = _grant_settings(raw)["members_and_grants_workspace_uuid"]
    return workspace_uuid


def read_config(root: Path, kinds: RecordKinds, provider_check_ids: frozenset[str] = frozenset()) -> LintConfig:
    path = root / CONFIG_FILE
    if not path.is_file():
        raise MalformedRecord(f"{CONFIG_FILE} not found in {root}; lint needs it to know what is governed")
    try:
        raw = load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedRecord(f"{CONFIG_FILE} does not parse: {str(error).splitlines()[0]}") from error
    return config_from_mapping(raw, kinds, provider_check_ids)


@dataclass(frozen=True)
class MergePolicy:
    """How a repository's commits reach its default branch (guideline:changes-and-commits § Merge Policy)."""

    changes_required: bool = True
    squash_merge_allowed: bool = False


def merge_policy_in(root: Path) -> MergePolicy:
    """The merge policy `.engine-lint.yaml` at `root` sets, read without the rest of lint; the defaults when there is none.
    MalformedRecord when the file does not parse or a key is not true or false."""
    path = root / CONFIG_FILE
    if not path.is_file():
        return MergePolicy()
    try:
        raw = load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedRecord(f"{CONFIG_FILE} does not parse: {str(error).splitlines()[0]}") from error
    raw = raw if isinstance(raw, dict) else {}
    defaults = MergePolicy()
    values = {key: raw.get(key, getattr(defaults, key)) for key in MERGE_POLICY_KEYS}
    for key, value in values.items():
        if not isinstance(value, bool):
            raise MalformedRecord(f"{CONFIG_FILE}: {key} is true or false")
    return MergePolicy(**values)
