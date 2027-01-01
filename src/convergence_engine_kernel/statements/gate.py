"""The gate that runs before a merge (`guideline:members-and-grants` § Signed Statements).

Every requirement `statements.coverage` finds is met by a statement, new in the request, signed over its exact bytes by a
key the member's record listed before the request, whose digests match each covered record before and after and whose
chain names the statement that last covered it. Statements are append only and each UUID counts once; a statement
covers nothing the request did not need. Symbolic links and submodules are refused. A Change that carries a
guardrail's pass in place of a signature names the run log, added in the same request, that shows the pass.

It applies only where members and grants govern, a workspace or a repository naming the workspace that holds them. In an
official repository it does not apply: GitHub permissions and signed commits govern there for now, and the gate reads no
workspace.
"""

import datetime
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.git_repository import WORKING_TREE, git
from convergence_engine_kernel.grants.model import BOOTSTRAP_BASIS
from convergence_engine_kernel.grants.records import fields_of
from convergence_engine_kernel.grants.workspaces import (
    WORKSPACE_IDENTITY_FILE,
    WorkspaceRecords,
    is_official_repository,
    members_and_grants_govern,
    official_identity_at,
    records_at,
)
from convergence_engine_kernel.lint.config import ENGINE_LINT_SETTINGS, members_and_grants_workspace_uuid_in, workspace_settings_in
from convergence_engine_kernel.record_kinds import GRANT_KIND, MEMBER_KIND, RecordKinds, RecordLocator
from convergence_engine_kernel.statements.coverage import public_keys, requirements
from convergence_engine_kernel.statements.model import (
    SIGNATURE_SUFFIX,
    STATEMENTS_DIRECTORY,
    Statement,
    digest,
    is_statement_path,
    parse_statement,
)
from convergence_engine_kernel.statements.signatures import signature_verifies
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

ReadBytes = Callable[[str], bytes | None]
SYMBOLIC_LINK_MODE, SUBMODULE_MODE = "120000", "160000"
CHANGE_KIND, RUN_LOG_DIRECTORY = "change", "guard-log"
CHANGE_GOVERNING_SETTINGS = "change-governing-configuration"
OFFICIAL_REPOSITORY_GOVERNANCE = (
    "the members-and-grants gate does not apply in an official repository (the kernel, an engine or a standards repository,"
    " which is no workspace and names none): GitHub permissions and signed commits govern it for now"
)
NO_GOVERNANCE = (
    "members and grants do not govern this repository, and it is no official repository (it declares itself neither the"
    " kernel, an engine nor a standards repository), so no mark can be checked and nothing passes"
)


@dataclass(frozen=True)
class ChangedPath:
    status: str  # A, M or D; a rename is a removal and an addition
    path: str
    mode: str  # the git file mode after the change; empty when removed


@dataclass(frozen=True)
class Members:
    """The members as they stood before the request: their keys, the holders of the root grant, and the members the root
    delegated governing configuration files to."""

    keys: Mapping[str, tuple[str, ...]]
    roots: frozenset[str]
    settings_delegates: frozenset[str] = frozenset()


def bytes_at(root: Path, revision: str, path: str) -> bytes | None:
    """A file's stored bytes at a revision, or on disk for the working tree; None when it does not exist there."""
    if revision == WORKING_TREE:
        target = root / path
        return target.read_bytes() if target.is_file() and not target.is_symlink() else None
    shown = subprocess.run(["git", "-C", str(root), "show", f"{revision}:{path}"], capture_output=True, check=False)
    return shown.stdout if shown.returncode == 0 else None


def changed_paths(root: Path, start: str, head: str) -> list[ChangedPath]:
    """Each file changed from `start` to `head`, with its mode; the working tree includes untracked files, as added."""
    revisions = [start] if head == WORKING_TREE else [start, head]
    changes = []
    for line in git(root, "diff", "--raw", "--no-renames", "--no-abbrev", *revisions).splitlines():
        if not line.startswith(":") or "\t" not in line:
            continue
        fields, path = line[1:].split("\t", 1)
        _old_mode, new_mode, _old, _new, status = fields.split()
        changes.append(ChangedPath(status[0], path, "" if status[0] == "D" else new_mode))
    if head == WORKING_TREE:
        for path in git(root, "ls-files", "--others", "--exclude-standard").splitlines():
            if path:
                changes.append(ChangedPath("A", path, SYMBOLIC_LINK_MODE if (root / path).is_symlink() else "100644"))
    return changes


