---
backlog_item_uuid: 2c51feb3-2ec7-4c7b-9d9e-63b6f09097fa
backlog_item_slug: convergence-means-practically-the-same-result
title: "Say that convergence means results practically the same under the standards, not identical"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-07
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The next change to the kernel's `engine` term, or the first Decision that defines when two results match"
concerns: [vocabulary]
cites_registries:
  - {document_kind: registry, document_uuid: 423a5a7a-9e59-4f69-81bb-058f8205ff48, document_title: "Kernel Terms"}
---

# Say that convergence means results practically the same under the standards, not identical

## What

`registry:terms` defines an engine as directing agents "so that independent sessions given the same request reach the same result". The kernel should say what "the same" means: results that converge on everything the selected standards rule, so that someone experiencing them meets the same result. Details no standard rules may differ (one agent writes "10,000" in a code comment, another "10K"), and that difference is not divergence. Standards rule only the details that matter; they do not try to rule every last one.

## Why It Matters

- Read as "identical", the definition sets a goal of exact sameness, which would send work chasing a long tail of differences that make no practical difference, raising cost with no value.
- A claim of identical results invites easy objection, and distracts from the convergence that is achieved.
- A check comparing two results (a clean-room comparison, a precision test such as Software Design's C11) needs to know which differences count; without this, two checkers would judge the same pair differently.
- Convergence is reached by a process that drives independent results toward agreement; it is not a property that holds results still. Saying "toward convergence" also keeps clear that the work is being built toward, where it has not yet been shown.

## Context to Resume

Found during: General points harvested from reasons given for writing edits.

- Source: reasons given for an edit that described an engine as driving independent results toward convergence rather than keeping them identical.
- Related: Software Design's precision test (independent implementers fulfil the same responsibilities, layers and call graph) is already stated in these terms; the kernel's own definition is not.

## Intended Shape

A sentence in the `engine` term (or a `convergence` term of its own): results converge when they agree on everything the selected standards rule; differences in what no standard rules are not divergence. Checks that compare results cite it.
