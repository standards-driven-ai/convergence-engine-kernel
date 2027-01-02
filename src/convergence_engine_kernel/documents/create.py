"""Creating a document: one use-case per kind, each minting its UUID and keeping its index registry in step."""

import datetime
import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from string import Template

from convergence_engine_kernel.declarations import WORKSPACE_REPOSITORIES, home_field_names
from convergence_engine_kernel.document_kinds import (
    GRANT_KIND,
    MEMBER_KIND,
    SOURCE_KIND,
    DocumentKind,
    DocumentKinds,
    folder_document_kind,
    home_path,
    kernel_kinds,
)
from convergence_engine_kernel.document_scopes import REPOSITORY_WIDE_SCOPE, DocumentScope, StandardModuleIdentity
from convergence_engine_kernel.documents.asks import AgentView, agent_view_value
from convergence_engine_kernel.documents.guardrails_in_force import guardrail_slug_problem, guardrails_in_force
from convergence_engine_kernel.documents.losses import losses_problem, losses_value
from convergence_engine_kernel.documents.objection_raising import RAISED_FIELD, RaisedBy, raised_value
from convergence_engine_kernel.documents.ratify import with_mark
from convergence_engine_kernel.documents.render import (
    append_index_row,
    append_module_index_row,
    decision_slug,
    index_row,
    module_section_heading,
    reference_object_lines,
    render_template,
    require_line,
    require_registered,
    require_registered_list,
    require_slug_words,
    with_template_part,
    without_template_guidance,
    yaml_flow_list,
)
from convergence_engine_kernel.documents.scopes import module_at
from convergence_engine_kernel.documents.written_by import WrittenBy, written_by_value
from convergence_engine_kernel.empty_fields import header_without_empty_fields
from convergence_engine_kernel.errors import DocumentExists, InvalidArgument, MalformedDocument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter, yaml_quoted
from convergence_engine_kernel.grants.model import QUALIFIED_CAPABILITY_SEPARATOR, is_qualified_capability
from convergence_engine_kernel.group_configuration.reading import is_workspace_repository
from convergence_engine_kernel.identity import MINTER_OF_CLASS, minted_on, uuid_version
from convergence_engine_kernel.kernel_data import (
    ENGINE_REPOSITORY_TEMPLATES,
    kernel_data_root,
    read_kernel_file,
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
from convergence_engine_kernel.lint.module_checks import module_identity
from convergence_engine_kernel.modules.loading import load_selected_modules
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE
from convergence_engine_kernel.relationship_fields import CITES_PREFIX, cites_field, kind_plural
from convergence_engine_kernel.utc_times import utc_text
from convergence_engine_kernel.versions.change_records import EFFECTS_VOCABULARY, MEMBER_REQUEST

UuidMinter = Callable[[], str]
INDEX_REGISTRY_TEMPLATE = "index-registry.template.md"
CITED_SOURCES_FIELD = "cited_sources"


def _minted_uuid(kind: DocumentKind, mint: UuidMinter | None) -> str:
    return (mint or MINTER_OF_CLASS[kind.identity_class])()


def _document_path(
    root: Path, kind: DocumentKind, slug: str, day: datetime.date | None = None, field_values: dict[str, str] | None = None
) -> Path:
    path = root / home_path(kind.homes[-1], slug, day, field_values)
    if path.exists():
        raise DocumentExists(f"{kind.cited_as}:{slug} already exists at {path.relative_to(root)}")
    return path


def _write_document(
    root: Path,
    kind: DocumentKind,
    slug: str,
    title: str,
    text: str,
    day: datetime.date | None = None,
    field_values: dict[str, str] | None = None,
    mint: UuidMinter | None = None,
) -> Path:
    path = _document_path(root, kind, slug, day, field_values)
    listed = _listed_in_index(root, kind, index_row(kind.cited_as, slug, title), mint)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header_without_empty_fields(text, kind.required_fields), encoding="utf-8")
    if listed is not None:
        listed[0].parent.mkdir(parents=True, exist_ok=True)
        listed[0].write_text(listed[1], encoding="utf-8")
    return path


def _repository_indexing(module_root: Path, index_registry: str) -> Path | None:
    """The directory of the repository whose `index_registry` lists the documents of the standard module at `module_root`:
    the nearest above the module holding it, else the repository's top (where `.git` sits), where it is created. None where
    the module is itself the repository, or no repository encloses it: the module then keeps its own index."""
    if (module_root / ".git").exists():
        return None
    for directory in module_root.parents:
        if (directory / index_registry).is_file() or (directory / ".git").exists():
            return directory
    return None


def _listed_in_index(root: Path, kind: DocumentKind, row: str, mint: UuidMinter | None) -> tuple[Path, str] | None:
    """The index registry a new document of an indexed kind is listed in, and its text with the document's row, read before
    anything is written so that a row which cannot be placed refuses the document rather than being dropped. At `root`, its
    own index; in a standard module without one, the module's section of the repository's index
    (`append_module_index_row`). An index that does not exist yet is created from its template, so no document is left
    unlisted. None only for a kind that is not indexed."""
    index_registry = kind.index_registry
    if index_registry is None:
        return None
    module = None if (root / index_registry).is_file() else module_at(root)
    repository = _repository_indexing(root, index_registry) if module is not None else None
    index_path = (root if repository is None else repository) / index_registry
    text = index_path.read_text(encoding="utf-8") if index_path.is_file() else _new_index_text(kind, index_registry, mint)
    try:
        if module is None or repository is None:
            return index_path, append_index_row(text, row)
        location = f"`{(root.relative_to(repository) / PurePosixPath(index_registry).parent).as_posix()}/`."
        return index_path, append_module_index_row(text, module_section_heading(module.standard_module_slug), location, row)
    except MalformedDocument as error:
        raise MalformedDocument(f"{index_path}: {error}; the document is not written") from error