def members_from(records: WorkspaceRecords, kinds: RecordKinds) -> Members:
    keys: dict[str, tuple[str, ...]] = {}
    roots: set[str] = set()
    for path, text in records.texts:
        located = kinds.locate(PurePosixPath(path))
        fields = fields_of(text) if located is not None else None
        if located is None or not fields or not isinstance(fields.get("member_uuid"), str):
            continue
        if located.kind.name == MEMBER_KIND:
            keys.setdefault(fields["member_uuid"], public_keys(fields.get("signing_keys")))
        elif located.kind.name == GRANT_KIND and fields.get("basis") == BOOTSTRAP_BASIS:
            roots.add(fields["member_uuid"])
    return Members(keys, frozenset(roots), settings_delegates(records, kinds))


def settings_delegates(records: WorkspaceRecords, kinds: RecordKinds, on: datetime.date | None = None) -> frozenset[str]:
    """The members holding, in force on `on` (today by default), a grant whose chain holds and which allows
    `change-governing-configuration` and denies it nowhere."""
    from convergence_engine_kernel.grants.chain import grant_problems, grant_records, validity_problem
    from convergence_engine_kernel.grants.records import GrantVocabularies, read_members_and_grants
    from convergence_engine_kernel.vocabularies import kernel_vocabularies

    day = on or datetime.datetime.now(datetime.UTC).date()
    grants, members = read_members_and_grants(records.texts, kinds, GrantVocabularies.of(kernel_vocabularies(kinds)))
    chain = grant_records(grants, members)
    delegates = set()
    for grant in grants:
        naming = [statement for statement in grant.statements if CHANGE_GOVERNING_SETTINGS in statement.capabilities]
        allowed = any(statement.effect == "allow" for statement in naming) and not any(statement.effect == "deny" for statement in naming)
        if allowed and validity_problem(grant, day, chain) is None and not grant_problems(grant, chain):
            delegates.add(grant.member_uuid)
    return frozenset(delegates)


def members_and_grants_workspace_named(root: Path, start: str) -> str | None:
    """The members-and-grants workspace `lint.members_and_grants_workspace_uuid` named at the merge base, so a request that
    changes it cannot move where its own signatures are checked."""
    data = bytes_at(root, start, ENGINE_LINT_SETTINGS)
    return members_and_grants_workspace_uuid_in(data.decode("utf-8", errors="replace") if data is not None else None, "at the merge base")


@dataclass(frozen=True)
class GovernanceFacts:
    """What the tests of governance read from a repository at a revision: its identity files and its lint settings."""

    holds_workspace_identity: bool
    workspace_identity_file: str | None
    members_and_grants_workspace_uuid: str | None


def governance_facts_at(root: Path, revision: str, where: str) -> GovernanceFacts:
    data = bytes_at(root, revision, ENGINE_LINT_SETTINGS)
    named = workspace_settings_in(data.decode("utf-8", errors="replace") if data is not None else None, where)
    return GovernanceFacts(
        holds_workspace_identity=bytes_at(root, revision, WORKSPACE_IDENTITY_FILE) is not None,
        workspace_identity_file=named.workspace_identity_file,
        members_and_grants_workspace_uuid=named.members_and_grants_workspace_uuid,
    )


def members_and_grants_govern_at(root: Path, revision: str, where: str = "at the merge base") -> bool:
    """Whether members and grants govern the repository at `revision` (the working tree included), by its identity file
    and its lint settings there; `where` names the revision in a refusal. The members-and-grants gate decides it at the
    merge base, so a request cannot change it (`guideline:members-and-grants` § Where Members and Grants Are Read, 5)."""
    facts = governance_facts_at(root, revision, where)
    return members_and_grants_govern(
        holds_workspace_identity=facts.holds_workspace_identity,
        workspace_identity_file=facts.workspace_identity_file,
        members_and_grants_workspace_uuid=facts.members_and_grants_workspace_uuid,
    )


def is_official_repository_at(root: Path, revision: str, where: str = "at the merge base") -> bool:
    """Whether the repository is an official one at `revision` (the working tree included), by the one test of an
    official repository (`is_official_repository`): it declares itself the kernel, an engine or a standards repository
    there, and members and grants do not govern it there. The gate does not apply in one
    (`guideline:members-and-grants` § Where Members and Grants Are Read, 1)."""
    facts = governance_facts_at(root, revision, where)
    return is_official_repository(
        holds_official_identity=official_identity_at(root, revision),
        holds_workspace_identity=facts.holds_workspace_identity,
        workspace_identity_file=facts.workspace_identity_file,
        members_and_grants_workspace_uuid=facts.members_and_grants_workspace_uuid,
    )


