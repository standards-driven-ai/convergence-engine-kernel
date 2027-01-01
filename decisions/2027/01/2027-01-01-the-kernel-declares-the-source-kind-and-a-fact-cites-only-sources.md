---
decision_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c
decision_slug: 2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources
title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-01
concerns: [sourcing, repository-structure]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:42:37Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: 0bfa7e9a-f571-4c60-8047-3cd5032f21c6, document_title: "A source records its form, where its information came from, and a standing that lets it fade"}
  - {document_kind: decision, document_uuid: 5e81eaa2-4426-47e3-ad72-618b3b76317f, document_title: "A fact is concluded from sources, kept apart from them, and rechecked"}
---

# The kernel declares the source kind, never edited once saved, and a fact cites only sources

## Challenge Statement

`decision:2026-12-08-a-fact-is-concluded-from-sources-and-kept-apart-from-them` declares a `fact` "distinct from `source`": a source is what a tool saved as received and is never edited, and a fact cites the sources it was concluded from. `decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing` rules what a source records. Neither kind of document existed in any repository, though: no repository declared a `source` kind, so a fact's `cited_sources` could name any document, and evidence gathered for a Change had no home but the Change itself, where a measurement's method, runs and numbers sat beside the account of what changed.

## Decision

1. **The kernel declares `source`**, a sealed kind with a time-ordered UUID, held in any repository at `sources/{YYYY}/{MM}/{DD}/{words}.md`, created with `engine-document new source`, which writes what was received after its title as it is. Its fields, home and rules: `artifact-types/registry.md` § Source.
2. **It records what the two earlier Decisions rule** as far as they settle it: one `source_form` from the starter list of eight in `registry:source-forms`, a required `source` saying where its information came from, and the documents it is about in typed relationship fields.
3. **A source is never edited once saved.** Its text after the header must equal the text of the commit that first added it (`SOURCE_UNEDITED`); what was received later is a new source.
4. **A fact cites only sources**, in `cited_sources`, and a source cites no fact: no source field may name one.
5. **The rest of the design stays open** in `backlog:source-documents`: the standing and fading from usual context, the privacy gate, a template per form, the form for a test result, and the topics a workspace owns.
6. **The measurement held in `change:an-assumptions-files-come-from-its-commits-and-it-names-its-gap` becomes a source**, with what it shows in a fact citing it, and the Decision that rested on it cites the fact.

## Rationale

The two earlier Decisions already chose the kinds and what a source records; this one carries them out in the kernel, where every repository reads the kinds, and builds only what they settle. Checking the received text against the commit that saved it enforces "never edited" from the history that already exists, with no digest to keep and none an editor could rewrite along with the text; the header is left out because the tools migrate it with its kind. The field keeps the name `source` the 2026-12-04 Decision gives it: no kernel kind declares another field of that name, and the one engine that uses it holds the same meaning in text, so the rule that a field keeps one type everywhere holds. Limiting `cited_sources` to sources is the consequence the 2026-12-08 Decision named for the day the kind was built. A measurement written into a Change mixes what was found with what was done, and a Decision citing it leans on a section of a record about something else; moved into a source and a fact, the evidence stays as it was written and its conclusions are cited where they are used.

**When to revisit:** when a received item cannot be held as Markdown text, such as a binary file; when lint's checks of prose (citations, terms, links) report on received text, which cannot be edited to satisfy them; or when the open parts of `backlog:source-documents` are ruled.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `source` is a kernel kind, with its template, `registry:source-forms`, `engine-document new source` and `SOURCE_UNEDITED`; `facts/` and `sources/` are governed directories here and in a new engine's lint configuration.
- `cited_sources` names sources only; `engine-document new fact` refuses any other document.
- The Decision that cited the measurement as a section of that Change cites the fact instead, as a correction.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
