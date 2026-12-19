---
pattern_uuid: 6ef58f89-2e4c-42b6-9b8d-21fe91e359e8
pattern_slug: citation-form
title: "A Citation"
record_schema_version: 2
scope: repository
standing: active
pattern_type: data-shape
governed_by:
  - {record_kind: decision, record_uuid: 4ac6888f-d731-4a04-8257-bd4b02e59fcd, record_title: "The citation forms are a data-shape pattern, which the sourcing guideline cites"}
  - {record_kind: decision, record_uuid: 03e14bfb-2f58-48d1-a694-7cc710f45e84, record_title: "No record cites a pull request, and a record not yet merged is cited by identity alone"}
related_records:
  - {record_kind: guideline, record_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, record_title: "Sourcing and Citation"}
---

# A Citation

## Applies To

The citation a statement carries for its source, wherever `guideline:sourcing-and-citation` requires one; that guideline also says whose source counts. How a citation is dated: `artifact-types/registry.md` § Citing Sources. Why this shape is a pattern: `decision:2026-12-09-citation-forms-are-a-data-shape-pattern`.

## Shape

A citation takes one of four forms, chosen by what its source is. A date alone ("the Tuesday conversation") is never a citation, and neither is a pull request: by its URL, its number or `owner/repository#number`, it names a place where records are proposed, not a record. Cite the records it changes; one not yet merged is cited by identity alone (`guideline:versioning` § Citations, 8). `engine-lint` refuses a pull request cited in a record the change adds or edits, except a ratified sealed record, which can no longer be edited (`PULL_REQUEST_CITATION`; why: `decision:2026-12-16-no-record-cites-a-pull-request`).

### A web source

Its title, the organization that owns it, the URL, and the date read where the source may change (`artifact-types/registry.md` § Citing Sources).

### A surface no link reaches

A setting or an account screen: the surface, the element and the date read, attested by whoever read it.

### A record

Its reference alone.

### A member's statement

The record that holds it. A statement held only in a conversation is recorded before it is cited.

## Example

```markdown
The example service allows 30 seconds per request (Service Quotas, Example Organization, https://example.org/docs/quotas, read 2026-12-09).
The example service's request timeout is raised to 60 seconds (Example Organization console, Service Quotas, "Request timeout", read 2026-12-09, attested by `<member_uuid>`).
Citations are dated only where the source may change (`decision:2026-12-03-a-citation-is-dated-only-where-its-source-may-change`).
The citation forms are a data-shape pattern (`decision:2026-12-09-citation-forms-are-a-data-shape-pattern`, which holds the member's stated approval).
```

## Conformance Question

> Does this citation give every part its form above requires for its kind of source, and is it more than a date alone?
