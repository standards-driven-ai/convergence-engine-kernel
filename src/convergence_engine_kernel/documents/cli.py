"""engine-document: create documents with minted UUIDs, or mint one for a kind the kernel has no template for yet."""

import argparse
import datetime
import sys
from collections.abc import Mapping
from pathlib import Path

from convergence_engine_kernel.clock import now
from convergence_engine_kernel.document_kinds import DocumentKind, kernel_kinds
from convergence_engine_kernel.document_scopes import REPOSITORY_WIDE
from convergence_engine_kernel.documents.asks import AGENT_VIEW_KEYS, AgentView, answer_ask
from convergence_engine_kernel.documents.change_commands import (
    CHANGE_TRAILER_COMMANDS,
    covered_document_argument,
    run_change_trailer_command,
    select_new_change,
)
from convergence_engine_kernel.documents.create import (
    AgentConduct,
    AskPut,
    ChangeLinks,
    cited_documents_lines,
    create_agent_definition,
    create_ask,
    create_assumption,
    create_backlog_item,
    create_change,
    create_consideration,
    create_decision,
    create_declared,
    create_fact,
    create_grant,
    create_guardrail,
    create_guideline,
    create_member,
    create_objection,
    create_pattern,
    create_principle,
    create_registry,
    create_source,
    create_tension,
    create_waiver,
    find_document,
    gap_in_argument,
    with_cites_lines,
)
from convergence_engine_kernel.documents.objection_raising import raised_by_given
from convergence_engine_kernel.documents.overturn import overturn_assumption, remove_overturn
from convergence_engine_kernel.documents.ratify import Ratification, ratify_record, record_correction
from convergence_engine_kernel.documents.retitle import run_retitle
from convergence_engine_kernel.documents.scopes import requested_scope, scope_of_new_change
from convergence_engine_kernel.documents.tables import sort_union_tables
from convergence_engine_kernel.documents.written_by import BriefGiven, WrittenBy, written_by_from_harness
from convergence_engine_kernel.empty_fields import header_without_empty_fields
from convergence_engine_kernel.errors import InvalidArgument, KernelDataMissing, KernelError
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.harness.known_models import known_models
from convergence_engine_kernel.identity import MINTER_OF_CLASS, UUID_VERSION_OF_CLASS, IdentityClass
from convergence_engine_kernel.kernel_data import kernel_data_root, read_vocabulary
from convergence_engine_kernel.lint.config import CONFIG_FILE, config_from_mapping, read_config
from convergence_engine_kernel.lint.grant_checks import machine_workspace_reader
from convergence_engine_kernel.lint.runner import known_capabilities, vocabularies_for
from convergence_engine_kernel.markdown import table_values
from convergence_engine_kernel.modules.held import held_check_ids
from convergence_engine_kernel.modules.loading import LoadedModules, kinds_in_force, load_selected_modules, module_standings, no_modules
from convergence_engine_kernel.modules.projects import project_directories, project_of
from convergence_engine_kernel.relationship_fields import CITES_PREFIX
from convergence_engine_kernel.review.battery import members_for_signing
from convergence_engine_kernel.statements.sign import sign_statement
from convergence_engine_kernel.utc_times import as_aware_time


def _date(text: str) -> datetime.date:
    try:
        return datetime.date.fromisoformat(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"`{text}` is not a date (YYYY-MM-DD)") from error


def _received_content(path: Path) -> str:
    """The text a source holds as received, read from the file a tool saved it to. Effect: reads the file."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise InvalidArgument(f"--content-file {path} is not UTF-8 text; a source holds text as received") from error
    except OSError as error:
        raise InvalidArgument(f"--content-file {path} cannot be read: {error.strerror}") from error


PATTERN_TYPES = "pattern-types"


def pattern_types_at(root: Path) -> frozenset[str]:
    """The pattern types in force at `root`: the kernel's, the selected standard modules', and the repository's own."""
    known = vocabularies_for(load_selected_modules(root)).of(PATTERN_TYPES)
    own = root / "registries" / f"{PATTERN_TYPES}.md"
    if own.is_file() and own.resolve() != (kernel_data_root() / "registries" / f"{PATTERN_TYPES}.md").resolve():
        known |= frozenset(table_values(split_front_matter(own.read_text(encoding="utf-8")).body))
    return known


def _root_in(argv: list[str]) -> Path:
    for position, argument in enumerate(argv):
        if argument == "--root" and position + 1 < len(argv):
            return Path(argv[position + 1]).resolve()
        if argument.startswith("--root="):
            return Path(argument.removeprefix("--root=")).resolve()
    return Path(".").resolve()


def _modules_at(root: Path) -> LoadedModules:
    """The standard modules in force at `root`, with the repository's own kinds, for the kinds `new` offers. Standard modules
    that cannot be loaded leave the kernel's kinds alone, with a warning naming why, so nothing is created under theirs."""
    try:
        return load_selected_modules(root)
    except KernelError as error:
        print(
            f"engine-document: warning: the kinds in force at {root} cannot be read, so only the kernel's are used: {error}",
            file=sys.stderr,
        )
        return no_modules()


def _declared_kinds(modules: LoadedModules) -> list[DocumentKind]:
    """The kinds `new` creates from their declared templates: every kind with a template and no subcommand of its own."""
    return [kind for kind in modules.kinds.kinds if kind.template is not None and kind.shape != "event"]


def _covered_document(text: str) -> tuple[str, str]:
    return covered_document_argument(text)


