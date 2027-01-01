---
backlog_item_uuid: 1b3ecc84-136a-4f44-81a2-421f3e3691b3
backlog_item_slug: official-repositories-refuse-unmeasured-contributions
title: "Official repositories refuse an unmeasured contribution"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
discovered_by: "Turning measurement on in each official repository's own settings"
trigger: "When a contribution reaches an official repository from a checkout that turned a measure off, or before the first contribution from outside the group's root"
concerns: [change-control, guardrails]
related_records:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
  - {record_kind: decision, record_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, record_title: "Measurement that costs tokens or time is an advanced opt-in"}
---

# Official repositories refuse an unmeasured contribution

## What

An official repository (the kernel, the standards repository, each engine and the steward) turns every measure on in its own settings, so every contribution to it is measured. A member trying one out locally, or working in a fork, may turn a measure off in the checkout's git-ignored `.engine-configuration/local/measurement.yaml` (`guideline:configuration` § Configuration in an Official Repository). Nothing yet refuses a contribution made that way: this backlog item is the check that does.

## Why It Matters

The measures are how the engines are understood and refined (`decision:2026-11-26-measurement-is-an-advanced-opt-in`). A contribution an official repository accepts unmeasured leaves a hole in what it learns from its own changes, and nobody sees the hole unless they look for a missing block.

## Context to Resume

- Each official repository's measurement is its own root `group-managed/measurement.yaml`; a checkout's local value counts only in a repository no members and grants govern, so in a workspace the group's root decides (`registry:configuration-keys` § measurement).
- What a contribution carries today: the battery's run log holds a `cost` block only when `measurement.battery_costs` is on. The other measures record their events in the main checkout's `.engine-measures/`, which is never committed, so nothing in a pull request shows whether they ran.
- The kernel's own settings turn every measure on; the standards repository, each engine and the steward turn theirs on when they move to the kernel commit that carries this.

## Intended Shape

- **Target.** A check in each official repository's pull-request gate that refuses a contribution unmeasured by any measure the repository's settings at the base turn on, naming the measure and how to turn it back on. It reads the base's settings, never the change's, so a change cannot turn off the check that reviews it.
- **What it reads.** For the battery's cost, the run log's `cost` block. For each measure recorded only locally, a committed attestation the contribution carries, such as a line in the run log naming the measures on when the battery ran; that attestation is designed with the check.
- **Gap meanwhile.** A contribution made with a measure turned off locally is not refused; a reviewer can see only that its run log carries no `cost` block. Contributions come today only from the group's own members.
