"""Agent definition documents for tests, written the way a person writes one: identity, the agent's fields, the H1 and
the instructions (pattern:agent-definition-source)."""

import re

DEFINITION_UUID = "00000000-0000-4000-8000-0000000000a1"
_NAME_LINE = re.compile(r"^name: *(?P<name>[^\n]*)\n", re.MULTILINE)


def title_of(name: str) -> str:
    return " ".join(word.capitalize() for word in name.split("-"))


def as_document(text: str, definition_uuid: str = DEFINITION_UUID) -> str:
    """A definition written with `name` (the shape before documents) as an agent definition document; text without a `name`
    line is returned as it is."""
    match = _NAME_LINE.search(text)
    if not text.startswith("---\n") or match is None:
        return text
    name = match["name"].strip()
    title = title_of(name)
    identity = f"agent_definition_uuid: {definition_uuid}\nagent_definition_slug: {name}\ntitle: {title}\ndocument_schema_version: 2\n"
    header_end = text.index("\n---\n", 4) + len("\n---\n")
    header = "---\n" + identity + _NAME_LINE.sub("", text[4:header_end], count=1)
    return f"{header}\n# {title}\n\n{text[header_end:].lstrip(chr(10))}"
