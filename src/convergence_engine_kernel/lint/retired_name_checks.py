"""A retired name never returns in a record (decision:2026-12-09-retired-names-are-listed-and-lint-refuses-them).

The kernel's declaration lists each name it retired with its replacement (`retired_names` in `record-kinds.yaml`). A
record that uses one, as a header key at any depth or as a code span in its body, is `RETIRED_NAME`. A ratified sealed
record is history, frozen by its mark: it may name what was current when it was signed, or the rename it records.
A retired name is checked for 30 days from its `retired_on`, long enough to root it out everywhere, and not after, so the
list does not grow into a lint run forever. Expiry only ever removes a finding, so a change that passes never starts
failing as days go by; that is why this check, unlike the rest of lint, reads the date.
"""

import datetime
import re
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.markdown import numbered_lines_outside_fences
from convergence_engine_kernel.record_kinds import RetiredName

RETIRED_NAME_LIFETIME = datetime.timedelta(days=30)

_CODE_SPAN = re.compile(r"`([^`\n]+)`")
# A code span names a key when it holds the key alone or the key followed by its value (`key: value`).
_SPAN_KEY = re.compile(r"^\s*([a-z][a-z0-9_-]*)\s*(?::.*)?$")


def retired_names_in_force(retired_names: Iterable[RetiredName], today: datetime.date) -> dict[str, str]:
    """Each retired name still checked on `today`, fewer than 30 days after it was retired, mapped to its replacement."""
    return {name.retired: name.replacement for name in retired_names if today < name.retired_on + RETIRED_NAME_LIFETIME}


def _keys(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, inner in value.items():
            yield str(key)
            yield from _keys(inner)
    elif isinstance(value, list):
        for item in value:
            yield from _keys(item)


def _finding(path: str, where: str, retired: str, replacement: str) -> Finding:
    return Finding("RETIRED_NAME", path, f"{where} names `{retired}`, a retired name; use `{replacement}`")


def check_retired_names(path: str, text: str, retired_names: Mapping[str, str]) -> list[Finding]:
    """Each use of a retired name in one record's header keys or body code spans, naming its replacement."""
    split = split_front_matter(text)
    findings: list[Finding] = []
    if split.front_matter_text is not None:
        fields = parse_front_matter(split.front_matter_text).fields or {}
        for key in sorted(set(_keys(fields)) & retired_names.keys()):
            findings.append(_finding(path, "the header", key, retired_names[key]))
    body_offset = 0 if split.front_matter_text is None else split.front_matter_text.count("\n") + 2
    for number, line in numbered_lines_outside_fences(split.body):
        for span in _CODE_SPAN.findall(line):
            match = _SPAN_KEY.match(span)
            if match and match.group(1) in retired_names:
                findings.append(_finding(path, f"line {number + body_offset}", match.group(1), retired_names[match.group(1)]))
    return findings
