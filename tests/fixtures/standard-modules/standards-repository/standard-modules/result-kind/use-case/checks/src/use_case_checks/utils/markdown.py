"""Pure readers of a use case's Markdown: each reads one shape of text and returns it as domain values."""

import re

import yaml

from use_case_checks.domain.errors import UseCaseUnreadableError
from use_case_checks.domain.model import Bullet, Field, Header, SourceTags, Step
from use_case_checks.domain.vocabulary import BULLET_LINE, FIELD_LINE, SOURCE_LINE, STEP_LINE, TAGGED_TEXT, TRIGGER_LINE

FRONT_MATTER_FENCE = "---"
CODE_FENCE = "```"

Section = tuple[str, tuple[str, ...]]


def split_front_matter(text: str) -> tuple[str, str]:
    """The header's YAML and the body after it."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != FRONT_MATTER_FENCE:
        raise UseCaseUnreadableError("the file does not start with a `---` header")
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == FRONT_MATTER_FENCE:
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1 :])
    raise UseCaseUnreadableError("the header has no closing `---`")


def read_header(front_matter: str) -> Header:
    try:
        fields = yaml.safe_load(front_matter)
    except yaml.YAMLError as error:
        raise UseCaseUnreadableError(f"the header is not YAML: {error}") from error
    if not isinstance(fields, dict):
        raise UseCaseUnreadableError("the header is not a mapping of fields")
    supersedes = fields.get("supersedes")
    references = supersedes if isinstance(supersedes, list) else []
    return Header(
        use_case_uuid=_text_or_none(fields.get("use_case_uuid")),
        use_case_slug=_text_or_none(fields.get("use_case_slug")),
        is_confirmed="ratified" in fields,
        superseded_uuids=tuple(
            reference["document_uuid"]
            for reference in references
            if isinstance(reference, dict) and isinstance(reference.get("document_uuid"), str)
        ),
    )


def _text_or_none(value: object) -> str | None:
    return value if isinstance(value, str) else None


def split_sections(lines: tuple[str, ...], level: int) -> tuple[tuple[str, ...], tuple[Section, ...]]:
    """The lines before the first heading of this level, then each heading's text with the lines under it.

    Headings inside fenced code blocks are not headings.
    """
    marker = "#" * level + " "
    preamble: list[str] = []
    sections: list[tuple[str, list[str]]] = []
    in_code_block = False
    for line in lines:
        if line.startswith(CODE_FENCE):
            in_code_block = not in_code_block
        if not in_code_block and line.startswith(marker):
            sections.append((line[len(marker) :].strip(), []))
        elif sections:
            sections[-1][1].append(line)
        else:
            preamble.append(line)
    return tuple(preamble), tuple((heading, tuple(body)) for heading, body in sections)


def _tags(match: re.Match[str]) -> SourceTags | None:
    tags = match.group("tags")
    return tuple(tags.split(", ")) if tags else None


def read_step(line: str) -> Step | None:
    match = STEP_LINE.match(line)
    return Step(int(match.group("number")), match.group("text"), _tags(match)) if match else None


def read_bullet(line: str) -> Bullet | None:
    match = BULLET_LINE.match(line)
    return Bullet(match.group("text"), None, _tags(match)) if match else None


def read_trigger(line: str) -> Bullet | None:
    match = TRIGGER_LINE.match(line)
    return Bullet(match.group("text"), match.group("identifier"), _tags(match)) if match else None


def read_source(line: str) -> Bullet | None:
    match = SOURCE_LINE.match(line)
    return Bullet(match.group("text"), match.group("identifier"), None) if match else None


def read_field(line: str) -> Field | None:
    match = FIELD_LINE.match(line)
    return Field(match.group("label").strip(), match.group("value")) if match and match.group("value") else None


def read_closing_tags(lines: tuple[str, ...]) -> SourceTags | None:
    """The source tags that end a paragraph: those on its last line that is not blank."""
    written = [line for line in lines if line.strip()]
    if not written:
        return None
    match = TAGGED_TEXT.match(written[-1].rstrip())
    return _tags(match) if match else None
