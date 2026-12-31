---
backlog_item_uuid: 808c6950-76c5-4e72-bfe5-eaf056f913cb
backlog_item_slug: situational-option-maps
title: "Situational option maps: for each kind of situation, its options, when each wins, and what settles a choice"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-31
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "the migration of existing repositories and projects onto the convergence engines is in flight, so the kinds of situation can be defined from the tagged notes gathered here; or on request"
concerns: [session-conduct, efficiency]
cites_guidelines:
  - {document_kind: guideline, document_uuid: 6762184e-f919-4d75-93be-675d8ab99b40, document_title: "Consideration"}
---

# Situational option maps: for each kind of situation, its options, when each wins, and what settles a choice

## What

A map for each kind of situation an agent meets: the basic types of option open in it, when each is the best, the trade-offs between them at a high level, and the kinds of information that settle a choice when its trade-offs are unclear at first. A map also says that a trade-off which first looks like one to avoid can prove worthwhile once everything is weighed, and that weighing everything can yield a blend keeping each option's strengths and dropping their downsides, usually for extra work. Standards name which maps an agent loads for its work; the agent remarks on every option the map lists and tests each one it has not ruled out.

## Why It Matters

Agents explore best when every option is in view, and they often miss some: an option never named is never weighed, and the miss surfaces only when a member names it or a later measurement shows it would have won. Exploring the full set once costs less than reworking a choice made from part of it.

## Context to Resume

The kinds of situation are defined only once the migration work is in flight: moving existing repositories and projects onto the convergence engines, such as a member's existing work moved onto a discipline's engine, which shows which situations recur. Until then this item gathers notes, one per option missed or found late, each tagged with the situation, the options considered where known, the option missed and how it was settled. Seed notes:

- **Situation: what context an agent loads before a change.** Considered: one context call per file, as each file is reached. Missed: one call up front for every file the change touches. Settled: measured afterwards; the single call won on turns (`decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once`).
- **Situation: renaming a core term and the vocabulary around it.** Considered: new names for the term and its relatives. Missed: renaming the workflow's Record step itself, and how its Check step relates to guardrails. Settled: by ruling; both steps keep their names, and "check" became the umbrella term for every kind of check.
- **Situation: judging whether a proposed form of statement would work.** Missed as the first offer, though it was the leading option: drafting a real statement and testing it. Settled: the drafted statement was tested and kept as a test only.
- **Situation: a document kind whose documents no index lists.** Missed as the answer, though the obvious fix: creating the index. Settled: by ruling; the index is created where missing (`decision:2026-12-29-every-document-of-an-indexed-kind-is-listed`).

## Intended Shape

A document kind or a pattern type for a map, decided once the situation kinds are known; one map per kind of situation, each listing the option types with when each wins, the trade-offs, and the information that settles a choice; a way for a standard to name the maps its work loads; and a step in `guideline:consideration` where the agent remarks on each option of the loaded maps and tests those not ruled out.
