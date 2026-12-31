"""What every command answers with: a set of files in tiers, each with the reason it is there, and a coverage statement.

Pure. An answer is a set, never a ranked page: nothing is cut. A document question's coverage says what each source gave
and what could not be resolved; a topic's says what was searched and what was not listed, never that it is complete.
"""

from dataclasses import dataclass, field

REASON_LIMIT = 200


@dataclass
class Member:
    path: str
    tier: str
    why: str
    section: str | None = None  # the one section that is all the work needs; None for the whole file


@dataclass
class Answer:
    heading: str
    tiers: tuple[tuple[str, str], ...]  # (tier, label), in the order shown
    members: list[Member]
    coverage: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    empty_tiers_shown: tuple[str, ...] = ()

    def in_tier(self, tier: str) -> list[Member]:
        return [member for member in self.members if member.tier == tier]

    @property
    def paths(self) -> list[str]:
        return [member.path for member in self.members]


def collect(members: list[Member], exclude: str | None = None) -> list[Member]:
    """One member per file (and section): the first tier it reached is kept, and its other reasons are joined."""
    found: dict[tuple[str, str | None], Member] = {}
    for member in members:
        if member.path == exclude:
            continue
        key = (member.path, member.section)
        if (member.path, None) in found and member.section is not None:
            key = (member.path, None)
        kept = found.get(key)
        if kept is None:
            found[key] = Member(member.path, member.tier, member.why, member.section)
        elif member.why not in kept.why and len(kept.why) < REASON_LIMIT:
            kept.why = f"{kept.why}; {member.why}"
    wholes = {path for path, section in found if section is None}
    return [member for (path, section), member in found.items() if section is None or path not in wholes]


def tier_counts(answer: Answer) -> str:
    counts = [f"{label.split(':')[0]} {len(answer.in_tier(tier))}" for tier, label in answer.tiers if answer.in_tier(tier)]
    return ", ".join(counts) or "none"
