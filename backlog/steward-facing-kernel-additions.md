---
backlog_item_uuid: e545cdcb-6895-4522-8beb-f674df40b676
backlog_item_slug: steward-facing-kernel-additions
title: "Assurance levels, the context tool across engines, and a default standard for messages to members"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-06
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Each part when its neighbour exists: capability records, the context tool, the standards repository"
concerns: [session-conduct, standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: 4a93bdc1-b32e-49f8-8509-d42c1bb0679e, document_title: "An engine frames its messages to the steward to a standard, and checks them before sending"}
---

# Assurance levels, the context tool across engines, and a default standard for messages to members

## What

Three kernel additions the steward needs, each waiting on a neighbour:

1. **Assurance levels and capability minimums.** The list `none`, `claimed`, `verified`, `verified-fresh`, beside the capability registry when it is built; each capability states the least assurance it accepts; and a capability to change the steward's name and voice.
2. **The context tool across installed engines.** `engine-context-retrieval` answers from any installed engine's published documents, and an engine's instructions name it as the way to look at another engine. Whether an engine's permissions should also refuse direct reads of sibling repositories waits on a trial of whether naming the tool is enough.
3. **A default standard for the steward's messages to members.** The light presentation standard is a kernel default, which each group selects and adjusts in its workspace. Checks are off by default; a group may opt in to closed questions.

## Why It Matters

Each is needed before the steward serves more than one member through more than one channel, reads across engines, or speaks to members other than the maintainer.

## Context to Resume

Found during: The steward-messaging consideration, 2026-12-06.

- Member, grant and capability documents, which assurance levels need, exist (`guideline:members-and-grants`).
- The context tool is being built; cross-engine reading uses the engine catalog (`guideline:finding-what-other-engines-provide`).
- The member-facing standard is a guideline once the standards repository's layout settles.

## Intended Shape

One change per part, each a guideline or registry with the checks that enforce it.
