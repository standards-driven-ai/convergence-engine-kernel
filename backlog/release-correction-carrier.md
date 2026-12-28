---
backlog_item_uuid: 924c2be1-0fe2-49a8-ba31-c85fae2bb544
backlog_item_slug: release-correction-carrier
title: "Choose how a release says which of its changes are corrections"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The first release of a shared standard that a consumer pins and moves"
concerns: [standards-packages]
cites_decisions:
  - {record_kind: decision, record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, record_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
---

# Choose how a release says which of its changes are corrections

## What

Choose where a publisher says which of a release's changed statements are corrections: the annotated tag's message, or a short change note in the standard module directory written and reviewed in the release's Change.

## Why It Matters

`engine-module lock` already lists each statement that changed, appeared or went when a pin moves, and treats every one as an alteration. Without a carrier a consumer re-checks corrections it need not.

## Context to Resume

Found during: The third standards-organization consideration, on how a consumer learns what a release altered.

- `decision:2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel` § Decision, What a release altered is found by comparing.
- The tag's message arrives with two objects where the host honours a `tree:0` filter, and with the commit's whole tree where it does not (measured locally). Whether the shared host honours it is untested; that one test decides the carrier.
- The comparison on the consumer side has not yet run on real releases.

## Intended Shape

One test of a `tree:0` fetch of one tag on the host; then the carrier, its format, and `engine-module lock` reading it to mark corrections.
