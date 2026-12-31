---
backlog_item_uuid: bc4b2234-bff5-45cf-8537-1f7d94d529a0
backlog_item_slug: model-and-harness-support
title: "Engines that state the models they were tested with, and models accepted by sample cases"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first live run of a non-Claude model on OpenCode, or the open-source release"
concerns: [guardrails, repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Engines that state the models they were tested with, and models accepted by sample cases

## What

Built, and no longer part of this item:

- Agents and skills defined once and rendered per harness, Claude Code and OpenCode (`decision:2026-12-05-agents-and-skills-are-defined-once-and-rendered-per-harness`, `guideline:harness-support` § Agent and Skill Definitions); an agent's `harness_models` names its model on one harness.
- Model pins per discipline, harness and capability grade (`guideline:model-pinning`, `model-grades.yaml`): OpenCode's advanced grade is `moonshotai/kimi-k3.1-pro`; blind reader B runs on `zhipuai/glm-5.4` there.
- The stop guard's OpenCode plugin, and the per-harness feature matrix (`guideline:harness-support`); blind readers headless on OpenCode (note 13).

Remaining:

- Each engine version states the models it was tested with and the models it supports; using a model not listed as tested shows a warning that the engine may not perform as expected.
- Accept a model for a kind of work only if it passes that work's sample cases (the guardrail fixtures, `pattern:guardrail-fixture`, are the first such cases).
- Run the OpenCode pins live: no session has yet run Kimi or GLM through OpenCode (below).

## Why It Matters

More people can test and use convergence engines if the engines are not tied to one provider. A stated test record tells a member what to expect before they rely on an untested model, and `guideline:harness-support` counts a harness supported only once its models have been tested with the engines.

## Context to Resume

Found during: Planning, 2026-11-25.

- First end-to-end test of Kimi on OpenCode (2026-12-08): not run. OpenCode v2.4.4 is installed, but its only provider here is OpenCode's own free models (`opencode models`); `--model moonshotai/kimi-k3.1-pro` is refused (`Model unavailable`). What a maintainer sets up, with no key in any file:
  - A Moonshot AI API key, given to OpenCode either through `opencode auth login`, choosing Moonshot AI (stored in OpenCode's own credential store) or as `MOONSHOT_API_KEY` in the shell that starts OpenCode. The models.dev catalog OpenCode reads names provider `moonshotai`, that variable, base URL `https://api.moonshot.ai/v1`, and model `kimi-k3.1-pro` (github.com/anomalyco/models.dev `providers/moonshotai/provider.toml` and `models/`, read 2026-12-08); opencode.ai/docs/providers has no Moonshot section (read 2026-12-08).
  - For blind reader B, likewise `zhipuai` with `ZHIPU_API_KEY` (model `glm-5.4`, same catalog).
  - With the background service, an environment variable reaches it only after `opencode service set env` and `opencode service restart` (opencode.ai/docs/rules, read 2026-12-08); `--standalone` runs read the calling shell.
  - Check: `opencode models | grep moonshotai/kimi-k3.1-pro` lists it.
- Then, in a kernel worktree: `uv run --frozen engine-harness install --harness opencode`; `opencode run --standalone --archived --model moonshotai/kimi-k3.1-pro "Run task lint and report its output"` (one engine's lint); and one guardrail, `engine-review explain-back` and the `headless` line it prints for reader A. Record here what works and what breaks.

## Intended Shape

A tested-and-supported model list in each engine version, a warning from the harness install when the member's model is not on it, and a sample-case run that adds a model to it.
