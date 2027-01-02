---
backlog_item_uuid: 1116b820-1b0f-400e-94a6-c09163c64d54
backlog_item_slug: module-trust
title: "Trust rules before an outside publisher's standard module is selected"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-02
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first standard module selected from a publisher other than the maintainer's"
concerns: [standard-modules, guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
---

# Trust rules before an outside publisher's standard module is selected

## What

Rules a selecting repository applies before a standard module from an outside publisher is locked, and before its check provider runs: a minimum age for the pinned commit, a way to declare a standard module that holds standards only and no code, and a signed list of publishers.

## Why It Matters

A selected standard module is text an agent obeys, and a standard module with a check provider runs code inside `engine-lint` with the kernel's permissions. Today the only publisher is the maintainer, and a pin is a reviewed change to the selecting repository, so the pin itself is the trust decision. Once others publish, a pin alone does not say whether that code or text should be trusted.

## Context to Resume

Found during: Designing how the kernel declares and loads standard modules.

- `decision:2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel` binds a provider to the standard module at the locked commit and digest, and runs it only where `.engine-lint.yaml` lists it under `extensions:`.
- The joint consideration on organizing standards (2026-12-01, not yet ruled) reserved three rules for the first outside publisher: the 14-day minimum age, a declared "standards only, no programs" kind of standard module, and signed lists.
- `module_publisher` is reserved in the manifest; signed official lists of engines are `backlog:release-identity`.

## Intended Shape

`engine-module lock` refuses a commit younger than the minimum age unless the standard module's publisher is trusted, and lint refuses to run a provider from a standard module declared standards-only or from an untrusted publisher. The publisher list is signed, as the official engine list is.
