---
backlog_item_uuid: 1bc0a9ab-deab-4d54-8c7d-512fd13078e1
backlog_item_slug: moving-an-existing-system-onto-the-engines
title: "A process for moving an existing system onto the convergence engines"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-16
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first existing system moved onto the convergence engines"
concerns: [change-control, repository-structure]
cites_guidelines:
  - {document_kind: guideline, document_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, document_title: "Versioning"}
cites_decisions:
  - {document_kind: decision, document_uuid: f45700cb-86da-4e86-9b20-7ada6937c433, document_title: "A Change records one change to one thing, split by what it concerns"}
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"}
---

# A process for moving an existing system onto the convergence engines

## What

A defined process for moving an existing system, built before the convergence engines held it, onto them: what is taken over as it stands, what records the move writes, and how the engines' checks treat the work that came before. Category: gap.

## Why It Matters

Every existing system moved onto the engines arrives with work that has no Change records. Without a defined process, each move decides for itself how that work is versioned and how the checks read it, so two moved systems would carry their history in two different shapes, and a check written for one could fail or pass the other wrongly.

## Context to Resume

Found during: The kernel's planning for Change records and versioning.

- **Prior work without Change records will always exist.** A record's number is 1 plus the Changes that altered it (`guideline:versioning` § A Record's Number, 3), and a Change records one change to one thing (`decision:2026-11-24-a-change-records-one-change-to-one-thing`). Work done before the move has no Change behind it, so versioning must stay valid for records and commits that have none.
- **What the checks read today.** `task versions -- agreement` and `check-changes` report a commit touching a record no Change declares (`guideline:versioning` § The Index, 5). The process has to say how commits made before the move are read, so that they do not show as disagreements for ever.
- **Open option, undecided.** One option is a single migration Change, written when the system is moved, that covers every record it takes over. Another is to let those records stand at a version with no Change behind it. Neither is chosen, and the single Change is not assumed to be best.
- **A related check, not the same item.** The `software-design-convergence-engine` repository holds the backlog item `check-migrated-projects-for-what-no-engine-produces` (backlog_item_uuid a57c95a7-d5c5-479c-8159-1296ea56d804, read at that repository's commit b002061ad4317a4f0c6bee04fc30c355463b9eed). Its What section asks that, when an existing project is moved onto the software engines, it be checked "for anything an engine would not produce today". That check is one step run during such a move; this item is the process the step belongs to, not the same item. It is cited in the text, because a citation of a record in another repository has no settled form yet (`backlog:cross-repository-citations`).
- **Not the kernel pin update.** `backlog:kernel-pin-update` moves an engine's kernel pin to a newer commit; it does not move a system onto the engines.

## Intended Shape

A process, with its steps and the records each step writes, that moves an existing system onto the engines. Done would include: how the work taken over is versioned (one migration Change covering everything, versions with no Change, or another form a consideration finds), how the version and Change checks read commits made before the move, and where per-engine steps such as the check above sit in it.
