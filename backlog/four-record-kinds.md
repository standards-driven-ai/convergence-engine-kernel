---
backlog_item_uuid: a2f3e875-c2d8-406d-93cb-8121208bebe8
backlog_item_slug: four-record-kinds
title: "The deferred parts of the Change, Assumption, objection and waiver kinds"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Each deferral's own trigger, listed below"
concerns: [decision-records, change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# The deferred parts of the Change, Assumption, objection and waiver kinds

## What

The four kinds are built: Change with its sign-off checks, and Assumption, objection and waiver with theirs (`decision:2026-12-08-an-assumption-records-a-gap-filled-without-its-owner`, `decision:2026-12-08-an-objection-asks-for-a-second-look-and-blocks-nothing-else`, `decision:2026-12-08-a-waiver-lets-one-finding-pass`). Their designs deferred the parts below, each until its trigger.

## Why It Matters

Each deferral leaves a known gap until its trigger fires; listing them in one place keeps a trigger from passing unnoticed.

## Context to Resume

Found during: Planning, 2026-12-08.

- Ruled: a waiver is its own kind and covers a guardrail's finding as well as a lint finding; `accept-assumption` exists and `waive-check` is active (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`); the checks launch with the deferrals below.
- The design these build from is `decision:2026-11-26-the-kernel-document-kinds-and-their-fields`, as later rulings on squash, paths files and signatures changed it (see its Consequences).

## Intended Shape

Each deferral, built when its trigger fires. The commit trailers, their checks, squash merging and the new Change fields are built (`guideline:changes-and-commits`); their own deferrals are `backlog:change-and-commit-deferrals`.

1. **A shared lint index keyed by blob ID** waits until the test project holds more than about 20,000 documents, or lint takes more than about 10 seconds. Below that, a full scan with the C YAML loader is fast enough.
2. **A content hash on a Change** waits until non-git content is signed through Changes, or a Change binds on standing authority. Until then, commits on the default branch already fix the content a Change covers.
3. **A hash of the engine pins on a Change** waits until an engine works on a repository with no committed pin. Until then, the tree of the commit carrying the Change's trailer already holds the pins.
4. **An expiry date on an Assumption** waits until someone asks to accept an Assumption for a limited time. An expiry would never change an Assumption's standing, so it would do nothing today.
5. **Full reference objects, with titles, from a group's repositories to requests** wait until the membership kind exists. Until then nobody can check that a group may read a request, and the request's UUID alone links them (`request_uuid`, built: `artifact-types/registry.md` § Change).
6. **A grant key for the kernel repository** waits until a member who is not a root must ratify kernel Changes or accept kernel Assumptions. Today only the root does, and a grant that names no engine covers kernel documents.
7. **Evaluating a grant statement's conditions** waits for the kernel's 1.0 release. Until then an allow statement carrying conditions covers nothing and a deny carrying them denies as if it had none, so an unevaluated condition never widens a grant. (Explicit deny, deferred with it in the design, is built: grants are checked deny first, `guideline:members-and-grants`.)
8. **A stored sign-off mode on a Change** waits until a third sign-off mode exists, or a Change's mode cannot be read from the tree that merged it, as in a repository outside the group. Until then the mode is read from `change_signer` in that tree (built: `CHANGE_REVIEWED`, `guideline:changes-and-commits`).
9. **The review battery reporting a guardrail's waived finding by itself** waits until a guardrail's finding is first waived. Until then the session reports it as waived, naming the waiver (`guideline:assumptions-objections-and-waivers` § Waivers).
10. **A report of waivers past their `expires_on`** waits until the first waiver carries an expiry. Lint never reads today's date, so until then nothing reports an expired waiver.
11. **The steward's view of open objections, and routing an urgent one** to a member who may resolve it, wait until the steward reads kernel documents. Until then an open objection is found by listing `objections/` against the records' `resolves_objections`.
