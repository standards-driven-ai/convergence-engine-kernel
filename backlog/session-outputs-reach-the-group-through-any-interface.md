---
backlog_item_uuid: da59c052-d7f8-4e8d-89a4-e8e7621b70d5
backlog_item_slug: session-outputs-reach-the-group-through-any-interface
title: "A standard way any interface organises a session's outputs for the group"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "Work starts on the steward's member interface, or on any other interface that shows several sessions' work"
concerns: [session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 95e60498-bf97-4e93-ad1e-639354733694, document_title: "Questions belong to the session that raised them; the steward, or an engine worked with directly, brings them to the right member, and interfaces bridge sessions to a common view"}
---

# A standard way any interface organises a session's outputs for the group

## What

A standard, kept in the kernel, for how a session's outputs (the questions it raises, its notifications, the results and records it reports, and the like) are held and described, so that any interface built to the standard can find them reliably, organise them, and make them available to the group, whichever harness or engine ran the session.

## Why It Matters

Questions belong to the session that raised them and interfaces bridge sessions to a common view (`guideline:session-conduct` § Questions). Without one standard way to read a session's outputs, each interface would learn each harness's and each engine's own form, a fleet of agents would have no common place to see what is still open, and a question could be missed because one interface could not read where it was kept.

## Context to Resume

- Ruled for request `01a27cc1-6a21-72aa-b14b-cdf3a0253245`, carried by `decision:2026-12-28-questions-belong-to-the-session-and-interfaces-bridge-sessions`.
- The steward's member interface, a view over all efforts with messages as answerable cards, is the first interface expected to read it (`steward-convergence-engine`, `backlog/member-interface-for-efforts-and-messages.md`, at commit `cac2af2de6711a1585eae168bb38c2695bdf3b3f`). That backlog item is the steward's to build; this one is the kernel's part every interface shares.
- Engine messages already carry what one engine sends another (`guideline:engine-messages`); whether session outputs are a kind of engine message, a record kind, or a log beside both is open.
- Open: what an output names so an interface can route it to the right member; how an answered question is marked; how outputs of sessions in different repositories are found without naming any workspace.

## Intended Shape

A described shape for a session's outputs, each naming its session, its kind (question, notification and so on), whom it is for, its state, and its full context; where a session keeps them; and the reading an interface does to show them, with fixtures an interface can be tested against.
