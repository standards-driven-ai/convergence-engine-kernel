"""What the measures read from the repository, each its own effect: run logs, when Decisions were added, and how the
standards are used (the context tool's call logs in every worktree, and the citations in tracked files)."""

import datetime
import json
import subprocess
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.context_retrieval.files import CALL_LOG_FILE, INDEX_DIRECTORY
from convergence_engine_kernel.document_kinds import RUN_LOG_DIRECTORY
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.measures.report import AddedDecision, AskRecords, AskSummary, RunLogSummary, StandardUse
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

DECISIONS_DIRECTORY = "decisions"
ASKS_DIRECTORY = "asks"  # asks/{YYYY}/{MM}/{DD}/
ASSUMPTIONS_DIRECTORY = "assumptions"  # assumptions/{YYYY}/{MM}/
NO_LOSS = "none"
# Standards are guidelines, patterns, checklists and registries; each kind's index lists its documents without citing them.
STANDARD_HOMES = {
    "guideline": ("guidelines", "guidelines/registry.md"),
    "pattern": ("patterns", "patterns/registry.md"),
    "checklist": ("checklists", "checklists/registry.md"),
    "registry": ("registries", "registries/registry.md"),
}
CITING_SUFFIXES = frozenset({".md", ".yaml", ".yml", ".py", ".tmpl", ".toml"})


def _git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True).stdout


def run_log_summaries(root: Path) -> list[RunLogSummary]:
    summaries = []
    for path in sorted((root / RUN_LOG_DIRECTORY).glob("*.yaml")):
        try:
            document = load_yaml(path.read_text(encoding="utf-8"))
        except YAMLError:
            continue
        if not isinstance(document, dict) or not isinstance(document.get("ran_at"), datetime.datetime):
            continue
        catches = tuple(
            (str(catch.get("by", "")), str(catch.get("class", ""))) for catch in document.get("catches") or [] if isinstance(catch, dict)
        )
        ran_at = document["ran_at"] if document["ran_at"].tzinfo else document["ran_at"].replace(tzinfo=datetime.UTC)
        summaries.append(RunLogSummary(str(document.get("branch", "")), ran_at, catches))
    return summaries


def _front_matter(path: Path) -> dict[str, object]:
    text = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
    return (parse_front_matter(text).fields or {}) if text is not None else {}


def added_decisions(root: Path) -> list[AddedDecision]:
    """Each Decision, on the day it was decided (`decided_on`), and whether it is ratified now."""
    decisions = []
    for path in sorted((root / DECISIONS_DIRECTORY).glob("*/*/*.md")):  # decisions/{YYYY}/{MM}/
        fields = _front_matter(path)
        decided_on = fields.get("decided_on")
        if isinstance(decided_on, datetime.date) and isinstance(fields.get("decision_slug"), str):
            decisions.append(AddedDecision(decided_on, str(fields["decision_slug"]), "ratified" in fields))
    return decisions


def _names_a_loss(value: object) -> bool:
    return isinstance(value, list) and any(loss != NO_LOSS for loss in value)


def ask_records(root: Path) -> AskRecords:
    """Each ask, with what it is about, whether its fill names a loss, the agent's note on going ahead and the answer; and
    for each Assumption, whether its fill names a loss. A document that cannot be read as one is left out; lint reports it."""
    asks = []
    for path in sorted((root / ASKS_DIRECTORY).glob("*/*/*/*.md")):
        fields = _front_matter(path)
        asked_at, view, answered = fields.get("asked_at"), fields.get("agent_view"), fields.get("answered")
        if not isinstance(asked_at, datetime.datetime):
            continue
        cited = fields.get("cites_assumptions")
        about = tuple(str(entry.get("document_uuid")) for entry in cited if isinstance(entry, dict)) if isinstance(cited, list) else ()
        asks.append(
            AskSummary(
                asked_at if asked_at.tzinfo else asked_at.replace(tzinfo=datetime.UTC),
                about,
                _names_a_loss(fields.get("losses_if_wrong")),
                isinstance(view, dict) and view.get("would_have_gone_ahead") is True,
                str(answered["answer"]) if isinstance(answered, dict) and "answer" in answered else None,
            )
        )
    losses = tuple(
        _names_a_loss(_front_matter(path).get("losses_if_wrong")) for path in sorted((root / ASSUMPTIONS_DIRECTORY).glob("*/*/*.md"))
    )
    return AskRecords(tuple(asks), losses)


def worktree_roots(root: Path) -> list[Path]:
    return [
        Path(line[len("worktree ") :])
        for line in _git(root, "worktree", "list", "--porcelain").splitlines()
        if line.startswith("worktree ")
    ]


def loaded_paths(roots: list[Path]) -> set[str]:
    """Every path the context tool gave, in any worktree's call log."""
    given: set[str] = set()
    for root in roots:
        log = root / INDEX_DIRECTORY / CALL_LOG_FILE
        if not log.is_file():
            continue
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                given.update(str(path) for path in json.loads(line).get("paths", []))
            except ValueError, AttributeError:
                continue
    return given


def standard_uses(root: Path, given: set[str]) -> list[StandardUse]:
    tracked = [path for path in _git(root, "ls-files").splitlines() if PurePosixPath(path).suffix in CITING_SUFFIXES]
    texts = {path: (root / path).read_text(encoding="utf-8", errors="replace") for path in tracked if (root / path).is_file()}
    uses = []
    for kind, (directory, index) in STANDARD_HOMES.items():
        for path in sorted(p for p in texts if PurePosixPath(directory) in PurePosixPath(p).parents and p.endswith(".md") and p != index):
            fields = _front_matter(root / path)
            slug, uuid = fields.get(f"{kind}_slug"), fields.get(f"{kind}_uuid")
            if not isinstance(slug, str):
                continue
            cited_as = f"{kind}:{slug}"
            needles = [cited_as, *([uuid] if isinstance(uuid, str) else [])]
            cited = any(any(needle in text for needle in needles) for other, text in texts.items() if other not in (path, index))
            uses.append(StandardUse(cited_as, path, path in given, cited))
    return uses
