"""Every setting as `registry:configuration-keys` records it: a section per heading, a key per heading beneath it, its
description, and, for a setting, the facts the resolver reads in one fenced YAML block. Pure, apart from reading the
kernel's registry.

The registry is the one home of a key's description and its facts; the kernel's defaults are `configuration-defaults/`.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.kernel_data import read_kernel_file
from convergence_engine_kernel.markdown import headings, section_text
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

CONFIGURATION_KEYS_REGISTRY = "registries/configuration-keys.md"
FILE_SECTION_SUFFIX = ".yaml"  # a section naming a file that is not settings, such as `selected-modules.yaml`
RENAMED_FROM = "renamed_from"  # a fact naming the names a key had before; the resolver refuses each, naming this one
CHILDREN = "children"

_KEY_HEADING = re.compile(r"^`([^`]+)`$")
_FACTS_FENCE = "```yaml"
_FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass(frozen=True)
class KeyDescription:
    description: str
    facts_text: str | None  # the fenced YAML block under the key's heading; None where it has none


def _described(text: str) -> KeyDescription:
    prose: list[str] = []
    blocks: list[list[str]] = []
    fenced: list[str] | None = None
    for line in text.splitlines():
        if fenced is not None:
            if _FENCE.match(line):
                blocks.append(fenced)
                fenced = None
            else:
                fenced.append(line)
        elif line.strip() == _FACTS_FENCE:
            fenced = []
        elif _FENCE.match(line):
            raise MalformedRecord("a key's facts are one ```yaml block; another fence is not read")
        elif line.strip():
            prose.append(line.strip())
    if fenced is not None:
        raise MalformedRecord("a ```yaml block is never closed")
    if len(blocks) > 1:
        raise MalformedRecord("a key holds one block of facts, not several")
    return KeyDescription(" ".join(prose), "\n".join(blocks[0]) if blocks else None)


def parse_descriptions(registry_text: str) -> dict[str, dict[str, KeyDescription]]:
    """Each section's keys: a key headed `parent.child` sits inside `parent`'s mapping. MalformedRecord naming the key
    whose text cannot be read."""
    body = split_front_matter(registry_text).body
    described: dict[str, dict[str, KeyDescription]] = {}
    for section in headings(body, 2):
        section_body = section_text(body, section, 2) or ""
        keys: dict[str, KeyDescription] = {}
        for heading in headings(section_body, 3):
            match = _KEY_HEADING.match(heading)
            if match is None:
                raise MalformedRecord(f"{CONFIGURATION_KEYS_REGISTRY}: {section}: the heading `{heading}` names no key, backticked")
            try:
                keys[match.group(1)] = _described(section_text(section_body, heading, 3) or "")
            except MalformedRecord as error:
                raise MalformedRecord(f"{CONFIGURATION_KEYS_REGISTRY}: {section}.{match.group(1)}: {error}") from None
        described[section] = keys
    return described


def facts_problems_and_sections(described: Mapping[str, Mapping[str, KeyDescription]]) -> tuple[list[str], dict[str, Any]]:
    """The facts the resolver reads, as `{sections, renamed}`, and every problem with them: a setting carries one block
    of facts and a child key or a file's key none, a block parses to a mapping, and a key's children are the keys headed
    `parent.child`, never listed in its block."""
    problems: list[str] = []
    sections: dict[str, dict[str, Any]] = {}
    renamed: dict[str, str] = {}
    for section, keys in described.items():
        is_file = section.endswith(FILE_SECTION_SUFFIX)
        settings: dict[str, Any] = {}
        for key, entry in keys.items():
            name = f"{section}.{key}"
            if is_file or "." in key:
                if entry.facts_text is not None:
                    problems.append(f"{name}: only a setting carries facts; {'a file' if is_file else 'a child key'} takes its parent's")
                continue
            if entry.facts_text is None:
                problems.append(f"{name}: a setting carries its facts in one ```yaml block under its heading")
                continue
            try:
                facts = load_yaml(entry.facts_text)
            except YAMLError as error:
                problems.append(f"{name}: its facts do not parse: {str(error).splitlines()[0]}")
                continue
            if not isinstance(facts, dict):
                problems.append(f"{name}: its facts are a mapping")
                continue
            if CHILDREN in facts:
                problems.append(f"{name}: its children are the keys headed `{key}.…`, never listed in its facts")
                continue
            old_names = facts.pop(RENAMED_FROM, [])
            if not isinstance(old_names, list) or not all(isinstance(old, str) and old for old in old_names):
                problems.append(f"{name}: {RENAMED_FROM} lists the names it had before")
                continue
            renamed.update(dict.fromkeys(old_names, name))
            children = [child.partition(".")[2] for child in keys if child.startswith(f"{key}.")]
            settings[key] = {**facts, CHILDREN: children} if children else facts
        if not is_file:
            sections[section] = settings
    return problems, {"sections": sections, "renamed": renamed}


_KERNEL_DESCRIPTIONS: dict[str, dict[str, KeyDescription]] | None = None


def kernel_descriptions() -> Mapping[str, Mapping[str, KeyDescription]]:
    """The kernel's registry, read once."""
    global _KERNEL_DESCRIPTIONS
    if _KERNEL_DESCRIPTIONS is None:
        _KERNEL_DESCRIPTIONS = parse_descriptions(read_kernel_file(CONFIGURATION_KEYS_REGISTRY))
    return _KERNEL_DESCRIPTIONS
