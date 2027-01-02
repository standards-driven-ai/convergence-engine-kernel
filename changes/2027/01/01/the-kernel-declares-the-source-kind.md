---
change_uuid: 01a2d30f-ccb8-718f-946f-ba1fb07b9f4a
change_slug: the-kernel-declares-the-source-kind
title: "The kernel declares the source kind, and a fact cites only sources"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing, repository-structure]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: 2b43eab0-b744-4c5e-a88b-e4f7603c0a9b, effect: altered}, {document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, effect: altered}, {document_uuid: 4a6067ca-02e7-428e-b5c2-438429cfc8c2, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T02:03:14.082000Z"}
---

# The kernel declares the source kind, and a fact cites only sources

## Change

Adds `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources` and the kind it backs. `document-kinds.yaml` declares `source`: sealed, time-ordered, at `sources/{YYYY}/{MM}/{DD}/{words}.md`, with `scope`, `source_form` (required, from the new `registry:source-forms`, the eight starter forms), `source` (required text: where the information came from), and the documents it is about in `bears_on_decisions`, `bears_on_changes` and `bears_on_backlog_items`; no section, since after its title it holds what was received. Its template is `templates/documents/source.template.md`, and `artifact-types/registry.md` gains § Source, a row in § Kinds and the kind among the records.

- **The tool.** `engine-document new source --slug … --title … --form … --source … --content-file PATH [--bears-on UUID]` writes the file's text after the title as it is, and refuses an unknown form, an empty or broken `--source`, empty content, content that is not UTF-8 text, and a document it would bear on of a kind it has no field for, a fact among them.
- **The check.** `SOURCE_UNEDITED` (`lint/source_checks.py`) reports a committed source whose text after the header differs from the commit that first added it; the header, which the tools migrate, is not compared, and an uncommitted source is not yet saved.
- **Facts.** `cited_sources` is limited to sources, meeting the consequence `decision:2026-12-08-a-fact-is-concluded-from-sources-and-kept-apart-from-them` named; `engine-document new fact` refuses a document of any other kind, and `registry:kept-relationship-field-names` and § Fact say so. No document but a fact uses the field.
- **The fact kind rises to 5**, since narrowing `cited_sources` refuses facts that were valid before (`guideline:shapes-and-migrations` § Changing a Shape, 3). The step `facts-cite-only-sources` raises a fact citing only sources and refuses one citing any other kind, naming each document to save as a source first.
- **Governed.** `facts/` and `sources/` are governed directories in this repository's lint configuration and in a new engine's.
- **Open.** `backlog:source-documents` records what is built and keeps open the standing and fading, the privacy gate, a template per form, the ninth form and workspace topics.

Tests (`tests/test_sources.py`): the kind's declaration and the eight forms; a source of each form created and lint-clean; the received text written as given; `bears_on_decisions` written; a missing or unknown form, a missing or two-line `source`, empty content, a fact to bear on, and non-text content refused by the tool; lint reporting a source without `source`, with an unknown form, with `cites_facts`, or naming a fact as what it bears on; `SOURCE_UNEDITED` reporting an edit after the saving commit, committed or not, and passing an unedited source, a header change and an uncommitted source; a fact citing a source passing, and one citing a Decision refused by the tool and reported by lint. `tests/test_facts.py`, `tests/test_documents.py` and `tests/test_utc_dates.py` now cite a saved source. `tests/test_migration_steps.py` covers the step: its fixtures, a fact citing a Decision or a guideline refused, and a fact at another version, a document of another kind and an unreadable header left alone.

## Rationale

The maintainer ruled that the kernel's `source` kind is built in this work, with the measurement written into a Change moved into a source and its conclusions into a fact that cites it, since `decision:2026-12-08-a-fact-is-concluded-from-sources-and-kept-apart-from-them` declares a fact distinct from a source that the kernel had not declared. The build carries out that Decision and `decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing` as far as they settle the kind, and leaves each unsettled choice open in the backlog item rather than inventing it; a sealed kind stores no standing (`artifact-types/registry.md` § The Document Header, rule 7), so the kind is whole without one. The kind is declared as `guideline:document-kind-standard` requires, its relationship fields named by `pattern:relationship-field-names`, and the Decision follows `guideline:writing-documents` § Decisions.

## Consequences

Evidence a session gathers has a home of its own, kept as saved, and a fact answers to sources alone. A source a tool fetches is still saved by hand through `--content-file`; the fetching command and the rest of the design wait on `backlog:source-documents`.