def _field_assignment(text: str) -> tuple[str, str]:
    name, separator, value = text.partition("=")
    if not separator or not name:
        raise argparse.ArgumentTypeError(f"`{text}` is not name=value")
    return name, value


def _form_fields(assignments: list[tuple[str, str]]) -> dict[str, str]:
    """The `--field` values, refused when one names a field twice."""
    fields: dict[str, str] = {}
    for name, value in assignments:
        if name in fields:
            raise InvalidArgument(f"--field {name} is given more than once")
        fields[name] = value
    return fields


def _offer_cites(subcommands: Mapping[str, argparse.ArgumentParser], kinds: list[DocumentKind]) -> None:
    """`--cites` on each kind's subcommand that declares a `cites_` field and does not offer it already."""
    for kind in kinds:
        subcommand = subcommands.get(kind.cited_as)
        offered = subcommand is not None and any("--cites" in action.option_strings for action in subcommand._actions)
        if subcommand is None or offered or not any(name.startswith(CITES_PREFIX) for name in kind.allowed_fields):
            continue
        subcommand.add_argument(
            "--cites",
            action="append",
            default=[],
            metavar="UUID",
            help="the UUID of a document it cites; written in cites_{the document's kinds}, its kind and title copied (repeat)",
        )


def _parser(declared: list[DocumentKind] | None = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="engine-document",
        description="Create documents whose UUIDs are minted by the kernel. Never type or invent a UUID.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    new = commands.add_parser("new", help="create a document from the kernel's template for its kind")
    new.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    kinds = new.add_subparsers(dest="kind", required=True)

    decision = kinds.add_parser("decision", help="a Decision, at decisions/{YYYY}/{MM}/{date}-{slug}.md, listed in decisions/registry.md")
    decision.add_argument("--slug", required=True, help="the words after the date, joined by hyphens")
    decision.add_argument("--title", required=True, help="the Decision's title; becomes its H1")
    decision.add_argument("--concern", action="append", required=True, help="a value from registry:concerns (repeat for each)")
    decision.add_argument("--date", type=_date, default=None, help="the decision date (default: today)")
    _add_scope_argument(decision)

    backlog = kinds.add_parser("backlog", help="a backlog item, at backlog/{slug}.md")
    backlog.add_argument("--slug", required=True, help="the item's words, joined by hyphens; unique in the repository")
    backlog.add_argument("--title", required=True, help="the item's title; becomes its H1")
    backlog.add_argument("--trigger", required=True, help="the condition that makes it worth doing, or on-request")
    backlog.add_argument("--category", action="append", required=True, help="a value from registry:backlog-kinds (repeat for each)")
    backlog.add_argument("--concern", action="append", required=True, help="a value from registry:concerns (repeat for each)")
    backlog.add_argument(
        "--cites",
        action="append",
        required=True,
        metavar="UUID",
        help="the UUID of a document it cites; written in cites_{the document's kinds}, its kind and title copied (repeat)",
    )
    backlog.add_argument("--date", type=_date, default=None, help="the discovery date (default: today)")
    _add_scope_argument(backlog)
    _add_written_by_arguments(backlog)

    change = kinds.add_parser("change", help="a draft Change, at changes/{YYYY}/{MM}/{DD}/{slug}.md: one change to one thing")
    change.add_argument("--slug", required=True, help="words joined by hyphens; the folders name the UTC day its UUID is minted")
    change.add_argument("--title", required=True, help="the Change's title; becomes its H1")
    change.add_argument("--concern", action="append", required=True, help="a value from registry:concerns (repeat for each)")
    change.add_argument(
        "--covers-document",
        type=_covered_document,
        action="append",
        default=[],
        help="UUID=EFFECT: a document its commits add, alter, correct, supersede or retire (repeat for each)",
    )
    change.add_argument(
        "--changed-path", action="append", default=[], help="only where squash merging is allowed: a path it changes (repeat)"
    )
    change.add_argument("--requested-in", default=None, help="what asked for it: a value from registry:change-origins")
    change.add_argument("--request-uuid", default=None, help="the steward's request UUID, with --requested-in member-request")
    change.add_argument(
        "--scope",
        default=None,
        help=(
            f"{REPOSITORY_WIDE}, or a standard module's slug; needed only where the documents it covers span several scopes, and"
            " then one of theirs or repository-wide (default: the one scope its covered documents share)"
        ),
    )
    _add_written_by_arguments(change)
    change.add_argument("--no-select", action="store_true", help="leave this worktree's selected Change as it is")

    assumption = kinds.add_parser(
        "assumption", help="a draft Assumption, at assumptions/{YYYY}/{MM}/{date}-{slug}.md, beside the Change that relies on it"
    )
    assumption.add_argument("--slug", required=True, help="the words after the date, joined by hyphens")
    assumption.add_argument("--title", required=True, help="the Assumption in a few words; becomes its H1")
    assumption.add_argument("--gap-kind", required=True, help="a value from registry:gap-kinds")
    _add_loss_argument(assumption)
    assumption.add_argument(
        "--gap-in",
        action="append",
        default=[],
        help="UUID, UUID=section:HEADING or UUID=part:WORDS: the document where the gap is, or the nearest that would hold it (repeat)",
    )
    _add_scope_argument(assumption)
    _add_written_by_arguments(assumption)

    ask = kinds.add_parser(
        "ask", help="an ask put to the member who owns a gap's answer, at asks/{YYYY}/{MM}/{DD}/{slug}.md, in the agent's own words"
    )
    ask.add_argument("--slug", required=True, help="words joined by hyphens; the folders name the UTC day its UUID is minted")
    ask.add_argument("--title", required=True, help="the ask in a few words; becomes its H1")
    ask.add_argument("--asked-member-uuid", required=True, help="the member_uuid of the member who owns the answer")
    ask.add_argument("--gap-kind", required=True, help="a value from registry:gap-kinds")
    _add_loss_argument(ask)
    for note, meaning in (
        ("belongs-to-person", "whether the answer is the kind that belongs to a person"),
        ("would-have-gone-ahead", "whether the agent would have gone ahead without asking"),
        ("easily-undone", "whether the fill is easily undone"),
        ("kept-contained", "whether the fill is kept contained"),
    ):
        ask.add_argument(f"--{note}", required=True, choices=("yes", "no"), help=f"the agent's view: {meaning}")
    ask.add_argument("--shown-commit", default=None, help="the full commit the member is shown with the ask")
    _add_scope_argument(ask)
    _add_written_by_arguments(ask)

    objection = kinds.add_parser(
        "objection", help="a draft objection to a Change or a Decision, at objections/{YYYY}/{MM}/{date}-{slug}.md"
    )
    objection.add_argument("--slug", required=True, help="the words after the date, joined by hyphens")
    objection.add_argument("--title", required=True, help="the objection in a few words; becomes its H1")
    objection.add_argument("--objects-to", required=True, help="the UUID of the Change or Decision objected to")
    objection.add_argument(
        "--date", type=_date, default=None, help="the day it is raised (default: the day of --stated-at in UTC, else today)"
    )
    objection.add_argument(
        "--raised-by", default=None, help="where an agent records it: the UUID of the member who raised it (with --stated-at)"
    )
    objection.add_argument(
        "--stated-at", default=None, help="where an agent records it: when the member stated it, with an offset (ISO 8601); written in UTC"
    )
    _add_scope_argument(objection)
    _add_written_by_arguments(objection)

    waiver = kinds.add_parser("waiver", help="a draft waiver of one check's findings at one path, at waivers/{YYYY}/{MM}/{date}-{slug}.md")
    waiver.add_argument("--slug", required=True, help="the words after the date, joined by hyphens")
    waiver.add_argument("--title", required=True, help="what is waived, in a few words; becomes its H1")
    waiver.add_argument(
        "--check",
        required=True,
        help=(
            "the check ID its findings carry: a lint check ID, or guardrail:{slug} for a guardrail in force here "
            "(the pinned kernel's, a selected standard module's or this repository's own)"
        ),
    )
    waiver.add_argument("--path", required=True, help="the repository path the finding is reported at")
    waiver.add_argument("--finding", default=None, help="the finding's message as reported, to waive that one finding alone")
    waiver.add_argument("--date", type=_date, default=None, help="the day it is written (default: today)")
    _add_scope_argument(waiver)

    registry = kinds.add_parser("registry", help="a vocabulary registry, at registries/{slug}.md, listed in registries/registry.md")
    registry.add_argument("--slug", required=True, help="the registry's slug")
    registry.add_argument("--title", required=True, help="the registry's title; becomes its H1")

    guardrail = kinds.add_parser("guardrail", help="a guardrail, at guardrails/{slug}.md, listed in guardrails/registry.md")
    guardrail.add_argument("--slug", required=True, help="the guardrail's slug")
    guardrail.add_argument("--title", required=True, help="the guardrail's title; becomes its H1")
    guardrail.add_argument("--review-pass", required=True, help="a value from registry:review-passes")

    guideline = kinds.add_parser("guideline", help="a guideline, at guidelines/{slug}.md, listed in guidelines/registry.md")
    guideline.add_argument("--slug", required=True, help="the guideline's slug")
    guideline.add_argument("--title", required=True, help="the guideline's title; becomes its H1")

    consideration = kinds.add_parser(
        "consideration", help="the document of one pass of research, at working-papers/{slug}/, which every file in that folder inherits"
    )
    consideration.add_argument("--slug", required=True, help="the working-paper folder's name; a later pass ends -2, -3")
    consideration.add_argument("--title", required=True, help="the question in a few words; becomes its H1")
    consideration.add_argument("--concern", action="append", default=[], help="a value from registry:concerns (repeat)")
    consideration.add_argument("--earlier-pass", default=None, help="the UUID of the pass this one follows")
    consideration.add_argument("--prior-work", action="append", default=[], help="the UUID of earlier work this pass starts from (repeat)")

    member = kinds.add_parser("member", help="a member of the group, at members/{slug}.md, listed in members/registry.md")
    member.add_argument("--slug", required=True, help="a handle: never a name, an account or an address")
    member.add_argument("--title", required=True, help="the member's role in the group, in a few words; becomes its H1")

    grant = kinds.add_parser("grant", help="a draft grant, at grants/{date}-{slug}.md, listed in grants/registry.md")
    grant.add_argument("--slug", required=True, help="the words after the date, joined by hyphens; never the member's handle")
    grant.add_argument("--title", required=True, help="what the grant gives; becomes its H1")
    grant.add_argument("--member-uuid", required=True, help="the member_uuid of the member who holds it")
    grant.add_argument("--basis", default="granted", help="a value from registry:grant-bases (default: granted)")
    grant.add_argument("--role", default=None, help="a value from registry:roles whose capabilities the grant lists in full")
    grant.add_argument(
        "--capability",
        action="append",
        default=[],
        help=(
            "a capability to give, each once: from registry:capabilities, one a selected standard module's kind is signed by,"
            " or {module_slug}/{capability} (repeat)"
        ),
    )
    grant.add_argument("--date", type=_date, default=None, help="the day it starts (default: today)")

    trailer = commands.add_parser("add-change-trailer", help="the commit-msg hook: add the commit's Change-UUID trailer, or refuse it")
    trailer.add_argument("message_file", help="the file holding the proposed commit message, as git passes it")
    trailer.add_argument("--root", default=".", help="the repository root (default: the current directory)")

    repair = commands.add_parser(
        "add-missing-change-trailers", help="trailer the unpushed commits made without the hook, by the hook's rule; pushed ones never"
    )
    repair.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    repair.add_argument(
        "--assign",
        type=_field_assignment,
        action="append",
        default=[],
        help="COMMIT=CHANGE_UUID: the explicit choice for one commit (repeat)",
    )
    repair.add_argument("--dry-run", action="store_true", help="say what would be added, and change nothing")

    assumption_trailers = commands.add_parser(
        "add-assumption-trailers",
        help="add a Relies-On-Assumption-UUID trailer to unpushed commits whose changes rest on an Assumption; pushed ones never",
    )
    assumption_trailers.add_argument(
        "assignment", nargs="+", type=_field_assignment, help="COMMIT=ASSUMPTION_UUID: one Assumption the commit's changes rest on"
    )
    assumption_trailers.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    assumption_trailers.add_argument("--dry-run", action="store_true", help="say what would be added, and change nothing")

    select = commands.add_parser("select-change", help="the Change this worktree's commits name when nothing else decides; print it")
    select.add_argument("change", nargs="?", default=None, help="an open Change's UUID or slug (left out: print the selection)")
    select.add_argument("--clear", action="store_true", help="select none")
    select.add_argument("--root", default=".", help="the repository root (default: the current directory)")

    retitle = commands.add_parser(
        "retitle", help="give a document a new title, and where safe a new slug, rewriting every copy held elsewhere"
    )
    retitle.add_argument("document", help="the document's UUID, or kind:slug")
    retitle.add_argument("--title", default=None, help="the new title; becomes its H1")
    retitle.add_argument(
        "--slug", default=None, help="the new slug: refused unless safe (artifact-types/registry.md § The Document Header, rule 6)"
    )
    retitle.add_argument(
        "--copies-only", action="store_true", help="set every copy of the title here to the document's current title, wherever it is held"
    )
    retitle.add_argument(
        "--foundation-work",
        action="store_true",
        help="until this repository's first release tag: retitle a sealed Decision in place and rewrite sealed Decisions' "
        "copies too, and reslug a merged document where every citation here can be rewritten "
        "(decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance)",
    )
    retitle.add_argument("--dry-run", action="store_true", help="list every file it would change, and change nothing")
    retitle.add_argument("--root", default=".", help="the repository root (default: the current directory)")

    paths = commands.add_parser("write-changed-paths", help="where squash merging is allowed: store each open Change's changed paths")
    paths.add_argument("--base", required=True, help="the branch the work merges into")
    paths.add_argument("--root", default=".", help="the repository root (default: the current directory)")

    statement = commands.add_parser(
        "sign-statement", help="write and sign the member's statement covering this request's marks (statements/), in one call"
    )
    statement.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    statement.add_argument("--member-uuid", required=True, help="the member_uuid of the member who signs")
    statement.add_argument("--key", required=True, help="the member's private SSH key file, or the public key of a key held by an agent")
    statement.add_argument("--base", required=True, help="the branch the request merges into")

    ratify = commands.add_parser("ratify", help="check the member's grant and write the document's ratified mark, in one call")
    ratify.add_argument("document", help="the document's path, relative to --root")
    ratify.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    ratify.add_argument("--member-uuid", required=True, help="the member_uuid of the member who signs")
    _refuse_retired_flag(
        ratify, "--source", "a mark records when the member gave the approval, never where it was signed; give --stated-at"
    )
    ratify.add_argument("--grant-uuid", default=None, help="the grant the member signs under (left out only before grants are required)")
    ratify.add_argument(
        "--grant-workspace-uuid",
        default=None,
        help="the workspace holding the grant (default: members_and_grants_workspace_uuid in .engine-lint.yaml, else this repository)",
    )
    ratify.add_argument(
        "--stated-at",
        required=True,
        help="when the member gave the approval, stated to an agent or given by running this, with an offset (ISO 8601); written in UTC",
    )
    ratify.add_argument("--date", type=_date, default=None, help="the day it is ratified, the UTC day of --stated-at (default: that day)")

    correction = commands.add_parser(
        "record-correction",
        help="name a commit that corrected a ratified document's text, changing no ruling, in its mark, so the mark keeps holding",
    )
    correction.add_argument("document", help="the document's path, relative to --root")
    correction.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    correction.add_argument("--commit", required=True, help="the correcting commit, made under a Change covering the document as corrected")

    overturn = commands.add_parser(
        "overturn-assumption", help="write an Assumption's overturned mark: the member's agreed overturn and the Change that applies it"
    )
    overturn.add_argument("document", help="the Assumption's path, relative to --root")
    overturn.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    overturn.add_argument("--member-uuid", default=None, help="the member_uuid of the member who agreed the overturn")
    overturn.add_argument("--stated-at", default=None, help="when the member stated it, with an offset (ISO 8601); written in UTC")
    overturn.add_argument("--change", default=None, help="the UUID of the Change that applies the overturn")
    overturn.add_argument(
        "--remove", action="store_true", help="take off an overturn not yet merged, for one that is dropped; takes no other option"
    )

    answer = commands.add_parser("answer-ask", help="write the member's answer on an ask: a value of registry:ask-answers, never words")
    answer.add_argument("document", help="the ask's path, relative to --root")
    answer.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    answer.add_argument("--member-uuid", required=True, help="the member_uuid of the member who answered")
    answer.add_argument("--answer", required=True, help="a value from registry:ask-answers")
    answer.add_argument("--stated-at", required=True, help="when the member answered, with an offset (ISO 8601); written in UTC")

    principle = kinds.add_parser("principle", help="a principle, at principles/{slug}.md, listed in principles/registry.md")
    principle.add_argument("--slug", required=True, help="the principle's slug")
    principle.add_argument("--title", required=True, help="the principle's title; becomes its H1")
    _add_scope_argument(principle)

    fact = kinds.add_parser("fact", help="a stable fact concluded from sources, at facts/{slug}.md, listed in facts/registry.md")
    fact.add_argument("--slug", required=True, help="the fact's slug")
    fact.add_argument("--title", required=True, help="the fact in a few words; becomes its H1")
    fact.add_argument(
        "--cites-source",
        action="append",
        default=[],
        metavar="UUID",
        help="the UUID of a source the fact was concluded from, written to cited_sources (repeat)",
    )
    _refuse_retired_flag(fact, "--source", "new fact takes --cites-source, named for cited_sources, the field it fills")
    fact.add_argument("--date", type=_date, default=None, help="the day it was concluded (default: today)")
    fact.add_argument("--recheck-on", type=_date, default=None, help="the day after which it is rechecked")
    fact.add_argument("--recheck-when", default=None, help="the event that would change it")
    _add_scope_argument(fact)

    source = kinds.add_parser(
        "source", help="a source saved as received, at sources/{YYYY}/{MM}/{DD}/{slug}.md; never edited once it reaches the default branch"
    )
    source.add_argument("--slug", required=True, help="words joined by hyphens; the folders name the UTC day its UUID is minted")
    source.add_argument("--title", required=True, help="what the source is, in a few words; becomes its H1")
    source.add_argument("--form", required=True, help="what was saved: a value from registry:source-forms")
    source.add_argument(
        "--obtained-from",
        required=True,
        help="where its information came from: a URL or a part of a page with the time it was read, and so on",
    )
    _refuse_retired_flag(source, "--source", "new source takes --obtained-from, named for obtained_from, the field it fills")
    source.add_argument(
        "--content-file", required=True, type=Path, help="the file holding what was received, written after the title as is"
    )
    source.add_argument(
        "--supersedes", default=None, metavar="UUID", help="the UUID of the earlier source this later reading of the same thing replaces"
    )
    source.add_argument(
        "--repository",
        default=None,
        help="where it may be held, from registry:repository-classes (default: workspace in a workspace, engine elsewhere)",
    )
    source.add_argument(
        "--field",
        type=_field_assignment,
        action="append",
        default=[],
        help="name=value for a field its form takes, as its form's template part names it: a test-result's tested_on, "
        "system_under_test, system_under_test_version and test_steps (repeat)",
    )
    _add_scope_argument(source)
    pattern = kinds.add_parser("pattern", help="a pattern, at patterns/{pattern-type}/{slug}.md, listed in patterns/registry.md")
    pattern.add_argument("--slug", required=True, help="the pattern's slug")
    pattern.add_argument("--title", required=True, help="the pattern's title; becomes its H1")
    pattern.add_argument(
        "--pattern-type",
        required=True,
        help="a value from registry:pattern-types, or one a selected standard module or this repository adds",
    )
    _add_scope_argument(pattern)

    tension = kinds.add_parser("tension", help="a tension between two principles, at tensions/{slug}.md, listed in tensions/registry.md")
    tension.add_argument("--slug", required=True, help="the tension's slug")
    tension.add_argument("--title", required=True, help="the tension's title; becomes its H1")
    tension.add_argument("--principle", action="append", required=True, help="the UUID of one of the two principles (twice)")
    _add_scope_argument(tension)

    agent = kinds.add_parser(
        "agent-definition",
        help="an agent definition, at .agent-definitions/agents/{slug}.md (the kernel's own: .kernel-agent-definitions/agents/)",
    )
    agent.add_argument("--slug", required=True, help="the agent's name: lowercase words joined by hyphens")
    agent.add_argument("--title", required=True, help="the agent's title; becomes its H1")
    agent.add_argument("--description", required=True, help="one line: what the agent does, which a harness shows when choosing it")
    agent.add_argument("--identity", action="store_true", help="an identity: names what kind of agent ran, and names no model")
    agent.add_argument("--model", default=None, help="one known model by the kernel's ID (guideline:model-pinning)")
    agent.add_argument("--model-grade", default=None, help="a value from registry:capability-grades, or `standard`")

    _offer_cites(kinds.choices, [*kernel_kinds().kinds, *(declared or [])])
    # A kind with a subcommand of its own keeps it; every other declared kind is created from its template.
    for declared_kind in [kind for kind in declared or [] if kind.cited_as not in kinds.choices]:
        generic = kinds.add_parser(
            declared_kind.cited_as, help=f"a {declared_kind.name}, at {declared_kind.homes[-1]}, from its declared template"
        )
        generic.add_argument("--slug", required=True, help="the document's words, joined by hyphens")
        generic.add_argument("--title", required=True, help="the document's title; becomes its H1")
        generic.add_argument(
            "--field", type=_field_assignment, action="append", default=[], help="name=value for a field the template names (repeat)"
        )
        generic.add_argument("--date", type=_date, default=None, help="the document's date, for a dated slug or home (default: today)")
        _add_scope_argument(generic)

    _offer_cites({kind.cited_as: kinds.choices[kind.cited_as] for kind in declared or []}, declared or [])

    sort = commands.add_parser("sort-tables", help="re-sort every table git merges by union, dropping rows listed twice word for word")
    sort.add_argument("--root", default=".", help="the repository root (default: the current directory)")

    classes = ", ".join(f"{identity_class} (version {version})" for identity_class, version in UUID_VERSION_OF_CLASS.items())
    mint = commands.add_parser("mint-uuid", help=f"print one UUID of an identity class: {classes}")
    mint.add_argument("identity_class", choices=[str(identity_class) for identity_class in IdentityClass], help=classes)
    return parser


def _add_scope_argument(parser: argparse.ArgumentParser) -> None:
    """The part of the repository the document governs or is about (artifact-types/registry.md § The Document Header, rule 8)."""
    parser.add_argument(
        "--scope",
        default=None,
        help=(
            f"{REPOSITORY_WIDE}, or a standard module's slug: the module --root is, or, for a document that does not govern, one"
            " this repository holds or selects (default: the module --root is, else repository-wide)"
        ),
    )


def _add_written_by_arguments(parser: argparse.ArgumentParser) -> None:
    """What made the document (artifact-types/registry.md § What Made a Document): inside a harness, the agent and model named
    in ENGINE_AGENT_NAME and ENGINE_AGENT_MODEL; outside one, the member --member-uuid names; refused otherwise."""
    parser.add_argument(
        "--member-uuid",
        default=None,
        help="the member who made it, for a member's own document, from their own terminal; refused inside a harness "
        "(an agent's document takes its agent and model from ENGINE_AGENT_NAME and ENGINE_AGENT_MODEL)",
    )
    parser.add_argument(
        "--engine-uuid",
        default=None,
        help="the engine writing it (default: this repository's, from engine.yaml; left out outside an engine)",
    )
    parser.add_argument("--purpose", default=None, help="a delegate's purpose, one line, where the repository records it (purpose-summary)")
    parser.add_argument(
        "--brief-file", default=None, type=Path, help="a delegate's full brief, where the repository records it (full-brief)"
    )


class _RetiredFlag(argparse.Action):
    """A flag the tool no longer takes: refused with exit 2 and a message naming what replaced it, never taken as another."""

    def __init__(self, option_strings: list[str], dest: str, replacement: str, **kwargs: object) -> None:
        super().__init__(option_strings, dest, nargs=0, help=argparse.SUPPRESS)
        self.replacement = replacement

    def __call__(
        self, parser: argparse.ArgumentParser, namespace: argparse.Namespace, values: object, option_string: str | None = None
    ) -> None:
        parser.error(f"{option_string} is no longer taken: {self.replacement}")


def _utc_day(moment: str) -> datetime.date | None:
    """The UTC day of a time given with an offset; None when it cannot be read, which the mark's check then reports."""
    aware = as_aware_time(moment)
    return aware.astimezone(datetime.UTC).date() if aware is not None else None


def _refuse_retired_flag(parser: argparse.ArgumentParser, flag: str, replacement: str) -> None:
    parser.add_argument(flag, action=_RetiredFlag, replacement=replacement, dest=f"retired_{flag.lstrip('-').replace('-', '_')}")


def main(argv: list[str] | None = None) -> int:
    given = sys.argv[1:] if argv is None else argv
    # `new` offers the kinds in force at --root; `ratify` and `sign-statement` read the kinds in force at each path themselves.
    modules = _modules_at(_root_in(given)) if given[:1] == ["new"] else no_modules()
    arguments = _parser(_declared_kinds(modules)).parse_args(given)
    if arguments.command == "mint-uuid":
        print(MINTER_OF_CLASS[IdentityClass(arguments.identity_class)]())
        return 0

    root = Path(arguments.root).resolve()
    if arguments.command in CHANGE_TRAILER_COMMANDS:
        return run_change_trailer_command(root, arguments)
    if arguments.command == "sort-tables":
        for relative in sort_union_tables(root):
            print(f"engine-document: re-sorted {relative}")
        return 0
    if arguments.command == "retitle":
        try:
            run_retitle(
                root,
                arguments.document,
                arguments.title,
                arguments.slug,
                arguments.copies_only,
                arguments.dry_run,
                print,
                arguments.foundation_work,
            )
        except KernelError as error:
            print(f"engine-document: {error}", file=sys.stderr)
            return 2
        return 0
    today = now().date()
    if arguments.command == "ratify":
        return _ratify(root, arguments, today)
    if arguments.command == "record-correction":
        try:
            print(record_correction(root, arguments.document, arguments.commit).relative_to(root))
        except KernelError as error:
            print(f"engine-document: {error}", file=sys.stderr)
            return 2
        return 0
    if arguments.command == "overturn-assumption":
        return _overturn(root, arguments)
    if arguments.command == "answer-ask":
        try:
            path = answer_ask(
                root,
                arguments.document,
                arguments.member_uuid,
                arguments.answer,
                arguments.stated_at,
                read_vocabulary("ask-answers"),
                kinds_in_force(root),
            )
        except KernelError as error:
            print(f"engine-document: {error}", file=sys.stderr)
            return 2
        print(path.relative_to(root))
        return 0
    if arguments.command == "sign-statement":
        try:
            path = sign_statement(
                root,
                arguments.base,
                arguments.member_uuid,
                Path(arguments.key).expanduser(),
                kinds_in_force(root),
                members_for_signing(root, arguments.base),
                now(),
            )
        except KernelError as error:
            print(f"engine-document: {error}", file=sys.stderr)
            return 2
        print(path.relative_to(root))
        return 0
    try:
        if not root.is_dir():
            raise InvalidArgument(f"--root {root} is not a directory")
        path = _create(root, modules, arguments, today)
    except KernelError as error:
        print(f"engine-document: {error}", file=sys.stderr)
        return 2
    print(path.relative_to(root))
    return 0


def _create(root: Path, modules: LoadedModules, arguments: argparse.Namespace, today: datetime.date) -> Path:
    """The document `new` writes, with the documents given by `--cites` in its `cites_` fields, each checked before it is written."""
    kind = modules.kinds.by_cited_as(arguments.kind)
    cited = (
        cited_documents_lines(root, kind, arguments.cites)
        if kind is not None and arguments.kind != "backlog" and getattr(arguments, "cites", None)
        else ""
    )
    path = _create_document(root, modules, arguments, today)
    if cited:
        path.write_text(header_without_empty_fields(with_cites_lines(path.read_text(encoding="utf-8"), cited)), encoding="utf-8")
    return path


def _create_document(root: Path, modules: LoadedModules, arguments: argparse.Namespace, today: datetime.date) -> Path:
    if arguments.kind == "member":
        path = create_member(root, arguments.slug, arguments.title)
    elif arguments.kind == "grant":
        path = create_grant(
            root,
            arguments.date or today,
            arguments.slug,
            arguments.title,
            arguments.member_uuid,
            arguments.basis,
            arguments.role,
            arguments.capability,
            known_capabilities(modules),
        )
    elif arguments.kind == "decision":
        scope = requested_scope(root, "decision", arguments.scope, modules)
        path = create_decision(root, arguments.date or today, arguments.slug, arguments.title, arguments.concern, scope=scope)
    elif arguments.kind == "change":
        links = ChangeLinks(
            covers_documents=tuple(arguments.covers_document),
            changed_paths=tuple(arguments.changed_path),
            requested_in=arguments.requested_in,
            request_uuid=arguments.request_uuid,
        )
        scope = scope_of_new_change(root, [document_uuid for document_uuid, _ in links.covers_documents], arguments.scope, modules)
        path = create_change(root, arguments.slug, arguments.title, arguments.concern, _written_by(root, arguments), links, scope=scope)
        if not arguments.no_select:
            select_new_change(root, path)
    elif arguments.kind == "assumption":
        path = create_assumption(
            root,
            now(),
            arguments.slug,
            arguments.title,
            arguments.gap_kind,
            _written_by(root, arguments),
            scope=requested_scope(root, "assumption", arguments.scope, modules),
            losses_if_wrong=arguments.loss_if_wrong,
            gap_in=[gap_in_argument(text) for text in arguments.gap_in],
        )
    elif arguments.kind == "ask":
        view = AgentView(*(getattr(arguments, note) == "yes" for note in AGENT_VIEW_KEYS))
        put = AskPut(arguments.asked_member_uuid, arguments.gap_kind, arguments.loss_if_wrong, view, arguments.shown_commit)
        scope = requested_scope(root, "ask", arguments.scope, modules)
        path = create_ask(root, now(), arguments.slug, arguments.title, put, _written_by(root, arguments), scope=scope)
    elif arguments.kind == "objection":
        written_by = _written_by(root, arguments)
        raised = raised_by_given(written_by, arguments.raised_by, arguments.stated_at)
        path = create_objection(
            root,
            arguments.date or (raised.stated_at.date() if raised is not None else today),
            arguments.slug,
            arguments.title,
            arguments.objects_to,
            written_by,
            scope=requested_scope(root, "objection", arguments.scope, modules),
            raised=raised,
        )
    elif arguments.kind == "waiver":
        path = create_waiver(
            root,
            arguments.date or today,
            arguments.slug,
            arguments.title,
            arguments.check,
            arguments.path,
            arguments.finding,
            scope=requested_scope(root, "waiver", arguments.scope, modules),
        )
    elif arguments.kind == "backlog":
        path = create_backlog_item(
            root,
            arguments.slug,
            arguments.title,
            arguments.trigger,
            arguments.category,
            arguments.concern,
            _written_by(root, arguments),
            arguments.cites,
            arguments.date or today,
            scope=requested_scope(root, "backlog_item", arguments.scope, modules),
        )
    elif arguments.kind == "guardrail":
        path = create_guardrail(root, arguments.slug, arguments.title, arguments.review_pass)
    elif arguments.kind == "guideline":
        path = create_guideline(root, arguments.slug, arguments.title)
    elif arguments.kind == "consideration":
        path = create_consideration(root, arguments.slug, arguments.title, arguments.concern, arguments.earlier_pass, arguments.prior_work)
    elif arguments.kind == "fact":
        path = create_fact(
            root,
            arguments.slug,
            arguments.title,
            arguments.date or today,
            arguments.cites_source,
            arguments.recheck_on,
            arguments.recheck_when,
            requested_scope(root, "fact", arguments.scope, modules),
        )
    elif arguments.kind == "source":
        path = create_source(
            root,
            arguments.slug,
            arguments.title,
            arguments.form,
            arguments.obtained_from,
            _received_content(arguments.content_file),
            requested_scope(root, "source", arguments.scope, modules),
            form_fields=_form_fields(arguments.field),
            supersedes_uuid=arguments.supersedes,
            repository=arguments.repository,
        )
    elif arguments.kind == "principle":
        path = create_principle(root, arguments.slug, arguments.title, requested_scope(root, "principle", arguments.scope, modules))
    elif arguments.kind == "pattern":
        scope = requested_scope(root, "pattern", arguments.scope, modules)
        path = create_pattern(root, arguments.slug, arguments.title, arguments.pattern_type, pattern_types_at(root), scope)
    elif arguments.kind == "tension":
        scope = requested_scope(root, "tension", arguments.scope, modules)
        path = create_tension(root, arguments.slug, arguments.title, arguments.principle, scope)
    elif arguments.kind == "registry":
        path = create_registry(root, arguments.slug, arguments.title)
    elif arguments.kind == "agent-definition":
        conduct = AgentConduct(arguments.identity, arguments.model, arguments.model_grade)
        path = create_agent_definition(root, arguments.slug, arguments.title, arguments.description, conduct, known_models(root).all)
    else:
        path = _create_declared(root, modules, arguments, today)
    return path


def _add_loss_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--loss-if-wrong",
        action="append",
        required=True,
        help="a value from registry:loss-kinds a wrong fill could expose someone to, or `none` alone when none was found (repeat)",
    )


