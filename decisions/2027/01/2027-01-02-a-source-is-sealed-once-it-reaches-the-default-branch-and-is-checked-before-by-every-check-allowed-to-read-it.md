---
decision_uuid: e9c8197c-157c-4585-bd4a-95747c5a034d
decision_slug: 2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-before-by-every-check-allowed-to-read-it
title: "A source is sealed once it reaches the default branch, and is checked before by every check allowed to read it"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [sourcing, privacy]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:37:25.787000Z"}
revises:
  - {document_kind: decision, document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, document_title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources", part: "Decision, point 3"}
---

# A source is sealed once it reaches the default branch, and is checked before by every check allowed to read it

## Challenge Statement

`decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources` § Decision, 3 seals a source from the commit that first added it, so a source saved with a fault on its branch could not be fixed before it merged, though nothing had relied on it yet. Lint's checks of prose also read a source's received text, which `backlog:source-documents` left open to skip.

## Decision

1. **A source is sealed once it reaches the default branch.** Until then it may be edited on its branch. From then its text after the header must equal the text it held when it first reached the default branch's first-parent line (`SOURCE_UNEDITED`); what was received later is a new source.
2. **A source is checked before it merges by every check allowed to read it.** Code checks always read its received text. A check run by a model reads a workspace source only where that model is cleared for the workspace's private information; where it isn't, that check doesn't run on the source. Privacy holds for a source as for any document, and a source failing a check is fixed before it reaches the default branch.

Its fields, home and rules: `artifact-types/registry.md` § Source.

## Rationale

A source is sealed so that what others cite keeps meaning what it meant; nothing on the default branch relies on a source before it merges, so sealing it from its first commit only blocks fixes made before anything there relies on it. The default branch is where it is first relied on, and the first-parent line records when it arrived. Privacy and the other checks guard what reaches the default branch; a source that skipped them would carry what they bar into every repository that reads it, so it is checked before it is sealed by every check allowed to read it.

**When to revisit:** when a received item must be kept though it fails a check that cannot be met by leaving part of it out.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `SOURCE_UNEDITED` compares a source with the text it reached the default branch with; a source on an unmerged branch is not compared.
- The open item on letting prose checks skip received text is closed: they read it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
