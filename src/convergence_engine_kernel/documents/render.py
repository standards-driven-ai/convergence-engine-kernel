"""Pure building blocks for a new document: validated slugs, rendered templates, index rows."""

import datetime
import re
from string import Template

from convergence_engine_kernel.document_kinds import SLUG_PATTERN
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.front_matter import split_front_matter, yaml_quoted


def require_slug_words(slug_words: str) -> str:
    if not SLUG_PATTERN.match(slug_words):
        raise InvalidArgument(f"--slug `{slug_words}` must be lowercase words joined by hyphens")
    return slug_words


def require_registered_list(argument: str, values: list[str], registered: frozenset[str], registry_slug: str) -> list[str]:
    if not values:
        raise InvalidArgument(f"{argument} needs at least one value from registry:{registry_slug}")
    if len(set(values)) != len(values):
        raise InvalidArgument(f"{argument} lists a value more than once")
    for value in values:
        require_registered(argument, value, registered, registry_slug)
    return values


def require_line(argument: str, text: str) -> str:
    stripped = text.strip()
    if not stripped or "\n" in stripped or "|" in stripped or stripped != text:
        raise InvalidArgument(f"{argument} must be one line of text, without `|` or surrounding spaces")
    return text


def require_registered(argument: str, value: str, registered: frozenset[str], registry_slug: str) -> str:
    if value not in registered:
        raise InvalidArgument(f"{argument} `{value}` is not in registry:{registry_slug} ({', '.join(sorted(registered))})")
    return value


def decision_slug(decision_date: datetime.date, slug_words: str) -> str:
    return f"{decision_date.isoformat()}-{slug_words}"


def yaml_flow_list(values: list[str]) -> str:
    return "[" + ", ".join(values) + "]"


def reference_object_lines(references: list[tuple[str, str, str]]) -> str:
    """One `- {document_kind, document_uuid, document_title}` line per (kind, UUID, title), indented under its field."""
    return "\n".join(
        f"  - {{document_kind: {kind}, document_uuid: {document_uuid}, document_title: {yaml_quoted(title)}}}"
        for kind, document_uuid, title in references
    )


def render_template(template_text: str, values: dict[str, str]) -> str:
    try:
        return Template(template_text).substitute(values)
    except (KeyError, ValueError) as error:
        raise MalformedDocument(f"the template has a placeholder with no value: {error}") from error


def with_template_part(template_text: str, part_text: str) -> str:
    """The template with a template part's lines appended to its front matter, before the line that closes it: the part adds
    the guidance and fields of one value, and replaces nothing (artifact-types/registry.md § The Document Header)."""
    split = split_front_matter(template_text)
    if split.front_matter_text is None:
        raise MalformedDocument("the template opens with no front matter, so no template part can be added to it")
    part = part_text if part_text.endswith("\n") else part_text + "\n"
    return f"---\n{split.front_matter_text}{part}---\n{split.body}"


def without_template_guidance(document_text: str) -> str:
    """The document without its template's guidance: every front-matter line starting `#` in the first column is dropped."""
    split = split_front_matter(document_text)
    if split.front_matter_text is None:
        return document_text
    header = "".join(line for line in split.front_matter_text.splitlines(keepends=True) if not line.startswith("#"))
    return f"---\n{header}---\n{split.body}"


def index_row(kind_name: str, slug: str, title: str) -> str:
    return f"| `{kind_name}:{slug}` | {title} |"


MODULE_SECTION_HEADING = re.compile(r"^## In the `[^`]+` Module$")


def module_section_heading(standard_module_slug: str) -> str:
    """The heading of the section of an index registry that lists one standard module's documents."""
    return f"## In the `{standard_module_slug}` Module"


def is_module_section_heading(line: str) -> bool:
    return MODULE_SECTION_HEADING.match(line) is not None


def append_module_index_row(registry_text: str, heading: str, location_line: str, row: str) -> str:
    """The registry with `row` closing the table of the section `heading` opens, the section that lists one standard module's
    documents; a missing section is added at the end in the same layout: the heading, the line naming where the module's documents
    sit, and a table under the registry's first table's header."""
    lines = registry_text.splitlines()
    table_lines = [index for index, line in enumerate(lines) if line.startswith("|")]
    if len(table_lines) < 2:
        raise MalformedDocument("the index registry has no table to add a row to")
    if heading not in lines:
        header = lines[table_lines[0] : table_lines[0] + 2]
        return "\n".join([*lines, "", heading, "", location_line, "", *header, row]).rstrip("\n").lstrip("\n") + "\n"
    start = lines.index(heading) + 1
    end = next((index for index in range(start, len(lines)) if lines[index].startswith("#")), len(lines))
    section_table = [index for index in table_lines if start <= index < end]
    if len(section_table) < 2:
        raise MalformedDocument(f"the index registry's section `{heading}` has no table to add a row to")
    insert_at = section_table[-1] + 1
    return "\n".join([*lines[:insert_at], row, *lines[insert_at:]]) + "\n"


def append_index_row(registry_text: str, row: str) -> str:
    """The registry with `row` closing its last table before the first standard module's section, the table that lists the
    repository's own documents."""
    lines = registry_text.splitlines()
    first_section = next((index for index, line in enumerate(lines) if is_module_section_heading(line)), len(lines))
    table_lines = [index for index, line in enumerate(lines[:first_section]) if line.startswith("|")]
    if len(table_lines) < 2:
        raise MalformedDocument("the index registry has no table for the repository's own documents to add a row to")
    insert_at = table_lines[-1] + 1
    return "\n".join([*lines[:insert_at], row, *lines[insert_at:]]) + "\n"
