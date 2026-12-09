"""Query words, and their regular inflections for the last tier of a topic set. Pure.

Stop words are dropped from a query, never from the index, so an ID that holds one still matches. Inflections are a
separate tier added after ranking: ranked inside the search, stems lowered recall on topics.
"""

import re

WORD = re.compile(r"[\w\-]+")
# fmt: off
STOP_WORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from", "has", "have", "how", "i", "if",
    "in", "into", "is", "it", "its", "of", "on", "or", "per", "should", "so", "that", "the", "their", "them", "then",
    "there", "these", "this", "those", "to", "was", "what", "when", "where", "which", "who", "why", "will", "with", "within",
    "without", "about", "across", "between", "via", "using",
})
# fmt: on
MINIMUM_STEM = 3


def query_words(query: str) -> list[str]:
    return list(dict.fromkeys(word for word in WORD.findall(query.lower()) if word not in STOP_WORDS and len(word) > 1))


def inflections(word: str) -> set[str]:
    """The word's regular inflections: plurals, -ing and -ed forms, and the base they share."""
    found = {word}
    for suffix, replacement in (("ies", "y"), ("es", ""), ("s", ""), ("ing", ""), ("ing", "e"), ("ed", ""), ("ed", "e")):
        if word.endswith(suffix) and len(word) - len(suffix) >= MINIMUM_STEM:
            found.add(word[: -len(suffix)] + replacement)
    base = min(found, key=len)
    found |= {base + "s", base + "es", base + "ing", base + "ed"}
    if base.endswith("e"):
        found |= {base[:-1] + "ing", base + "d"}
    if base.endswith("y"):
        found.add(base[:-1] + "ies")
    return {form for form in found if len(form) >= MINIMUM_STEM}


def stem_variants(words: list[str]) -> list[str]:
    """Every inflection of the words that is not itself a query word."""
    return sorted({form for word in words if "-" not in word for form in inflections(word)} - set(words))