def members_before(root: Path, start: str, read_workspace: Callable[[str], WorkspaceRecords], kinds: RecordKinds) -> Members:
    """The members as they stood before the request, each source decided at the merge base, so a request here cannot move
    it: the default branch of the workspace the repository named, else the repository's own. Only called where members and
    grants govern (`members_and_grants_govern_at`); never reads the workspace this machine acts for."""
    workspace_uuid = members_and_grants_workspace_named(root, start)
    records = read_workspace(workspace_uuid) if workspace_uuid else records_at(root, start, "the merge base")
    if records.unresolved is not None:
        raise InvalidArgument(f"the members' keys cannot be read: {records.unresolved}")
    return members_from(records, kinds)


def last_statements(statements: Mapping[str, bytes]) -> dict[str, str]:
    """For each covered path, the UUID of the latest statement among `statements` (path to bytes) that covers it."""
    last: dict[str, tuple[datetime.datetime, str]] = {}
    for data in statements.values():
        try:
            statement = parse_statement(data.decode("utf-8"))
        except MalformedRecord, UnicodeDecodeError:
            continue
        for entry in statement.covers:
            if entry.path not in last or last[entry.path][0] < statement.made_at:
                last[entry.path] = (statement.made_at, statement.statement_uuid)
    return {path: uuid for path, (_made_at, uuid) in last.items()}


def merged_statements(root: Path, start: str) -> dict[str, bytes]:
    listed = git(root, "ls-tree", "--name-only", start, f"{STATEMENTS_DIRECTORY}/").splitlines()
    return {path: data for path in listed if is_statement_path(path) and (data := bytes_at(root, start, path)) is not None}


@dataclass(frozen=True)
class GateInput:
    """What the gate reads of one request; the effectful reads are made by `gate_request`."""

    changes: tuple[ChangedPath, ...]
    before: ReadBytes
    after: ReadBytes
    merged: Mapping[str, bytes]  # the statements merged before the request, by path
    members: Members


def _new_statements(gate: GateInput, problems: list[str]) -> list[tuple[str, Statement]]:
    statement_changes = [change for change in gate.changes if change.path.startswith(f"{STATEMENTS_DIRECTORY}/")]
    added = {change.path for change in statement_changes if change.status == "A"}
    used = {path.rsplit("/", 1)[1][16:-5] for path in gate.merged}  # the UUID after `YYYY-MM-DD-HHMM-`
    found: list[tuple[str, Statement]] = []
    for change in statement_changes:
        if change.status != "A":
            problems.append(f"{change.path}: a statement already merged is never changed, moved or removed")
        elif change.path.endswith(SIGNATURE_SUFFIX):
            if change.path[: -len(SIGNATURE_SUFFIX)] not in added:
                problems.append(f"{change.path}: a signature without its statement")
        elif not is_statement_path(change.path):
            problems.append(f"{change.path}: the statements directory holds only statements and their signatures")
        else:
            statement = _verified(change.path, gate, used, problems)
            if statement is not None:
                found.append((change.path, statement))
    return found


def _verified(path: str, gate: GateInput, used: set[str], problems: list[str]) -> Statement | None:
    data, signature = gate.after(path), gate.after(path + SIGNATURE_SUFFIX)
    if data is None or signature is None:
        problems.append(f"{path}: a statement needs its signature beside it, {path}{SIGNATURE_SUFFIX}")
        return None
    try:
        statement = parse_statement(data.decode("utf-8"))
    except (MalformedRecord, UnicodeDecodeError) as error:
        problems.append(f"{path}: {error}")
        return None
    if not path.endswith(f"-{statement.statement_uuid}.yaml"):
        problems.append(f"{path}: its file name ends in its statement_uuid")
        return None
    if statement.statement_uuid in used:
        problems.append(f"{path}: statement {statement.statement_uuid} is already used; a statement counts once")
        return None
    used.add(statement.statement_uuid)
    if not signature_verifies(data, signature, statement.member_uuid, gate.members.keys.get(statement.member_uuid, ())):
        problems.append(
            f"{path}: not signed by a key member {statement.member_uuid}'s record listed before this request, over these exact bytes"
        )
        return None
    return statement


def _link_problems(gate: GateInput) -> list[str]:
    return [
        f"{change.path}: {'a symbolic link' if change.mode == SYMBOLIC_LINK_MODE else 'a submodule'} is refused; "
        "the gate reads records only as files"
        for change in gate.changes
        if change.mode in (SYMBOLIC_LINK_MODE, SUBMODULE_MODE)
    ]


