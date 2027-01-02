---
registry_uuid: 76d2f658-c518-4b57-8410-d73baadd9b59
registry_slug: grant-effects
title: "Grant Statement Effects"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
---

# Grant Statement Effects

What a grant statement does with the capabilities it names, stored in its `effect` (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`; `guideline:members-and-grants`). Deny statements are checked first; anything no allow statement covers is refused.

| Value | Meaning |
| --- | --- |
| `allow` | The member holds these capabilities wherever the statement covers |
| `deny` | The member does not hold these capabilities wherever the statement covers, whatever any allow statement says |
