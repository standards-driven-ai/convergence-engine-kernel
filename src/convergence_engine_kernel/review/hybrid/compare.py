"""Compare a hybrid run with the agentic battery (a shadow run) or with the fixes a past battery led to.

Matches are by guardrail and place: the same file, and lines within `LINE_SLACK` or the same section, or a file-level
finding on that file. Unmatched findings on either side are listed for a person to adjudicate; neither side is
assumed right.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass

LINE_SLACK = 3
_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@", re.MULTILINE)


@dataclass(frozen=True)
class Place:
    guardrail: str | None  # None matches any guardrail (a fix commit does not say which guardrail asked for it)
    path: str
    line: int | None
    section: str | None
    verdict: str
    note: str


@dataclass(frozen=True)
class Comparison:
    matched: list[tuple[Place, Place]]  # (reference, hybrid)
    reference_only: list[Place]
    hybrid_only: list[Place]


def same_place(reference: Place, hybrid: Place) -> bool:
    if reference.path != hybrid.path or (reference.guardrail is not None and reference.guardrail != hybrid.guardrail):
        return False
    if reference.line is None or hybrid.line is None:
        return True
    if reference.section and hybrid.section and reference.section == hybrid.section:
        return True
    return abs(reference.line - hybrid.line) <= LINE_SLACK


def compare(reference: Sequence[Place], hybrid: Sequence[Place]) -> Comparison:
    matched: list[tuple[Place, Place]] = []
    used: set[int] = set()
    reference_only: list[Place] = []
    for place in reference:
        hits = [index for index, candidate in enumerate(hybrid) if same_place(place, candidate)]
        if hits:
            matched += [(place, hybrid[index]) for index in hits if index not in used]
            used.update(hits)
        else:
            reference_only.append(place)
    return Comparison(matched, reference_only, [candidate for index, candidate in enumerate(hybrid) if index not in used])


def place_from_row(row: dict[str, object]) -> Place:
    """A recorded finding: {guardrail, path, line?, section?, verdict?, note?}."""
    line, section = row.get("line"), row.get("section")
    return Place(
        str(row["guardrail"]) if row.get("guardrail") is not None else None,
        str(row["path"]),
        line if isinstance(line, int) else None,
        str(section) if section else None,
        str(row.get("verdict", "")),
        str(row.get("note", "")),
    )


def hybrid_places(report_json: str, include_advisory: bool) -> list[Place]:
    return [
        Place(
            finding["guardrail"],
            finding["location"]["path"],
            finding["location"]["line"],
            finding["location"]["section"],
            finding["verdict"],
            finding["correction"],
        )
        for finding in json.loads(report_json)["findings"]
        if include_advisory or finding["verdict"] != "advisory"
    ]


def agentic_places(findings_json: str) -> list[Place]:
    """The agentic findings the battery recorded: a JSON list of {guardrail, path, line?, section?, verdict, note?}."""
    return [place_from_row(row) for row in json.loads(findings_json)]


def fix_places(fix_diff: str) -> list[Place]:
    """One place per hunk of a fix commit (`git diff -U0`), at the pre-fix line it changed."""
    places: list[Place] = []
    for block in re.split(r"^diff --git ", fix_diff, flags=re.MULTILINE)[1:]:
        path = re.search(r"^--- a/(.+)$", block, re.MULTILINE)
        if path is not None:
            places += [
                Place(None, path.group(1), int(hunk.group(1)), None, "fixed", "changed by the fix commit") for hunk in _HUNK.finditer(block)
            ]
    return places


def render(comparison: Comparison, reference_name: str) -> str:
    total = len(comparison.matched) + len(comparison.reference_only)
    caught = len({id(reference) for reference, _ in comparison.matched})
    lines = [
        f"**{reference_name} places caught by hybrid:** {caught} of {total} (by place; check each match)",
        f"**Hybrid findings with no {reference_name} counterpart:** {len(comparison.hybrid_only)} "
        "(adjudicate: a miss by the reference, or a false positive)",
        "",
        "| Kind | Guardrail | Place | Verdict | Note |",
        "| --- | --- | --- | --- | --- |",
    ]

    def row(kind: str, place: Place) -> str:
        where = f"{place.path}:{place.line}" if place.line else place.path
        return f"| {kind} | {place.guardrail or '-'} | {where} | {place.verdict} | {place.note[:120]} |"

    lines += [row("matched", hybrid) for _, hybrid in comparison.matched]
    lines += [row(f"{reference_name} only", reference) for reference in comparison.reference_only]
    lines += [row("hybrid only", hybrid) for hybrid in comparison.hybrid_only]
    return "\n".join(lines) + "\n"
