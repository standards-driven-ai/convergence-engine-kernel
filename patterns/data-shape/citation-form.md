---
pattern_uuid: 6ef58f89-2e4c-42b6-9b8d-21fe91e359e8
pattern_slug: citation-form
title: "A Citation"
record_schema_version: 1
scope: repository
standing: active
pattern_type: data-shape
related_records:
  - {record_kind: decision, record_uuid: 4ac6888f-d731-4a04-8257-bd4b02e59fcd, record_title: "The citation forms are a data-shape pattern, which the sourcing guideline cites"}
  - {record_kind: guideline, record_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, record_title: "Sourcing and Citation"}
---

# A Citation

## Applies To

The citation a statement carries for its source, wherever a session writes one: a record, a guideline, a README, a configuration comment, or an answer to a member. Which statements need a citation and whose source counts: `guideline:sourcing-and-citation`. How a citation is dated: `artifact-types/registry.md` § Citing Sources. Why this shape is a pattern: `decision:2026-12-09-citation-forms-are-a-data-shape-pattern`.

## Shape

A citation takes one of four forms, chosen by what its source is. A date alone ("the Tuesday conversation") is never a citation.

### A web source

Its title, the organization that owns it, the URL, and the date read where the source may change.

### A surface no link reaches

A setting or an account screen: the surface, the element and the date read, attested by whoever read it.

### A record

Its reference alone.

### A member's statement

The record that holds it. A statement held only in a conversation is recorded before it is cited.

## Example

```markdown
The example service allows 30 seconds per request (Service Quotas, Example Organization, https://example.org/docs/quotas, read 2026-12-09).
The repository's default branch is protected (repository settings, Branches, "Require a pull request before merging", read 2026-12-09 by `d34b098e-07cd-4331-9010-6bf509f0f0dc`).
Citations are dated only where the source may change (`decision:2026-12-03-a-citation-is-dated-only-where-its-source-may-change`).
```

## Conformance Question

> Does this citation give every part its form above requires for its kind of source, and is it more than a date alone?
