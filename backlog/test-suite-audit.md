---
backlog_item_uuid: 1eb3aec3-b5d3-4342-8802-49da0294f8b1
backlog_item_slug: test-suite-audit
title: "An audit of the kernel's tests for redundant or unneeded ones"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-31
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "on request"
concerns: [efficiency]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: f600ba84-40b5-48b3-bde4-599bfb5e7078, document_title: "Mutation testing deferred to the end, run on every repository before launch"}
---

# An audit of the kernel's tests for redundant or unneeded ones

## What

An audit of the kernel's tests to find those that are redundant (asserting what another test already asserts) or unneeded (asserting nothing a change could break), and to remove or merge them. A test added after a failing case stays, whatever it overlaps.

## Why It Matters

The suite has grown to 2,940 test functions across 89 files (counted 2026-12-31), and every one is run in `task pre-commit` and in CI on each pull request. A redundant test costs run time and upkeep at every change it touches, and a large suite hides which tests carry the guarantee.

## Context to Resume

- Mutation testing shows what the tests would notice (`backlog:mutation-testing-before-launch`); a test whose removal leaves no mutant surviving that another test would not kill is a candidate.
- Tests added to reproduce a bug before its fix are kept: they name a case that once failed.
- Open questions: how a test added after a failing case is told from others where its commit does not say so; and whether the audit runs once or recurs.

## Intended Shape

A pass over the suite that lists each candidate with the test that covers it, removes or merges those a member accepts, and records how a test added after a failing case is marked, so later audits keep it.
