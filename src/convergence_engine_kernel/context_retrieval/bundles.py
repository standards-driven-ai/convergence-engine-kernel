"""The normalized answer: what many subjects lead to, with each item once. Pure: no I/O.

An answer about several subjects repeats little: 100 files made by 10 Changes name those 10 Changes once each. So it is
two parts. The edges say how each subject reaches an item (and how one item reaches another, as a Change reaches the
records it covers), with the version and the relationship. The items hold each item exactly once: its ID, kind, title,
standing, version and a size estimate, and its text only where the call asked for text. A manifest is the answer without
text; `read <item…>` then gives the texts of many items in one answer.

An item is kept by its identity, a record's UUID (with the section, when only one is meant), so a rename never makes one
record two items or makes a session's delivered text look new; it is shown by its record ID (`kind:slug`), which reads
better. An item that is no record (a file, a commit) is kept and shown by its path or hash.
"""

from dataclasses import dataclass, field

CHARACTERS_PER_TOKEN = 4  # a rough English average; every size is labelled approximate
LISTED = "listed"
WHOLE = "whole"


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


def render_manifest(bundle: Bundle) -> str:
    text_characters = sum(
        item.characters or 0 for item in bundle.items.values() if item.included != LISTED and item.identity not in bundle.known
    )
    given_characters = sum(
        item.characters or 0 for item in bundle.items.values() if item.included != LISTED and item.identity in bundle.texts
    )
    grouped = grouped_edges(bundle.edges)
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
    lines = [
        f"# {bundle.heading}",
        *bundle.notes,
        "",
        f"{len(bundle.subjects)} subject(s), {len(bundle.items)} item(s), {len(bundle.edges)} edge(s) in {len(grouped)} row(s). {texts}",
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
        lines.append("| - | none | - | |")
    lines += [
        "",
        "## Items",
        "",
        "| Item | Kind | Title | Standing | Version | Includes | Size |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in bundle.items.values():
        title = item.title + (f" ({item.detail})" if item.detail else "")
        lines.append(
            f"| `{_cell(item.key)}` | {_cell(item.kind)} | {_cell(title)} | {_cell(item.standing)} | {_cell(item.version)} "
            f"| {_cell(item.included)} | {_cell(_size(item, bundle.known))} |"
        )
    lines += ["", "Coverage:", *(f"- {line}" for line in bundle.coverage)]
    if bundle.known:
        lines.append(f"- {len(bundle.known)} item(s) already delivered in this session are named by ID only, without their text.")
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


def render_bundle(bundle: Bundle) -> str:
    texts = render_texts(bundle)
    return render_manifest(bundle) + ("\n" + texts if texts else "")
