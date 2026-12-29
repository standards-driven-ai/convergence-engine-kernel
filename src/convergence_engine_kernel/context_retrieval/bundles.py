"""The normalized answer: what many subjects lead to, with each item once. Pure: no I/O.

An answer about several subjects repeats little: 100 files made by 10 Changes name those 10 Changes once each. So it is
two parts. The edges say how each subject reaches an item (and how one item reaches another, as a Change reaches the
records it covers), with the version and the relationship. The items hold each item exactly once: its ID, kind, title,
standing, version and a size estimate, and its text only where the call asked for text. A manifest is the answer without
text; `read <item…>` then gives the texts of many items in one answer.

An item is kept by its identity, a record's UUID (with the section, when only one is meant), so a rename never makes one
record two items or makes a session's delivered text look new; it is shown by its record ID (`kind:slug`), which reads
better. An item that is no record (a file, a commit) is kept and shown by its path or hash.

A commit is shown folded under its Change, one line each, never as an items row and an edge apiece. Where the answer was
asked about paths, a commit's line names only the asked paths it changed, and the Change's commits that changed none of
them are a count in its heading. With `--known <session>`, a manifest row an earlier call of that session listed unchanged
(an item, an edge, a commit's line) is left out, and the answer says how many were.
"""

import hashlib
from collections.abc import Collection
from dataclasses import dataclass, field

CHARACTERS_PER_TOKEN = 4  # a rough English average; every size is labelled approximate
LISTED = "listed"
WHOLE = "whole"
COMMIT = "commit"  # a commit item's kind, and the relationship from its Change to it
ROW_DIGEST_LENGTH = 16


@dataclass(frozen=True)
class Item:
    key: str  # how a later call names it: a record ID, a path (with ` § section`), or a commit's hash
    kind: str  # the record kind, `file`, `commit`, or `not held here`
    title: str
    path: str | None = None
    section: str | None = None  # the one section the text is, when not the whole file
    standing: str | None = None
    version: str | None = None
    characters: int | None = None  # the size of its text, when it has one here
    detail: str | None = None  # what the manifest says beside it, such as a commit's date and paths
    included: str = LISTED  # `whole`, `§ section`, or `listed`: what `--text` gives for it
    record_uuid: str | None = None  # the record's UUID, which keeps it; None for an item that is no record

    @property
    def identity(self) -> str:
        """What keeps the item once, in a bundle and in a session: its record's UUID (with its section), else its key."""
        if self.record_uuid is None:
            return self.key
        return self.record_uuid + (f" § {self.section}" if self.section else "")


@dataclass(frozen=True)
class BundleEdge:
    source: str  # a subject as given, or an item's key
    relationship: str
    target: str  # an item's key
    version: str | None = None
    note: str | None = None


@dataclass
class Bundle:
    heading: str
    subjects: list[str]
    edges: list[BundleEdge] = field(default_factory=list)
    coverage: list[str] = field(default_factory=list)
    items: dict[str, Item] = field(default_factory=dict)  # item identity -> the item
    texts: dict[str, str] = field(default_factory=dict)  # item identity -> its text, only for items whose text was asked for
    known: dict[str, str] = field(default_factory=dict)  # item identity -> where its text was delivered before
    notes: list[str] = field(default_factory=list)
    commits_changing_no_asked_path: set[str] = field(default_factory=set)  # commit keys, where the answer was asked about paths

    def add_item(self, item: Item) -> None:
        """Keep each item once; text taken whole outranks one section, which outranks a listing."""
        kept = self.items.get(item.identity)
        if kept is None or _rank(item.included) > _rank(kept.included):
            self.items[item.identity] = item

    def add_edge(self, edge: BundleEdge) -> None:
        if edge not in self.edges:
            self.edges.append(edge)

    def add_coverage(self, lines: list[str]) -> None:
        self.coverage += [line for line in lines if line not in self.coverage]


def _rank(included: str) -> int:
    return 2 if included == WHOLE else 0 if included == LISTED else 1


def tokens(characters: int) -> int:
    return max(1, round(characters / CHARACTERS_PER_TOKEN)) if characters else 0


def _cell(text: str | None) -> str:
    return (text or "").replace("|", "/").replace("\n", " ")


@dataclass(frozen=True)
class EdgeRow:
    """Edges shown as one row: every source and every target of edges that share the rest."""

    sources: tuple[str, ...]
    relationship: str
    targets: tuple[str, ...]
    version: str | None
    note: str | None


