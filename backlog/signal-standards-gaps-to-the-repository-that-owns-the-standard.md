---
backlog_item_uuid: 774d2da2-0199-406b-b87e-c3267d9a4b54
backlog_item_slug: signal-standards-gaps-to-the-repository-that-owns-the-standard
title: "Signal a standards gap to the repository that owns the standard"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-29
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A member creating standards asks to receive the gaps that agents meet in their standards, or a second workspace records Assumptions filling gaps in one shared standard module"
concerns: [session-conduct, decision-records]
cites_decisions:
  - {document_kind: decision, document_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, document_title: "An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is"}
---

# Signal a standards gap to the repository that owns the standard

## What

A way for an agent that meets a gap in a standard to signal it to the repository that owns the standard (the standards repository, an engine, or a standard module's own repository), in place of keeping the gap only as an Assumption in the workspace where the work happened.

## Why It Matters

An Assumption names where its gap is (`gap_in`, `decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap`), but it lives in the repository of the work that relied on it, often a private workspace. The people who write the standard never see the gaps agents meet in it, so the same gap is filled again, differently, in every workspace that selects the standard, and the standard does not improve from use.

## Context to Resume

Found during: the maintainer's rulings on linking an Assumption to the files that rest on it.

- Ruled: `gap_in` is required for every gap kind by default, and a member creating standards may turn on `advanced.assumptions.gaps_proposed_as_standard_changes` so that an agent proposes the standard's change in place of recording an Assumption. Both work inside one repository; neither reaches the standard's owner when the standard lives elsewhere.
- A signal would carry no personal data and nothing private from the workspace: only which document and section is silent, the gap kind, and what the agent needed to know.
- Related: `backlog:cross-repository-citations` (naming a document held in another repository), `guideline:repository-routing` (where a change belongs and how an issue is raised).

## Intended Shape

From an Assumption whose `gap_in` names a document another repository owns, one command drafts an issue or a message for that repository, stripped of the workspace's content, and records on the Assumption that the gap was signalled. A count of signals per standard lets its owners see where it is most often silent.
