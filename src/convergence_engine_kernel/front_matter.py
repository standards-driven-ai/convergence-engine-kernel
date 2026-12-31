"""Splitting a Markdown document into its YAML front matter and its body."""

import json
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

_DELIMITER = "---"


@dataclass(frozen=True)
class SplitDocument:
    front_matter_text: str | None
    body: str


@dataclass(frozen=True)
class ParsedFrontMatter:
    fields: dict[str, Any] | None
    error: str | None


def split_front_matter(text: str) -> SplitDocument:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != _DELIMITER:
        return SplitDocument(front_matter_text=None, body=text)
    for index in range(1, len(lines)):
        if lines[index].rstrip("\r\n") == _DELIMITER:
            return SplitDocument(front_matter_text="".join(lines[1:index]), body="".join(lines[index + 1 :]))
    return SplitDocument(front_matter_text=None, body=text)


def parse_front_matter(front_matter_text: str) -> ParsedFrontMatter:
    try:
        loaded = load_yaml(front_matter_text)
    except YAMLError as error:
        return ParsedFrontMatter(fields=None, error=str(error).splitlines()[0])
    if not isinstance(loaded, dict):
        return ParsedFrontMatter(fields=None, error="front matter is not a mapping")
    return ParsedFrontMatter(fields={str(key): value for key, value in loaded.items()}, error=None)


def yaml_quoted(text: str) -> str:
    """A YAML double-quoted scalar for any string (JSON strings are valid YAML)."""
    return json.dumps(text, ensure_ascii=False)