def grouped_edges(edges: list[BundleEdge]) -> list[EdgeRow]:
    """Edges that differ only in their source as one row naming every source, then rows that differ only in their target
    as one row naming every target: what keeps 100 subjects made by one Change, or one Change covering 100 records, to
    one row each. Every edge is in exactly one row."""
    by_target: dict[tuple[str, str, str | None, str | None], list[str]] = {}
    for edge in edges:
        sources = by_target.setdefault((edge.relationship, edge.target, edge.version, edge.note), [])
        if edge.source not in sources:
            sources.append(edge.source)
    rows: dict[tuple[tuple[str, ...], str, str | None, str | None], list[str]] = {}
    for (relationship, target, version, note), sources in by_target.items():
        rows.setdefault((tuple(sources), relationship, version, note), []).append(target)
    return [
        EdgeRow(sources, relationship, tuple(targets), version, note) for (sources, relationship, version, note), targets in rows.items()
    ]


def _size(item: Item, known: dict[str, str]) -> str:
    if item.identity in known:
        return f"delivered in {known[item.identity]}"
    if item.characters is None:
        return "-"
    return f"~{tokens(item.characters):,} tokens"


def _row_digest(part: str, row: str) -> str:
    return hashlib.sha256(f"{part}\x1f{row}".encode()).hexdigest()[:ROW_DIGEST_LENGTH]


def _item_row(item: Item, known: dict[str, str]) -> str:
    title = item.title + (f" ({item.detail})" if item.detail else "")
    return (
        f"| `{_cell(item.key)}` | {_cell(item.kind)} | {_cell(title)} | {_cell(item.standing)} | {_cell(item.version)} "
        f"| {_cell(item.included)} | {_cell(_size(item, known))} |"
    )


def _edge_digest(edge: BundleEdge) -> str:
    return _row_digest("edge", "\x1f".join((edge.source, edge.relationship, edge.target, edge.version or "", edge.note or "")))


@dataclass(frozen=True)
class CommitFold:
    """A Change's commits as the manifest shows them: a heading line, then one line for each commit, each line with the
    digest that tells whether a session holds it already."""

    change: str
    heading: tuple[str, str]  # (digest, text)
    lines: tuple[tuple[str, str], ...]


def commit_folds(bundle: Bundle) -> list[CommitFold]:
    """Each Change's commits, in the order the bundle reached them. A commit that changed no asked path is counted in the
    heading, not given a line."""
    by_change: dict[str, list[str]] = {}
    notes: dict[tuple[str, str], str | None] = {}
    for edge in bundle.edges:
        if edge.relationship == COMMIT:
            by_change.setdefault(edge.source, []).append(edge.target)
            notes[(edge.source, edge.target)] = edge.note
    commits = {item.key: item for item in bundle.items.values() if item.kind == COMMIT}
    folds = []
    for change, keys in by_change.items():
        aside = [key for key in keys if key in bundle.commits_changing_no_asked_path]
        heading = f"`{_cell(change)}`: {len(keys)} commit(s)"
        if aside:
            heading += f", {len(aside)} changing none of the asked paths"
        lines = []
        for key in keys:
            item = commits.get(key)
            if key in aside or item is None:
                continue
            note = notes[(change, key)]
            text = f"- `{key}` {_cell(item.title)}" + (f" ({_cell(item.detail)})" if item.detail else "")
            text += f"; named by {note}" if note else ""
            text += f"; {_size(item, bundle.known)}" if item.included != LISTED or item.identity in bundle.known else ""
            lines.append((_row_digest(COMMIT, f"{change}\x1f{text}"), text))
        folds.append(CommitFold(change, (_row_digest("commits of", heading), heading), tuple(lines)))
    return folds


def listed_rows(bundle: Bundle) -> list[str]:
    """The digest of every manifest row the bundle lists: what a session holds once it is given the manifest."""
    found = [_row_digest("item", _item_row(item, bundle.known)) for item in bundle.items.values() if item.kind != COMMIT]
    found += [_edge_digest(edge) for edge in bundle.edges if edge.relationship != COMMIT]
    for fold in commit_folds(bundle):
        found += [fold.heading[0], *(digest for digest, _ in fold.lines)]
    return found


