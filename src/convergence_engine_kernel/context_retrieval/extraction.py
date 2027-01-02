"""Turn one file's text into the rows the index stores. Pure: no I/O.

Every text file gives a document row, search rows and literal tokens. A Markdown or YAML file also gives its identity,
title, status and links: front-matter fields read by the type the document-kinds declaration gives them, every inline
citation, UUID, Markdown link and backticked path in the text. Sections are stored as line ranges, never as text: the
text is read from the file when it is shown.
"""

import posixpath
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from convergence_engine_kernel.context_retrieval.catalog import KindCatalog, KindEntry
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
FENCE = re.compile(r"^\s*(```|~~~)")
UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
SLUG = r"[a-z0-9](?:[a-z0-9.\-]*[a-z0-9])?"
FIELD_CITATION = re.compile(rf"^\s*([a-z][a-z0-9\-]*):({SLUG})\s*(?:\(?\s*§\s*([^)]+?)\s*\)?)?\s*$")
SECTION_HINT = re.compile(r"^`?\s*§\s*([^`;|)\n]+)")
MARKDOWN_LINK = re.compile(r"\]\(([^)\s]+)\)")
BACKTICKED = re.compile(r"`([^`\s]+)`")
PATH_EXTENSIONS = (".md", ".yaml", ".yml", ".py", ".json", ".jsonl", ".toml", ".tmpl", ".txt", ".sh", ".tsv", ".csv", ".diff")
# A literal token is a maximal run of these characters. A needle made only of them, holding one of the punctuation
# marks below, lies inside exactly one token that holds the same mark, so a token lookup finds what `grep -F` finds.
LITERAL_RUN = re.compile(r"[\w.:/\-]+")
LITERAL_MARKS = frozenset(":/.-")
TEXT_CHUNK = 4000  # characters per search row for a file that is not Markdown
YAML_PARSE_LIMIT = 1_000_000  # characters; a larger YAML file is searched as text only
FRONT_MATTER_SECTION = "front matter"
CITES = "cites"
CITES_BY_UUID = "cites by UUID"
MENTIONS_PATH = "mentions path"
LINKS_TO = "links to"


@dataclass(frozen=True)
class SectionRow:
    ordinal: int
    heading: str
    level: int
    start_line: int  # 1-based, the heading's own line, in the whole file
    end_line: int  # exclusive


@dataclass(frozen=True)
class SearchRow:
    heading: str
    document_id: str
    title: str
    body: str
    front_matter: str


@dataclass(frozen=True)
class LinkRow:
    section: str
    relation: str
    raw: str
    cited_id: str | None = None
    cited_uuid: str | None = None
    cited_path: str | None = None
    target_section: str | None = None
    version: str | None = None  # the version a reference object names
    effect: str | None = None  # what a Change did to the document a `covers_documents` entry names


@dataclass(frozen=True)
class DocumentRow:
    document_id: str | None
    document_uuid: str | None
    kind: str | None  # the kind's cited form
    title: str
    status: str | None
    sealed: bool
    ratified: bool


@dataclass
class ExtractedFile:
    document: DocumentRow
    sections: list[SectionRow] = field(default_factory=list)
    search_rows: list[SearchRow] = field(default_factory=list)
    links: list[LinkRow] = field(default_factory=list)
    tokens: set[str] = field(default_factory=set)


def literal_tokens(text: str) -> set[str]:
    return {token for token in LITERAL_RUN.findall(text) if not LITERAL_MARKS.isdisjoint(token)}


def is_literal_needle(needle: str) -> bool:
    """Whether a token lookup finds exactly what `grep -F needle` finds."""
    return bool(needle) and LITERAL_RUN.fullmatch(needle) is not None and not LITERAL_MARKS.isdisjoint(needle)


def citation_pattern(prefixes: frozenset[str]) -> re.Pattern[str]:
    alternatives = "|".join(sorted(map(re.escape, prefixes), key=len, reverse=True)) or "(?!)"
    return re.compile(rf"(?<![\w/.\-])({alternatives}):({SLUG})(?![\w\-])")


def outside_fences(lines: list[str]) -> Iterator[tuple[int, str]]:
    """(0-based index, line) for every line outside fenced code blocks."""
    in_fence = False
    for index, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield index, line


def markdown_sections(lines: list[str], first_line: int) -> list[SectionRow]:
    """Each heading with only its own text: up to the next heading of any level. Line numbers are 1-based in the file."""
    marks = [(index, len(m.group(1)), m.group(2)) for index, line in outside_fences(lines) if (m := HEADING.match(line))]
    sections = []
    for ordinal, (index, level, heading) in enumerate(marks):
        end = marks[ordinal + 1][0] if ordinal + 1 < len(marks) else len(lines)
        sections.append(SectionRow(ordinal, heading, level, first_line + index, first_line + end))
    return sections


