"""A retired name never returns in a record (decision:2026-12-09-retired-names-are-listed-and-lint-refuses-them).

The kernel's declaration lists each name it retired with its replacement (`retired_names` in `record-kinds.yaml`), and
an engine's or a standard module's declaration lists its own, which apply in the repositories that use it. A record that
uses one, as a header key at any depth or as a code span in its body, is `RETIRED_NAME`; so is a compound name (one
holding `_` or `-`, which cannot be an ordinary word) in the body's prose, and a single word whose entry says `prose:
true`. A ratified sealed record is history, frozen by its mark: it may name what was current when it was signed, or the
rename it records. A retired name is checked for 30 days from its `retired_on`, long enough to root it out everywhere,
and not after, so the list does not grow into a lint run forever. Expiry only ever removes a finding, so a change that
passes never starts failing as days go by; that is why this check, unlike the rest of lint, reads the date.
"""

import datetime
import re
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from convergence_engine_kernel.declarations import is_compound_name
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.markdown import numbered_lines_outside_fences
from convergence_engine_kernel.record_kinds import RetiredName

RETIRED_NAME_LIFETIME = datetime.timedelta(days=30)

_CODE_SPAN = re.compile(r"`([^`\n]+)`")
# A code span names a key when it holds the key alone or the key followed by its value (`key: value`).
_SPAN_KEY = re.compile(r"^\s*([a-z][a-z0-9_-]*)\s*(?::.*)?$")
# A name stands alone in prose when no letter, digit, `_` or `-` touches it, so a longer name that holds it passes.
_NAME_CHARACTER = "A-Za-z0-9_-"


def retired_names_in_force(retired_names: Iterable[RetiredName], today: datetime.date) -> dict[str, RetiredName]:
    """Each retired name still checked on `today`, fewer than 30 days after it was retired. A name listed by more than one
    declaration is read from the first: the kernel's, then each extension's in the order they are read."""
    in_force: dict[str, RetiredName] = {}
    for name in retired_names:
        if today < name.retired_on + RETIRED_NAME_LIFETIME:
            in_force.setdefault(name.retired, name)
    return in_force


def is_checked_in_prose(name: RetiredName) -> bool:
    return name.prose or is_compound_name(name.retired)


def _prose_pattern(retired_names: Mapping[str, RetiredName]) -> re.Pattern[str] | None:
    names = sorted((name for name, entry in retired_names.items() if is_checked_in_prose(entry)), key=lambda name: (-len(name), name))
    if not names:
        return None
    alternatives = "|".join(map(re.escape, names))
    return re.compile(rf"(?<![{_NAME_CHARACTER}])({alternatives})(?![{_NAME_CHARACTER}])", re.IGNORECASE)


def _keys(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, inner in value.items():
            yield str(key)
            yield from _keys(inner)
    elif isinstance(value, list):
        for item in value:
            yield from _keys(item)


def _finding(path: str, where: str, retired: RetiredName) -> Finding:
    return Finding("RETIRED_NAME", path, f"{where} names `{retired.retired}`, a retired name; use `{retired.replacement}`")


def check_retired_names(path: str, text: str, retired_names: Mapping[str, RetiredName]) -> list[Finding]:
    """Each use of a retired name in one record's header keys, body code spans, or body prose where its name is checked
    there, naming its replacement."""
    split = split_front_matter(text)
    findings: list[Finding] = []
    if split.front_matter_text is not None:
        fields = parse_front_matter(split.front_matter_text).fields or {}
        for key in sorted(set(_keys(fields)) & retired_names.keys()):
            findings.append(_finding(path, "the header", retired_names[key]))
    body_offset = 0 if split.front_matter_text is None else split.front_matter_text.count("\n") + 2
    prose_pattern = _prose_pattern(retired_names)
    for number, line in numbered_lines_outside_fences(split.body):
        where = f"line {number + body_offset}"
        for span in _CODE_SPAN.findall(line):
            match = _SPAN_KEY.match(span)
            if match and match.group(1) in retired_names:
                findings.append(_finding(path, where, retired_names[match.group(1)]))
        if prose_pattern is not None:
            prose = _CODE_SPAN.sub(" ", line)
            for match in prose_pattern.finditer(prose):
                findings.append(_finding(path, f"{where}, in prose,", retired_names[match.group(1).lower()]))
    return findings
