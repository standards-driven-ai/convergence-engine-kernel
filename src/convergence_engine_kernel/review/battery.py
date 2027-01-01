"""The review battery's use-cases: scope a change, write the review context, write the reviewer files."""

import datetime
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import create_atomically
from convergence_engine_kernel.context_retrieval.review_context import ChangedPath, reviewer_context_lines
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.grants.chain import chain_problems, grant_records
from convergence_engine_kernel.grants.model import mark_from_fields
from convergence_engine_kernel.grants.records import GrantVocabularies, fields_of, read_members_and_grants
from convergence_engine_kernel.grants.workspaces import records_at
from convergence_engine_kernel.identity import mint_time_ordered_uuid
from convergence_engine_kernel.kernel_data import (
    REVIEW_FINDINGS_PATTERN,
    REVIEWER_TEMPLATES,
    kernel_data_root,
    read_kernel_file,
    read_vocabulary,
)
from convergence_engine_kernel.lint.change_checks import CHANGE_KIND
from convergence_engine_kernel.lint.checks import RatificationMark
from convergence_engine_kernel.lint.grant_checks import WorkspaceReader, machine_workspace_reader
from convergence_engine_kernel.lint.runner import kernel_vocabularies, lint_every_scope
from convergence_engine_kernel.markdown import section_text
from convergence_engine_kernel.modules.loading import kinds_in_force
from convergence_engine_kernel.record_kinds import RUN_LOG_DIRECTORY, kernel_kinds
from convergence_engine_kernel.review.config import (
    CONFIG_FILE,
    DEFAULT_PAUSE_THRESHOLD_MINUTES,
    LOCAL_CONFIG_FILE,
    ClosedQuestionSettings,
    CommittedDisclosureSettings,
    ForbiddenString,
    ReviewConfig,
    committed_base,
    committed_disclosure_settings,
    config_from_mappings,
)
from convergence_engine_kernel.review.context import review_context
from convergence_engine_kernel.review.diff import parse_diff
from convergence_engine_kernel.review.explain_back import reader_task
from convergence_engine_kernel.review.fixtures import FixtureOutcome, GuardrailFixture
from convergence_engine_kernel.review.forbidden import forbidden_string_matches
from convergence_engine_kernel.review.git import (
    WORKING_TREE,
    commit_of,
    default_branch,
    diff_text,
    file_at,
    full_diff_text,
    git,
    holds,
    is_ancestor,
    line_counts,
    main_checkout,
    merge_base,
    object_exists,
    running_kernel_commit,
)
from convergence_engine_kernel.review.guardrails import available_guardrails
from convergence_engine_kernel.review.hybrid.closed_questions import ClosedQuestionClient, DisclosureRefused
from convergence_engine_kernel.review.hybrid.compare import Place
from convergence_engine_kernel.review.hybrid.disclosure import FRAMEWORK_MARKER, DisclosureGate, sending_refusal
from convergence_engine_kernel.review.hybrid.engine_guardrails import hybrid_guardrails_in_force
from convergence_engine_kernel.review.hybrid.evaluation import Reference, Score, score
from convergence_engine_kernel.review.hybrid.guardrails import HybridGuardrail
from convergence_engine_kernel.review.hybrid.realizations import closed_question_client
from convergence_engine_kernel.review.hybrid.run import HybridRun, run_hybrid
from convergence_engine_kernel.review.reviewers import (
    AGENT_PREFIX,
    AGENTS_DIRECTORY,
    BLIND_READING,
    CHECKLIST,
    PlannedFile,
    ReviewerTemplates,
    agent_names,
    is_generated,
    plan_reviewer_files,
)
from convergence_engine_kernel.review.run_log import (
    ChangeSize,
    ReviewedRange,
    RunLog,
    minute_in_utc,
    render_run_log,
    run_log_path,
    run_log_uuid_reviewing,
)
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet, Selection, select_guardrails, selected_guardrails
from convergence_engine_kernel.review.session_agents import require_agent_definitions
from convergence_engine_kernel.review.sign_off import SignOffRequirement, sign_off_requirement
from convergence_engine_kernel.review.surfaces import matches_any
from convergence_engine_kernel.statements.gate import (
    OFFICIAL_REPOSITORY_GOVERNANCE,
    Members,
    gate_request,
    members_and_grants_govern_at,
    members_before,
)