def flatten(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [text for item in value.values() for text in flatten(item)]
    if isinstance(value, list):
        return [text for item in value for text in flatten(item)]
    return [] if value is None or isinstance(value, bool) else [str(value)]


def clean_section(raw: str | None) -> str | None:
    """A section name as written after `§`, ended by the sentence it sits in."""
    cleaned = re.split(r"\.\s", (raw or "").strip(), maxsplit=1)[0].strip().rstrip(".,:;").strip()
    return cleaned or None


def normalized_path(raw: str, citing_path: str, relative_to_file: bool) -> str | None:
    target = raw.split("#", 1)[0].strip()
    if not target or "://" in target or target.startswith(("mailto:", "~", "$", "{")) or any(c in target for c in "*?<>{}"):
        return None
    joined = posixpath.join(posixpath.dirname(citing_path), target) if relative_to_file else target.lstrip("/")
    normalized = posixpath.normpath(joined).rstrip("/")
    return None if normalized.startswith("..") or normalized in ("", ".") else normalized


def looks_like_path(token: str) -> bool:
    return " " not in token and ":" not in token and ("/" in token or token.endswith(PATH_EXTENSIONS)) and not token.startswith("-")


UUID_FIELD_SUFFIX = "_uuid"
VERSION_KEY = "version"  # a reference object's version (guideline:versioning § Citations)
EFFECT_KEY = "effect"  # a `covers_documents` entry's effect (registry:change-effects)


class _LinkReader:
    def __init__(self, path: str, catalog: KindCatalog, own_id: str | None) -> None:
        self.path = path
        self.catalog = catalog
        self.own_id = own_id
        self.citation = citation_pattern(catalog.cited_as)

    def reference_object(self, relation: str, entry: Mapping[str, Any]) -> LinkRow | None:
        document_uuid = entry.get("document_uuid")
        if not isinstance(document_uuid, str):
            return None
        section = entry.get("section") or entry.get("part")
        version, effect = entry.get(VERSION_KEY), entry.get(EFFECT_KEY)
        return LinkRow(
            FRONT_MATTER_SECTION,
            relation,
            document_uuid,
            cited_uuid=document_uuid,
            target_section=clean_section(str(section)) if section else None,
            version=str(version) if isinstance(version, str) and version else None,
            effect=str(effect) if isinstance(effect, str) and effect else None,
        )

    def cited_string(self, relation: str, value: str) -> LinkRow | None:
        match = FIELD_CITATION.match(value)
        if match is None or match.group(1) not in self.catalog.cited_as:
            return None
        cited = f"{match.group(1)}:{match.group(2)}"
        return LinkRow(FRONT_MATTER_SECTION, relation, value.strip(), cited_id=cited, target_section=clean_section(match.group(3)))

    def walk(self, relation: str, value: Any) -> list[LinkRow]:
        """Reference objects and `kind:slug` strings anywhere in a value, under the field's name."""
        if isinstance(value, dict):
            found = self.reference_object(relation, value)
            return [found] if found else [link for item in value.values() for link in self.walk(relation, item)]
        if isinstance(value, list):
            return [link for item in value for link in self.walk(relation, item)]
        if isinstance(value, str):
            found = self.cited_string(relation, value)
            return [found] if found else []
        return []

    def path_values(self, relation: str, value: Any) -> list[LinkRow]:
        links = []
        for text in flatten(value):
            target = normalized_path(text, self.path, relative_to_file=text.startswith("."))
            if target:
                links.append(LinkRow(FRONT_MATTER_SECTION, relation, text, cited_path=target))
        return links

    def slug_values(self, relation: str, kind: KindEntry, value: Any) -> list[LinkRow]:
        return [
            LinkRow(FRONT_MATTER_SECTION, relation, text, cited_id=f"{kind.cited_as}:{text}")
            for text in flatten(value)
            if re.fullmatch(SLUG, text)
        ]

    def front_matter(self, fields: Mapping[str, Any], kind: KindEntry | None) -> list[LinkRow]:
        links: list[LinkRow] = []
        own_fields = {kind.uuid_field, kind.slug_field, "title"} if kind else {"title"}
        for name, value in fields.items():
            if name in own_fields:
                continue
            if kind is not None and name in kind.path_fields:
                links += self.path_values(name, value)
            elif (named := self.catalog.kind_named_by(name)) is not None:
                links += self.slug_values(name, named, value)
            elif name.endswith(UUID_FIELD_SUFFIX) and isinstance(value, str) and UUID.fullmatch(value):
                # a document named by its bare UUID, as a grant names its member: the link the reverse question follows
                links.append(LinkRow(FRONT_MATTER_SECTION, name, value, cited_uuid=value))
            else:  # a declared reference field, or a field the declaration does not type: read what names a document
                links += self.walk(name, value)
        return [link for link in links if link.cited_id is None or link.cited_id != self.own_id]

    def text(self, lines: list[str], first_line: int, sections: list[SectionRow], markdown: bool) -> list[LinkRow]:
        links: list[LinkRow] = []
        starts = [(section.start_line, section.heading) for section in sections]
        current = ""
        numbered = outside_fences(lines) if markdown else enumerate(lines)
        for index, line in numbered:
            number = first_line + index
            while starts and starts[0][0] <= number:
                current = starts.pop(0)[1]
            where = current if markdown else f"line {number}"
            for match in self.citation.finditer(line):
                cited = f"{match.group(1)}:{match.group(2)}"
                if cited == self.own_id:
                    continue
                hint = SECTION_HINT.match(line[match.end() :].lstrip())
                links.append(LinkRow(where, CITES, cited, cited_id=cited, target_section=clean_section(hint.group(1)) if hint else None))
            links += [LinkRow(where, CITES_BY_UUID, found, cited_uuid=found) for found in UUID.findall(line)]
            if markdown:
                for target in MARKDOWN_LINK.findall(line):
                    if (resolved := normalized_path(target, self.path, relative_to_file=True)) is not None:
                        links.append(LinkRow(where, LINKS_TO, target, cited_path=resolved))
                for token in BACKTICKED.findall(line):
                    if looks_like_path(token) and (resolved := normalized_path(token, self.path, token.startswith("."))) is not None:
                        links.append(LinkRow(where, MENTIONS_PATH, token, cited_path=resolved))
        return links


def _title(fields: Mapping[str, Any], sections: list[SectionRow], path: str) -> str:
    title = fields.get("title")
    if isinstance(title, str) and title.strip():
        return title.strip()
    first = next((section.heading for section in sections if section.level == 1), None)
    return first or posixpath.basename(path)


def _identity(fields: Mapping[str, Any], kind: KindEntry | None) -> tuple[str | None, str | None]:
    if kind is None:
        return None, None
    slug = fields.get(kind.slug_field)
    document_uuid = fields.get(kind.uuid_field)
    document_id = f"{kind.cited_as}:{slug}" if isinstance(slug, str) and re.fullmatch(SLUG, slug) else None
    return document_id, document_uuid if isinstance(document_uuid, str) and UUID.fullmatch(document_uuid) else None


def _status(fields: Mapping[str, Any], kind: KindEntry | None) -> str | None:
    key = kind.status_field if kind and kind.status_field else "status"
    value = fields.get(key)
    return value if isinstance(value, str) else None


def _search_rows_markdown(lines: list[str], first_line: int, sections: list[SectionRow], document_id: str, title: str) -> list[SearchRow]:
    rows = []
    preamble_end = sections[0].start_line - first_line if sections else len(lines)
    preamble = "\n".join(lines[:preamble_end]).strip()
    if preamble:
        rows.append(SearchRow("", document_id, title, preamble, ""))
    for section in sections:
        body = "\n".join(lines[section.start_line - first_line + 1 : section.end_line - first_line])
        rows.append(SearchRow(section.heading, document_id, title, body, ""))
    return rows


def _parse_mapping(text: str) -> dict[str, Any]:
    if len(text) > YAML_PARSE_LIMIT:
        return {}
    try:
        loaded = load_yaml(text)
    except YAMLError:
        return {}
    return {str(key): value for key, value in loaded.items()} if isinstance(loaded, dict) else {}


def extract(path: str, text: str, catalog: KindCatalog) -> ExtractedFile:
    markdown = path.endswith(".md")
    fields: dict[str, Any] = {}
    body = text
    first_line = 1
    if markdown:
        split = split_front_matter(text)
        if split.front_matter_text is not None:
            fields = parse_front_matter(split.front_matter_text).fields or {}
            first_line = split.front_matter_text.count("\n") + 3
        body = split.body
    elif path.endswith((".yaml", ".yml")):
        fields = _parse_mapping(text)
    kind = catalog.kind_of(fields)
    document_id, document_uuid = _identity(fields, kind)
    lines = body.splitlines()
    sections = markdown_sections(lines, first_line) if markdown else []
    title = _title(fields, sections, path)
    document = DocumentRow(
        document_id=document_id,
        document_uuid=document_uuid,
        kind=kind.cited_as if kind else None,
        title=title,
        status=_status(fields, kind),
        sealed=bool(kind and kind.sealed),
        # In force once on the default branch: marked, or of a sealed kind no capability signs (a source).
        ratified=bool(fields.get("ratified")) or bool(kind and kind.sealed and not kind.signed),
    )
    reader = _LinkReader(path, catalog, document_id)
    links = reader.front_matter(fields, kind) + reader.text(lines, first_line, sections, markdown)
    if markdown:
        rows = _search_rows_markdown(lines, first_line, sections, document_id or "", title)
        if fields:
            rows.append(SearchRow(FRONT_MATTER_SECTION, document_id or "", title, "", "\n".join(flatten(fields))))
    else:
        rows = [
            SearchRow("", document_id or "", title, text[start : start + TEXT_CHUNK], "")
            for start in range(0, max(len(text), 1), TEXT_CHUNK)
        ]
    return ExtractedFile(document, sections, rows, links, literal_tokens(text))
