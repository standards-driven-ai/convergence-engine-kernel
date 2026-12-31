---
backlog_item_uuid: a276030a-ba46-4fb9-a6a8-0d6fdb1c3420
backlog_item_slug: group-and-personal-settings
title: "Classify every setting as group or personal, and let a member override only personal ones"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Before a second member joins a group"
concerns: [repository-structure, session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 962d60ad-9d81-4cfe-91df-5509a8f56a91, document_title: "The group's configuration is one file in its workspace, read by one reader in a fixed order"}
  - {document_kind: decision, document_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, document_title: "Measurement that costs tokens or time is an advanced opt-in"}
---

# Classify every setting as group or personal, and let a member override only personal ones

## What

The group holds every setting. Settings about how the workspace works, how information is recorded and organized, or anything affecting more than one member are **group** settings only: a member cannot set them. **Personal** settings, about how agents engage with one member (presentation format, how the member ratifies), take the group's value as a default, and a member's own value always wins. Today `group-configuration.yaml` lets a member override any setting (`decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order`), and `registry:configuration-keys` records no class.

## Why It Matters

Until it is built, one member can change for everyone how documents are written (for example, how members are cited), and nothing tells a member which settings are theirs to choose.

## Context to Resume

Found during: Planning, 2026-12-08.

- **Ruled 2026-12-08** (the conflicts that held this back in the launch round):
  - **Measurement switches are group settings.** The `advanced.measurement.*` switches record information, so a member cannot set them. This departs from `decision:2026-11-26-measurement-is-an-advanced-opt-in` ("switched per member"), which is merged, so building it needs a Decision that revises it.
  - **How a member is cited in Decisions is a group setting, and the group may delegate it to members.** `other.decision_citation` is the group's value unless the group says members may choose; then a member's own value applies. This changes `decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order`, also merged, so it needs a revising Decision too. Its cascade by directory (`decision:2026-12-07-configuration-cascades-by-directory`) stays.
  - **Personalization settings are group defaults a member's own value overrides.** Settings about how agents engage with one member (presentation format, how the member ratifies) take the group's value unless the member sets one.
- Classes, by these rulings: `set_at_initialization.ratification` personal; `set_at_initialization.posture`, `advanced.grade_fallback_order` and every `advanced.measurement.*` switch group; `other.decision_citation` group, delegable.
- Engines describe their options in their own registries in the same table, so a new column must be read as optional there, defaulting to group (fail closed).

## Intended Shape

- A `Class` column (`group`, `personal`, or `group, delegable`) in every `group-configuration.yaml` table of `registry:configuration-keys`, read by `group_configuration/options.py`, and a group setting that says whether a delegable key is delegated.
- `engine-config` and lint refuse a member's value for a group setting (`GROUP_CONFIGURATION`), and resolve a member's value only for a personal one or a delegated one; the guideline's resolution order says so, and the revising Decisions above record the rulings.
- Tests for each class, delegated and not, at the root, per member and in a subdirectory.
