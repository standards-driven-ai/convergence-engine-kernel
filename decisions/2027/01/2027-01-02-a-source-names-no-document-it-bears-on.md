---
decision_uuid: e2edbef0-5fb1-4f46-9aa9-91857558d348
decision_slug: 2027-01-02-a-source-names-no-document-it-bears-on
title: "A source names no document it bears on, since links point one way"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [sourcing]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
revises:
  - {document_kind: decision, document_uuid: 0bfa7e9a-f571-4c60-8047-3cd5032f21c6, document_title: "A source records its form, where its information came from, and a standing that lets it fade", part: "Decision, Subjects by links"}
  - {document_kind: decision, document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, document_title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources", part: "Decision, point 2"}
---

# A source names no document it bears on, since links point one way

## Challenge Statement

`decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing` gives a source its subjects by links to existing documents, and `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources` carries that out as three fields on the source, `bears_on_decisions`, `bears_on_changes` and `bears_on_backlog_items`. A source then points at the documents that draw on it, while a fact citing the source points back, so the same relationship is held at both ends and either end can change without the other.

## Decision

1. **A source names no document it bears on.** The kind holds no field that points from a source to a Decision, a Change, a backlog item or any other document; `engine-document new source` takes no such document.
2. **A link to a source runs from the document that draws on it.** Today a fact cites the sources it was concluded from (`cited_sources`); whether a Decision, a Change or a backlog item also cites a source directly, or only through a fact, is not ruled here.
3. **A source saved with such a field loses it** when the kind's version rises: `engine-migrate` removes the fields from the header and leaves the text after it as received.

The rule in full: `artifact-types/registry.md` § Source.

## Rationale

Links between documents run one way so that a relationship is stated once and cannot drift between two files that each hold half of it; `decision:2026-11-26-later-documents-relate-to-earlier-ones` rules this for relationship fields, and this Decision applies the same principle to a source. A source is saved as received and sealed once merged, so it cannot keep up with the documents that later draw on it; the document that draws on a source is written with it in view and can say exactly how it is relevant.

**When to revisit:** when the maintainer rules whether Decisions, Changes and backlog items cite sources directly, or when the context tool needs to find the documents a source bears on and the reverse lookup proves too slow.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- The source kind drops its three subject fields and rises to version 2, with the migration step `sources-name-no-subject`; `engine-document new source` loses `--bears-on`.
- The kernel's one source, the assumption-link measurement, loses its two subject fields; it stays linked through the fact that cites it, which the assumptions Decision cites.
- Finding the documents that draw on a source means reading their citations, not the source.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
