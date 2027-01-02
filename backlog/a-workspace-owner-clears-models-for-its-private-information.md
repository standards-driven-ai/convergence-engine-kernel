---
backlog_item_uuid: a14d5ab1-08d5-4dac-bd63-8e286f2485a5
backlog_item_slug: a-workspace-owner-clears-models-for-its-private-information
title: "A workspace's owner clears a model for its private information"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
trigger: "a workspace owner asks to let a model read the workspace's sources, or a model is chosen to answer one closed question over a workspace's private information"
concerns: [privacy, sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, document_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"}
  - {document_kind: decision, document_uuid: e9c8197c-157c-4585-bd4a-95747c5a034d, document_title: "A source is sealed once it reaches the default branch, and is checked before by every check allowed to read it"}
---

# A workspace's owner clears a model for its private information

## What

Record which models are cleared for a workspace's private information: the workspace owner's recorded permission, one clearance per model and its provider. A reviewer or closed question whose model is cleared for a workspace may read that workspace's sources and content; one whose model is not reads neither. No model is cleared until a clearance is recorded.

## Why It Matters

No model is cleared for a workspace's sources, so every check over a workspace source runs as a program check or not at all; a workspace's other content reaches a model only under the per-workspace permission below, or through the review agents, which nothing gates beyond its sources. Some closed questions over private information are narrow enough for a purpose-built model run locally, where nothing leaves the owner's control: a clearance would let such a model answer them without opening the workspace to every model.

## Context to Resume

Recorded on 2027-01-02 with the rule that a source is checked before it merges by every check allowed to read it (`decision:2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-before-by-every-check-allowed-to-read-it` § Decision, 2): code checks always read its received text, and a check run by a model reads a workspace source only where that model is cleared for the workspace's private information. Every model stays uncleared until this item records how a clearance is given. The motivating case is a locally run, purpose-built model answering one closed question.

The existing gate is coarser. `decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates` sends a workspace's content to the closed-question service only with its owner's recorded permission (`closed_questions.workspace_content_permitted_by`, signed under the capability `permit-workspace-content`), and that permission is per workspace: it clears whichever model the service is configured with, and it does not reach a workspace source, which no model-run check reads (`guideline:review-battery` § Battery Modes). Its own revisit condition names this case: a workspace that needs a gate finer than all or nothing.

**Known gap meanwhile:** no model is cleared for any workspace, and nothing yet refuses a workspace source to a model-run check; the kernel holds no workspace source. A closed question over a workspace's content is sent only under the per-workspace permission, to whichever model is configured.

## Intended Shape

A clearance names the workspace, the model by the ID its provider gives it, the provider, and the member who gave it, signed under a capability the owner holds, and is recorded in the workspace. The disclosure check and `engine-context-retrieval`, given a refusal of a workspace source to a model-run check, which is not built here yet, read it: a check whose configured model and provider match a clearance may read the workspace's sources and content, and every other is refused. Whether the per-workspace permission becomes a clearance of the configured model, or stays beside it, is settled when this is built. Tests both ways: a cleared model reads a workspace source; an uncleared one, a cleared model of another provider, and a clearance for another workspace do not.
