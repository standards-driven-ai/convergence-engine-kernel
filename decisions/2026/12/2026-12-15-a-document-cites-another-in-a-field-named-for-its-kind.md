---
decision_uuid: b650260b-f840-42f7-b564-26a30f73d99c
decision_slug: 2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind
title: "A document cites another in a field named for the cited kind, and no field holds a relationship generically"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-15
concerns: [vocabulary, decision-records]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de, document_title: "Each relationship a document states is a typed header field of its own", section: Decision}
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields", section: Decision}
  - {document_kind: decision, document_uuid: c20daaaf-f59e-4e03-af0f-afad49ad8acf, document_title: "Standards live in guidelines, and Decisions explain them", section: Decision}
  - {document_kind: decision, document_uuid: 35d6fff1-5bac-485c-bf4f-b581f36f7e68, document_title: "Later documents supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender", section: Decision}
  - {document_kind: decision, document_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, document_title: "A document's kind is chosen by a stated test, and a checklist is a kind of its own", section: Decision}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 2ea074a1-ef47-49e0-942d-975fc14d1f0a, document_title: "Citing a file that is not a document"}
cites_decisions:
  - {document_kind: decision, document_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, document_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
  - {document_kind: decision, document_uuid: 559cbc59-43c8-447a-92b3-f8fe5d4b7981, document_title: "Until release, foundation work may edit Decisions and kept evidence to match changed structure and names"}
---

# A document cites another in a field named for the cited kind, and no field holds a relationship generically

## Challenge Statement

`decision:2026-12-09-each-relationship-is-a-typed-header-field` ruled that every relationship a document states is a typed header field named for that relationship, and that no generic field holds one. Yet sixteen kernel kinds still declared `related_records`, a `references` field that may name a document of any kind, and it was required on a backlog item. It was the field most documents used: in the kernel alone, over two hundred documents held it (counted by `grep -l related_records` over the kernel's `backlog/`, `decisions/`, `guidelines/`, `guardrails/` and `patterns/` before the migration), nearly all on backlog items and Decisions, citing Decisions, backlog items, guidelines, patterns, guardrails and registries. One engine's own kind and two standard modules' kinds declared it too. While it stood, a reader could not follow one meaning of citation apart from another, lint could not limit what each entry names, and new kinds kept copying it from the kernel's templates.

The naming form for a new relationship field (a verb phrase and the plural of the kind it points to) was stated in that Decision and in `guideline:document-kind-standard`, but only a reviewer checked it, under `guardrail:standards-conformance`, so a declaration could break it and pass lint.

## Decision

- **No field holds a relationship generically.** `related_records` is removed from every kind, in the kernel and in every repository that pins it, and is not declared again.
- **A document cites another without changing it in `cites_{plural of the cited kind}`** (`cites_decisions`, `cites_backlog_items`, `cites_registries`), a `references` field limited by `reference_kinds` to that kind. A kind declares a `cites_` field for each kind its documents cite; one more is declared, with the first document that needs it, by the kind's declarer. The kernel's kinds declare the fields their documents and their templates' guidance cite today (`document-kinds.yaml`): a Decision cites Decisions, backlog items, guidelines, patterns and guardrails; a backlog item those and registries; a guideline and a pattern cite guidelines, their Decisions being in `governed_by`; an assumption and a waiver cite Changes; a member cites grants; a Change cites none, since it names the standards it applied in `conforms_to` (`decision:2026-12-15-a-change-names-what-asked-for-it-and-who-wrote-it`); every other kind that held `related_records` cites Decisions.
- **A backlog item cites at least one document.** A kind's `required_any_of` lists groups of fields of which a document holds at least one, beside `required_one_of`'s exactly one (`FIELDS_ALLOWED`). `engine-document new backlog --cites <UUID>` takes the place of `--related-record`: it writes each document in the `cites_` field of its kind, its kind and title copied, and refuses a document of a kind the backlog item does not cite.
- **The naming form is a data-shape pattern and lint checks it.** `pattern:relationship-field-names` states it: a new relationship field names the one kind it points to in `reference_kinds`, and is named as a verb phrase and that kind, plural for `references` and singular for `reference`; the names that predate the form are kept, listed in `registry:kept-relationship-field-names`. `RELATIONSHIP_FIELD_NAME`, blocking, refuses any other name in the kernel's, an engine's or a standard module's declaration, and reports rather than drops the declaration, so every tool still reads it.
- **`STANDARD_DECISION_FIELD` is retired.** A guideline and a pattern declare no `cites_decisions`, so a Decision named in their header outside `governed_by` is refused as an undeclared field (`FIELDS_ALLOWED`); this replaces the part of `decision:2026-12-09-each-relationship-is-a-typed-header-field` § Decision that refused a Decision in a migrated standard's `related_records`.
- **No field holds a path a document relates to.** `related_paths` is removed from every kind and template, in the kernel and in every repository that pins it: a document names a file that is not a governed document in its prose. A field for a file a document takes as input waits for an engine that needs one (`backlog:citing-a-file-that-is-not-a-document`); a guardrail's `mechanism` is unchanged.
- **A kind's plural is English, irregular forms included.** Appending `s` misnames irregular kinds, and handling them is simple, so it is done now rather than deferred. The kernel's own few lines give it (`criterion` → `criteria`, `analysis` → `analyses`, `-y` → `-ies`, a sibilant ending → `-es`), and a declaration's optional `plural` key overrides it.
- **A relationship a kind declares can be written and is read.** A declared relationship that cannot be written is an operational gap, not a second path. Every kind that declares a `cites_` field takes `--cites` when `engine-document new` creates it, and a Change can be cited, since the lookup reaches its home four folders deep. A document named by its bare UUID in a `*_uuid` field, as a grant names its member, is a link the context tool's `cited-by` follows. A field no document fills yet stays declared until a document needs it.
- **No untyped field returns.** `related_records` is not restored on any kind.
- **A document supersedes only a document of its own kind.** Whatever takes a document's place is the same kind of thing, so `supersedes`, on every kind that declares it, in the kernel and in every repository that pins it, names only the declaring kind (`reference_kinds: [{kind}]`). The declaration check refuses any other `supersedes` (`EXTENSION_DECLARATION`), which also keeps it from counting as a field with two meanings (`FIELD_COLLISION`), and lint refuses a document that names another kind in it (`REFERENCE_OBJECT`). A document of another kind that replaces one is related by `retires` or a citation. The step `record-kinds-supersede-their-own-kind` adds the limit to each declaration; no kind rises a schema version for it, since the kernel's three kinds with `supersedes` (Decision, fact, grant) already rise in this unreleased kernel, and a kind declared elsewhere keeps its version.
- **The kernel migrates every repository.** Two steps, run by `engine-migrate` when a repository moves its kernel pin: `record-kinds-with-typed-relationships` drops `related_records` and `related_paths` from each kind a declaration declares them on, and `records-with-typed-relationships` moves each entry of a document's `related_records`, in order, into the `cites_` field of its kind, merged with one already written and without an exact duplicate, drops `related_paths`, and drops a template's guidance lines for both. Each kind that declared the field when the steps were written (the kernel's sixteen, and three declared outside it) is raised one schema version, in its declaration, its template and every document of it. The rules are `artifact-types/registry.md` § The Document Header, rule 11, and § Backlog Item; `guideline:document-kind-standard` § What Every Kind Meets, 7; `pattern:relationship-field-names`.
- **A migration's touch is `migrated`.** The Change that runs a migration covers each document it rewrote with the effect `migrated`, which makes a version of the document but never makes a citation of it out of date (`registry:change-effects`; `decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text`). This was chosen over listing each document `corrected` or exempting migration commits from the declaration rule.

## Rationale

The perspective that decided this is that a citation is a relationship like any other, so the rule already ruled for every relationship applies to it: its name says what the field holds. A field named for the cited kind tells a reader, lint and the context tool which kind each entry is before it is opened, lets lint refuse an entry of another kind, and lets `trace --follow cites_decisions` follow citations of Decisions alone. "Cites" is the verb the templates already used to describe `related_records` ("records cited without changing them"), so the new names say what the old field meant, one kind at a time.

Declaring for each kind only the `cites_` fields its documents cite today keeps every declaration and template short: a field per citable kind on every kind would have added well over a hundred fields that no document uses, each stated in a template a writer must read. A field a kind's documents come to need is one line in its declaration, added with the first document, as `decision:2026-12-09-each-relationship-is-a-typed-header-field` § Consequences already expects of a new relationship. Until it is added, a document moved into a field its kind does not declare is refused by `FIELDS_ALLOWED`, so the migration loses nothing silently.

A backlog item records a gap in relation to what it concerns, which is why it was required to cite a document. Spread over several fields, that rule needs a group of which at least one is held; `required_one_of` means exactly one, which a backlog item citing a Decision and a guideline would break, so a second group key states the other rule rather than changing the meaning of the first (`decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations`).

The naming form becomes a check because a form a reviewer must remember is applied unevenly, and declarations are written in every engine and standard module. It reports a finding instead of refusing the declaration because a refused declaration stops every tool reading the documents of its kinds, which is out of proportion to a name. The names that predate the form are listed in a registry rather than renamed, since renaming them would move fields in every repository for no gain in what they say.

A migration step is a pure function of one file's text, so it cannot see which kinds a repository's documents cite, nor which kind declared a field. The steps therefore drop the field from a declaration and leave the `cites_` fields to its declarer, and they hold a frozen copy of the kinds that declared it. A kind they do not know keeps its version, because raising it would leave every document of it that did not hold the field behind a version no step could raise. The kernel's own sealed Decisions are migrated in place under `decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence`, since no release has been made.

`related_paths` goes for the same reason: a field that may hold any path says nothing of why the document names it, and the paths documents held annotated what they concern rather than what they read. A path dropped by the migration stays in git's history, and the field a document would need to cite a file it reads is named for that relationship when an engine first needs it. It is dropped by the same steps so that each kind is raised one schema version, not two.

**When to revisit:** when a kind needs to cite documents of a kind its declarer cannot list in advance; or when a declaration's `field_extensions` is read, so a repository could declare a `cites_` field on a kernel kind for its own documents.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- Kernel tools: `engine-lint` gains `RELATIONSHIP_FIELD_NAME` and the `required_any_of` rule of `FIELDS_ALLOWED`, and loses `STANDARD_DECISION_FIELD`; `engine-document new backlog` takes `--cites` in place of `--related-record`; `engine-migrate` gains the two steps. An engine, the standards repository and a workspace receive them when they move their kernel pin, and `engine-migrate` moves their documents in the same pull request.
- Every Decision, backlog item, guideline, pattern and guardrail of the kernel is raised one schema version, its citations are in `cites_` fields, and it holds no `related_paths`.
- A repository whose own kinds declared `related_records` declares the `cites_` fields its documents need after migrating, where `FIELDS_ALLOWED` names them.
- A declaration whose `supersedes` is unlimited is limited by `engine-migrate` at the pin move; a declaration that writes it as a block mapping is corrected by hand, since the declaration check names it.
- A Change declares no `cites_` field: a Change record whose `related_records` the migration moves into `cites_decisions` is refused by `FIELDS_ALLOWED`, and its Decisions move to `conforms_to` with a stated reason, or to the standards that carry them.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
