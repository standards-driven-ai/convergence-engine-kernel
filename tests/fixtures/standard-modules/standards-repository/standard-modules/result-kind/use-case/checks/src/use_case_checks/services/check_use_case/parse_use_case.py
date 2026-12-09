"""Composed: a use case's text read into the domain model, part by part, in the form each part takes."""

from collections.abc import Callable

from use_case_checks.domain.model import Entry, Part, UseCase
from use_case_checks.domain.vocabulary import ENTRY_HEADINGS, NONE_MARKER, PART_FORMS, PartForm
from use_case_checks.utils.markdown import (
    read_bullet,
    read_closing_tags,
    read_field,
    read_header,
    read_source,
    read_step,
    read_trigger,
    split_front_matter,
    split_sections,
)


def parse_use_case(text: str) -> UseCase:
    front_matter, body = split_front_matter(text)
    _, sections = split_sections(tuple(body.splitlines()), level=2)
    first_of_each = {name: lines for name, lines in reversed(sections) if name in PART_FORMS}
    parts = tuple(parse_part(name, first_of_each[name]) for name in PART_FORMS if name in first_of_each)
    return UseCase(read_header(front_matter), tuple(name for name, _ in sections), parts)


def parse_part(name: str, lines: tuple[str, ...]) -> Part:
    written = tuple(line.rstrip() for line in lines if line.strip())
    holds_none = written == (NONE_MARKER,)
    if holds_none or not written:
        return Part(name, holds_none, not written, None, (), (), (), ())
    form = PART_FORMS[name]
    if form is PartForm.PARAGRAPH:
        return Part(name, False, False, read_closing_tags(written), (), (), (), ())
    if form is PartForm.STEPS:
        steps, unformed = _read_lines(written, read_step)
        return Part(name, False, False, None, (), steps, (), unformed)
    if form is PartForm.ENTRIES:
        preamble, subsections = split_sections(lines, level=3)
        entries = tuple(parse_entry(name, heading, entry_lines) for heading, entry_lines in subsections)
        return Part(name, False, False, None, (), (), entries, tuple(line for line in preamble if line.strip()))
    reader = {PartForm.BULLETS: read_bullet, PartForm.TRIGGERS: read_trigger, PartForm.SOURCES: read_source}[form]
    bullets, unformed = _read_lines(written, reader)
    return Part(name, False, False, None, bullets, (), (), unformed)


def _read_lines[Item](lines: tuple[str, ...], reader: Callable[[str], Item | None]) -> tuple[tuple[Item, ...], tuple[str, ...]]:
    items: list[Item] = []
    unformed: list[str] = []
    for line in lines:
        item = reader(line)
        if item is None:
            unformed.append(line)
        else:
            items.append(item)
    return tuple(items), tuple(unformed)


def parse_entry(part_name: str, heading: str, lines: tuple[str, ...]) -> Entry:
    pattern, _ = ENTRY_HEADINGS[part_name]
    match = pattern.match(heading)
    fields = tuple(field for line in lines if (field := read_field(line.rstrip())))
    steps = tuple(step for line in lines if (step := read_step(line.rstrip())))
    return Entry(heading, match.group(1) if match else None, fields, steps)
