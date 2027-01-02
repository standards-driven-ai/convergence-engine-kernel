---
backlog_item_uuid: 62d97dc8-313b-4c57-b0cc-53a01ca8cdce
backlog_item_slug: revisit-the-rename-rule
title: "Revisit the rule that a new type or meaning is a new key name"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "the migration process is proven on real pin moves, or the kernel is released"
concerns: [change-control, vocabulary]
cites_decisions:
  - {document_kind: decision, document_uuid: 53e27b18-c0e1-46d7-938e-f050b7b20cbe, document_title: "Before release, a key may change type under its name in one kernel-wide migration"}
  - {document_kind: decision, document_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, document_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
---


# Revisit the rule that a new type or meaning is a new key name

## What

Revisit `guideline:shapes-and-migrations` § Changing a Shape, rule 1, itself: whether a key must take a new name whenever its type or meaning changes, now that it binds only after release (`decision:2026-12-28-a-key-may-change-type-under-its-name-before-release`).

## Why It Matters

The rule trades clarity of terms for safety. A field whose right name is already taken must be given a worse one when its type changes, and every reader, tool and template learns the new word, while the old shape is told from the keys alone. A sound migration process gives that safety another way: a kernel step that moves every file in the same change and tells the old shape by its value leaves no reader to meet the old shape unannounced. If migration proves sound on real pin moves, the rule may cost more than it saves; if it does not, the rule's protection is needed again in full, as it is after release.

## Context to Resume

Found during: the ruling that let `scope` keep its name when it became a mapping (`decision:2026-12-23-a-documents-scope-names-the-part-of-the-repository-it-governs-or-is-about`).

- The rule comes from `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations`; before release it now allows a change of type under the same name, made in one kernel-wide migration. A change of meaning still takes a new name.
- Evidence to gather: whether pin moves in engines, the standards repository and workspaces ran the chain cleanly, whether any reader met a file in an old shape it misread, and how often a step had to tell an old shape by value rather than by key.
- Open question: whether a released kernel could keep the relaxation for a key whose every file a step can recognise by value, with lint's `SHAPE_CURRENT` on the merged result as the safety net.

## Intended Shape

A Decision that keeps, relaxes or narrows rule 1 for released kernels, on the evidence above, and the guideline's rule restated to match.
