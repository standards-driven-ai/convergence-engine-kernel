"""Considerations: stated by a document at the folder where one exists, inferred from folder names where none does. Pure.

A consideration is a folder directly under a papers root (a folder named `working-papers` or `plans`). A document of the
kind declared `folder_document` in that folder states it: its `earlier_pass` names the pass it follows and its
`prior_work` the earlier work it starts from. A folder with no document is inferred: the folders named `name`, `name-2`,
`name-3` beside it are its passes, `name-2` following `name`. The answer says which a consideration is.
"""

import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise

PAPER_ROOT_NAMES = frozenset({"working-papers", "plans"})
PASS_NUMBER = re.compile(r"^(?P<base>.+?)-(?P<number>\d+)$")
# The fields of the folder-document kind the tool reads; its kind is found by `folder_document`, never by name.
EARLIER_PASS_FIELD = "earlier_pass"
PRIOR_WORK_FIELD = "prior_work"


@dataclass(frozen=True)
class Consideration:
    folder: str
    pass_number: int
    earlier: tuple[str, ...]
    later: tuple[str, ...]
    stated: bool = False  # True when a document in the folder states it; False when inferred from folder names
    prior: tuple[str, ...] = ()  # folders of the earlier work a stated document names in `prior_work`


@dataclass(frozen=True)
class StatedConsideration:
    """What one consideration document states: its folder, the folder of the pass it follows, and its prior work's folders."""

    folder: str
    earlier_pass: str | None
    prior: tuple[str, ...] = ()


def consideration_folder(path: str) -> str | None:
    """The consideration folder holding a file: the deepest papers root above it, then one folder more."""
    parts = path.split("/")
    for index in range(len(parts) - 2, -1, -1):
        if parts[index] in PAPER_ROOT_NAMES and index + 2 < len(parts) and parts[index + 1] not in PAPER_ROOT_NAMES:
            return "/".join(parts[: index + 2])
    return None


def _inferred_predecessors(folders: Iterable[str]) -> dict[str, str]:
    """Each folder's previous pass by name: `name-3` follows the highest lower pass beside it."""
    passes: dict[tuple[str, str], list[tuple[int, str]]] = defaultdict(list)
    for folder in folders:
        parent, _, name = folder.rpartition("/")
        match = PASS_NUMBER.match(name)
        base, number = (match.group("base"), int(match.group("number"))) if match else (name, 1)
        passes[(parent, base)].append((number, folder))
    predecessors = {}
    for group in passes.values():
        group.sort()
        for (_, earlier), (_, later) in pairwise(group):
            predecessors[later] = earlier
    return predecessors


def _chain(start: str, predecessor: dict[str, str]) -> tuple[str, ...]:
    """The passes before `start`, earliest first; a cycle stops where it would repeat."""
    seen = [start]
    current = predecessor.get(start)
    while current is not None and current not in seen:
        seen.append(current)
        current = predecessor.get(current)
    return tuple(reversed(seen[1:]))


def considerations(folders: Iterable[str], stated: Iterable[StatedConsideration] = ()) -> dict[str, Consideration]:
    """Every consideration: a stated document's passes and prior work where the folder has one, names elsewhere."""
    documents = {document.folder: document for document in stated}
    every = set(folders) | set(documents) | {document.earlier_pass for document in documents.values() if document.earlier_pass}
    inferred = _inferred_predecessors(every)
    predecessor = {folder: earlier for folder, earlier in inferred.items() if folder not in documents}
    predecessor.update({folder: document.earlier_pass for folder, document in documents.items() if document.earlier_pass})
    earlier_of = {folder: _chain(folder, predecessor) for folder in every}
    later_of: dict[str, list[str]] = defaultdict(list)
    for folder, chain in earlier_of.items():
        for earlier in chain:
            later_of[earlier].append(folder)
    found = {}
    for folder in every:
        chain = earlier_of[folder]
        document = documents.get(folder)
        found[folder] = Consideration(
            folder,
            len(chain) + 1,
            chain,
            tuple(sorted(later_of[folder], key=lambda later: (len(earlier_of[later]), later))),
            stated=document is not None,
            prior=document.prior if document else (),
        )
    return found
