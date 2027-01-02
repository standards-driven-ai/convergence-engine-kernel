---
decision_uuid: e9c8197c-157c-4585-bd4a-95747c5a034d
decision_slug: 2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-in-full-before
title: "A source is sealed once it reaches the default branch, and is checked in full before"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [sourcing, privacy]
decision_form: directive
revises:
  - {document_kind: decision, document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, document_title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources", part: "Decision, point 3"}
---

# A source is sealed once it reaches the default branch, and is checked in full before

## Challenge Statement

`decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources` § Decision, 3 seals a source from the commit that first added it, so a source saved with a fault on its branch could not be fixed before it merged, though nothing had relied on it yet. Lint's checks of prose also read a source's received text, which `backlog:source-documents` left open to skip.

## Decision

1. **A source is sealed once it reaches the default branch.** Until then it may be edited on its branch. From then its text after the header must equal the text it held when it first reached the default branch's first-parent line (`SOURCE_UNEDITED`); what was received later is a new source.
2. **A source is linted and checked in full before it merges.** No check skips a source's received text: privacy holds for it as for any document, and a source holding text that fails a check is fixed before it reaches the default branch.

Its fields, home and rules: `artifact-types/registry.md` § Source.

## Rationale

A source is sealed so that what others cite keeps meaning what it meant; nothing on the default branch relies on a source before it merges, so sealing it from its first commit only blocks fixes made before anything there relies on it. The default branch is where it is first relied on, and the first-parent line records when it arrived. Privacy and the other checks guard what reaches the default branch; a source that skipped them would carry what they bar into every repository that reads it, so it is checked in full before it is sealed.

**When to revisit:** when a received item must be kept though it fails a check that cannot be met by leaving part of it out.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `SOURCE_UNEDITED` compares a source with the text it reached the default branch with; a source on an unmerged branch is not compared.
- The open item on letting prose checks skip received text is closed: they read it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
