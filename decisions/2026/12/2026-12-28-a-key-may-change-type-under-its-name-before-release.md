---
decision_uuid: 53e27b18-c0e1-46d7-938e-f050b7b20cbe
decision_slug: 2026-12-28-a-key-may-change-type-under-its-name-before-release
title: "Before release, a key may change type under its name in one kernel-wide migration"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [change-control, vocabulary]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, document_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates", part: "the rename rule, for a change of type before release"}
cites_decisions:
  - {document_kind: decision, document_uuid: cb8962c2-6175-4cd8-9f48-ca88abfb07db, document_title: "A document's scope names the part of the repository it governs or is about"}
---

# Before release, a key may change type under its name in one kernel-wide migration

## Challenge Statement

`decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations` ruled that a new type or meaning is a new key name, in every machine-read file and document field, so that a file's shape is told from its keys alone. `decision:2026-12-23-a-documents-scope-names-the-part-of-the-repository-it-governs-or-is-about` changed `scope` from a word to a mapping and kept its name: `scope` is the right term for what the field holds, and a new name would trade that clarity for a word chosen only to differ. The rule left no room for it, though nothing has been released, so no file outside the kernel's own migration can be in the old shape when a reader meets it.

## Decision

1. **The rename rule binds once the kernel is released.** After the first release, a key never changes type or meaning under the same name.
2. **Before release, a key may keep its name across a change of type** made in one kernel-wide migration: one step moves every file to the new type in the same change, and tells the old shape by its value, since its key is the same. A change of meaning still takes a new key name.
3. **The rule itself is to be revisited** when the migration process is proven on real pin moves, or when the kernel is released (`backlog:revisit-the-rename-rule`).

The rule a session follows is `guideline:shapes-and-migrations` § Changing a Shape, rule 1.

## Rationale

The rename rule protects readers who meet a file in an old shape: with a new name, the shape is plain from the keys. Before release, every such file is moved by the kernel's own migration in the change that alters the shape, and a step that tells the old shape by its value is as safe as one that tells it by its key, so the rule costs clarity of terms and buys nothing a sound migration does not already give. After release, files in old shapes live in repositories the kernel does not migrate in the same change, and the rule's protection is real again.

**When to revisit:** the migration process proven on real pin moves, which may show the rule can relax further, or the first release, when the rule binds again in full.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:shapes-and-migrations` § Changing a Shape, rule 1, states the exception.
- `scope` keeps its name across its change to a mapping.
- A backlog item records the trade-off for the revisit.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