def _new_index_text(kind: DocumentKind, index_registry: str, mint: UuidMinter | None) -> str:
    """A new, empty index registry for `kind`: the engine repository's template for it where the scaffold has one, else the
    kernel's index template."""
    registry_uuid = _minted_uuid(kernel_kinds()["registry"], mint)
    scaffolded = kernel_data_root() / ENGINE_REPOSITORY_TEMPLATES / f"{index_registry}.tmpl"
    if scaffolded.is_file():
        return Template(scaffolded.read_text(encoding="utf-8")).substitute(registry_uuid=registry_uuid)
    kind_words = kind.name.replace("_", " ")
    kind_heading = kind_words.title()
    values = {
        "registry_uuid": registry_uuid,
        "registry_slug": PurePosixPath(index_registry).parent.name,
        "title_yaml": yaml_quoted(f"{kind_heading} Registry"),
        "title": f"{kind_heading} Registry",
        "kind_words": kind_words,
        "kind_heading": kind_heading,
        "cited_as": kind.cited_as,
    }
    return without_template_guidance(render_template(read_template(INDEX_REGISTRY_TEMPLATE), values))


# Homes run four folders deep at most: a Change sits at changes/{YYYY}/{MM}/{DD}/{slug}.md.
_HOME_DEPTHS = ("*/*.md", "*/*/*.md", "*/*/*/*.md", "*/*/*/*/*.md")


def _document_in(
    base: Path, document_uuid: str, kinds: DocumentKinds, enclosing_module: StandardModuleIdentity | None = None
) -> tuple[str, str] | None:
    """The kind and title of the document with this UUID at a document home under `base`, read as a repository's root or,
    with `enclosing_module`, as the root of that standard module."""
    for path in sorted(path for depth in _HOME_DEPTHS for path in base.glob(depth)):
        located = kinds.locate(PurePosixPath(path.relative_to(base).as_posix()), enclosing_module=enclosing_module)
        front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text if located else None
        fields = parse_front_matter(front_matter).fields if front_matter is not None else None
        if located and fields and fields.get(located.kind.uuid_field) == document_uuid and isinstance(fields.get("title"), str):
            return located.kind.name, fields["title"]
    return None


def _held_module_roots(root: Path) -> list[Path]:
    """Each standard module the repository holds in its own tree: a directory holding a `module.yaml`, outside dot-directories."""
    found = []
    for directory, subdirectories, files in os.walk(root):
        subdirectories[:] = sorted(name for name in subdirectories if not name.startswith("."))
        if MANIFEST_FILE in files and Path(directory) != root:
            found.append(Path(directory))
    return found


def _module_document(root: Path, document_uuid: str) -> tuple[str, str] | None:
    """A document a standard module in force holds: one the repository holds in its own tree, then a selected one, from the
    cache; read at the module's document homes, as lint reads them (REFERENCE_RESOLVES)."""
    kinds = kernel_kinds()
    for module_root in _held_module_roots(root):
        manifest_text = (module_root / MANIFEST_FILE).read_text(encoding="utf-8")
        found = _document_in(module_root, document_uuid, kinds, module_identity(manifest_text, module_root.name))
        if found is not None:
            return found
    for module in load_selected_modules(root).modules:
        identity = StandardModuleIdentity(module.manifest.module_uuid, module.manifest.module_slug)
        found = _document_in(module.directory, document_uuid, kinds, identity)
        if found is not None:
            return found
    return None


def find_document(root: Path, document_uuid: str, in_modules: bool = False) -> tuple[str, str] | None:
    """The kind and title of the document with this UUID, in the repository or the pinned kernel, and with `in_modules` in a
    standard module in force (`_module_document`); None if none holds it."""
    kinds = kernel_kinds()
    for base in dict.fromkeys((root.resolve(), kernel_data_root().resolve())):
        found = _document_in(base, document_uuid, kinds)
        if found is not None:
            return found
    return _module_document(root, document_uuid) if in_modules else None


def _referenced_documents(root: Path, document_uuids: list[str], option: str) -> list[tuple[str, str, str]]:
    """The (kind, UUID, title) of each document an option names by UUID, found in the repository, the pinned kernel or a
    standard module in force."""
    if not document_uuids:
        raise InvalidArgument(f"{option} is needed at least once: the UUID of a document")
    found = []
    for document_uuid in document_uuids:
        document = find_document(root, document_uuid, in_modules=True) if uuid_version(document_uuid) is not None else None
        if document is None:
            raise InvalidArgument(
                f"{option} {document_uuid} names no document in this repository, the pinned kernel or a standard module in force"
            )
        found.append((document[0], document_uuid, document[1]))
    return found


def cited_documents_lines(root: Path, kind: DocumentKind, cited_uuids: list[str]) -> str:
    """The `cites_{kinds}` fields naming each document given by `--cites`, checked before anything is written; empty when none
    is given. InvalidArgument when a UUID names no document or the kind declares no field for the cited document's kind."""
    return cites_lines(kind, _referenced_documents(root, cited_uuids, "--cites")) if cited_uuids else ""


def with_cites_lines(text: str, lines: str) -> str:
    """The document with its `cites_{kinds}` fields closing its front matter, after every field the writer gave it."""
    split = split_front_matter(text)
    if not lines or split.front_matter_text is None:
        return text
    return "---\n" + split.front_matter_text.rstrip("\n") + "\n" + lines.rstrip("\n") + "\n---\n" + split.body


def cites_lines(kind: DocumentKind, cited: list[tuple[str, str, str]]) -> str:
    """The `cites_{kinds}` fields holding each cited document, in the order the kind declares them; InvalidArgument when the
    kind declares no field for a cited document's kind (artifact-types/registry.md § The Document Header, rule 11)."""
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
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
) -> Path:
    kind = kernel_kinds()["decision"]
    slug = decision_slug(decision_date, require_slug_words(slug_words))
    require_line("--title", title)
    require_registered_list("--concern", concerns, read_vocabulary("concerns"), "concerns")
    _document_path(root, kind, slug, decision_date)
    text = without_template_guidance(
        render_template(
            read_template("decision.template.md"),
            {
                "decision_uuid": _minted_uuid(kind, mint),
                "decision_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "scope": scope.as_flow_mapping(),
                "decided_on": decision_date.isoformat(),
                "concerns_yaml": yaml_flow_list(concerns),
            },
        )
    )
    return _write_document(root, kind, slug, title, text, decision_date, mint=mint)


