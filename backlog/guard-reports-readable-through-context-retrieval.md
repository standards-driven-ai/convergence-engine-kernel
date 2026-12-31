---
backlog_item_uuid: fd6fd6e8-37e9-4e98-b0b4-3f56d5c776b4
backlog_item_slug: guard-reports-readable-through-context-retrieval
title: "Guardrail reviewers cannot read the pull request description through engine-context-retrieval"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The next change to engine-context-retrieval's index or to the checklist reviewers' allowed commands"
concerns: [guardrails]
cites_guidelines:
  - {document_kind: guideline, document_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, document_title: "Review Battery"}
---

# Guardrail reviewers cannot read the pull request description through engine-context-retrieval

## What

The review battery drafts the pull request description (`guideline:review-battery` § The Review Battery) and saves it to `.claude/guard-reports/{date}-{branch}.description.md` (`.agent-definitions/skills/review-battery.md` § Steps, 3), but a checklist reviewer's shell is limited to read-only git commands and `engine-context-retrieval` (`templates/review-agents/checklist-reviewer.md.tmpl`), and `engine-context-retrieval` indexes only files that are tracked or untracked and not ignored (`src/convergence_engine_kernel/context_retrieval/git_state.py`). `.claude/guard-reports/` is git-ignored, so the description is not in its index, and a guardrail reviewer that needs it cannot read it within its allowed commands.

## Why It Matters

A reviewer that checks the change against what the description says it does (a claim the description makes, a scope it states) either works without it or reaches outside its allowed commands, which the battery forbids.

## Context to Resume

Found during: A kernel session, on a maintainer's direction, 2026-12-09.

- Found while preparing a kernel pull request; the blind readers must still never see the description (`guardrail:explain-back`), so any change keeps it out of their reach.

## Intended Shape

`engine-context-retrieval` can read the battery's own reports for the branch under review, the description among them (for example, a command that reads one named file under `.claude/guard-reports/`), offered to checklist reviewers and never to the blind readers.
