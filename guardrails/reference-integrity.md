---
guardrail_uuid: 8d03d0b5-789f-42bd-a6d8-5703d742cfa5
guardrail_slug: reference-integrity
title: "Reference Integrity"
document_schema_version: 3
standing: active
review_pass: checklist
---

# Reference Integrity

Does the change restate anything another file owns?

## Checklist

- Every changed sentence passes the keep-or-drop test: if it states a fact another file owns, it is replaced by a reference to that owner (`kind:slug`, a path, or a path and section), unless the restatement is a short summary that names its owner and helps the reader.
- Vocabularies are defined once, in `registries/`; templates once, in `templates/`; code reads them from there and never copies their values.
- A relationship is declared on the later document only: a later Decision names what it supersedes, and the earlier document is not edited to point back.

## Findings

Per `pattern:review-findings`. A restatement is `violation` unless it is a summary that names its owner.
