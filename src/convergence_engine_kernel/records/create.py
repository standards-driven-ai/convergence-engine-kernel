"""Creating a record: one use-case per kind, each minting its UUID and keeping its index registry in step."""

import datetime
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from string import Template

from convergence_engine_kernel.declarations import home_field_names
from convergence_engine_kernel.empty_fields import header_without_empty_fields
from convergence_engine_kernel.errors import InvalidArgument, RecordExists
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter, yaml_quoted
from convergence_engine_kernel.grants.model import QUALIFIED_CAPABILITY_SEPARATOR, is_qualified_capability
from convergence_engine_kernel.identity import MINTER_OF_CLASS, minted_on, uuid_version
from convergence_engine_kernel.kernel_data import (
    ENGINE_REPOSITORY_TEMPLATES,
    kernel_data_root,
    read_role_capabilities,
    read_template,
    read_vocabulary,
)
from convergence_engine_kernel.lint.checks import is_lint_check, is_repository_path
from convergence_engine_kernel.lint.exception_checks import (
    GUARDRAIL_PREFIX,
    UNWAIVABLE_CHECK_IDS,
    WAIVES_GUARDRAIL_FIELD,
    WAIVES_LINT_CHECK_FIELD,
    content_sha256,
    finding_fingerprint,
)
from convergence_engine_kernel.record_kinds import GRANT_KIND, MEMBER_KIND, RecordKind, folder_record_kind, home_path, kernel_kinds
from convergence_engine_kernel.records.held_guardrails import held_guardrails
from convergence_engine_kernel.records.render import (
    append_index_row,
    decision_slug,
    index_row,
    reference_object_lines,
    render_template,
    require_line,
    require_registered,
    require_registered_list,
    require_slug_words,
    without_template_guidance,
    yaml_flow_list,
)
from convergence_engine_kernel.relationship_fields import CITES_PREFIX, cites_field
from convergence_engine_kernel.versions.change_records import EFFECTS_VOCABULARY, MEMBER_REQUEST

UuidMinter = Callable[[], str]
GUARDRAIL_REGISTRY = "guardrails/registry.md"


def _minted_uuid(kind: RecordKind, mint: UuidMinter | None) -> str:
    return (mint or MINTER_OF_CLASS[kind.identity_class])()


def _record_path(
    root: Path, kind: RecordKind, slug: str, day: datetime.date | None = None, field_values: dict[str, str] | None = None
) -> Path:
    path = root / home_path(kind.homes[-1], slug, day, field_values)
    if path.exists():
        raise RecordExists(f"{kind.cited_as}:{slug} already exists at {path.relative_to(root)}")
    return path


def _write_record(
    root: Path,
    kind: RecordKind,
    slug: str,
    title: str,
    text: str,
    index_registry: str | None,
    day: datetime.date | None = None,
    field_values: dict[str, str] | None = None,
) -> Path:
    path = _record_path(root, kind, slug, day, field_values)
    index_path = root / index_registry if index_registry else None
    updated_index = None
    if index_path is not None and index_path.is_file():
        updated_index = append_index_row(index_path.read_text(encoding="utf-8"), index_row(kind.cited_as, slug, title))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header_without_empty_fields(text, kind.required_fields), encoding="utf-8")
    if index_path is not None and updated_index is not None:
        index_path.write_text(updated_index, encoding="utf-8")
    return path


def find_record(root: Path, record_uuid: str) -> tuple[str, str] | None:
    """The kind and title of the record with this UUID, in the repository or the pinned kernel; None if neither holds it."""
    kinds = kernel_kinds()
    for base in dict.fromkeys((root.resolve(), kernel_data_root().resolve())):
        # Homes run four folders deep at most: a Change sits at changes/{YYYY}/{MM}/{DD}/{slug}.md.
        depths = ("*/*.md", "*/*/*.md", "*/*/*/*.md", "*/*/*/*/*.md")
        for path in sorted(path for depth in depths for path in base.glob(depth)):
            located = kinds.locate(PurePosixPath(path.relative_to(base).as_posix()))
            front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text if located else None
            fields = parse_front_matter(front_matter).fields if front_matter is not None else None
            if located and fields and fields.get(located.kind.uuid_field) == record_uuid and isinstance(fields.get("title"), str):
                return located.kind.name, fields["title"]
    return None


