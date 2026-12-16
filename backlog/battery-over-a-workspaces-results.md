---
backlog_item_uuid: 6ddac6be-cde1-4ccb-8028-7f264f5dccdc
backlog_item_slug: battery-over-a-workspaces-results
title: "The review battery runs over a workspace's results"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "The product and design engines, reporting to the kernel through the steward"
trigger: "An engine's results first need the battery in a workspace, or on-request; raised by the product and design engines"
concerns: [guardrails]
related_records:
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
  - {record_kind: guideline, record_uuid: 28f60420-5250-4e55-bf34-c28d56f9f2d2, record_title: "An Engine's Own Guardrails"}
---

# The review battery runs over a workspace's results

## What

The review battery cannot run over the results an engine writes into a workspace. `engine-review` and the guardrail definitions assume the repository under review is an engine (or the kernel): `.engine-review.yaml` is written by `engine-scaffold create` for an engine, its `surfaces` map an engine's layout (`records`, `templates`, `tooling`, `guidance`), and each guardrail's checklist reads an engine's conventions (its `CLAUDE.md` working agreements, its templates, its tooling). A workspace holds an engine's results (use cases, designs, product records) under its own layout, has no scaffolded `.engine-review.yaml`, and its guardrails, if any, are not the ones that judge those results.

## Why It Matters

The known gap meanwhile: an engine's results land in a workspace with lint as their only automatic check; no guardrail reads them, so the questions a battery answers (does the content follow its kind, do its citations support it, is there a hidden choice) go unasked for exactly the output the engines exist to produce. The product and design engines both raised it (the steward's request 01a27cc1-6a21-72aa-b14b-cdf3a0253245; secondhand, TODO(verify) against those engines' own reports).

## Context to Resume

- Raised by the product and design engines, as relayed in the steward's request 01a27cc1-6a21-72aa-b14b-cdf3a0253245 (secondhand, TODO(verify)); the exact commands they ran and the refusals they met were not recorded with the report and should be asked for (from those two engines, through the steward, which holds request 01a27cc1-6a21-72aa-b14b-cdf3a0253245), or reproduced, before designing.
- What exists: `guideline:review-battery` § Selecting Guardrails (the `.engine-review.yaml` keys), § Battery Modes (a workspace's content goes to the closed-question service only with `closed_questions.workspace_content_permitted_by`), § Standard Module Closed-Question Guardrails (a standard module's checks already run on a workspace's records of its kinds). `guideline:engine-guardrails` covers an engine's own guardrails, which run in the engine's repository.
- Options to weigh: (a) a workspace `.engine-review.yaml` written by workspace setup, with surfaces from the workspace's kinds and their homes; (b) an engine's guardrails, or a result kind's standard module, carried to the workspace that holds its results, selected there like a standard module; (c) the battery run from the engine's repository over a workspace path.
- Constraint: privacy. A workspace holds personal data; its guardrails' agents read it on the session's models, and the closed-question gates stay fail-closed.

## Intended Shape

`engine-review scope`, `write-context` and the guardrail selection work in a workspace: the workspace selects guardrails over surfaces drawn from its record kinds' homes, the guardrails that judge an engine's results are available there (from the engine or from the result kind's standard module), and a battery over a workspace's results reports `full` only when they all ran. A test runs a battery's scope and context over a fixture workspace holding one result of each engine kind.