BARE_PATH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")  # written bare in a flow list; any other path is quoted


@dataclass(frozen=True)
class ChangeLinks:
    """What a new Change states beside its identity and what made it: the documents it covers and what asked for it."""

    covers_documents: tuple[tuple[str, str], ...] = ()  # (document_uuid, effect)
    changed_paths: tuple[str, ...] = ()
    requested_in: str | None = None  # a value of registry:change-origins
    request_uuid: str | None = None


def _change_link_lines(links: ChangeLinks) -> list[str]:
    effects = read_vocabulary(EFFECTS_VOCABULARY)
    for document_uuid, effect in links.covers_documents:
        if uuid_version(document_uuid) is None:
            raise InvalidArgument(f"--covers-document {document_uuid}: not a document's UUID")
        if effect not in effects:
            raise InvalidArgument(f"--covers-document {document_uuid}={effect}: the effect is one of {', '.join(sorted(effects))}")
    for changed_path in links.changed_paths:
        require_line("--changed-path", changed_path)
    if links.requested_in is not None:
        require_registered_list("--requested-in", [links.requested_in], read_vocabulary("change-origins"), "change-origins")
    if links.request_uuid is not None and (uuid_version(links.request_uuid) != 7 or links.requested_in != MEMBER_REQUEST):
        raise InvalidArgument(f"--request-uuid is the request's version 7 UUID, given only with --requested-in {MEMBER_REQUEST}")
    lines = []
    if links.covers_documents:
        entries = ", ".join(f"{{document_uuid: {document_uuid}, effect: {effect}}}" for document_uuid, effect in links.covers_documents)
        lines.append(f"covers_documents: [{entries}]")
    if links.changed_paths:
        quoted = [path if BARE_PATH.match(path) else yaml_quoted(path) for path in links.changed_paths]
        lines.append(f"changed_paths: {yaml_flow_list(quoted)}")
    if links.requested_in is not None:
        lines.append(f"requested_in: {links.requested_in}")
    if links.request_uuid is not None:
        lines.append(f"request_uuid: {links.request_uuid}")
    return lines