def _overturn(root: Path, arguments: argparse.Namespace) -> int:
    given = [f"--{name.replace('_', '-')}" for name in ("member_uuid", "stated_at", "change") if getattr(arguments, name) is not None]
    if arguments.remove == bool(given) or (not arguments.remove and len(given) != 3):
        print("engine-document: give --member-uuid, --stated-at and --change to write an overturn, or --remove alone", file=sys.stderr)
        return 2
    try:
        if arguments.remove:
            path = remove_overturn(root, arguments.document, kinds_in_force(root))
        else:
            path = overturn_assumption(
                root, arguments.document, arguments.member_uuid, arguments.stated_at, arguments.change, kinds_in_force(root), find_document
            )
    except KernelError as error:
        print(f"engine-document: {error}", file=sys.stderr)
        return 2
    print(path.relative_to(root))
    return 0


def _written_by(root: Path, arguments: argparse.Namespace) -> WrittenBy:
    brief_file: Path | None = arguments.brief_file
    try:
        text = brief_file.read_text(encoding="utf-8") if brief_file is not None else None
    except OSError as error:
        raise InvalidArgument(f"--brief-file {brief_file} cannot be read: {error.strerror}") from error
    return written_by_from_harness(root, arguments.member_uuid, arguments.engine_uuid, BriefGiven(arguments.purpose, text))


