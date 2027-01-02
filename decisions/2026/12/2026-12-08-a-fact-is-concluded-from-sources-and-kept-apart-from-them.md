---
decision_uuid: 5e81eaa2-4426-47e3-ad72-618b3b76317f
decision_slug: 2026-12-08-a-fact-is-concluded-from-sources-and-kept-apart-from-them
title: "A fact is concluded from sources, kept apart from them, and rechecked"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [sourcing, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T00:03:36Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 0bfa7e9a-f571-4c60-8047-3cd5032f21c6, document_title: "A source records its form, where its information came from, and a standing that lets it fade"}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: ae939c9a-79db-4bda-b0b5-c20fe3c17b43, document_title: "The context tool shows a fact that is due for its recheck"}
---

# A fact is concluded from sources, kept apart from them, and rechecked

## Challenge Statement

Agents look up the same stable facts about the outside world again and again: what a product supports, what a platform allows, how a standard defines a term. A fact found once should be kept, so that the next session reads it rather than repeating the research, and it should say when it may have changed, because a stale outside fact used as if it were current is the failure that keeping it was meant to prevent. Two things were being held in one place. A source is what a tool saved as it was received, a page, a document, a statement, and is never edited afterwards, so that a later reader can see what was actually read. A fact is what an agent concluded from one or more sources and wrote down to be used: it is kept current, and when it changes, the document that says it changes. Kept together, either the sources get edited to keep facts current, losing what was received, or facts become a chain of received items that no reader can use without re-deriving the conclusion. Nothing in the kernel held a concluded fact, and the existing entries of this kind sat in an engine-specific type that no other engine could use.

## Decision

1. **The kernel declares a `fact` kind**, distinct from `source`. A fact is one stable fact, or a few that change together, that an agent concluded and wrote, stated so it can be used without opening its sources. A source is what a tool saved as received. A fact cites the sources it was concluded from; a source never cites a fact.
2. **Every fact cites its sources** in `cited_sources` (required), and says in its Basis section how it was concluded from them. A statement about the outside world in it follows `guideline:sourcing-and-citation`.
3. **Every fact names a recheck point**: `recheck_on`, the day after which it is due to be rechecked, `recheck_when`, the event that would change it, or both. Whether a fact is due is computed when it is read, never stored, so no stored value can disagree with the date and no lint result depends on today's date.
4. **A changed fact is a new fact that supersedes the old one** (`supersedes`), so what was relied on before stays readable; a correction that does not change the fact edits it in place.
5. **Any repository may hold facts**, at `facts/{slug}.md`, a module's at that home inside the module. The fields, home and template: `artifact-types/registry.md` § Fact; `templates/documents/fact.template.md`; `engine-document new fact`.

## Rationale

The two kinds change for different reasons and are read for different purposes. A source changes never: it is the evidence, and its value is that it holds what was received. A fact changes whenever the world it describes changes: its value is that it is current and usable without re-reading the evidence. Giving each its own kind lets each keep its own rule, never edited for one and kept current for the other, and lets the context tool give a session the fact it needs without the sources behind it, while still naming them. Requiring the citation keeps a fact answerable to evidence; requiring a recheck point keeps it from outliving its truth. Computing whether a fact is due, rather than storing a status, follows the kernel's rule that what can be derived is not stored.

Folding facts into sources would have kept one kind fewer, but would have made a fact kept current into a chain of superseding sources, each re-deriving the conclusion, and would have mixed what was received with what was concluded in one store. The name `fact` says what the document holds; a name such as `digest` describes how it was made, and `knowledge` names a field of study rather than one document.

**When to revisit:** when facts are found to need a typed subject or topic to be found, when a fact proves to need fields that only a source has, or when the recheck point proves too coarse for facts that change on a schedule.

## Options Considered

### A `fact` kind beside `source`, citing its sources, with a recheck point (chosen)

**Advantages**

- What was received and what was concluded each keep their own rule: a source is never edited, a fact is kept current.
- A session reads a fact without re-deriving it from its sources, and the citation still leads back to the evidence.
- The recheck point makes staleness visible, and computing it keeps lint independent of the day it runs.
- One kernel kind serves every engine and workspace, so no engine keeps its own copy of the type.

**Disadvantages**

- One more kernel kind, home and template; a session must know to look in `facts/` as well as in sources.
- Until the `source` kind is built, `cited_sources` cannot be limited to sources, and a fact may cite any document.

### Fold facts into `source`, as sources of a research-report or statement form with a recheck point

**Advantages**

- No new kind; every existing entry has a home in an already-ruled kind.

**Disadvantages**

- A fact kept current becomes a chain of superseding sources, and the store of what was received then also holds what was concluded.
- The rule that a source is never edited and the need to keep a fact current pull against each other inside one kind.

### The same separate kind, named `digest`

**Advantages**

- The name says the content was worked over from its sources.

**Disadvantages**

- It names how the document was made rather than what it holds, and is a less familiar word for what a reader is looking for.

### Drop the idea

**Advantages**

- Nothing to build or maintain.

**Disadvantages**

- Facts are researched again in every session, and stale outside facts go unnoticed, the failure the type existed to prevent.

## Consequences

- `fact` is a kernel kind (`document-kinds.yaml`), created with `engine-document new fact`, with its template and its section in `artifact-types/registry.md`.
- When the `source` kind is built, `cited_sources` is limited to sources and documents of the forms the source Decision names.
- Showing a fact that is due for its recheck is held in `backlog:fact-recheck-in-context`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