def _referenced_records(root: Path, record_uuids: list[str], option: str) -> list[tuple[str, str, str]]:
    """The (kind, UUID, title) of each record an option names by UUID, found in the repository or the pinned kernel."""
    if not record_uuids:
        raise InvalidArgument(f"{option} is needed at least once: the UUID of a record")
    found = []
    for record_uuid in record_uuids:
        record = find_record(root, record_uuid) if uuid_version(record_uuid) is not None else None
        if record is None:
            raise InvalidArgument(f"{option} {record_uuid} names no record in this repository or the pinned kernel")
        found.append((record[0], record_uuid, record[1]))
    return found


def cited_records_lines(root: Path, kind: RecordKind, cited_uuids: list[str]) -> str:
    """The `cites_{kinds}` fields naming each record given by `--cites`, checked before anything is written; empty when none
    is given. InvalidArgument when a UUID names no record or the kind declares no field for the cited record's kind."""
    return cites_lines(kind, _referenced_records(root, cited_uuids, "--cites")) if cited_uuids else ""


def with_cites_lines(text: str, lines: str) -> str:
    """The record with its `cites_{kinds}` fields closing its front matter, after every field the writer gave it."""
    split = split_front_matter(text)
    if not lines or split.front_matter_text is None:
        return text
    return "---\n" + split.front_matter_text.rstrip("\n") + "\n" + lines.rstrip("\n") + "\n---\n" + split.body


def cites_lines(kind: RecordKind, cited: list[tuple[str, str, str]]) -> str:
    """The `cites_{kinds}` fields holding each cited record, in the order the kind declares them; InvalidArgument when the
    kind declares no field for a cited record's kind (artifact-types/registry.md § The Record Header, rule 11)."""
    by_field: dict[str, list[tuple[str, str, str]]] = {}
    for reference in cited:
        field_name = cites_field(reference[0])
        if field_name not in kind.allowed_field_set:
            declared = ", ".join(name for name in kind.allowed_fields if name.startswith(CITES_PREFIX))
            raise InvalidArgument(
                f"--cites {reference[1]} names a {reference[0]}, and a {kind.name} declares no {field_name} (it cites in: {declared})"
            )
        if reference not in by_field.setdefault(field_name, []):
            by_field[field_name].append(reference)
    return "\n".join(
        f"{field_name}:\n{reference_object_lines(by_field[field_name])}" for field_name in kind.allowed_fields if field_name in by_field
    )


def create_decision(
    root: Path,
    decision_date: datetime.date,
    slug_words: str,
    title: str,
    concerns: list[str],
    mint: UuidMinter | None = None,
) -> Path:
    kind = kernel_kinds()["decision"]
    slug = decision_slug(decision_date, require_slug_words(slug_words))
    require_line("--title", title)
    require_registered_list("--concern", concerns, read_vocabulary("concerns"), "concerns")
    _record_path(root, kind, slug, decision_date)
    text = without_template_guidance(
        render_template(
            read_template("decision.template.md"),
            {
                "decision_uuid": _minted_uuid(kind, mint),
                "decision_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "decided_on": decision_date.isoformat(),
                "concerns_yaml": yaml_flow_list(concerns),
            },
        )
    )
    return _write_record(root, kind, slug, title, text, "decisions/registry.md", decision_date)


BARE_PATH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")  # written bare in a flow list; any other path is quoted


@dataclass(frozen=True)
class ChangeLinks:
    """What a new Change states beside its identity: the records it covers, what asked for it, and who recorded it."""

    covers_records: tuple[tuple[str, str], ...] = ()  # (record_uuid, effect)
    changed_paths: tuple[str, ...] = ()
    requested_in: str | None = None  # a value of registry:change-origins
    request_uuid: str | None = None
    recorded_by_engine_uuid: str | None = None


