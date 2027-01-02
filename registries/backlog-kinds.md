---
registry_uuid: 25d8d160-d367-41da-9706-ad407e8ff954
registry_slug: backlog-kinds
title: "Backlog Kinds"
document_schema_version: 2
standing: active
---

# Backlog Kinds

The categories a backlog item belongs to, stored in its `categories` list. A slug never repeats them, so a category can change without renaming the item (`decision:2026-11-26-the-kernel-document-kinds-and-their-fields`).

| Value | Meaning |
| --- | --- |
| `idea` | Something new worth considering |
| `improvement` | A better way to do something that already works |
| `gap` | Something needed that is missing: a mechanism, a standard, a check |
| `debt` | Something done expediently that should be done properly |
