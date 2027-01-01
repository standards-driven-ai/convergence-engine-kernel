---
decision_uuid: 4d7229b9-2472-443f-993e-95e54033cedc
decision_slug: 2026-11-25-document-header-and-identity-fields
title: "Every document carries its own kind's identity fields"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [decision-records, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 23e42655-b1ef-4393-b86f-00c5767d0016, document_title: "Living documents store a status named for its vocabulary; a sealed record's standing is computed"}
  - {document_kind: decision, document_uuid: 35d6fff1-5bac-485c-bf4f-b581f36f7e68, document_title: "Later documents supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender"}
  - {document_kind: decision, document_uuid: f6d405ed-53de-48f2-a8bc-d4b7b172ec33, document_title: "A Decision's slug is its date and words, and it is filed by scope, year and month"}
---

# Every document carries its own kind's identity fields

## Challenge Statement

Every engine writes documents, and documents travel: between repositories, into an index, and later into events, a store or an interface. A data field's name is not cheap to change once it has spread. A field in one table with little data behind it migrates easily, but a field held in many repositories, indexes and stores, with large volumes behind it, may cost a migration in each of them; and a poorly chosen name is often lived with for years, because the dollar cost of a rename is easy to see while the cost of everyone working around a misleading name is not. Without a rule, headers drift: one generic `id` field holding `kind:slug` identifies every document, generic keys (`id`, `kind`, `status`, `source`, `by`) change meaning from file to file, and one name holds values of different types, such as `scope` as a string on a Decision and a mapping on a grant, or `at` as a time in one place, a URL in another and a location in a third. Dates carry no common suffix, and actor fields name a role rather than a member. Six engines are generated from the kernel, so whatever header the kernel defines is copied into all of them, and nothing has been released yet: this is the cheapest moment the header will ever have for a change.

## Decision

The document header is defined once in the kernel and checked by `engine-lint`. Its rules for usual work are in `artifact-types/registry.md` § The Document Header; in summary:

**Identity**

- Every kind has `{kind}_uuid`, the first key, then `{kind}_slug` when prose cites the kind by name, then `title`. The slug holds the bare value; prose cites it as `kind:slug`.
- The UUID's version follows the kind's identity class, declared with the kind:
  - **standing** (version 4): engines, parties, and every document that stands as itself (Decisions, backlog items, registries, standards, packages, grants, members);
  - **time-ordered** (version 7): only documents sorted, filtered or searched by time (events, run logs, Changes, occurrences);
  - **slug-only**: a document embedded in another and identified by its slug alone;
  - **singleton**: one per repository, with neither slug nor UUID (a configuration file).
- Only the kernel's tooling mints a UUID (`engine-document`, `engine-scaffold`). Nobody, person or agent, types one.
- `title` is written once, in the front matter, and equals the document's single H1. Lint checks this only for documents the change touches. A document of shape `event` (a procedure run, a run log) is a YAML file with no H1 and carries no `title`.
- An engine carries `engine_uuid`, `engine_slug` and `engine_name` in `engine.yaml`.

**Field names**

- A field keeps one name everywhere it travels (files, the index, tools, any later store or interface), and the name says what its value is (`decision_slug`, `member_uuid`, never a bare `id`). Two fields share a name only when they hold the same kind of value, and a field keeps one type everywhere (`FIELD_COLLISION`).
- Every field is on its kind's allow-list. A new field is named once, when it is added to its kind.
- A date field ends in `_on` and a time field in `_at`; nothing else uses those suffixes (`DATE_FIELD_SUFFIX`).
- Every date and time is in UTC, wherever its writer is: a time is ISO 8601 ending `Z`, and a date is the UTC date (`TIME_IN_UTC`; the rule for usual work: `guideline:writing-documents` § Every Document).
- An actor field names the member: a `ratified` mark, or `…_by_member_uuid`. An agent is never a member; where an agent acted, the field is `…_by_agent_name`.
- Claude Code's own files (`CLAUDE.md`, `CLAUDE.local.md`, anything under `.claude/`) keep Claude Code's formats; no field rule applies to them.

**References**

- A field named for one kind (ending `_slug`, `_slugs`, `_uuid` or `_uuids`, or declared one-kind by its kind) holds that kind's bare value, never `kind:value`.
- A field that may cite several kinds holds reference objects `{document_kind, document_uuid, document_title}`, with at most one of `section` (one heading of the cited document) or `part` (free text naming the part, where no heading does). A kind may declare extra keys on its reference objects. `document_title` is copied from the cited document; lint checks it against any document it can resolve (`REFERENCE_TITLE`).
- A line of text, as opposed to a front-matter field, keeps the cited prose form `kind:slug`, as prose does.