def _change_link_lines(links: ChangeLinks) -> list[str]:
    effects = read_vocabulary(EFFECTS_VOCABULARY)
    for record_uuid, effect in links.covers_records:
        if uuid_version(record_uuid) is None:
            raise InvalidArgument(f"--covers-record {record_uuid}: not a record's UUID")
        if effect not in effects:
            raise InvalidArgument(f"--covers-record {record_uuid}={effect}: the effect is one of {', '.join(sorted(effects))}")
    for changed_path in links.changed_paths:
        require_line("--changed-path", changed_path)
    if links.requested_in is not None:
        require_registered_list("--requested-in", [links.requested_in], read_vocabulary("change-origins"), "change-origins")
    if links.request_uuid is not None and (uuid_version(links.request_uuid) != 7 or links.requested_in != MEMBER_REQUEST):
        raise InvalidArgument(f"--request-uuid is the request's version 7 UUID, given only with --requested-in {MEMBER_REQUEST}")
    if links.recorded_by_engine_uuid is not None and uuid_version(links.recorded_by_engine_uuid) != 4:
        raise InvalidArgument("--recorded-by-engine-uuid is the recording engine's version 4 UUID")
    lines = []
    if links.covers_records:
        entries = ", ".join(f"{{record_uuid: {record_uuid}, effect: {effect}}}" for record_uuid, effect in links.covers_records)
        lines.append(f"covers_records: [{entries}]")
    if links.changed_paths:
        quoted = [path if BARE_PATH.match(path) else yaml_quoted(path) for path in links.changed_paths]
        lines.append(f"changed_paths: {yaml_flow_list(quoted)}")
    if links.requested_in is not None:
        lines.append(f"requested_in: {links.requested_in}")
    if links.request_uuid is not None:
        lines.append(f"request_uuid: {links.request_uuid}")
    if links.recorded_by_engine_uuid is not None:
        lines.append(f"recorded_by_engine_uuid: {links.recorded_by_engine_uuid}")
    return lines


