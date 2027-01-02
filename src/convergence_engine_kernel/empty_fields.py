"""A document leaves out every top-level header field that holds nothing, and leaving it out states "none"
(decision:2026-12-19-a-document-leaves-out-fields-that-hold-nothing).

A field holds nothing when its value is `[]`, `{}`, a blank string or null (written as `null`, `~` or no value at all).
`false` and `0` are values. Only top-level fields count: an entry of an open mapping is not a field.

Writers render documents from templates, so the rule is applied to the rendered text rather than to a mapping: that keeps
each kept line, its comment and its place exactly as written.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter

_TOP_LEVEL_KEY = re.compile(r"^(?P<key>[A-Za-z_][A-Za-z0-9_]*):")


def holds_nothing(value: Any) -> bool:
    return value is None or value == [] or value == {} or (isinstance(value, str) and not value.strip())


@dataclass(frozen=True)
class EmptyField:
    name: str
    line: int  # the field's line in the file, counting the opening `---` as line 1


def empty_fields(text: str) -> list[EmptyField]:
    """Every top-level header field of a document that holds nothing, in the order written; none when the header does not
    parse (the front-matter check reports that)."""
    split = split_front_matter(text)
    if split.front_matter_text is None:
        return []
    fields = parse_front_matter(split.front_matter_text).fields
    if not fields:
        return []
    empty = {name for name, value in fields.items() if holds_nothing(value)}
    found = []
    for number, line in enumerate(split.front_matter_text.split("\n"), start=2):
        match = _TOP_LEVEL_KEY.match(line)
        if match and match["key"] in empty:
            found.append(EmptyField(match["key"], number))
            empty.discard(match["key"])
    return found


def empty_field_names(fields: Mapping[str, Any]) -> list[str]:
    return [name for name, value in fields.items() if holds_nothing(value)]


def header_without_empty_fields(text: str, required: Iterable[str] = ()) -> str:
    """The document with every top-level header field that holds nothing left out, with any indented lines that follow it.
    Refuses a required field that holds nothing: a required field always holds a value."""
    found = empty_fields(text)
    required_empty = sorted({field.name for field in found} & set(required))
    if required_empty:
        raise MalformedDocument(f"a required field holds nothing: {', '.join(required_empty)}")
    if not found:
        return text
    lines = text.split("\n")
    dropped = set()
    for field in found:
        index = field.line - 1
        dropped.add(index)
        while index + 1 < len(lines) and lines[index + 1][:1] in (" ", "\t") and lines[index + 1].strip() != "---":
            index += 1
            dropped.add(index)
    return "\n".join(line for number, line in enumerate(lines) if number not in dropped)