Status, relationships and slugs are decided separately: `decision:2026-11-26-status-fields-are-named-per-vocabulary`, `decision:2026-11-26-later-documents-relate-to-earlier-ones`, `decision:2026-11-26-decision-slugs-are-a-date-and-words`.

## Rationale

The perspective that decided this header is that a data field's name is part of the data. Within a system, a kind of data should carry the same name wherever it appears: in the variables of clients and services, in every database whether relational or not, in a warehouse, and over every interface, with the same type of value behind it. A system named that way is far easier to reason about, and when an organization pulls many systems together, it is clear what each column holds. Names could arguably be global across systems, but that needs a cooperation not everyone will give, and the engines do not force a naming scheme on others: a group keeps the freedom to choose. Within the engines, though, one name per field is held strictly, because the alternative is paid for at every boundary a document crosses and at every rename that follows.

Every rule in the header follows from that perspective. A field named for what it holds (`decision_uuid`, `member_uuid`) tells a reader, a query or a migration which kind of value it is at a glance, without a glossary, so the name travels unchanged into an index, an event or a store; a bare `id` passes "one name" only by hiding which kind a value is, which is why the generic key loses even though it is the cheapest change. Storing the bare value under a name that states the kind gives one rule for slug kinds and UUID kinds alike, where storing `kind:value` would need a second rule and a suffix the naming rules do not allow. Where a field must cite several kinds, a reference object does what a record reference does in code: one field says which document, another says what kind of document it is, so a lookup knows where to look. A field named for one kind holding that kind's name beside every value would be redundant, and a `kind:value` string asks every reader to parse it. `document_title` is added because a reviewer can then see which document is meant without opening it; lint keeps it honest. Writing every date and time in UTC follows from the same perspective applied to values: one time means one moment wherever it travels, so two documents compare by their text, a file named by its time sorts beside others written elsewhere, and a date never shifts by a day between a member in one zone and a session in another. The `_on` and `_at` suffixes make a value's type readable from its name, and read the way the code is meant to read, as natural language; a plain `date` would win only if it were clearly better for agents, and nothing showed it is. The allow-list and `FIELD_COLLISION` stop unreviewed fields and second meanings, which is where names drift.

Identity follows the same logic. The UUID comes first because it survives a slug rename and because time-ordered and embedded kinds may have no slug, so "UUID first" covers every kind and "slug first" does not. UUIDs, rather than slugs or counters, keep documents unique when workspaces or tenants merge. Version 4 is the default because nothing reads the order of a standing identity and version 4 reveals nothing about when it was made; version 7 is kept for the documents whose use is sorting, filtering or searching by time. Kinds cited in prose keep a slug beside the UUID, because a person reads a slug and nobody reads a UUID. Minting only in code addresses a real risk: not a collision, which UUIDs make negligible, but an agent reusing a UUID it has seen or inventing a plausible one, either of which would silently join two documents or point a reference nowhere. `title` stays in the front matter: tools read a front-matter field more easily than an H1, titles are written once and rarely change, so drift between the two is a small risk, and a check limited to the documents a change touches holds them equal without lengthening runs. Where it does not serve that reason it is dropped: an event is a YAML file with no H1 to match, nothing displays it by name, and its file name already says what it is (its time and procedure or branch), so an event carries no `title`. Claude Code's own files are left alone because the field rules apply to what the engines create, not to formats another tool owns.

The change is made fully and at once. Moving from a generic identifier to per-kind fields while planning UUIDs, and then switching to UUIDs later, would migrate every document twice; doing both now, before release, migrates once and leaves the header consistent in every engine.

**When to revisit:** if agents paste bare slugs into prose where a `kind:slug` citation belongs often enough to matter (then consider storing the cited form); if `document_title` is not enough to tell referenced documents apart.

## Options Considered

### Per-kind identity fields with bare values, one name per field (chosen)

`decision_uuid`, `decision_slug: …`; each field name states its value's kind and type, and a field citing several kinds holds reference objects.

**Advantages**