def create_change(
    root: Path,
    slug_words: str,
    title: str,
    concerns: list[str],
    written_by: WrittenBy,
    links: ChangeLinks | None = None,
    mint: UuidMinter | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
) -> Path:
    """A draft Change at `changes/{YYYY}/{MM}/{DD}/{slug}.md`, the UTC day its time-ordered UUID is minted, naming what
    made it; it is signed with `ratify`, or carries `guardrail_passed`, once ready to merge."""
    kind = kernel_kinds()["change"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered_list("--concern", concerns, read_vocabulary("concerns"), "concerns")
    link_lines = _change_link_lines(links or ChangeLinks())
    change_uuid = _minted_uuid(kind, mint)
    day = minted_on(change_uuid)
    _document_path(root, kind, slug, day)
    text = without_template_guidance(
        render_template(
            read_template("change.template.md"),
            {
                "change_uuid": change_uuid,
                "change_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "scope": scope.as_flow_mapping(),
                "concerns_yaml": yaml_flow_list(concerns),
                "written_by": written_by_value(written_by),
                "change_link_lines": "\n".join(link_lines),
            },
        )
    )
    text = text.replace("\n\n---\n", "\n---\n", 1) if not link_lines else text
    return _write_document(root, kind, slug, title, text, day, mint=mint)


def create_backlog_item(
    root: Path,
    slug_words: str,
    title: str,
    trigger: str,
    categories: list[str],
    concerns: list[str],
    written_by: WrittenBy,
    cited_uuids: list[str],
    discovered_on: datetime.date,
    mint: UuidMinter | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
) -> Path:
    kind = kernel_kinds()["backlog_item"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_line("--trigger", trigger)
    require_registered_list("--category", categories, read_vocabulary("backlog-kinds"), "backlog-kinds")
    require_registered_list("--concern", concerns, read_vocabulary("concerns"), "concerns")
    _document_path(root, kind, slug)
    cited = cites_lines(kind, _referenced_documents(root, cited_uuids, "--cites"))
    text = without_template_guidance(
        render_template(
            read_template("backlog.template.md"),
            {
                "backlog_item_uuid": _minted_uuid(kind, mint),
                "backlog_item_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "scope": scope.as_flow_mapping(),
                "categories_yaml": yaml_flow_list(categories),
                "discovered_on": discovered_on.isoformat(),
                "written_by": written_by_value(written_by),
                "trigger_yaml": yaml_quoted(trigger),
                "concerns_yaml": yaml_flow_list(concerns),
                "cites_lines": cited,
            },
        )
    )
    return _write_document(root, kind, slug, title, text, mint=mint)


STANDARD_MODEL_GRADE = "standard"


@dataclass(frozen=True)
class AgentConduct:
    """How a new agent definition runs: an identity, which names no model, or a model or a capability grade; or neither,
    leaving the model to the harness."""

    identity: bool = False
    model: str | None = None
    model_grade: str | None = None


def agent_definition_home(root: Path, slug: str) -> Path:
    """The kernel's own definitions ship in `.kernel-agent-definitions/`; every other repository's live in
    `.agent-definitions/` (pattern:agent-definition-source § Shape)."""
    kind = kernel_kinds()["agent_definition"]
    shipped = root.resolve() == kernel_data_root().resolve()
    return root / home_path(kind.homes[-1] if shipped else kind.homes[0], slug)


def _conduct_lines(conduct: AgentConduct, known: frozenset[str], grades: frozenset[str]) -> list[str]:
    if sum((conduct.identity, conduct.model is not None, conduct.model_grade is not None)) > 1:
        raise InvalidArgument("--identity, --model and --model-grade exclude one another: an identity names no model")
    if conduct.identity:
        return ["identity: true"]
    if conduct.model is not None:
        if conduct.model not in known:
            raise InvalidArgument(f"--model {conduct.model} is not a known model (known-models.yaml, guideline:model-pinning)")
        return [f"model: {conduct.model}"]
    if conduct.model_grade is not None:
        if conduct.model_grade not in grades | {STANDARD_MODEL_GRADE}:
            raise InvalidArgument(f"--model-grade {conduct.model_grade} is not in registry:capability-grades, nor `standard`")
        return [f"model_grade: {conduct.model_grade}"]
    return []


def create_agent_definition(
    root: Path,
    slug_words: str,
    title: str,
    description: str,
    conduct: AgentConduct,
    known_model_ids: frozenset[str],
    mint: UuidMinter | None = None,
) -> Path:
    kind = kernel_kinds()["agent_definition"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_line("--description", description)
    path = agent_definition_home(root, slug)
    if path.exists():
        raise DocumentExists(f"{kind.cited_as}:{slug} already exists at {path.relative_to(root)}")
    if (kernel_data_root() / home_path(kind.homes[-1], slug)).exists():
        raise DocumentExists(f"{kind.cited_as}:{slug} is the kernel's own; a repository's definition never takes its name")
    extra = _conduct_lines(conduct, known_model_ids, read_vocabulary("capability-grades"))
    text = without_template_guidance(
        render_template(
            read_template("agent-definition.template.md"),
            {
                "agent_definition_uuid": _minted_uuid(kind, mint),
                "agent_definition_slug": slug,
                "title_yaml": yaml_quoted(title),
                "description_yaml": yaml_quoted(description),
                "title": title,
            },
        )
    )
    if extra:
        opening, closing = text.split("\n---\n", 1)
        text = "\n".join([opening, *extra]) + "\n---\n" + closing
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header_without_empty_fields(text, kind.required_fields), encoding="utf-8")
    return path


def create_registry(root: Path, slug_words: str, title: str, mint: UuidMinter | None = None) -> Path:
    kind = kernel_kinds()["registry"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    _document_path(root, kind, slug)
    text = without_template_guidance(
        render_template(
            read_template("registry.template.md"),
            {"registry_uuid": _minted_uuid(kind, mint), "registry_slug": slug, "title_yaml": yaml_quoted(title), "title": title},
        )
    )
    return _write_document(root, kind, slug, title, text, mint=mint)


def create_guardrail(root: Path, slug_words: str, title: str, review_pass: str, mint: UuidMinter | None = None) -> Path:
    kind = kernel_kinds()["guardrail"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered("--review-pass", review_pass, read_vocabulary("review-passes"), "review-passes")
    _document_path(root, kind, slug)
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
    return _write_document(root, kind, slug, title, text, mint=mint)


def create_guideline(root: Path, slug_words: str, title: str, mint: UuidMinter | None = None) -> Path:
    kind = kernel_kinds()["guideline"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    _document_path(root, kind, slug)
    text = without_template_guidance(
        render_template(
            read_template("guideline.template.md"),
            {"guideline_uuid": _minted_uuid(kind, mint), "guideline_slug": slug, "title_yaml": yaml_quoted(title), "title": title},
        )
    )
    return _write_document(root, kind, slug, title, text, mint=mint)


def create_member(root: Path, slug_words: str, title: str, mint: UuidMinter | None = None) -> Path:
    kind = kernel_kinds()[MEMBER_KIND]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    _document_path(root, kind, slug)
    text = without_template_guidance(
        render_template(
            read_template("member.template.md"),
            {"member_uuid": _minted_uuid(kind, mint), "member_slug": slug, "title_yaml": yaml_quoted(title), "title": title},
        )
    )
    return _write_document(root, kind, slug, title, text, mint=mint)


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
    _document_path(root, kind, slug)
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
    return _write_document(root, kind, slug, title, text, mint=mint)


def create_principle(
    root: Path, slug_words: str, title: str, scope: DocumentScope = REPOSITORY_WIDE_SCOPE, mint: UuidMinter | None = None
) -> Path:
    """A principle at `principles/{slug}.md` under `root` (a standard module's directory, with that module as its `scope`, for one
    in a principles standard module), listed in its index (`_listed_in_index`)."""
    kind = kernel_kinds()["principle"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    _document_path(root, kind, slug)
    values = {"principle_uuid": _minted_uuid(kind, mint), "principle_slug": slug, "title_yaml": yaml_quoted(title), "title": title}
    text = without_template_guidance(render_template(read_template("principle.template.md"), {**values, "scope": scope.as_flow_mapping()}))
    return _write_document(root, kind, slug, title, text, mint=mint)


def create_pattern(
    root: Path,
    slug_words: str,
    title: str,
    pattern_type: str,
    pattern_types: frozenset[str],
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
    mint: UuidMinter | None = None,
) -> Path:
    """A pattern at `patterns/{pattern_type}/{slug}.md` under `root` (a standard module's directory, with that module as its `scope`, for
    one in a standard module), listed in its index (`_listed_in_index`). `pattern_types` are the types in force
    there: the kernel's, the selected standard modules' and the repository's own."""
    kind = kernel_kinds()["pattern"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered("--pattern-type", pattern_type, pattern_types, "pattern-types")
    placed = {"pattern_type": pattern_type}
    _document_path(root, kind, slug, field_values=placed)
    values = {
        "pattern_uuid": _minted_uuid(kind, mint),
        "pattern_slug": slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "scope": scope.as_flow_mapping(),
        "pattern_type": pattern_type,
    }
    text = without_template_guidance(render_template(read_template("pattern.template.md"), values))
    return _write_document(root, kind, slug, title, text, field_values=placed, mint=mint)


def create_tension(
    root: Path,
    slug_words: str,
    title: str,
    principle_uuids: list[str],
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
    mint: UuidMinter | None = None,
) -> Path:
    """A tension at `tensions/{slug}.md` naming exactly two principles, found by UUID in `root` or the pinned kernel."""
    kind = kernel_kinds()["tension"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    if len(set(principle_uuids)) != 2:
        raise InvalidArgument("a tension names exactly two different principles (--principle twice)")
    related = _referenced_documents(root, principle_uuids, "--principle")
    if any(kind_name != "principle" for kind_name, _, _ in related):
        raise InvalidArgument("a tension names principles only")
    _document_path(root, kind, slug)
    values = {
        "tension_uuid": _minted_uuid(kind, mint),
        "tension_slug": slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "scope": scope.as_flow_mapping(),
        "principle_lines": reference_object_lines(related),
    }
    text = without_template_guidance(render_template(read_template("tension.template.md"), values))
    return _write_document(root, kind, slug, title, text, mint=mint)


def create_fact(
    root: Path,
    slug_words: str,
    title: str,
    concluded_on: datetime.date,
    source_uuids: list[str],
    recheck_on: datetime.date | None = None,
    recheck_when: str | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
    mint: UuidMinter | None = None,
) -> Path:
    """A fact at `facts/{slug}.md`, citing the sources it was concluded from (found by UUID in `root` or the pinned
    kernel) and naming when it is rechecked: a day, an event, or both."""
    kind = kernel_kinds()["fact"]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    if not source_uuids:
        raise InvalidArgument("--cites-source is needed at least once: the UUID of a source the fact was concluded from")
    if recheck_on is None and recheck_when is None:
        raise InvalidArgument("a fact names when it is rechecked: give --recheck-on, --recheck-when, or both")
    if recheck_when is not None:
        require_line("--recheck-when", recheck_when)
    if recheck_on is not None and recheck_on <= concluded_on:
        raise InvalidArgument(f"--recheck-on {recheck_on.isoformat()} must fall after the day the fact was concluded")
    sources = _referenced_documents(root, source_uuids, "--cites-source")
    citable = next(field for field in kind.fields if field.name == CITED_SOURCES_FIELD).reference_kinds
    not_citable = [f"{uuid} names a {kind_name}" for kind_name, uuid, _ in sources if citable and kind_name not in citable]
    if not_citable:
        raise InvalidArgument(
            f"--cites-source names a document of kind {', '.join(citable)} a fact was concluded from: {'; '.join(not_citable)}"
        )
    recheck = ([f"recheck_on: {recheck_on.isoformat()}"] if recheck_on else []) + (
        [f"recheck_when: {yaml_quoted(recheck_when)}"] if recheck_when else []
    )
    _document_path(root, kind, slug)
    values = {
        "fact_uuid": _minted_uuid(kind, mint),
        "fact_slug": slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "scope": scope.as_flow_mapping(),
        "concluded_on": concluded_on.isoformat(),
        "source_lines": reference_object_lines(sources),
        "recheck_lines": "\n".join(recheck),
    }
    text = without_template_guidance(render_template(read_template("fact.template.md"), values))
    return _write_document(root, kind, slug, title, text, mint=mint)


TESTED_ON_FIELD = "tested_on"


def _form_field_values(kind: DocumentKind, source_form: str, given: Mapping[str, str]) -> dict[str, str]:
    """The template part's placeholders for the fields a form takes, from `--field NAME=VALUE`: a date as written, once it
    parses, and text quoted, once it is one line. Refused: a field the form does not take, or one it requires left out."""
    applying = {
        field.name: field for field in kind.fields if field.applies_when is not None and field.applies_to({"source_form": source_form})
    }
    foreign = sorted(set(given) - set(applying))
    if foreign:
        takes = ", ".join(applying) or "none"
        raise InvalidArgument(f"--field {', '.join(foreign)}: a {source_form} source takes no such field (it takes: {takes})")
    missing = [name for name, field in applying.items() if field.required and name not in given]
    if missing:
        raise InvalidArgument(f"a {source_form} source needs --field for each of: {', '.join(missing)}")
    values = {}
    for name, value in given.items():
        if applying[name].field_type == "date":
            try:
                values[name] = datetime.date.fromisoformat(value).isoformat()
            except ValueError as error:
                raise InvalidArgument(f"--field {name}=`{value}` is not a date (YYYY-MM-DD)") from error
        else:
            values[f"{name}_yaml"] = yaml_quoted(require_line(f"--field {name}", value))
    return values


def _source_marking(root: Path, repository: str | None) -> str:
    """Where a new source may be held: as given, or `workspace` in a workspace and `engine` elsewhere. A marking for a
    workspace is refused outside one, as lint would refuse the source (KIND_REPOSITORY)."""
    in_workspace = is_workspace_repository(root)
    marking = repository if repository is not None else ("workspace" if in_workspace else "engine")
    require_registered("--repository", marking, read_vocabulary("repository-classes"), "repository-classes")
    if marking in WORKSPACE_REPOSITORIES and not in_workspace:
        raise InvalidArgument(
            f"--repository {marking}: a source so marked is held only in a workspace, and this repository is not one "
            "(no workspace_identity_file in .engine-lint.yaml)"
        )
    return marking


def create_source(
    root: Path,
    slug_words: str,
    title: str,
    source_form: str,
    source: str,
    received: str,
    bears_on_uuids: list[str] | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
    mint: UuidMinter | None = None,
    form_fields: Mapping[str, str] | None = None,
    supersedes_uuid: str | None = None,
    repository: str | None = None,
) -> Path:
    """A source at `sources/{YYYY}/{MM}/{DD}/{slug}.md`, the UTC day its time-ordered UUID is minted, written from the kind's
    template with its form's template part appended: its form, where its information came from, the fields its form takes
    (`form_fields`), and, after its title, `received` exactly as given, never edited afterwards (artifact-types/registry.md
    § Source). The documents it bears on are named by UUID; a fact is never among them. `supersedes_uuid` names the earlier
    source this later reading replaces, a source only. `repository` marks where it may be held (registry:repository-classes):
    by default `workspace` in a workspace and `engine` elsewhere; a marking for a workspace is refused outside one."""
    kind = kernel_kinds()[SOURCE_KIND]
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered("--form", source_form, read_vocabulary("source-forms"), "source-forms")
    require_line("--source", source)
    marking = _source_marking(root, repository)
    form_values = _form_field_values(kind, source_form, form_fields or {})
    if not received.strip():
        raise InvalidArgument("the received content is empty: a source holds what was received")
    bears_on = _referenced_documents(root, bears_on_uuids, "--bears-on") if bears_on_uuids else []
    by_field: dict[str, list[tuple[str, str, str]]] = {}
    for reference in bears_on:
        field_name = f"bears_on_{kind_plural(reference[0])}"
        if field_name not in kind.allowed_field_set:
            raise InvalidArgument(f"--bears-on {reference[1]} names a {reference[0]}, and a source bears on no {reference[0]}")
        if reference not in by_field.setdefault(field_name, []):
            by_field[field_name].append(reference)
    bears_on_lines = "\n".join(
        f"{field_name}:\n{reference_object_lines(by_field[field_name])}" for field_name in kind.allowed_fields if field_name in by_field
    )
    if supersedes_uuid is not None:
        superseded = _referenced_documents(root, [supersedes_uuid], "--supersedes")
        if superseded[0][0] != SOURCE_KIND:
            raise InvalidArgument(f"--supersedes {supersedes_uuid} names a {superseded[0][0]}; a source supersedes only an earlier source")
        bears_on_lines = "\n".join(filter(None, [bears_on_lines, f"supersedes:\n{reference_object_lines(superseded)}"]))
    source_uuid = _minted_uuid(kind, mint)
    day = minted_on(source_uuid)
    tested_on = form_values.get(TESTED_ON_FIELD)
    if tested_on is not None and datetime.date.fromisoformat(tested_on) > day:
        raise InvalidArgument(f"--field {TESTED_ON_FIELD}={tested_on} falls after {day.isoformat()}, the day the source is saved")
    _document_path(root, kind, slug, day)
    part = kind.template_part(source_form)
    assert kind.template is not None and part is not None  # the kernel declares both (KIND_TEMPLATE)
    text = without_template_guidance(
        render_template(
            with_template_part(read_kernel_file(kind.template), read_kernel_file(part)),
            {
                **form_values,
                "source_uuid": source_uuid,
                "source_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "scope": scope.as_flow_mapping(),
                "repository": marking,
                "source_form": source_form,
                "source_yaml": yaml_quoted(source),
                "received": received.rstrip("\n"),
            },
        )
    )
    return _write_document(root, kind, slug, title, with_cites_lines(text, bears_on_lines), day, mint=mint)


def create_consideration(
    root: Path,
    slug_words: str,
    title: str,
    concerns: list[str],
    earlier_pass_uuid: str | None = None,
    prior_work_uuids: list[str] | None = None,
    mint: UuidMinter | None = None,
) -> Path:
    """The document of one pass of a consideration, in the working-paper folder it describes (the folder is the slug)."""
    kind = folder_document_kind(kernel_kinds())
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    require_registered_list("--concern", concerns, read_vocabulary("concerns"), "concerns")
    relations = []
    if earlier_pass_uuid is not None:
        earlier = _referenced_documents(root, [earlier_pass_uuid], "--earlier-pass")[0]
        if earlier[0] != kind.name:
            raise InvalidArgument(f"--earlier-pass {earlier_pass_uuid} names a {earlier[0]}, not an earlier pass")
        kind_name, document_uuid, document_title = earlier
        relations.append(
            f"earlier_pass: {{document_kind: {kind_name}, document_uuid: {document_uuid}, document_title: {yaml_quoted(document_title)}}}"
        )
    if prior_work_uuids:
        prior_work = _referenced_documents(root, prior_work_uuids, "--prior-work")
        relations.append(f"prior_work:\n{reference_object_lines(prior_work)}")
    _document_path(root, kind, slug)
    values = {
        "uuid_field": kind.uuid_field,
        "document_uuid": _minted_uuid(kind, mint),
        "slug_field": kind.slug_field,
        "document_slug": slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "concerns": yaml_flow_list(concerns),
        "relations": "".join(f"{relation}\n" for relation in relations),
    }
    text = without_template_guidance(render_template(read_template(f"{kind.cited_as}.template.md"), values))
    return _write_document(root, kind, slug, title, text, mint=mint)


def _declared_field_values(kind: DocumentKind, given: dict[str, str], vocabularies: Mapping[str, frozenset[str]]) -> dict[str, str]:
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
    kind: DocumentKind,
    template_text: str,
    slug_words: str,
    title: str,
    day: datetime.date,
    field_values: dict[str, str] | None = None,
    vocabularies: Mapping[str, frozenset[str]] | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
    mint: UuidMinter | None = None,
) -> Path:
    """A document of any declared kind (the kernel's, a selected standard module's, the repository's own) from the template its
    declaration names, filled with the kind's identity fields, `title`, `scope`, the kind's date for a dated slug, and the
    `--field` values. A placeholder the template keeps with no value is refused, never written blank. A document of an indexed
    kind is listed in its index registry (`_listed_in_index`), created where missing."""
    if kind.shape == "event":
        raise InvalidArgument(f"a {kind.name} is an event, written by the tool that records it, never created by hand")
    missing = [f"{name}: ${name}" for name in (kind.uuid_field, kind.slug_field) if f"${name}" not in template_text]
    if missing:
        raise InvalidArgument(f"the {kind.name} template does not take its identity from engine-document; it needs {', '.join(missing)}")
    slug_words = require_slug_words(slug_words)
    require_line("--title", title)
    values = _declared_field_values(kind, field_values or {}, vocabularies or {})
    slug = decision_slug(day, slug_words) if kind.slug_form == "dated-words" else slug_words
    if kind.slug_date_field is not None:
        values.setdefault(kind.slug_date_field, day.isoformat())
    document_uuid = _minted_uuid(kind, mint)
    placed = {name: values[name] for name in (name for home in kind.homes for name in home_field_names(home)) if name in values}
    folder_day = minted_on(document_uuid) if uuid_version(document_uuid) == 7 else day
    _document_path(root, kind, slug, folder_day, placed)
    substitutions = {
        **values,
        kind.uuid_field: document_uuid,
        kind.slug_field: slug,
        "title_yaml": yaml_quoted(title),
        "title": title,
        "scope": scope.as_flow_mapping(),
    }
    text = without_template_guidance(render_template(template_text, substitutions))
    return _write_document(root, kind, slug, title, text, folder_day, placed, mint=mint)


def _require_losses(losses: list[str]) -> str:
    """The `losses_if_wrong` value for the judgement given by `--loss-if-wrong`; InvalidArgument when it is not one."""
    require_registered_list("--loss-if-wrong", losses, read_vocabulary("loss-kinds"), "loss-kinds")
    problem = losses_problem(losses)
    if problem is not None:
        raise InvalidArgument(f"--loss-if-wrong: {problem}")
    return losses_value(losses)


@dataclass(frozen=True)
class GapIn:
    """Where an Assumption's gap is, as `--gap-in` gives it: a document, and the section or part of it, where one applies."""

    document_uuid: str
    place_key: str | None = None  # `section` or `part`
    place: str | None = None


GAP_IN_PLACES = ("section", "part")


def gap_in_argument(text: str) -> GapIn:
    """`UUID`, `UUID=section:HEADING` or `UUID=part:WORDS`; InvalidArgument for any other form. Pure."""
    document_uuid, separator, rest = text.partition("=")
    if not separator:
        return GapIn(document_uuid)
    place_key, colon, place = rest.partition(":")
    if not colon or place_key not in GAP_IN_PLACES or not place.strip():
        raise InvalidArgument(f"--gap-in {text}: give UUID, UUID=section:HEADING or UUID=part:WORDS")
    require_line("--gap-in", place)
    return GapIn(document_uuid, place_key, place.strip())


def _gap_in_value(root: Path, gaps: list[GapIn], version_of: Callable[[str], str] | None) -> str:
    """The `gap_in` field naming each document at the version it is read, with its section or part; empty when none is given.
    InvalidArgument when a UUID names no document here, in the pinned kernel or in a standard module in force."""
    if not gaps:
        return ""
    found = _referenced_documents(root, [gap.document_uuid for gap in gaps], "--gap-in")
    if version_of is None:
        from convergence_engine_kernel.versions.numbering import versions_to_cite

        version_of = versions_to_cite(root)
    lines = []
    for gap, (kind, document_uuid, title) in zip(gaps, found, strict=True):
        place = f", {gap.place_key}: {yaml_quoted(gap.place)}" if gap.place_key and gap.place else ""
        reference = f"document_kind: {kind}, document_uuid: {document_uuid}, document_title: {yaml_quoted(title)}{place}"
        lines.append(f"  - {{{reference}, version: {version_of(document_uuid)}}}")
    return "gap_in:\n" + "\n".join(lines) + "\n"


def create_assumption(
    root: Path,
    assumed_at: datetime.datetime,
    slug_words: str,
    title: str,
    gap_kind: str,
    written_by: WrittenBy,
    mint: UuidMinter | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
    *,
    losses_if_wrong: list[str],
    gap_in: list[GapIn] | None = None,
    version_of: Callable[[str], str] | None = None,
) -> Path:
    """A draft Assumption at `assumptions/{YYYY}/{MM}/{date}-{slug}.md`, stamped with the moment it was assumed, in UTC
    to the second, whose date names its slug and folder, naming the one agent or member that made it and the losses a wrong
    fill could expose someone to; the Change that relies on it lists it in `relies_on_assumptions`
    (guideline:assumptions-objections-and-waivers)."""
    kind = kernel_kinds()["assumption"]
    if assumed_at.utcoffset() is None:
        raise InvalidArgument("an Assumption's time is stamped with its offset, to be written in UTC")
    moment = assumed_at.astimezone(datetime.UTC).replace(microsecond=0)
    assumed_on = moment.date()
    slug = decision_slug(assumed_on, require_slug_words(slug_words))
    require_line("--title", title)
    require_registered("--gap-kind", gap_kind, read_vocabulary("gap-kinds"), "gap-kinds")
    losses = _require_losses(losses_if_wrong)
    _document_path(root, kind, slug, assumed_on)
    gaps = _gap_in_value(root, gap_in or [], version_of)
    text = without_template_guidance(
        render_template(
            read_template("assumption.template.md"),
            {
                "assumption_uuid": _minted_uuid(kind, mint),
                "assumption_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "scope": scope.as_flow_mapping(),
                "assumed_at": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "written_by": written_by_value(written_by),
                "gap_kind": gap_kind,
                "losses_if_wrong": losses,
                "gap_in": gaps,
            },
        )
    )
    return _write_document(root, kind, slug, title, text, assumed_on, mint=mint)


@dataclass(frozen=True)
class AskPut:
    """What an ask is about and the agent's judgement of it, as `engine-document new ask` takes them."""

    asked_member_uuid: str
    gap_kind: str
    losses_if_wrong: list[str]
    agent_view: AgentView
    shown_commit: str | None = None


def create_ask(
    root: Path,
    asked_at: datetime.datetime,
    slug_words: str,
    title: str,
    put: AskPut,
    written_by: WrittenBy,
    mint: UuidMinter | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
) -> Path:
    """An ask at `asks/{YYYY}/{MM}/{DD}/{slug}.md`, the UTC day its time-ordered UUID is minted, stamped with the moment it
    was put, naming the member asked, the agent that asked and its view; the agent writes its own text of the ask in § Ask,
    and the member's answer is written by `answer-ask` (artifact-types/registry.md § Ask)."""
    kind = kernel_kinds()["ask"]
    if asked_at.utcoffset() is None:
        raise InvalidArgument("an ask's time is stamped with its offset, to be written in UTC")
    slug = require_slug_words(slug_words)
    require_line("--title", title)
    if uuid_version(put.asked_member_uuid) != 4:
        raise InvalidArgument(f"--asked-member-uuid {put.asked_member_uuid} is not a member's version 4 UUID")
    require_registered("--gap-kind", put.gap_kind, read_vocabulary("gap-kinds"), "gap-kinds")
    losses = _require_losses(put.losses_if_wrong)
    if put.shown_commit is not None and re.fullmatch(r"[0-9a-f]{40}", put.shown_commit) is None:
        raise InvalidArgument(f"--shown-commit {put.shown_commit} is not a full, lowercase commit hash")
    ask_uuid = _minted_uuid(kind, mint)
    day = minted_on(ask_uuid)
    _document_path(root, kind, slug, day)
    text = without_template_guidance(
        render_template(
            read_template("ask.template.md"),
            {
                "ask_uuid": ask_uuid,
                "ask_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "scope": scope.as_flow_mapping(),
                "asked_at": utc_text(asked_at.astimezone(datetime.UTC).replace(microsecond=0)),
                "written_by": written_by_value(written_by),
                "asked_member_uuid": put.asked_member_uuid,
                "gap_kind": put.gap_kind,
                "losses_if_wrong": losses,
                "agent_view": agent_view_value(put.agent_view),
            },
        )
    )
    shown = f"shown_commit: {put.shown_commit}\n" if put.shown_commit is not None else ""
    return _write_document(root, kind, slug, title, with_mark(text, shown) if shown else text, day, mint=mint)


OBJECTABLE_KINDS = ("change", "decision")


def create_objection(
    root: Path,
    raised_on: datetime.date,
    slug_words: str,
    title: str,
    objects_to_uuid: str,
    written_by: WrittenBy,
    mint: UuidMinter | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
    raised: RaisedBy | None = None,
) -> Path:
    """A draft objection at `objections/{YYYY}/{MM}/{date}-{slug}.md` to a Change or a Decision in this repository, naming
    what made it and, where an agent records it for a member, who raised it (`raised`); the raiser signs it with `ratify`
    under `raise-objection`."""
    kind = kernel_kinds()["objection"]
    slug = decision_slug(raised_on, require_slug_words(slug_words))
    require_line("--title", title)
    if raised is not None and raised.stated_at.date() != raised_on:
        raise InvalidArgument(
            f"--stated-at falls on {raised.stated_at.date().isoformat()} in UTC, and the objection is raised on {raised_on.isoformat()}"
        )
    found = find_document(root, objects_to_uuid) if uuid_version(objects_to_uuid) is not None else None
    if found is None or found[0] not in OBJECTABLE_KINDS:
        raise InvalidArgument(f"--objects-to {objects_to_uuid} names no Change or Decision in this repository or the pinned kernel")
    _document_path(root, kind, slug, raised_on)
    objects_to = f"{{document_kind: {found[0]}, document_uuid: {objects_to_uuid}, document_title: {yaml_quoted(found[1])}}}"
    text = without_template_guidance(
        render_template(
            read_template("objection.template.md"),
            {
                "objection_uuid": _minted_uuid(kind, mint),
                "objection_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "scope": scope.as_flow_mapping(),
                "raised_on": raised_on.isoformat(),
                "objects_to": objects_to,
                "written_by": written_by_value(written_by),
            },
        )
    )
    if raised is not None:
        text = text.replace(
            f"written_by: {written_by_value(written_by)}\n",
            f"written_by: {written_by_value(written_by)}\n{RAISED_FIELD}: {raised_value(raised)}\n",
            1,
        )
    return _write_document(root, kind, slug, title, text, raised_on, mint=mint)


def _waives_line(root: Path, check_id: str) -> str:
    """The field naming what a waiver covers: `waives_guardrail`, the one guardrail in force that `guardrail:{slug}` names
    (the pinned kernel's, a selected standard module's or the repository's own), or `waives_lint_check`, a check ID lint
    registers that a waiver may cover."""
    if check_id.startswith(GUARDRAIL_PREFIX):
        guardrail_slug = check_id.removeprefix(GUARDRAIL_PREFIX)
        in_force = guardrails_in_force(root)
        problem = guardrail_slug_problem(guardrail_slug, in_force)
        if problem is not None:
            raise InvalidArgument(f"--check {check_id}: {problem}")
        return f"{WAIVES_GUARDRAIL_FIELD}: {in_force[guardrail_slug][0].reference_object()}"
    if not is_lint_check(check_id) or check_id in UNWAIVABLE_CHECK_IDS:
        raise InvalidArgument(f"--check {check_id} is neither a lint check a waiver may cover nor guardrail:{{slug}}")
    return f"{WAIVES_LINT_CHECK_FIELD}: {check_id}"


def create_waiver(
    root: Path,
    waived_on: datetime.date,
    slug_words: str,
    title: str,
    check_id: str,
    applies_to_path: str,
    finding_message: str | None,
    mint: UuidMinter | None = None,
    scope: DocumentScope = REPOSITORY_WIDE_SCOPE,
) -> Path:
    """A draft waiver at `waivers/{YYYY}/{MM}/{date}-{slug}.md` of one check's findings at one path, bound to the file's
    content now; with `finding_message`, of that one finding. `check_id` is the check ID the findings carry: a lint
    check's, or `guardrail:{slug}`. It applies once a member signs it under `waive-check`."""
    kind = kernel_kinds()["waiver"]
    slug = decision_slug(waived_on, require_slug_words(slug_words))
    require_line("--title", title)
    require_line("--check", check_id)
    require_line("--path", applies_to_path)
    if not is_repository_path(applies_to_path):
        raise InvalidArgument(f"--path {applies_to_path} is not a repository path")
    target = root / applies_to_path
    if not target.is_file():
        raise InvalidArgument(f"--path {applies_to_path} is not a file in this repository")
    waives_line = _waives_line(root, check_id)
    _document_path(root, kind, slug, waived_on)
    text = without_template_guidance(
        render_template(
            read_template("waiver.template.md"),
            {
                "waiver_uuid": _minted_uuid(kind, mint),
                "waiver_slug": slug,
                "title_yaml": yaml_quoted(title),
                "title": title,
                "scope": scope.as_flow_mapping(),
                "waived_on": waived_on.isoformat(),
                "waives_line": waives_line,
                "applies_to_path_yaml": applies_to_path if BARE_PATH.match(applies_to_path) else yaml_quoted(applies_to_path),
                "content_sha256": content_sha256(target.read_text(encoding="utf-8", errors="replace")),
            },
        )
    )
    if finding_message is not None:
        fingerprint = finding_fingerprint(check_id, applies_to_path, finding_message)
        text = text.replace("\ncontent_sha256:", f"\nfinding_fingerprint: {yaml_quoted(fingerprint)}\ncontent_sha256:", 1)
    return _write_document(root, kind, slug, title, text, waived_on, mint=mint)
