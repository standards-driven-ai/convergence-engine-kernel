---
backlog_item_uuid: 943e1298-250e-493d-b1a7-1acd80923843
backlog_item_slug: review-battery-remaining-tools
title: "The review battery's remaining tools and its adoption by engines"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-27
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "When the first engine built moves its kernel pin to a kernel that holds `engine-review`"
concerns: [guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails", section: Consequences}
---

# The review battery's remaining tools and its adoption by engines

## What

The battery's tools are in the kernel: scope, review context and reviewer files; hybrid and shadow modes (`run-hybrid`, `compare`, `evaluate`) behind the closed-question gates; `explain-back`, which writes the blind readers' task for the session's subagents; `report-costs`; version-bump-only files left out of the reviewed diff; the run log as a record kind with `new-run-log`; guardrail fixtures with `run-fixtures`; the scaffold's `.engine-review.yaml`, reviewer files, `review` task and CI workflow for new engines; and the scaffold's `guardrails/` package, whose hybrid guardrails `run-hybrid` runs beside the kernel's (`engine_guardrails`). Still to do:

- **The first engine built switches to the kernel's tool** (its own repository and pull request; plan below).
- **An engine's own rule-based lint checks, run by `engine-lint`.** The scaffold's `guardrails/` package is their home, as it is already the home of an engine's own hybrid guardrails (`guideline:engine-guardrails`). Loading them needs the kernel to run check providers from a standard module an engine holds, which the standard module manifest and loader provide (`artifact-types/registry.md` § Standard Module Manifest); with it, the scaffold adds the standard module manifest declaring a `rules.py` provider in `guardrails/` and lists it under `extensions:` in `.engine-lint.yaml`.
- **A live hybrid run in the kernel.** Hybrid mode has run only against stubs here. The key is available: the kernel reads `JEV_API_KEY` from the environment or from a git-ignored `.env` in its main checkout.
- **Not ported:** the first engine built's closed questions over images, its MCP server over closed questions, and its blind import bundle. Each moves only when a second engine needs it.

## Why It Matters

Until the first engine built switches, it keeps a second copy of the battery tooling, which drifts from the kernel's.

## Context to Resume

Found during: Moving the review battery into the kernel (`decision:2026-11-27-the-review-battery-is-a-kernel-tool`).

The source is the first engine built's `tooling/src/engine_review/`. Settled: `decision:2026-11-27-the-review-battery-is-a-kernel-tool`, `decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates` and `decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned` (the last two drafts awaiting ratification).

## Intended Shape

The switch, in the first engine built's repository, on its own branch and pull request:

1. **Pin.** Move its kernel pin to a kernel commit that holds `engine-review`.
2. **Configuration.** Write `.engine-review.yaml` in the kernel's shape: `surfaces` from its surfaces registry, `guardrails` from each guardrail's `applies_to`, `agent_models` from its model pins, its `explain_back.command` dropped (the readers run as the session's subagents), `closed_questions` from its closed-question settings block (keys renamed: `max_questions_per_request` to `maximum_questions_per_request`, `max_parallel_requests` to `maximum_parallel_requests`), `default_mode` and `change_signer`.
3. **Guardrails.** Delete each of its guardrails the kernel now defines under the same or a successor slug, selecting the kernel's instead; convert the rest to the kernel's `guardrail` kind (`review_pass` in place of `runs` and `applies_to`), under slugs the kernel does not use. Its contract guardrail gives way to `guideline:review-battery`.
4. **Hybrid guardrails.** Its hybrid guardrails read its own owner index, which the kernel's `GuardrailContext` does not carry. Keep them in its own Python behind a thin command named for the engine that calls the kernel's `run_hybrid` with them beside `kernel_hybrid_guardrails()`, passing its personal-details leak terms with the forbidden strings; move one into the kernel only once it needs nothing engine-specific.
5. **Gates.** Its workspace permission (`workspace_content` under the closed-question settings in a workspace's `config.yaml`) becomes `closed_questions.workspace_content_permitted_by` in the workspace's `.engine-review.yaml`, the member's mark with capability `permit-workspace-content`; a session confirms with the workspace's owner before moving it.
6. **Generated files.** Run `engine-review write-reviewers`; delete its own agent definitions, skill and the `engine_review` standard modules the kernel now provides, keeping images, the MCP server and the blind import bundle.
7. **Check.** Run the battery in `shadow` on a recent pull request, and `evaluate` against its existing references, comparing with its last recorded scores before deleting its copies.

Open for the maintainer before the switch: whether its thirteen existing run logs are migrated to the record kind (a minted `run_log_uuid` each) or moved where lint does not read them.
