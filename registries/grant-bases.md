---
registry_uuid: b6e9ab93-f972-4a02-933a-7a931c19b237
registry_slug: grant-bases
title: "Grant Bases"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
---

# Grant Bases

Where a grant's authority comes from, stored in its `basis` (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`; `guideline:members-and-grants`).

| Value | Meaning |
| --- | --- |
| `granted` | Signed by another member under a grant of `grant-capability`, which is the next link of its chain |
| `bootstrap` | A root: the first grant of an authority domain, grounded in control of the repository that holds it, signed by its own holder with no grant behind the mark. One is in force per domain |