def _load_yaml(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise MalformedRecord(f"{path.name} does not parse: {str(error).splitlines()[0]}") from error


def local_config_paths(root: Path) -> list[Path]:
    """The git-ignored local files: the main checkout's, which every worktree shares, then this worktree's own, which adds to it
    and never replaces it."""
    directories = dict.fromkeys(directory.resolve() for directory in (main_checkout(root), root))
    return [directory / LOCAL_CONFIG_FILE for directory in directories if (directory / LOCAL_CONFIG_FILE).is_file()]


def read_review_config(root: Path) -> ReviewConfig:
    path = root / CONFIG_FILE
    if not path.is_file():
        raise MalformedRecord(f"{CONFIG_FILE} not found in {root}; the review battery needs it to know what to select")
    return config_from_mappings(
        _load_yaml(path),
        tuple(_load_yaml(local) for local in local_config_paths(root)),
        read_vocabulary("battery-modes"),
    )


def pause_threshold_minutes(root: Path) -> int:
    """The repository's pause threshold for a run's elapsed time; the default where the repository has no review configuration."""
    return read_review_config(root).pause_threshold_minutes if (root / CONFIG_FILE).is_file() else DEFAULT_PAUSE_THRESHOLD_MINUTES


def target_branch(root: Path, base: str | None) -> str:
    """The branch a change is reviewed against: `base` when the caller names it, else `base` in the configuration committed on the
    repository's default branch, never the working tree's, which the change under review controls. Refused when unresolvable."""
    if base is not None:
        return base
    default = default_branch(root)
    if default is None:
        raise InvalidArgument("the repository's default branch cannot be resolved (no origin/HEAD, no local default branch); pass --base")
    committed = file_at(root, default, CONFIG_FILE)
    if committed is None:
        raise InvalidArgument(f"{CONFIG_FILE} is not committed on the default branch {default}, so it names no base; pass --base")
    try:
        return committed_base(yaml.safe_load(committed))
    except yaml.YAMLError as error:
        raise MalformedRecord(f"{CONFIG_FILE} on the default branch {default} does not parse: {str(error).splitlines()[0]}") from None


@dataclass(frozen=True)
class _ChangedFiles:
    files: tuple[ChangedFile, ...]
    generated: tuple[str, ...]
    version_bump_only: tuple[str, ...]
    touched: tuple[str, ...]


def _changed_files(root: Path, start: str, head: str, generated_files: tuple[str, ...]) -> _ChangedFiles:
    changes = parse_diff(diff_text(root, start, head))
    generated = tuple(change.path for change in changes if matches_any(generated_files, change.path))
    authored = [change for change in changes if change.path not in generated]
    files = tuple(
        ChangedFile(
            change,
            file_at(root, start, change.old_path or change.path) if change.status != "added" else None,
            file_at(root, head, change.path) if change.status != "deleted" else None,
        )
        for change in authored
        if not change.is_version_bump_only
    )
    version_bump_only = tuple(change.path for change in authored if change.is_version_bump_only)
    touched = tuple(path for change in changes for path in (change.path, change.old_path) if path)
    return _ChangedFiles(files, generated, version_bump_only, touched)


def reviewed_since(root: Path, since_reviewed_head: str, start: str, head: str) -> str:
    """The commit a re-run's diff starts from: `since_reviewed_head`, the head the battery last reviewed, resolved. Refused unless it is an
    ancestor of the head under review and holds the change's merge base, so the diff holds only the change's own later work."""
    commit = commit_of(root, since_reviewed_head)
    if commit is None:
        raise InvalidArgument(f"--since-reviewed-head {since_reviewed_head} names no commit in this repository")
    later = "HEAD" if head == WORKING_TREE else head
    if not is_ancestor(root, commit, head):
        raise InvalidArgument(
            f"--since-reviewed-head {since_reviewed_head} ({commit[:12]}) is not an ancestor of {later}; "
            "pass the head the battery last reviewed on this branch (`reviewed_head` in its run log)"
        )
    if not is_ancestor(root, start, commit):
        raise InvalidArgument(
            f"--since-reviewed-head {since_reviewed_head} ({commit[:12]}) does not hold the change's merge base {start[:12]}; "
            "a re-run starts from a commit of the change"
        )
    return commit


def load_change_set(
    root: Path, base: str, head: str, generated_files: tuple[str, ...], since_reviewed_head: str | None = None
) -> ChangeSet:
    """The change from its merge base with `base` to `head`; refused when `base` already holds `head`, as the diff would then be
    empty or hide the change's own commits. With `since_reviewed_head`, a re-run after fixes: the files reviewed are those changed from
    `since_reviewed_head` to `head`, while the request's own facts (its Change records, the sign-off its paths require) still come from the
    whole change."""
    if holds(root, base, head):
        raise InvalidArgument(
            f"{base} already holds the change's head, so a diff from their merge base would be empty or hide the change's commits; "
            "review against the branch the change merges into, with the change committed on its own branch"
        )
    start = merge_base(root, base, head)
    request = _changed_files(root, start, head, generated_files)
    since_commit = None if since_reviewed_head is None else reviewed_since(root, since_reviewed_head, start, head)
    reviewed = request if since_commit is None else _changed_files(root, since_commit, head, generated_files)
    records, signed = change_records_signed(request.files)
    return ChangeSet(
        base,
        start,
        head,
        reviewed.files,
        reviewed.generated,
        reviewed.version_bump_only,
        committed_sign_off(root, start, list(request.touched)),
        signed,
        records,
        since_commit,
    )


def change_records_signed(files: tuple[ChangedFile, ...]) -> tuple[tuple[str, ...], bool]:
    """The Change records the request adds or changes, and whether every one carries a member's signature (`ratified`);
    a request with none is unsigned. Whether a signature counts is the gate's to decide (`engine-review gate`)."""
    kinds = kernel_kinds()
    records = [
        changed
        for changed in files
        if changed.after_text is not None
        and (located := kinds.locate(PurePosixPath(changed.path))) is not None
        and located.kind.name == CHANGE_KIND
    ]
    signed = bool(records) and all("ratified" in (fields_of(changed.after_text or "") or {}) for changed in records)
    return tuple(changed.path for changed in records), signed


def committed_sign_off(root: Path, commit: str, paths: list[str]) -> SignOffRequirement:
    """The sign-off the Change's paths require, read from the configuration files as committed at `commit`, the merge base, so
    a change never loosens its own requirement. A path a file moved from counts as much as the one it moved to."""

    def read(file_path: str) -> Mapping[str, Any] | None:
        committed = file_at(root, commit, file_path)
        if committed is None:
            return None
        try:
            parsed = yaml.safe_load(committed)
        except yaml.YAMLError as error:
            raise MalformedRecord(f"{file_path} at the base commit {commit[:12]} does not parse: {str(error).splitlines()[0]}") from None
        if not isinstance(parsed, Mapping):
            raise MalformedRecord(f"{file_path} at the base commit {commit[:12]} must be a mapping")
        return parsed

    return sign_off_requirement(CONFIG_FILE, paths, read)


@dataclass(frozen=True)
class Scope:
    config: ReviewConfig
    change_set: ChangeSet
    selection: Selection


def scope_change(
    root: Path, base: str | None, head: str = WORKING_TREE, today: datetime.date | None = None, since_reviewed_head: str | None = None
) -> Scope:
    """What is reviewed and which guardrails it selects; with `since_reviewed_head`, only what changed after the head last reviewed."""
    config = read_review_config(root)
    change_set = load_change_set(root, target_branch(root, base), head, config.generated_files, since_reviewed_head)
    available = available_guardrails(root, kernel_data_root())
    selection = select_guardrails(change_set, config, available, today=today or datetime.date.today())
    return Scope(config, change_set, selection)


def gate_merge(root: Path, base: str | None, head: str, read_workspace: WorkspaceReader | None = None) -> list[str]:
    """The pre-merge gate: every mark the request adds, changes or removes, and every record changed under a mark, is
    covered by a statement its member signed with a key listed before the request (statements/gate.py). Where members
    and grants do not govern, an official repository, nothing is checked and no workspace is read. The marks
    are those of every kind in force at each path, the selected standard modules' included, read at `root` as lint reads them."""
    kinds = kernel_kinds()
    start = merge_base(root, target_branch(root, base), head)
    if not members_and_grants_govern_at(root, start):
        return []
    members = members_before(root, start, read_workspace or machine_workspace_reader(), kinds)
    return gate_request(root, start, head, kinds_in_force(root), members)


def members_and_grants_govern(root: Path, base: str | None, head: str) -> bool:
    """Whether members and grants govern the request from the merge base with `base` to `head`; in an official repository
    they do not, and GitHub permissions and signed commits govern there for now."""
    return members_and_grants_govern_at(root, merge_base(root, target_branch(root, base), head))


def members_for_signing(root: Path, base: str, read_workspace: WorkspaceReader | None = None) -> Members:
    """The members as they stand before the working tree's request, for `engine-record sign-statement`; refused in an
    official repository, which takes no signed statements."""
    kinds = kernel_kinds()
    start = merge_base(root, base, WORKING_TREE)
    if not members_and_grants_govern_at(root, start):
        raise InvalidArgument(OFFICIAL_REPOSITORY_GOVERNANCE)
    return members_before(root, start, read_workspace or machine_workspace_reader(), kinds)


def lint_lines(root: Path, since: str) -> list[str]:
    """What `engine-lint --since` reports: every scope, with the standard modules and the repository's own kinds in force."""
    findings = lint_every_scope(root, since, all_titles=False)
    return [f"{finding.check_id} {finding.path}: {finding.message}" for finding, _ in findings] or ["No findings."]


def changed_path(changed: ChangedFile) -> ChangedPath:
    change = changed.change
    return ChangedPath(
        changed.path,
        change.old_path,
        change.status == "deleted",
        tuple(text for _, text in change.added),
        tuple(text for _, text in change.removed),
    )


def write_review_context(root: Path, scope: Scope, into: Path, module_checks: Sequence[str] = ()) -> Path:
    """The review context, with `module_checks`, the standard module closed-question guardrails' section, at its end."""
    in_force = forbidden_strings_in_force(base_disclosure_settings(root, scope.change_set.start), scope.config)
    matches = forbidden_string_matches(scope.change_set, in_force)
    text = review_context(
        scope.change_set,
        scope.config.surfaces,
        scope.selection,
        matches,
        len(in_force),
        lint_lines(root, scope.change_set.start),
        reviewer_context_lines(root, [changed_path(changed) for changed in scope.change_set.files]),
    )
    if module_checks:
        text = text.rstrip("\n") + "\n\n" + "\n".join(module_checks)
    into.parent.mkdir(parents=True, exist_ok=True)
    into.write_text(text, encoding="utf-8")
    return into


def reviewer_templates() -> ReviewerTemplates:
    return ReviewerTemplates(
        checklist_reviewer=read_kernel_file(f"{REVIEWER_TEMPLATES}/checklist-reviewer.md.tmpl"),
        blind_reader=read_kernel_file(f"{REVIEWER_TEMPLATES}/blind-reader.md.tmpl"),
        skill=read_kernel_file(f"{REVIEWER_TEMPLATES}/review-battery-skill.md.tmpl"),
    )


def findings_contract() -> str:
    found = section_text(read_kernel_file(REVIEW_FINDINGS_PATTERN), "Shape", 2)
    if not found:
        raise MalformedRecord(f"{REVIEW_FINDINGS_PATTERN} has no `## Shape` section")
    return found


def planned_reviewer_files(root: Path) -> list[PlannedFile]:
    config = read_review_config(root)
    selected = selected_guardrails(config, available_guardrails(root, kernel_data_root()))
    return plan_reviewer_files(selected, config.agent_models, reviewer_templates(), findings_contract())


def reviewer_files_for_new_engine(config_text: str) -> list[PlannedFile]:
    """The reviewer files a new engine starts with, from its `.engine-review.yaml` and the kernel's guardrails alone."""
    try:
        raw = yaml.safe_load(config_text)
    except yaml.YAMLError as error:
        raise MalformedRecord(f"the engine template {CONFIG_FILE} does not parse: {str(error).splitlines()[0]}") from error
    config = config_from_mappings(raw, (), read_vocabulary("battery-modes"))
    kernel_root = kernel_data_root()
    selected = selected_guardrails(config, available_guardrails(kernel_root, kernel_root))
    return plan_reviewer_files(selected, config.agent_models, reviewer_templates(), findings_contract())


def stale_reviewer_files(root: Path, planned: list[PlannedFile]) -> list[Path]:
    """Generated agent definitions no selected guardrail needs any longer; hand-written ones are never touched."""
    keep = {root / file.path for file in planned}
    directory = root / AGENTS_DIRECTORY
    if not directory.is_dir():
        return []
    return [
        path
        for path in sorted(directory.glob(f"{AGENT_PREFIX}*.md"))
        if path not in keep and is_generated(path.read_text(encoding="utf-8"))
    ]


@dataclass(frozen=True)
class ReviewerFileDrift:
    differing: list[str]  # planned files missing or different on disk
    stale: list[str]  # generated files no longer planned


def _drift(root: Path, planned: list[PlannedFile]) -> ReviewerFileDrift:
    differing = [
        file.path for file in planned if not (root / file.path).is_file() or (root / file.path).read_text(encoding="utf-8") != file.text
    ]
    return ReviewerFileDrift(differing, [str(path.relative_to(root)) for path in stale_reviewer_files(root, planned)])


def reviewer_file_drift(root: Path) -> ReviewerFileDrift:
    return _drift(root, planned_reviewer_files(root))


def write_reviewer_files(root: Path) -> ReviewerFileDrift:
    """Writes every planned file and removes stale generated ones; returns what changed."""
    planned = planned_reviewer_files(root)
    drift = _drift(root, planned)
    for file in planned:
        target = root / file.path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(file.text, encoding="utf-8")
    for path in stale_reviewer_files(root, planned):
        path.unlink()
    return drift


def reviewed_diff(root: Path, change_set: ChangeSet) -> str:
    return full_diff_text(root, change_set.diff_start, change_set.head, change_set.generated + change_set.version_bump_only)


@dataclass(frozen=True)
class BlindReading:
    """What a blind-reading guardrail's readers are given, each launched as a subagent of the session."""

    task: str  # the reader's whole task: the instruction and the reviewed diff, nothing about intent
    reader_names: tuple[str, ...]


def explain_back(root: Path, base: str | None, head: str, guardrail_slug: str, since_reviewed_head: str | None = None) -> BlindReading:
    """A selected blind-reading guardrail's readers and the one task they share: only the reviewed diff."""
    scope = scope_change(root, base, head, since_reviewed_head=since_reviewed_head)
    if guardrail_slug not in scope.selection.selected:
        raise MalformedRecord(f"guardrail:{guardrail_slug} is not selected or no changed path is on its surfaces")
    guardrail = scope.selection.selected[guardrail_slug][0]
    if guardrail.review_pass != BLIND_READING:
        raise MalformedRecord(f"guardrail:{guardrail_slug} is not a {BLIND_READING} guardrail")
    readers = agent_names(guardrail)
    require_agent_definitions(root, readers)
    return BlindReading(reader_task(reviewed_diff(root, scope.change_set)), readers)


ClientFactory = Callable[[Path, str], ClosedQuestionClient]  # (main checkout, model) -> client


def _hybrid_inputs(scope: Scope, guardrails: Mapping[str, HybridGuardrail], wanted: frozenset[str] | None) -> dict[str, frozenset[str]]:
    unknown = sorted((wanted or frozenset()) - set(guardrails))
    if unknown:
        raise InvalidArgument(
            f"no hybrid guardrail exists for: {', '.join(unknown)} (available: {', '.join(sorted(guardrails)) or 'none'})"
        )
    return {
        slug: frozenset(paths)
        for slug, (_, paths) in scope.selection.selected.items()
        if slug in guardrails and (wanted is None or slug in wanted)
    }


def base_commit(root: Path, base: str) -> str:
    """The merge base of HEAD with `base`, the commit the gates read; refused when it cannot be resolved."""
    try:
        return merge_base(root, base, "HEAD")
    except InvalidArgument as error:
        raise DisclosureRefused(f"the base commit (the merge base with {base}) cannot be resolved, so nothing is sent: {error}") from None


def _framework_marker_in(root: Path, head: str) -> bool:
    return (root / FRAMEWORK_MARKER).is_file() if head == WORKING_TREE else object_exists(root, f"{head}:{FRAMEWORK_MARKER}")


def base_disclosure_settings(root: Path, commit: str) -> CommittedDisclosureSettings:
    """The disclosure settings the base `commit` holds; refused when the commit is missing or its configuration does not parse."""
    if not object_exists(root, f"{commit}^{{commit}}"):
        raise DisclosureRefused(f"the base commit {commit[:12]} is not in this checkout (a shallow clone?), so nothing is sent")
    committed = file_at(root, commit, CONFIG_FILE)
    try:
        settings = committed_disclosure_settings(yaml.safe_load(committed) if committed is not None else None)
    except (yaml.YAMLError, MalformedRecord) as error:
        first_line = str(error).splitlines()[0]
        raise DisclosureRefused(
            f"{CONFIG_FILE} at the base commit {commit[:12]} does not parse, so nothing is sent: {first_line}"
        ) from None
    return settings


def forbidden_strings_in_force(base: CommittedDisclosureSettings, config: ReviewConfig) -> tuple[ForbiddenString, ...]:
    """The base commit's forbidden strings, then the change's and the local files' (`config`): a change adds strings, never drops one."""
    return tuple(dict.fromkeys(base.forbidden_strings + config.forbidden_strings))


def disclosure_gate(
    root: Path, commit: str, config: ReviewConfig, head: str = WORKING_TREE, read_workspace: WorkspaceReader | None = None
) -> DisclosureGate:
    """The gates' inputs from the base `commit`, so the change under review (`head`, read as `config`) can close them but never
    open them: the marker and the permission count only when both sides hold them, and the forbidden strings of both count.
    Refused when the base cannot be read."""
    settings = base_disclosure_settings(root, commit)
    still_permitted = config.closed_questions is not None and config.closed_questions.workspace_content_permitted_by is not None
    permission = settings.workspace_content_permitted_by if still_permitted else None
    if permission is not None:
        _require_entitled(root, commit, permission, read_workspace or machine_workspace_reader())
    listed = [forbidden.text for forbidden in forbidden_strings_in_force(settings, config)]
    return DisclosureGate(
        commit,
        object_exists(root, f"{commit}:{FRAMEWORK_MARKER}") and _framework_marker_in(root, head),
        permission,
        tuple(dict.fromkeys(listed)),
    )


def _require_entitled(root: Path, commit: str, permission: RatificationMark, read_workspace: WorkspaceReader) -> None:
    """A permission naming a grant counts only when the grant entitles it, read from the base commit or the workspace that holds
    it (guideline:members-and-grants); any problem refuses sending, so the gate fails closed."""
    if permission.grant is None:
        return
    kinds = kernel_kinds()
    vocabularies = GrantVocabularies.of(kernel_vocabularies(kinds))
    workspace_uuid = permission.grant.get("workspace_uuid")
    found = records_at(root, commit, "this repository") if workspace_uuid is None else read_workspace(workspace_uuid)
    if found.unresolved is not None:
        raise DisclosureRefused(f"the permission's grant cannot be checked, so nothing is sent: {found.unresolved}")
    mark = mark_from_fields(
        {
            "member_uuid": permission.member_uuid,
            "capability": permission.capability,
            "grant": permission.grant,
            "covered_as": permission.covered_as,
        },
        permission.ratified_on,
    )
    problems = chain_problems(mark, grant_records(*read_members_and_grants(found.texts, kinds, vocabularies)))
    if problems:
        raise DisclosureRefused("the permission's grant does not entitle it, so nothing is sent: " + "; ".join(problems))


def _closed_question_settings(config: ReviewConfig, gate: DisclosureGate) -> ClosedQuestionSettings:
    if config.closed_questions is None:
        raise MalformedRecord(
            f"{CONFIG_FILE} has no `closed_questions` settings, so no hybrid guardrail can ask the closed-question service"
        )
    refusal = sending_refusal(gate)
    if refusal is not None:
        raise DisclosureRefused(refusal)
    return config.closed_questions


@dataclass(frozen=True)
class HybridReview:
    scope: Scope
    run: HybridRun
    closed_questions: ClosedQuestionSettings


def run_hybrid_review(
    root: Path,
    base: str | None,
    head: str,
    description: str | None,
    wanted: frozenset[str] | None = None,
    guardrails: Mapping[str, HybridGuardrail] | None = None,
    client_factory: ClientFactory = closed_question_client,
    since_reviewed_head: str | None = None,
) -> HybridReview:
    """The hybrid guardrails of every selected, applicable guardrail that has one (or only those `wanted`); on a re-run, over
    what changed `since_reviewed_head` the head last reviewed."""
    scope = scope_change(root, base, head, since_reviewed_head=since_reviewed_head)
    guardrails = guardrails if guardrails is not None else hybrid_guardrails_in_force(root, scope.config.engine_guardrails)
    gate = disclosure_gate(root, scope.change_set.start, scope.config, scope.change_set.head)
    closed_questions = _closed_question_settings(scope.config, gate)
    covered = _hybrid_inputs(scope, guardrails, wanted)
    client = client_factory(main_checkout(root), closed_questions.model)
    run = run_hybrid(scope.change_set, guardrails, covered, description, client, closed_questions, list(gate.personal_details))
    return HybridReview(scope, run, closed_questions)


EVALUATION_WORKTREES = ".claude/worktrees"  # git-ignored


def evaluation_checkout(root: Path, head: str) -> Path:
    """A detached worktree at `head`, under the main checkout, reused across evaluations."""
    resolved = git(root, "rev-parse", head).strip()
    path = main_checkout(root) / EVALUATION_WORKTREES / f"evaluate-{resolved[:10]}"
    if not path.is_dir():
        git(root, "worktree", "add", "--detach", str(path), resolved)
    return path


@dataclass(frozen=True)
class Evaluation:
    score: Score
    missed: list[Place]
    hybrid_only: list[Place]
    run: HybridRun
    closed_questions: ClosedQuestionSettings


def evaluate_reference(
    root: Path,
    reference: Reference,
    wanted: frozenset[str] | None = None,
    guardrails: Mapping[str, HybridGuardrail] | None = None,
    client_factory: ClientFactory = closed_question_client,
    checkout: Callable[[Path, str], Path] = evaluation_checkout,
) -> Evaluation:
    """Today's hybrid guardrails and selection over a past change, checked out at its head, scored against its reference."""
    config = read_review_config(root)
    guardrails = guardrails if guardrails is not None else hybrid_guardrails_in_force(root, config.engine_guardrails)
    gate = disclosure_gate(root, base_commit(root, target_branch(root, None)), config)
    closed_questions = _closed_question_settings(config, gate)
    tree = checkout(root, reference.head)
    change_set = load_change_set(tree, reference.base, reference.head, config.generated_files)
    available = available_guardrails(root, kernel_data_root())
    scope = Scope(config, change_set, select_guardrails(change_set, config, available, today=datetime.date.today()))
    covered = _hybrid_inputs(scope, guardrails, wanted)
    description = (root / reference.description).read_text(encoding="utf-8") if reference.description else None
    client = client_factory(main_checkout(root), closed_questions.model)
    run = run_hybrid(change_set, guardrails, covered, description, client, closed_questions, list(gate.personal_details))
    in_scope = Reference(
        reference.name, reference.base, reference.head, reference.description, tuple(p for p in reference.places if p.guardrail in covered)
    )
    result, missed, hybrid_only = score(in_scope, run, closed_questions.input_price_per_million_tokens)
    return Evaluation(result, missed, hybrid_only, run, closed_questions)


def selection_reasons(scope: Scope) -> dict[str, str]:
    """Why each selected guardrail ran or was not applicable, in one line each."""
    selection, surfaces = scope.selection, scope.config.selected_guardrails
    reasons: dict[str, str] = {}
    for slug, (_, paths) in selection.selected.items():
        beside = "; beside a member's signature in the signing trial: recorded, not blocking" if slug in selection.not_blocking else ""
        reasons[slug] = f"{len(paths)} reviewed path(s) on its surfaces ({', '.join(surfaces[slug])}){beside}"
    for slug in selection.not_applicable:
        if slug in selection.held_by_sign_off:
            reasons[slug] = "a member signs the Change, outside a signing trial"
        else:
            reasons[slug] = f"no reviewed path on its surfaces ({', '.join(surfaces[slug])})"
    return reasons


def change_size(root: Path, change_set: ChangeSet) -> ChangeSize:
    """The reviewed diff's files and lines: generated and version-bump-only files left out."""
    counts = line_counts(root, change_set.diff_start, change_set.head, change_set.paths)
    return ChangeSize(len(change_set.paths), sum(added for added, _ in counts.values()), sum(removed for _, removed in counts.values()))


def checked_cost(cost: dict[str, Any], time: dict[str, int] | None) -> dict[str, Any]:
    """A measured cost block must count cache reads, since every reviewer reads its context from the cache, and come with
    its time; anything else means the reviewers were not found."""
    if cost.get("measured") is not True:
        return cost
    totals = cost.get("totals")
    if not isinstance(totals, dict) or not totals.get("cache_read_tokens"):
        raise InvalidArgument(
            "the measured cost holds no cache reads, so its reviewers were not found: tag each reviewer's task description "
            "`guard:{guardrail}` and give the session that ran them"
        )
    if time is None:
        raise InvalidArgument("a measured cost comes with its time")
    return cost


def write_run_log(
    root: Path,
    base: str | None,
    mode: str | None,
    lint_findings: dict[str, int],
    cost: dict[str, Any],
    started_at: datetime.datetime,
    mint_uuid: Callable[[], str] = mint_time_ordered_uuid,
    head: str = WORKING_TREE,
    since_reviewed_head: str | None = None,
    time: dict[str, int] | None = None,
    read_kernel_commit: Callable[[], str | None] = running_kernel_commit,
    guardrail_findings: dict[str, dict[str, int]] | None = None,
) -> Path:
    """A new run log for the battery just run; its guardrails, their reasons and the change's size come from the scope, not
    from memory, and it records the head reviewed, from which the next re-run's `--since-reviewed-head` starts. A re-run
    names the run log whose head it started from, and is refused when none here records that head. Each guardrail that ran
    is given its findings by verdict class, and only those. It ran at `started_at`, the run's start, and is scoped as of that day."""
    scope = scope_change(root, base, head, today=started_at.date(), since_reviewed_head=since_reviewed_head)
    chosen = mode or scope.config.default_mode
    if chosen not in read_vocabulary("battery-modes"):
        raise InvalidArgument(f"--mode `{chosen}` is not in registry:battery-modes")
    change_set = scope.change_set
    ran = tuple(scope.selection.selected)
    running_kernel = read_kernel_commit()
    if running_kernel is None:
        raise InvalidArgument("the kernel these tools run from records no commit, so the run log cannot name the versions that ran")
    rerun_of = None
    if change_set.since_reviewed_head:
        rerun_of = run_log_uuid_reviewing(root / RUN_LOG_DIRECTORY, change_set.since_reviewed_head)
        if rerun_of is None:
            raise InvalidArgument(
                f"no run log in {RUN_LOG_DIRECTORY}/ records reviewed_head {change_set.since_reviewed_head[:12]}, "
                "so this re-run cannot name the run it follows; log that run first"
            )
    given = guardrail_findings or {}
    if set(given) != set(ran):
        missing, unknown = sorted(set(ran) - set(given)), sorted(set(given) - set(ran))
        raise InvalidArgument(
            f"give each guardrail that ran its findings by verdict, and only those (--findings GUARDRAIL=VERDICT:COUNT,...; "
            f"GUARDRAIL= for none): missing {missing or 'none'}, not run {unknown or 'none'}"
        )
    log = RunLog(
        run_log_uuid=mint_uuid(),
        ran_at=minute_in_utc(started_at),
        branch=git(root, "rev-parse", "--abbrev-ref", "HEAD").strip(),
        mode=chosen,
        lint_findings=lint_findings,
        ran=ran,
        not_applicable=scope.selection.not_applicable,
        reviewed=ReviewedRange(
            since=git(root, "rev-parse", "--verify", f"{change_set.diff_start}^{{commit}}").strip(),
            head=git(root, "rev-parse", "--verify", "HEAD" if head == WORKING_TREE else f"{head}^{{commit}}").strip(),
            rerun_of_run_log_uuid=rerun_of,
        ),
        change_size=change_size(root, change_set),
        kernel_commit=running_kernel,
        guardrail_findings=given,
        selection_reasons=selection_reasons(scope),
        cost=checked_cost(cost, time),
        time=time,
        not_blocking=scope.selection.not_blocking,
    )
    path = root / run_log_path(log)
    try:
        create_atomically(path, render_run_log(log))
    except FileExistsError:
        raise InvalidArgument(f"{path.relative_to(root)} already exists: the minted UUID names a run log already; write it again") from None
    return path


@dataclass(frozen=True)
class FixtureRun:
    outcomes: list[FixtureOutcome]
    hybrid: list[HybridRun]  # empty when the guardrail's reviewer answered


def fixture_reviewer(root: Path, guardrail_slug: str) -> str:
    """The selected checklist guardrail's reviewer, which the session launches once per fixture."""
    config = read_review_config(root)
    guardrails = {guardrail.slug: guardrail for guardrail in selected_guardrails(config, available_guardrails(root, kernel_data_root()))}
    if guardrail_slug not in guardrails or guardrails[guardrail_slug].review_pass != CHECKLIST:
        raise MalformedRecord(
            f"guardrail:{guardrail_slug} is not a selected {CHECKLIST} guardrail, so it has no reviewer to send fixtures to"
        )
    name = agent_names(guardrails[guardrail_slug])[0]
    require_agent_definitions(root, [name])
    return name


def fixture_change_set(fixture: GuardrailFixture) -> ChangeSet:
    files = tuple(ChangedFile(change, None, None) for change in parse_diff(fixture.diff))
    return ChangeSet("fixture", "fixture", "fixture", files, ())


def run_fixtures_hybrid(
    root: Path,
    guardrail_slug: str,
    fixtures: list[GuardrailFixture],
    guardrails: Mapping[str, HybridGuardrail] | None = None,
    client_factory: ClientFactory = closed_question_client,
) -> FixtureRun:
    """Each fixture through the guardrail's hybrid form; a confident finding counts as found, anything for the agent as no verdict."""
    config = read_review_config(root)
    guardrails = guardrails if guardrails is not None else hybrid_guardrails_in_force(root, config.engine_guardrails)
    if guardrail_slug not in guardrails:
        raise InvalidArgument(f"no hybrid guardrail exists for guardrail:{guardrail_slug}")
    gate = disclosure_gate(root, base_commit(root, target_branch(root, None)), config)
    closed_questions = _closed_question_settings(config, gate)
    client = client_factory(main_checkout(root), closed_questions.model)
    outcomes: list[FixtureOutcome] = []
    hybrid_runs: list[HybridRun] = []
    for fixture in fixtures:
        change_set = fixture_change_set(fixture)
        covered = {guardrail_slug: frozenset(change_set.paths)}
        run = run_hybrid(change_set, guardrails, covered, fixture.description, client, closed_questions, list(gate.personal_details))
        found: bool | None = True if any(f.verdict in ("violation", "escalation") for f in run.findings) else None if run.review else False
        detail = "\n".join(
            [f"- finding: {f.location.render()} {f.verdict} ({f.confidence})" for f in run.findings]
            + [f"- for the agent: {item.location.render()} {item.reason}" for item in run.review]
        )
        outcomes.append(FixtureOutcome(fixture.name, fixture.expects_finding, found, detail or "No findings."))
        hybrid_runs.append(run)
    return FixtureRun(outcomes, hybrid_runs)