def create_change(
    root: Path,
    slug_words: str,
    title: str,
    concerns: list[str],
    links: ChangeLinks | None = None,
    mint: UuidMinter | None = None,
) -> Path:
    """A draft Change at `changes/{YYYY}/{MM}/{DD}/{slug}.md`, the UTC day its time-ordered UUID is minted; it is signed
    with `ratify`, or carries `guardrail_passed`, once ready to merge."""
    kind = kernel_kinds()["change"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered_list("--concern", concerns, read_vocabulary("concerns"), "concerns")
    link_lines = _change_link_lines(links or ChangeLinks())
    change_uuid = _minted_uuid(kind, mint)
    day = minted_on(change_uuid)
    _record_path(root, kind, slug, day)
    text = without_template_guidance(
        render_template(
            read_template("change.template.md"),
            {
                "change_uuid": change_uuid,
                "change_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "concerns_yaml": yaml_flow_list(concerns),
                "change_link_lines": "\n".join(link_lines),
            },
        )
    )
    text = text.replace("\n\n---\n", "\n---\n", 1) if not link_lines else text
    return _write_record(root, kind, slug, title, text, None, day)


def create_backlog_item(
    root: Path,
    slug_words: str,
    title: str,
    trigger: str,
    categories: list[str],
    concerns: list[str],
    discovered_by: str,
    cited_uuids: list[str],
    discovered_on: datetime.date,
    mint: UuidMinter | None = None,
) -> Path:
    kind = kernel_kinds()["backlog_item"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_line("--trigger", trigger)
    require_line("--discovered-by", discovered_by)
    require_registered_list("--category", categories, read_vocabulary("backlog-kinds"), "backlog-kinds")
    require_registered_list("--concern", concerns, read_vocabulary("concerns"), "concerns")
    _record_path(root, kind, slug)
    cited = cites_lines(kind, _referenced_records(root, cited_uuids, "--cites"))
    text = without_template_guidance(
        render_template(
            read_template("backlog.template.md"),
            {
                "backlog_item_uuid": _minted_uuid(kind, mint),
                "backlog_item_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "categories_yaml": yaml_flow_list(categories),
                "discovered_on": discovered_on.isoformat(),
                "discovered_by_yaml": yaml_quoted(discovered_by),
                "trigger_yaml": yaml_quoted(trigger),
                "concerns_yaml": yaml_flow_list(concerns),
                "cites_lines": cited,
            },
        )
    )
    return _write_record(root, kind, slug, title, text, None)


def create_registry(root: Path, slug_words: str, title: str, mint: UuidMinter | None = None) -> Path:
    kind = kernel_kinds()["registry"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    _record_path(root, kind, slug)
    text = without_template_guidance(
        render_template(
            read_template("registry.template.md"),
            {"registry_uuid": _minted_uuid(kind, mint), "registry_slug": slug, "title_yaml": yaml_quoted(title), "title": title},
        )
    )
    return _write_record(root, kind, slug, title, text, "registries/registry.md")


def create_guardrail(root: Path, slug_words: str, title: str, review_pass: str, mint: UuidMinter | None = None) -> Path:
    kind = kernel_kinds()["guardrail"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered("--review-pass", review_pass, read_vocabulary("review-passes"), "review-passes")
    _record_path(root, kind, slug)
    text = without_template_guidance(
        render_template(
            read_template("guardrail.template.md"),
            {
                "guardrail_uuid": _minted_uuid(kind, mint),
                "guardrail_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "review_pass": review_pass,
            },
        )
    )
    _ensure_guardrail_registry(root, mint)
    return _write_record(root, kind, slug, title, text, GUARDRAIL_REGISTRY)


def _ensure_guardrail_registry(root: Path, mint: UuidMinter | None) -> None:
    """Write the engine's guardrail index registry, as the scaffold does, when it is missing, so the new guardrail is listed."""
    path = root / GUARDRAIL_REGISTRY
    if path.is_file():
        return
    template = (kernel_data_root() / ENGINE_REPOSITORY_TEMPLATES / f"{GUARDRAIL_REGISTRY}.tmpl").read_text(encoding="utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(Template(template).substitute(registry_uuid=_minted_uuid(kernel_kinds()["registry"], mint)), encoding="utf-8")


def create_guideline(root: Path, slug_words: str, title: str, mint: UuidMinter | None = None) -> Path:
    kind = kernel_kinds()["guideline"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    _record_path(root, kind, slug)
    text = without_template_guidance(
        render_template(
            read_template("guideline.template.md"),
            {"guideline_uuid": _minted_uuid(kind, mint), "guideline_slug": slug, "title_yaml": yaml_quoted(title), "title": title},
        )
    )
    return _write_record(root, kind, slug, title, text, "guidelines/registry.md")


def create_member(root: Path, slug_words: str, title: str, mint: UuidMinter | None = None) -> Path:
    kind = kernel_kinds()[MEMBER_KIND]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    _record_path(root, kind, slug)
    text = without_template_guidance(
        render_template(
            read_template("member.template.md"),
            {"member_uuid": _minted_uuid(kind, mint), "member_slug": slug, "title_yaml": yaml_quoted(title), "title": title},
        )
    )
    return _write_record(root, kind, slug, title, text, "members/registry.md")


def grant_capabilities(role: str | None, capabilities: list[str], known_capabilities: frozenset[str]) -> list[str]:
    """The capabilities a new grant lists in full: the role's bundle, then any named beside it, each once. Each named one is
    known here (`known_capabilities`: the kernel's, and those the selected standard modules' kinds are signed by) or names a
    standard module's capability qualified by its slug, which is checked where the grant is relied on."""
    if role is None and not capabilities:
        raise InvalidArgument("--role or --capability is needed: a grant lists the capabilities it gives")
    bundled: list[str] = []
    if role is not None:
        roles = read_role_capabilities()
        require_registered("--role", role, frozenset(roles), "roles")
        bundled = list(roles[role])
    if len(set(capabilities)) != len(capabilities):
        raise InvalidArgument("--capability lists a value more than once")
    for capability in capabilities:
        if capability not in known_capabilities and not is_qualified_capability(capability):
            raise InvalidArgument(
                f"--capability `{capability}` is not in registry:capabilities, and no standard module selected here signs a kind"
                f" with it ({', '.join(sorted(known_capabilities))}); name a standard module's capability as"
                f" {{module_slug}}{QUALIFIED_CAPABILITY_SEPARATOR}{{capability}}"
            )
    return list(dict.fromkeys([*bundled, *capabilities]))


def create_grant(
    root: Path,
    starts_on: datetime.date,
    slug_words: str,
    title: str,
    member_uuid: str,
    basis: str,
    role: str | None,
    capabilities: list[str],
    known_capabilities: frozenset[str],
    mint: UuidMinter | None = None,
) -> Path:
    """A draft grant of one allow statement; narrowing it with `within` and signing it come after."""
    kind = kernel_kinds()[GRANT_KIND]
    slug = decision_slug(starts_on, require_slug_words(slug_words))
    require_line("--title", title)
    if uuid_version(member_uuid) != 4:
        raise InvalidArgument("--member-uuid must be the member's lowercase version 4 UUID")
    require_registered("--basis", basis, read_vocabulary("grant-bases"), "grant-bases")
    given = grant_capabilities(role, capabilities, known_capabilities)
    _record_path(root, kind, slug)
    text = without_template_guidance(
        render_template(
            read_template("grant.template.md"),
            {
                "grant_uuid": _minted_uuid(kind, mint),
                "grant_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "member_uuid": member_uuid,
                "role_line": f"role_slug: {role}\n" if role is not None else "",
                "basis": basis,
                "starts_on": starts_on.isoformat(),
                "statements_yaml": f"  - {{effect: allow, capabilities: {yaml_flow_list(given)}}}",
            },
        )
    )
    return _write_record(root, kind, slug, title, text, "grants/registry.md")


def _scope(scope: str) -> str:
    return require_slug_words(scope)


def create_principle(root: Path, slug_words: str, title: str, scope: str = "repository", mint: UuidMinter | None = None) -> Path:
    """A principle at `principles/{slug}.md` under `root` (a standard module's directory, with its slug as `scope`, for one
    in a principles standard module), listed in `principles/registry.md` when that index exists."""
    kind = kernel_kinds()["principle"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    _record_path(root, kind, slug)
    values = {"principle_uuid": _minted_uuid(kind, mint), "principle_slug": slug, "title_yaml": yaml_quoted(title), "title": title}
    text = without_template_guidance(render_template(read_template("principle.template.md"), {**values, "scope": _scope(scope)}))
    return _write_record(root, kind, slug, title, text, "principles/registry.md")


def create_pattern(
    root: Path,
    slug_words: str,
    title: str,
    pattern_type: str,
    pattern_types: frozenset[str],
    scope: str = "repository",
    mint: UuidMinter | None = None,
) -> Path:
    """A pattern at `patterns/{pattern_type}/{slug}.md` under `root` (a standard module's directory, with its slug as `scope`, for
    one in a standard module), listed in `patterns/registry.md` when that index exists. `pattern_types` are the types in force
    there: the kernel's, the selected standard modules' and the repository's own."""
    kind = kernel_kinds()["pattern"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered("--pattern-type", pattern_type, pattern_types, "pattern-types")
    placed = {"pattern_type": pattern_type}
    _record_path(root, kind, slug, field_values=placed)
    values = {
        "pattern_uuid": _minted_uuid(kind, mint),
        "pattern_slug": slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "scope": _scope(scope),
        "pattern_type": pattern_type,
    }
    text = without_template_guidance(render_template(read_template("pattern.template.md"), values))
    return _write_record(root, kind, slug, title, text, "patterns/registry.md", field_values=placed)


def create_tension(
    root: Path, slug_words: str, title: str, principle_uuids: list[str], scope: str = "repository", mint: UuidMinter | None = None
) -> Path:
    """A tension at `tensions/{slug}.md` naming exactly two principles, found by UUID in `root` or the pinned kernel."""
    kind = kernel_kinds()["tension"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    if len(set(principle_uuids)) != 2:
        raise InvalidArgument("a tension names exactly two different principles (--principle twice)")
    related = _referenced_records(root, principle_uuids, "--principle")
    if any(kind_name != "principle" for kind_name, _, _ in related):
        raise InvalidArgument("a tension names principles only")
    _record_path(root, kind, slug)
    values = {
        "tension_uuid": _minted_uuid(kind, mint),
        "tension_slug": slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "scope": _scope(scope),
        "principle_lines": reference_object_lines(related),
    }
    text = without_template_guidance(render_template(read_template("tension.template.md"), values))
    return _write_record(root, kind, slug, title, text, "tensions/registry.md")


def create_fact(
    root: Path,
    slug_words: str,
    title: str,
    concluded_on: datetime.date,
    source_uuids: list[str],
    recheck_on: datetime.date | None = None,
    recheck_when: str | None = None,
    scope: str = "repository",
    mint: UuidMinter | None = None,
) -> Path:
    """A fact at `facts/{slug}.md`, citing the records it was concluded from (found by UUID in `root` or the pinned
    kernel) and naming when it is rechecked: a day, an event, or both."""
    kind = kernel_kinds()["fact"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    if not source_uuids:
        raise InvalidArgument("--source is needed at least once: the UUID of a record the fact was concluded from")
    if recheck_on is None and recheck_when is None:
        raise InvalidArgument("a fact names when it is rechecked: give --recheck-on, --recheck-when, or both")
    if recheck_when is not None:
        require_line("--recheck-when", recheck_when)
    if recheck_on is not None and recheck_on <= concluded_on:
        raise InvalidArgument(f"--recheck-on {recheck_on.isoformat()} must fall after the day the fact was concluded")
    sources = _referenced_records(root, source_uuids, "--source")
    recheck = ([f"recheck_on: {recheck_on.isoformat()}"] if recheck_on else []) + (
        [f"recheck_when: {yaml_quoted(recheck_when)}"] if recheck_when else []
    )
    _record_path(root, kind, slug)
    values = {
        "fact_uuid": _minted_uuid(kind, mint),
        "fact_slug": slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "scope": _scope(scope),
        "concluded_on": concluded_on.isoformat(),
        "source_lines": reference_object_lines(sources),
        "recheck_lines": "\n".join(recheck),
    }
    text = without_template_guidance(render_template(read_template("fact.template.md"), values))
    return _write_record(root, kind, slug, title, text, "facts/registry.md")


def create_consideration(
    root: Path,
    slug_words: str,
    title: str,
    concerns: list[str],
    earlier_pass_uuid: str | None = None,
    prior_work_uuids: list[str] | None = None,
    mint: UuidMinter | None = None,
) -> Path:
    """The record of one pass of a consideration, in the working-paper folder it describes (the folder is the slug)."""
    kind = folder_record_kind(kernel_kinds())
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered_list("--concern", concerns, read_vocabulary("concerns"), "concerns")
    relations = []
    if earlier_pass_uuid is not None:
        earlier = _referenced_records(root, [earlier_pass_uuid], "--earlier-pass")[0]
        if earlier[0] != kind.name:
            raise InvalidArgument(f"--earlier-pass {earlier_pass_uuid} names a {earlier[0]}, not an earlier pass")
        kind_name, record_uuid, record_title = earlier
        relations.append(
            f"earlier_pass: {{record_kind: {kind_name}, record_uuid: {record_uuid}, record_title: {yaml_quoted(record_title)}}}"
        )
    if prior_work_uuids:
        prior_work = _referenced_records(root, prior_work_uuids, "--prior-work")
        relations.append(f"prior_work:\n{reference_object_lines(prior_work)}")
    _record_path(root, kind, slug)
    values = {
        "uuid_field": kind.uuid_field,
        "record_uuid": _minted_uuid(kind, mint),
        "slug_field": kind.slug_field,
        "record_slug": slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "concerns": yaml_flow_list(concerns),
        "relations": "".join(f"{relation}\n" for relation in relations),
    }
    text = without_template_guidance(render_template(read_template(f"{kind.cited_as}.template.md"), values))
    return _write_record(root, kind, slug, title, text, None)


def _declared_field_values(kind: RecordKind, given: dict[str, str], vocabularies: Mapping[str, frozenset[str]]) -> dict[str, str]:
    """The `--field` values, each a field the kind declares; a vocabulary field's value is one its registry lists."""
    declared = {field.name: field for field in kind.fields}
    for name, value in given.items():
        field = declared.get(name)
        if field is None:
            raise InvalidArgument(f"--field {name}: a {kind.name} declares no such field ({', '.join(kind.allowed_fields)})")
        require_line(f"--field {name}", value)
        if field.field_type == "date":
            try:
                datetime.date.fromisoformat(value)
            except ValueError as error:
                raise InvalidArgument(f"--field {name}: `{value}` is not a date (YYYY-MM-DD)") from error
        if field.field_type == "vocabulary" and field.vocabulary is not None:
            require_registered(f"--field {name}", value, vocabularies.get(field.vocabulary, frozenset()), field.vocabulary)
    return dict(given)


def create_declared(
    root: Path,
    kind: RecordKind,
    template_text: str,
    slug_words: str,
    title: str,
    day: datetime.date,
    field_values: dict[str, str] | None = None,
    vocabularies: Mapping[str, frozenset[str]] | None = None,
    scope: str = "repository",
    mint: UuidMinter | None = None,
) -> Path:
    """A record of any declared kind (the kernel's, a selected standard module's, the repository's own) from the template its
    declaration names, filled with the kind's identity fields, `title`, `scope`, the kind's date for a dated slug, and the
    `--field` values. A placeholder the template keeps with no value is refused, never written blank. The record is listed
    in the index registry at its home's first directory, `{directory}/registry.md`, when that index exists."""
    if kind.shape == "event":
        raise InvalidArgument(f"a {kind.name} is an event, written by the tool that records it, never created by hand")
    missing = [f"{name}: ${name}" for name in (kind.uuid_field, kind.slug_field) if f"${name}" not in template_text]
    if missing:
        raise InvalidArgument(f"the {kind.name} template does not take its identity from engine-record; it needs {', '.join(missing)}")
    slug_words = require_slug_words(slug_words)
    require_line("--title", title)
    values = _declared_field_values(kind, field_values or {}, vocabularies or {})
    slug = decision_slug(day, slug_words) if kind.slug_form == "dated-words" else slug_words
    if kind.slug_date_field is not None:
        values.setdefault(kind.slug_date_field, day.isoformat())
    record_uuid = _minted_uuid(kind, mint)
    placed = {name: values[name] for name in (name for home in kind.homes for name in home_field_names(home)) if name in values}
    folder_day = minted_on(record_uuid) if uuid_version(record_uuid) == 7 else day
    _record_path(root, kind, slug, folder_day, placed)
    substitutions = {
        **values,
        kind.uuid_field: record_uuid,
        kind.slug_field: slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "scope": _scope(scope),
    }
    text = without_template_guidance(render_template(template_text, substitutions))
    index = f"{PurePosixPath(kind.homes[-1]).parts[0]}/registry.md"
    return _write_record(root, kind, slug, title, text, index, folder_day, placed)


def create_assumption(
    root: Path,
    assumed_on: datetime.date,
    slug_words: str,
    title: str,
    gap_kind: str,
    assumed_by_agent_name: str | None,
    assumed_by_member_uuid: str | None,
    mint: UuidMinter | None = None,
) -> Path:
    """A draft Assumption at `assumptions/{YYYY}/{MM}/{date}-{slug}.md`, made by exactly one agent or one member; the
    Change that relies on it lists it in `relies_on_assumptions` (guideline:assumptions-objections-and-waivers)."""
    kind = kernel_kinds()["assumption"]
    slug = decision_slug(assumed_on, require_slug_words(slug_words))
    require_line("--title", title)
    require_registered("--gap-kind", gap_kind, read_vocabulary("gap-kinds"), "gap-kinds")
    if (assumed_by_agent_name is None) == (assumed_by_member_uuid is None):
        raise InvalidArgument("give exactly one of --assumed-by-agent-name and --assumed-by-member-uuid")
    if assumed_by_member_uuid is not None:
        if uuid_version(assumed_by_member_uuid) is None:
            raise InvalidArgument(f"--assumed-by-member-uuid {assumed_by_member_uuid} is not a UUID")
        assumed_by_line = f"assumed_by_member_uuid: {assumed_by_member_uuid}"
    else:
        assumed_by_line = f"assumed_by_agent_name: {yaml_quoted(require_line('--assumed-by-agent-name', assumed_by_agent_name or ''))}"
    _record_path(root, kind, slug, assumed_on)
    text = without_template_guidance(
        render_template(
            read_template("assumption.template.md"),
            {
                "assumption_uuid": _minted_uuid(kind, mint),
                "assumption_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "assumed_on": assumed_on.isoformat(),
                "assumed_by_line": assumed_by_line,
                "gap_kind": gap_kind,
            },
        )
    )
    return _write_record(root, kind, slug, title, text, None, assumed_on)


OBJECTABLE_KINDS = ("change", "decision")


def create_objection(
    root: Path,
    raised_on: datetime.date,
    slug_words: str,
    title: str,
    objects_to_uuid: str,
    mint: UuidMinter | None = None,
) -> Path:
    """A draft objection at `objections/{YYYY}/{MM}/{date}-{slug}.md` to a Change or a Decision in this repository; the
    raiser signs it with `ratify` under `raise-objection`."""
    kind = kernel_kinds()["objection"]
    slug = decision_slug(raised_on, require_slug_words(slug_words))
    require_line("--title", title)
    found = find_record(root, objects_to_uuid) if uuid_version(objects_to_uuid) is not None else None
    if found is None or found[0] not in OBJECTABLE_KINDS:
        raise InvalidArgument(f"--objects-to {objects_to_uuid} names no Change or Decision in this repository or the pinned kernel")
    _record_path(root, kind, slug, raised_on)
    objects_to = f"{{record_kind: {found[0]}, record_uuid: {objects_to_uuid}, record_title: {yaml_quoted(found[1])}}}"
    text = without_template_guidance(
        render_template(
            read_template("objection.template.md"),
            {
                "objection_uuid": _minted_uuid(kind, mint),
                "objection_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "raised_on": raised_on.isoformat(),
                "objects_to": objects_to,
            },
        )
    )
    return _write_record(root, kind, slug, title, text, None, raised_on)


def _waives_line(root: Path, waives_check: str) -> str:
    """The field naming what a waiver covers: `waives_guardrail`, the guardrail record `guardrail:{slug}` names, or
    `waives_lint_check`, a check ID lint registers that a waiver may cover."""
    if waives_check.startswith(GUARDRAIL_PREFIX):
        guardrail = held_guardrails(root).get(waives_check.removeprefix(GUARDRAIL_PREFIX))
        if guardrail is None:
            raise InvalidArgument(f"--check {waives_check} names no guardrail this repository holds")
        return f"{WAIVES_GUARDRAIL_FIELD}: {guardrail.reference_object()}"
    if not is_lint_check(waives_check) or waives_check in UNWAIVABLE_CHECK_IDS:
        raise InvalidArgument(f"--check {waives_check} is neither a lint check a waiver may cover nor guardrail:{{slug}}")
    return f"{WAIVES_LINT_CHECK_FIELD}: {waives_check}"


def create_waiver(
    root: Path,
    waived_on: datetime.date,
    slug_words: str,
    title: str,
    waives_check: str,
    applies_to_path: str,
    finding_message: str | None,
    mint: UuidMinter | None = None,
) -> Path:
    """A draft waiver at `waivers/{YYYY}/{MM}/{date}-{slug}.md` of one check's findings at one path, bound to the file's
    content now; with `finding_message`, of that one finding. `waives_check` is the check ID the findings carry: a lint
    check's, or `guardrail:{slug}`. It applies once a member signs it under `waive-check`."""
    kind = kernel_kinds()["waiver"]
    slug = decision_slug(waived_on, require_slug_words(slug_words))
    require_line("--title", title)
    require_line("--check", waives_check)
    require_line("--path", applies_to_path)
    if not is_repository_path(applies_to_path):
        raise InvalidArgument(f"--path {applies_to_path} is not a repository path")
    target = root / applies_to_path
    if not target.is_file():
        raise InvalidArgument(f"--path {applies_to_path} is not a file in this repository")
    waives_line = _waives_line(root, waives_check)
    _record_path(root, kind, slug, waived_on)
    text = without_template_guidance(
        render_template(
            read_template("waiver.template.md"),
            {
                "waiver_uuid": _minted_uuid(kind, mint),
                "waiver_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "waived_on": waived_on.isoformat(),
                "waives_line": waives_line,
                "applies_to_path_yaml": applies_to_path if BARE_PATH.match(applies_to_path) else yaml_quoted(applies_to_path),
                "content_sha256": content_sha256(target.read_text(encoding="utf-8", errors="replace")),
            },
        )
    )
    if finding_message is not None:
        fingerprint = finding_fingerprint(waives_check, applies_to_path, finding_message)
        text = text.replace("\ncontent_sha256:", f"\nfinding_fingerprint: {yaml_quoted(fingerprint)}\ncontent_sha256:", 1)
    return _write_record(root, kind, slug, title, text, None, waived_on)