def _create_declared(root: Path, modules: LoadedModules, arguments: argparse.Namespace, today: datetime.date) -> Path:
    kind = modules.kinds.by_cited_as(arguments.kind)
    directory = modules.declaring_directory(kind.name) if kind is not None else None
    if kind is None or kind.template is None or directory is None:
        raise InvalidArgument(f"no kind in force at {root} is cited as {arguments.kind}")
    template = directory / kind.template
    if not template.is_file():
        raise KernelDataMissing(f"the {kind.name} template {kind.template} is missing ({template})")
    return create_declared(
        root,
        kind,
        template.read_text(encoding="utf-8"),
        arguments.slug,
        arguments.title,
        arguments.date or today,
        dict(arguments.field),
        vocabularies_for(modules, [root]).values,
        requested_scope(root, kind.name, arguments.scope, modules),
    )


def _ratify(root: Path, arguments: argparse.Namespace, today: datetime.date) -> int:
    try:
        # The kinds in force where the document sits, read as lint reads them: a project's own inside a project, configured by
        # its own .engine-lint.yaml when it has one. Standard modules that cannot be loaded stop it, as they stop lint.
        project = project_of(arguments.document, project_directories(root))
        modules = load_selected_modules(root, project)
        kinds = modules.kinds
        project_root = root / project if project is not None else root
        own_roots = [project_root, root] if project is not None else [root]
        configured_at = project_root if (project_root / CONFIG_FILE).is_file() else root
        provider_check_ids = modules.check_ids | held_check_ids(project_root, module_standings())
        # A workspace not yet linted by the kernel has no .engine-lint.yaml; its defaults apply.
        config = (
            read_config(configured_at, kinds, provider_check_ids)
            if (configured_at / CONFIG_FILE).is_file()
            else config_from_mapping({}, kinds, provider_check_ids)
        )
        workspace_uuid = arguments.grant_workspace_uuid
        if workspace_uuid is None and arguments.grant_uuid is not None:
            workspace_uuid = config.members_and_grants_workspace_uuid
        ratification = Ratification(
            member_uuid=arguments.member_uuid,
            ratified_on=arguments.date or _utc_day(arguments.stated_at) or today,
            grant_uuid=arguments.grant_uuid,
            grant_workspace_uuid=workspace_uuid,
            stated_at=arguments.stated_at,
        )
        result = ratify_record(
            root,
            arguments.document,
            ratification,
            config,
            kinds,
            vocabularies_for(modules, own_roots),
            machine_workspace_reader(),
            modules.module_slug_by_signed_kind,
            project,
        )
    except KernelError as error:
        print(f"engine-document: {error}", file=sys.stderr)
        return 2
    for warning in result.warnings:
        print(f"engine-document: warning: {warning}", file=sys.stderr)
    print(result.path.relative_to(root))
    return 0


if __name__ == "__main__":
    sys.exit(main())
