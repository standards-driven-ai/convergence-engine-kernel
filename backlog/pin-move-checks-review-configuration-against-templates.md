---
backlog_item_uuid: 2c88efec-e042-4b23-9bb5-87719c873f86
backlog_item_slug: pin-move-checks-review-configuration-against-templates
title: "A pin move checks a repository's review configuration and hooks against the kernel's templates"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The kernel-pin-update process is built, or a second repository is found drifted from the templates"
concerns: [change-control, guardrails]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 3da42025-4b58-4100-b6a5-3540106c5562, document_title: "Moving an engine to a newer kernel commit"}
cites_decisions:
  - {document_kind: decision, document_uuid: cc89ca5f-a407-4149-899d-8c1ee590a097, document_title: "Documents state the pins they used; pin updates are a separate process; the kernel provider tests"}
---

# A pin move checks a repository's review configuration and hooks against the kernel's templates

## What

When a repository moves its kernel pin, a check compares its review configuration and hooks (`.engine-review.yaml`, `.githooks/pre-commit`, the agent-definition paths `.gitignore` names) with the kernel's engine-repository templates at the new pin (`templates/engine-repository/`), and reports where they differ. Drift is then caught by tooling at the pin move, not found by hand.

## Why It Matters

A repository that falls behind the templates loses checks without anyone noticing: a guardrail the kernel's template selects goes unselected, the hook stops checking that the reviewer files are current, and `generated_files` names paths the tools no longer write, so generated files reach reviewers' diffs as if hand-written. Nothing reports it; it surfaces only when someone happens to compare.

## Context to Resume

Found during: A review of the standards repository's review configuration, 2026-12-28.

- Found in the standards repository (request 01a27cc1-6a21-72aa-b14b-cdf3a0253245). At its default branch's commit 345522b873164c81cf2080ca367d343c317d0dc3 (`convergence-engine-standards`, owned by the standards-driven-ai organization, https://github.com/standards-driven-ai/convergence-engine-standards/commit/345522b873164c81cf2080ca367d343c317d0dc3), against the kernel templates at that repository's pin, its `.engine-review.yaml` did not select `guardrail:external-claims`, its `generated_files` named the git-ignored per-harness renders under `.claude/` rather than `.agent-definitions/`, and its pre-commit hook did not run `engine-review write-reviewers --check`. A manual sweep found it; `convergence-engine-standards` pull request #13, "Select the external-claims guard, commit the reviewer files; MEM-1 in the use-case supplier backlog item" (owned by the standards-driven-ai organization, https://github.com/standards-driven-ai/convergence-engine-standards/pull/13, head d8728f35a024fd9bb8339ba64eb9fd61fbecf15e, read 2026-12-28), corrects it.
- The pin move itself: `backlog:kernel-pin-update` (refresh the kernel-owned files, run `engine-migrate` in the same pull request) and `decision:2026-11-24-documents-state-their-pins-and-pin-updates-are-a-separate-process`. `engine-migrate` converts files from an older shape (`guideline:shapes-and-migrations` § Migrating); this check is different, since a drifted file can be in the current shape and still differ from the template.
- Open questions: what counts as drift where a repository may choose (its guardrail selection, its surfaces, an engine's own hook steps), so that only kernel-owned parts are compared and a repository's own choices are not reported; whether the check reports, fails, or offers to rewrite the kernel-owned parts; and whether it runs only at a pin move or also in CI.

## Intended Shape

A check, run by the pin-update process (and possibly in CI), that compares the kernel-owned parts of a repository's review configuration and hooks with the templates at the pinned kernel and names each difference, telling a deliberate local choice from drift. It is part of `backlog:kernel-pin-update` when that is built, or a step that process runs.