def _shown_by_run_log(data: bytes | None, named: set[str], passed_at: object) -> bool:
    try:
        log = load_yaml((data or b"").decode("utf-8"))
    except YAMLError, UnicodeDecodeError:
        return False
    guardrails = log.get("guardrails") if isinstance(log, dict) else None
    if not isinstance(log, dict) or not isinstance(guardrails, dict):
        return False
    gating = set(guardrails.get("ran") or []) - set(guardrails.get("not_blocking") or [])
    return bool(named) and named <= gating and str(log.get("ran_at")) == str(passed_at)


def _guardrail_pass_problems(gate: GateInput, kinds: RecordLocator) -> list[str]:
    """A Change's `guardrail_passed` names a run log added in this request that ran each named guardrail, at that time."""
    added = {change.path for change in gate.changes if change.status == "A"}
    problems = []
    for change in gate.changes:
        located = kinds.locate(PurePosixPath(change.path))
        data = gate.after(change.path) if located is not None and located.kind.name == CHANGE_KIND else None
        passed = (fields_of(data.decode("utf-8", errors="replace")) or {}).get("guardrail_passed") if data is not None else None
        if not isinstance(passed, Mapping):
            continue
        source = passed.get("source")
        if not isinstance(source, str) or not source.startswith(f"{RUN_LOG_DIRECTORY}/") or source not in added:
            problems.append(f"{change.path}: guardrail_passed.source names the run log added in this request that shows the pass")
        elif not _shown_by_run_log(gate.after(source), set(passed.get("guardrails") or []), passed.get("passed_at")):
            problems.append(f"{change.path}: the run log {source} does not show each named guardrail run, gating, at passed_at")
    return problems


def _coverage_problems(path: str, statement: Statement, gate: GateInput, acceptable: Mapping[str, set[str]]) -> dict[str, str]:
    """Each covered path this statement may count for, or the problem that stops it, keyed by covered path."""
    previous = last_statements(gate.merged)
    outcome: dict[str, str] = {}
    for entry in statement.covers:
        if statement.member_uuid not in acceptable.get(entry.path, set()):
            outcome[entry.path] = f"{path}: covers {entry.path}, which needs no statement from member {statement.member_uuid} here"
        elif entry.before_sha256 != digest(gate.before(entry.path)) or entry.after_sha256 != digest(gate.after(entry.path)):
            outcome[entry.path] = f"{path}: its digests of {entry.path} do not match the record before and after this request"
        elif entry.previous_statement_uuid != previous.get(entry.path):
            outcome[entry.path] = (
                f"{path}: names {entry.previous_statement_uuid} as the statement before it for {entry.path}; "
                f"the last merged one is {previous.get(entry.path)}"
            )
        else:
            outcome[entry.path] = ""
    return outcome


def gate_problems(gate: GateInput, kinds: RecordLocator) -> list[str]:
    """Everything that stops the request merging, each as one line; empty when every requirement is met."""
    problems = _link_problems(gate)
    statements = _new_statements(gate, problems)
    record_paths = [change.path for change in gate.changes if not change.path.startswith(f"{STATEMENTS_DIRECTORY}/")]
    needed, refused = requirements(record_paths, gate.before, gate.after, kinds, gate.members.roots, gate.members.settings_delegates)
    problems += [f"{refusal.path}: {refusal.reason}" for refusal in refused]
    acceptable: dict[str, set[str]] = {}
    for requirement in needed:
        acceptable.setdefault(requirement.path, set()).update(requirement.acceptable)
    covered: dict[str, set[str]] = {}
    for path, statement in statements:
        for covered_path, problem in _coverage_problems(path, statement, gate, acceptable).items():
            if problem:
                problems.append(problem)
            else:
                covered.setdefault(covered_path, set()).add(statement.member_uuid)
    for requirement in needed:
        if not requirement.acceptable & covered.get(requirement.path, set()):
            who = " or ".join(sorted(requirement.acceptable)) or "the root, and no root grant is known"
            problems.append(f"{requirement.path}: {requirement.reason} needs a statement signed by member {who}, covering it")
    return problems + _guardrail_pass_problems(gate, kinds)


def gate_request(root: Path, start: str, head: str, kinds: RecordLocator, members: Members) -> list[str]:
    """The gate over the request from `start` (the merge base) to `head`."""
    gate = GateInput(
        tuple(changed_paths(root, start, head)),
        lambda path: bytes_at(root, start, path),
        lambda path: bytes_at(root, head, path),
        merged_statements(root, start),
        members,
    )
    return gate_problems(gate, kinds)