def render_manifest(bundle: Bundle, listed_before: Collection[str] = frozenset()) -> str:
    """The manifest: edges, items, each Change's commits, and coverage. A row whose digest is in `listed_before` (rows an
    earlier call of the session listed, unchanged) is left out and counted."""
    text_characters = sum(
        item.characters or 0 for item in bundle.items.values() if item.included != LISTED and item.identity not in bundle.known
    )
    given_characters = sum(
        item.characters or 0 for item in bundle.items.values() if item.included != LISTED and item.identity in bundle.texts
    )
    shown_edges = [edge for edge in bundle.edges if edge.relationship != COMMIT]
    new_edges = [edge for edge in shown_edges if _edge_digest(edge) not in listed_before]
    grouped = grouped_edges(new_edges)
    others = [item for item in bundle.items.values() if item.kind != COMMIT]
    item_rows = [_item_row(item, bundle.known) for item in others]
    new_item_rows = [row for row in item_rows if _row_digest("item", row) not in listed_before]
    folds = commit_folds(bundle)
    commit_count = sum(1 for item in bundle.items.values() if item.kind == COMMIT)
    if not text_characters:
        texts = "The steps list every item; `read <item…>` gives the texts of those you need, in one call."
    elif given_characters >= text_characters:
        texts = f"Text the steps include: about {tokens(text_characters):,} tokens, below."
    elif given_characters:
        texts = (
            f"Text the steps include: about {tokens(text_characters):,} tokens; about {tokens(given_characters):,} of them below, "
            "the rest listed: `read <item…>` gives them, or --text gives every text."
        )
    else:
        texts = (
            f"Text the steps include: about {tokens(text_characters):,} tokens, not included: add --text, "
            "or `read <item…>` for the items you need, in one call."
        )
    counts = f"{len(bundle.subjects)} subject(s), {len(others)} item(s), {len(shown_edges)} edge(s) in {len(grouped)} row(s)"
    if commit_count:
        counts += f", {commit_count} commit(s) under {len(folds)} Change(s)"
    lines = [
        f"# {bundle.heading}",
        *bundle.notes,
        "",
        f"{counts}. {texts}",
        "",
        "## Edges",
        "",
        "| From | Relationship | To | Version |",
        "| --- | --- | --- | --- |",
    ]
    for row in grouped:
        relationship = row.relationship + (f" ({row.note})" if row.note else "")
        sources, targets = (", ".join(f"`{_cell(name)}`" for name in names) for names in (row.sources, row.targets))
        lines.append(f"| {sources} | {_cell(relationship)} | {targets} | {_cell(row.version)} |")
    if not grouped:
        lines.append("| - | none | - | |" if not shown_edges else "| - | every edge listed before | - | |")
    lines += [
        "",
        "## Items",
        "",
        "| Item | Kind | Title | Standing | Version | Includes | Size |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *new_item_rows,
    ]
    held_commit_lines = 0
    commit_lines: list[str] = []
    for fold in folds:
        new_lines = [text for digest, text in fold.lines if digest not in listed_before]
        held = len(fold.lines) - len(new_lines)
        held_commit_lines += held
        if not new_lines and fold.heading[0] in listed_before:
            continue
        commit_lines += [fold.heading[1] + (f"; {held} listed before" if held else ""), *new_lines]
    if commit_lines:
        lines += ["", "## Commits by Change", "", *commit_lines]
    lines += ["", "Coverage:", *(f"- {line}" for line in bundle.coverage)]
    if bundle.known:
        lines.append(f"- {len(bundle.known)} item(s) already delivered in this session are named by ID only, without their text.")
    held_rows = (len(item_rows) - len(new_item_rows), len(shown_edges) - len(new_edges), held_commit_lines)
    if any(held_rows):
        lines.append(
            f"- Rows this session was listed before, unchanged, are left out: {held_rows[0]} item(s), {held_rows[1]} edge(s), "
            f"{held_rows[2]} commit line(s); the rows shown still name them by key."
        )
    return "\n".join(lines) + "\n"


def render_texts(bundle: Bundle) -> str:
    """Each item's text once, in manifest order."""
    lines: list[str] = []
    for item in bundle.items.values():
        text = bundle.texts.get(item.identity)
        if text is None:
            continue
        attributes = (
            f' key="{item.key}"'
            + (f' uuid="{item.record_uuid}"' if item.record_uuid else "")
            + (f' path="{item.path}"' if item.path else "")
            + (f' section="{item.section}"' if item.section else "")
        )
        lines += [f"<context-item{attributes}>", text.rstrip(), "</context-item>", ""]
    return "\n".join(lines)


def render_bundle(bundle: Bundle, listed_before: Collection[str] = frozenset()) -> str:
    texts = render_texts(bundle)
    return render_manifest(bundle, listed_before) + ("\n" + texts if texts else "")
