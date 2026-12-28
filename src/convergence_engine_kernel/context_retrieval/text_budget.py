"""How much text one `gather` call returns for a recipe whose set is decided (`guideline:finding-context` § Asking About
Many Subjects at Once).

A decided set returns its texts in the same call, within a budget of estimated tokens: every text when they fit, else
the texts of the first tiers that fit, whole tiers in step order, and the rest listed for `read`. The budget is the
group's setting `advanced.context_text_budget_tokens`, read through the group's configuration; an exploratory set, or a
call with `--text` or `--manifest`, never reads it.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.context_retrieval.bundles import tokens
from convergence_engine_kernel.group_configuration.reading import read_group_settings

BUDGET_KEY = "advanced.context_text_budget_tokens"


@dataclass(frozen=True)
class TextBudget:
    tokens: int
    defined_in: str  # where the value was set: the registry's default, or the group's file
    unresolved: str | None = None  # why the group's settings could not be read, so the default applies


@dataclass(frozen=True)
class TiersGiven:
    """Which tiers' texts fit the budget, and what the whole set and the part given cost."""

    tiers: frozenset[int]
    tiers_total: int
    texts_tokens: int  # every text the steps take, estimated
    given_tokens: int  # the texts given, estimated


def read_text_budget(root: Path) -> TextBudget:
    """The group's budget for a decided set; the registry's default where the group's settings cannot be read."""
    settings = read_group_settings(root)
    resolved = settings.configuration.setting(BUDGET_KEY)
    return TextBudget(int(resolved.value), resolved.defined_in, settings.unresolved)


def tiers_within(characters_by_tier: Mapping[int, int], budget_tokens: int) -> TiersGiven:
    """The tiers given, lowest first, while their texts together stay within the budget; the first tier that does not
    fit, and every tier after it, is listed instead. Pure."""
    given: set[int] = set()
    used = 0
    for tier in sorted(characters_by_tier):
        if tokens(used + characters_by_tier[tier]) > budget_tokens:
            break
        used += characters_by_tier[tier]
        given.add(tier)
    total = sum(characters_by_tier.values())
    return TiersGiven(frozenset(given), len(characters_by_tier), tokens(total), tokens(used))
