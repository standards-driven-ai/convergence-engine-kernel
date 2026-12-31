---
registry_uuid: 32d796d9-1470-45c2-885a-3b4ad194e8f7
registry_slug: scope-kinds
title: "Scope Kinds"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
---

# Scope Kinds

The kinds of part of the repository a document's `scope` names, under `scope_kind`: the part the document governs or is about (`artifact-types/registry.md` § The Document Header, rule 8). A grant statement limits itself to documents of some of them under `within.scope_kinds` (`guideline:members-and-grants`).

| Value | Meaning |
| --- | --- |
| `repository-wide` | The whole repository: `scope: {scope_kind: repository-wide}` |
| `standard-module` | One standard module, named by `standard_module_uuid`, which resolves it, and `standard_module_slug` beside it |
