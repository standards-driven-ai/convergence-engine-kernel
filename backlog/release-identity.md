---
backlog_item_uuid: 976cda7a-d97c-45ae-a20b-3a65d985b01c
backlog_item_slug: release-identity
title: "Release identity: a signed official list of engines and standards packages"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-25
trigger: "Due at the first public release"
concerns: [change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: 4d7229b9-2472-443f-993e-95e54033cedc, record_title: "Every record carries its own kind's identity fields"}
---

# Release identity: a signed official list of engines and standards packages

## What

At the first public release: an official list of engines and standards packages (UUID, slug, name, publisher; per release a version, digest and publish time), signed from the official repository; signed releases; an install-time check; forks that mint a new UUID and record what they forked; rotation of the signing identity; withdrawal of a release.

## Why It Matters

A name or a UUID is a claim, not proof. Without a signed list, an unofficial copy can reuse an official engine's name or UUID.

## Context to Resume

Found during: The kernel's early planning.

Design: a private working paper; `decision:2026-11-27-a-release-starts-fresh-and-goes-through-a-dedicated-release-repository` holds what is ruled. Not established: attestation availability by plan and visibility; whether signed tags alone suffice.

## Intended Shape

Standards packages get `standards_package_uuid` minted like `engine_uuid`. The list lives in the official account's repository, append-only.
