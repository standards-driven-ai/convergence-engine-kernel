---
backlog_item_uuid: 302fb527-d15b-4bb2-8e5c-1c2ba09d2638
backlog_item_slug: rule-based-checks-in-rust
title: "Rewrite stable kernel tooling in Rust where a measured gain is worth it, run side by side first"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-01
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The kernel's tooling stabilizes, so a tool changes rarely enough that slower iteration costs little; or a tool's speed starts to matter on real repositories"
concerns: [efficiency, guardrails, change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Rewrite stable kernel tooling in Rust where a measured gain is worth it, run side by side first

## What

Rewrite in Rust the kernel tools, or the parts of them, whose speed gain is worth its cost, once they are stable: not necessarily all of the tooling. The rule-based checks are one candidate among the `engine-` tools. Measure first which tools would gain and by how much, on real repositories; then rewrite only where the gain pays for the change to the build. Each rewritten part runs side by side with the Python one for a while, and their results are compared.

## Why It Matters

- Speed where it is felt: the pre-commit hook, CI and every agent session run these tools, often many times a request.
- A second implementation run beside the first catches mistakes in either.
- Python lets the tooling change quickly while it still changes often. A rewrite made too early slows every change after it, and one made where speed does not matter pays the cost for nothing.

## Context to Resume

Found during: Planning, 2026-12-01.

- First recorded for the rule-based checks alone (planning, 2026-12-01). Broadened to stable kernel tooling generally at the maintainer's request (request 01a27cc1-6a21-72aa-b14b-cdf3a0253245). The slug is kept as it was: the record tools have no rename for a backlog item.
- Every engine runs the Python checks: `decision:2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance`.
- Python stays while the tooling changes often. The trigger is either the tooling stabilizing or a tool's speed starting to matter, whichever comes first, and it applies tool by tool.
- **Measure first.** The kernel already times some tools at scale on synthetic repositories: `task benchmark` (lint, with each YAML loader), `task benchmark-history` (lint's reads of a long history), `task benchmark-context` (`engine-context-retrieval`). `backlog:module-lock-and-load-costs` records lock and load costs. Before choosing, add timings on real repositories (the kernel, the standards repository and the engines, at their current size): which tools take the time, which part of each (parsing YAML and Markdown, walking git history, the checks themselves), and what share of a pre-commit run, a CI run and a session each takes. Then estimate what a rewrite would gain for each: a prototype of the hottest part, timed against the Python one on the same input, rather than a general claim about the two languages. A cheaper fix inside Python (a C-backed loader, a cache, a better algorithm) is weighed first; libyaml's loader is already measured in `task benchmark`.
- **Side by side.** For a while, both implementations run on the same input, in CI and on request, and any difference in their results fails loudly until one is fixed. The Python one is retired only after a period with no difference.

## Intended Shape

- A measurement, recorded, naming each tool's time on real repositories and the gain a Rust rewrite would bring, with the tools worth rewriting chosen from it.
- How it changes the build, weighed before any rewrite, and settled in a Decision: how the Rust code is packaged and reaches an engine (inside the Python package or as a separate program), whether that means built packages for each platform and which platforms, what CI then builds and tests, and what a contributor must install to work on the kernel. A repository that pins the kernel must still install it frozen, under the 14-day release age.
- The chosen tools rewritten one at a time, each run side by side with the Python one until their results have agreed for a set period, then the Python one retired.
