---
registry_uuid: 446309fd-4278-412a-83f1-f27359d25275
registry_slug: decision-forms
title: "Decision Forms"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: e955fc7d-8a0c-4518-9eb7-0a68a63a5535, document_title: "A ruling becomes a Decision in the repository that owns it, carries the options weighed, and merges with its change"}
---

# Decision Forms

The form a Decision declares in `decision_form`, which says what its Options Considered must hold (`DECISION_FORM`). A Decision that leaves the field out is `weighed`. Why: `decision:2026-11-25-a-ruling-becomes-a-decision-in-its-owning-repository-and-merges-with-its-change`.

| Value | Meaning |
| --- | --- |
| `weighed` | A choice among courses: Options Considered names at least two, each under its own `###` heading with its advantages and disadvantages |
| `directive` | An instruction given with no alternative weighed: Options Considered holds only the line `No alternative was weighed: this Decision records a directive.`, and no option is invented |
