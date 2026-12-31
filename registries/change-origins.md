---
registry_uuid: eff52fe4-81ef-4445-b9d5-4fda99dd7fd8
registry_slug: change-origins
title: "Change Origins"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, document_title: "A Change names the documents it covers, what asked for it and the engine that wrote it, and its sign-off is read from the tree that merged it"}
---

# Change Origins

What asked for a Change, stored in its `requested_in` when no document names it (`artifact-types/registry.md` § Change; why: `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-wrote-it`).

| Value | Meaning |
| --- | --- |
| `member-request` | A member asked for it, through the steward; the Change may carry the request's UUID in `request_uuid` |
| `standards-update` | A standard it follows changed, and the Change brings the work in line |
| `correction` | Something already merged was wrong, and the Change corrects it |