- Every field name states its value domain, so a reader, a query and a migration tell values apart by name, in a file, the index or any later store.
- One storage rule for slug kinds and UUID kinds: kind in the name, bare value.
- A field keeps its name across every boundary, so no mapping is needed between files, the index and a future store, and no rename has to be carried through them later.
- Reference objects say which document and what kind of document, as a record reference does in code, and their copied title lets a reviewer see the target without opening it.
- Made fully now, before release, it is one migration rather than two.

**Disadvantages**

- More names to learn: two identity fields per kind instead of one.
- A stored slug is not itself a citation, so an agent may paste it bare into prose. No check catches that yet.

### Per-kind fields holding `kind:value`

`decision_id: decision:…`.

**Advantages**

- A value pastes into prose as a citation unchanged.

**Disadvantages**

- Two storage rules: slug kinds would store the full handle while UUID kinds store a bare UUID.
- `_id` is not on the naming rules' list of identifier suffixes, so the field name no longer says whether the value is a slug or a UUID.
- The kind is stated twice, in the field's name and in its value.

### One generic key for every document

`record_id: decision:…`, or a bare `id`.

**Advantages**

- One key to learn; the cheapest change.

**Disadvantages**

- The name does not say which kind of document it identifies; a column of every kind under one name says nothing of what it holds, which is exactly what makes data hard to combine across systems.
- A bare `id` is the short, unqualified name the field-name rule exists to rule out.

### Names local to each file or store, with mappings

**Advantages**

- Each place picks its most natural word.

**Disadvantages**

- Every boundary needs a mapping, and renames drift across them; the cost grows with every repository, index and store the field reaches.

### Slug as the first key

**Advantages**

- The handle a person reads comes first.

**Disadvantages**

- Kinds with no slug (time-ordered, embedded) need a second rule.
- A slug can in principle be renamed; the UUID never changes, so it is the steadier first key.

### Version 7 UUIDs for every document

**Advantages**

- Every identifier sorts by creation time.

**Disadvantages**

- A standing identity, such as a member or an engine, would reveal when it was made, and nothing reads the order of standing identities.

### Every date and time in UTC (chosen)

A time is ISO 8601 ending `Z`; a date is the UTC date; a time stated elsewhere is converted before it is written.

**Advantages**

- A time means one moment wherever it is read, so documents, file names and indexes compare and sort by their text alone.
- A date never moves by a day between members and sessions in different zones, so a mark's `ratified_on` and a slug's date agree however the document was made.
- Lint can check it with no knowledge of where anyone was.

**Disadvantages**

- A member reading a time converts it to their own zone, and a date near midnight may be the day after or before their own.

### Each time in its writer's own offset

A time carries the offset of the place it was written, as the first marks did.

**Advantages**

- A member reads the time as their own clock showed it.

**Disadvantages**

- The same moment is written several ways, so times compare only after parsing, and a date derived from a time depends on who wrote it.
- The offset reveals where the writer was, which a document has no need to hold.

### An event keeps `title`

Every kind keeps `title`; a run's title is written from its procedure and start.

**Advantages**

- One header rule for every kind, with no exception.

**Disadvantages**

- The field is written on every run, and nothing reads it, displays it or matches it against a heading, so it no longer serves the reason `title` is kept.

### No `title` field; the H1 alone

**Advantages**

- The title is written once, in one place, so the two cannot disagree.

**Disadvantages**

- Tools read a front-matter field more easily than they find and parse an H1, and an index or interface would have to parse every body to list titles.

### Generate UUIDs in the session's model

**Advantages**

- No tool call is needed to create a document.

**Disadvantages**

- An agent may reuse a UUID it has seen or invent a plausible one, which would silently join two documents or leave a reference pointing nowhere.

## Consequences

- Every generated engine starts on this header.
- `engine-lint` refuses a UUID of the wrong version for its kind, a header out of order, a field off the allow-list, a field whose type differs from its type elsewhere, a date or time field without its suffix, a `kind:` prefix in a one-kind field, a malformed reference object, and a title that differs from its H1.
- Every date and time field carries its suffix; a field that holds a URL or a location within evidence is named for it; `scope` keeps its one meaning on Decisions and backlog items, and other kinds name what they hold (`applies_within`, `runs_in`, `surfaces`); where a ruling was made is part of the `ratified` mark; and actor fields name the member, or the agent with `…_by_agent_name`.
- The tools write every time in UTC, and a mark's `ratified_on` is its `stated_at`'s UTC date.
- Python is 3.14, where `uuid.uuid7()` is in the standard library, so no hand-written UUID function is needed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
