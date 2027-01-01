---
decision_uuid: 0bfa7e9a-f571-4c60-8047-3cd5032f21c6
decision_slug: 2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing
title: "A source records its form, where its information came from, and a standing that lets it fade"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-04
concerns: [sourcing, privacy]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, document_title: "Source documents: a form, a source field, a template per form, and research management"}
---

# A source records its form, where its information came from, and a standing that lets it fade

## Challenge Statement

Sources (research reports, captures, statements, received documents) pile up in workspaces with uneven metadata. The context tool cannot pull them by what they are, information a source should carry goes missing, and agents cannot work with sources reliably. Sources also record where research stands, so research already done is redone when a source cannot be found. And a thought captured in a source and later discarded can resurface in context as if it were guidance. The design is held in `backlog:source-documents`, which is the work, not the ruling.

## Decision

- **Form.** Every source has one `source_form`, from a starter list; a source that fits no form signals a form to consider adding.
- **A template per form**, with the variation each form allows.
- **A required `source` field** on every source: where its information came from (a URL or a section of a page at a time, something physical, a member's statement at a time, and so on).
- **Subjects by links** to existing documents, plus optional topics from a list each workspace owns, in flat fields.
- **Standing.** Sources fade from usual context requests unless relevant, and each carries a standing that says how far it may be relied on.
- **Privacy.** Private information in a source stays private, under the rule the proposal set.
- **Timing.** Built before launch, in parallel with the engine buildouts once the foundation merges.

## Rationale

Sources represent information as it was come across at some point in time. They may be drawn from, but they do not lead the work; the standards drive the work. Every part of the ruling serves that view. A form and a template per form make a source's information complete and let agents work with sources reliably, and they let the context tool pull sources by what they are, which is why the work began. The `source` field says where the information came from, which is what lets a later reader overturn a source when better information appears (later research, new market research, or a member arriving at a new perspective), and what lets work cite research already done instead of repeating it. A standing, and fading from usual context, keep old material available without letting it lead: a discarded thought does not return as a ghost in context to haunt later work. Free-form descriptors would avoid relabelling existing sources, but would leave every one of these problems in place.

Building it before launch matters because the context tool depends on it, and building it in parallel with the engines, once the foundation merges, keeps it from holding the engines back.

**When to revisit:** when the source kind is built and a form or field proves wrong; when one-off sources that should have no form are identified.

## Options Considered

### Forms, templates, a source field and a standing (chosen)

**Advantages**

- A template per form keeps a source's information from going missing unnecessarily, and lets agents work with sources reliably.
- The context tool can pull sources by form and subject, as needed.
- The `source` field lets a source be overturned when later research, new market research or a member's changed perspective supersedes it.
- Research already done can be found and cited rather than repeated.
- A standing and fading from usual context keep discarded material from leading the work.
- A source that fits no form signals a gap in the list rather than being forced into a wrong form.

**Disadvantages**

- Existing sources must be relabelled.
- The starter list of forms will need additions as unusual sources appear.

### Free-form source descriptors

**Advantages**

- No migration and no list of forms to maintain.

**Disadvantages**

- The context tool cannot pull sources reliably.
- Information a source should carry goes missing, with nothing to show it is absent.
- Old or discarded material surfaces as guidance.

## Consequences

- `backlog:source-documents` builds the kind to this Decision.
- `backlog:prune-sources` prunes sources by form, once forms exist.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
