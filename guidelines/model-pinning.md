---
guideline_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9
guideline_slug: model-pinning
title: "Model Pinning"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: d517ab6a-f9d0-4432-97b9-66f1ae3e966a, document_title: "The consideration process is a kernel procedure, and models are pinned by discipline and capability grade"}
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known", backs_section: "Known Models"}
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known", backs_section: "The Kernel's Defaults"}
  - {document_kind: decision, document_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, document_title: "An experiment's subjects receive only what the experiment gives them"}
  - {document_kind: decision, document_uuid: 96e29958-62cb-4163-8571-bc576c083c5f, document_title: "Agent definitions are living documents, and a reviewer cites its guardrail at a version", backs_section: "Agent Definitions"}
---

# Model Pinning

Which model an agent runs on in each harness. Read it when writing an agent definition, when assigning models in a procedure run, and when a plan or provider lacks a model.

## Grades and Disciplines

- **A role names a capability grade, or `standard`, never a model.** The grades, most capable first, are in `registry:capability-grades`: `frontier`, `advanced`, `proficient`, `light`.
- **Pins are per discipline and per harness.** For each discipline, each harness lists its models at each grade, most preferred first, as full versioned names, never an alias (an alias resolves to whatever model is current). `default` stands for every discipline not named, and a discipline's own list for a grade replaces the default's for that grade.
- **A grade may hold several models.** The first available is the default; the lead may choose any of them and records the choice.
- **`standard` is a tag, per discipline,** naming which grade is standard for that work. A group may shift it: one group's standard for coding may be `proficient` and another's `advanced`.

## The Kernel's Defaults

In `model-grades.yaml`, shipped with the kernel. `standard` is `advanced` for every discipline.

| Grade | Claude Code | OpenCode |
| --- | --- | --- |
| `frontier` | `claude-fable-5-2` | none pinned |
| `advanced` | `claude-opus-5-5` | `moonshotai/kimi-k3.1-pro` |
| `proficient` | `claude-sonnet-5-5` | none pinned |
| `light` | `claude-haiku-5-5` | none pinned |

Kimi K3.1 Pro is named through the `moonshotai` provider. Its ID is in the model catalog OpenCode reads (models.dev, provider `moonshotai`, read 2026-12-08T10:30:00Z); no session has run it. Its grade against the others is not yet measured. It stays OpenCode's default while it is untested (§ Known Models), so an OpenCode session on the default pin can make no Assumption, Change, objection or backlog item in an official repository, and so no commit there, except in a run for evaluation; it works there on a tested model, or works in a workspace.

## Changing the Pins

A repository replaces any list, and any discipline's standard grade, in its `.engine-harness.yaml`:

```yaml
standard_grade:
  software-implementation: proficient
model_grades:
  software-implementation:
    claude-code:
      light: [claude-haiku-5-5, claude-sonnet-5-5]
```

A new harness gets its grades pinned in `model-grades.yaml` when it is added.

## Availability and Fallback

- **A person lists what their plan or provider lacks** in the git-ignored `.engine-harness.local.yaml`, at the main checkout's root (a worktree's own file adds to it): `unavailable_models: {claude-code: [claude-fable-5-2]}`. Claude Code's model-configuration documentation describes no command, setting or environment variable that lists a plan's models before a request: the `/model` picker shows the models an account may select, inside an interactive session only, and `availableModels` and an organization's restrictions narrow that list without exposing it (code.claude.com, "Model configuration" § Restrict model selection and § Checking your current model, https://code.claude.com/docs/en/model-config, read 2026-12-22). A gateway can list its own models, which the picker reads when `CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY=1` (same page, § Add a custom model option).
- **A grade with nothing available falls to a more capable grade first**: to each grade above it in turn, nearest first, then to each below it. `proficient` without Sonnet runs on `advanced`; `frontier`, with nothing above it, runs on `advanced` without Fable. A group that would rather spend less sets `advanced.grade_fallback_order` in `group-configuration.yaml` to `less-capable-first`, which tries the grades below first, then those above (`registry:configuration-keys` § group-configuration.yaml). When no grade offers a model, install stops and names what to pin.
- **Every fallback is recorded.** `engine-harness install` names it in its output and in the rendered file's front matter; `engine-harness models` prints each grade's models and any fallback, for the run to record (a procedure records its step `completed-on-fallback-model`). A delegation that fails because a model is missing is a fallback found late: list the model, install again and record the step again.

## Known Models

Every model a pin, an agent definition or a document names is a known model (`decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model`).

- **The list only grows.** The kernel's `known-models.yaml` maps each model ID it knows to `{tested_since: YYYY-MM-DD}` or `{}`; a repository adds its own in `.engine-harness.yaml`, `known_models: [ID, …]`. No entry is removed, since every document naming the model would then fail. Pins, an agent definition's `model` and its `harness_models` (normalised as `guideline:harness-support` § What Made a Document says) name listed models (`KNOWN_MODELS`).
- **Tested** means a recorded run has used the model: the kernel's list gives it `tested_since`, the day of the first document in the kernel whose `written_by` the harness wrote naming it, the agent form without `attested_in`. That document shows the run, since only a harness's shell running an agent on that model writes it; a backfill shows none, and neither does a pin. `KNOWN_MODELS` checks in the kernel that each model with `tested_since` has such a document. A model sessions used before any document here named it is tested on a member's statement instead: its entry adds `tested_basis: member-statement`, `tested_since` is the day of the statement, and `KNOWN_MODELS` asks no document of it. A model keeps its date after the pins move on, and pinning a model does not test it. A repository's own additions are never tested. No other standing is stored: which models are pinned now is read from the pins.
- **A run for evaluation** tests an untested known model: the branch that holds the run's documents gives the model `tested_since` in the kernel's `known-models.yaml`, the day of its first document there, so the creator and lint accept those documents on that branch, and the date lands with the documents that show the run or not at all. Until a formal process for evaluating a model exists (`backlog:a-formal-model-evaluation-process`), adding a model this way is ad hoc.
- **Which models agents use** is, for now, the maintainer's direction, within the pins and the tested models.
- **Where it matters.** A document made in an official repository names a tested model (`WRITTEN_BY`); in its own workspaces a group may use any known model. A document valid when it was made stays valid, since neither its model's entry nor its date ever goes.
- **Today** `claude-opus-5-5` is tested by a recorded run, from 2026-12-28, and Claude Fable 5.2, Claude Sonnet 5.5 and Claude Haiku 5.5 on the maintainer's statement, from 2026-12-29, which `decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model` records. Kimi K3.1 Pro and GLM-5.4 are pinned or named but untested, so an agent on one of them makes no document of these kinds in an official repository outside a run for evaluation.

## Agent Definitions

An agent definition in `.agent-definitions/agents/` (or the kernel's `.kernel-agent-definitions/agents/`, rendered in every repository that pins the kernel) names its model in one of three ways, whose fields are in `pattern:agent-definition-source` § Shape: a grade, one fixed model, or a harness's own model for it there, which wins over the other two in that harness. A role names a grade, or `standard`, never a model (§ Grades and Disciplines).

A definition whose model is named by whoever starts it names none of these: the kernel's `agent-definition:experiment-subject`, whose model each experiment's frame names (`guideline:consideration` § Roles and Grades).

`engine-harness install` renders each into every harness's agent file. In Claude Code a subagent runs on a pinned version through its definition's `model` field, which takes a full model ID such as `claude-opus-5-5`; a model Claude passes when it starts a subagent wins over that field but takes only an alias, which runs whatever version the alias points to, and `CLAUDE_CODE_SUBAGENT_MODEL` sets one model for every subagent whose definition names none (code.claude.com, "Create custom subagents" § Choose a model, https://code.claude.com/docs/en/sub-agents, read 2026-12-22).

## Guardrail Reviewers

Reviewers are pinned in `.engine-review.yaml` (`agent_models`): `default`, `by_agent`, `by_harness`, a harness's own model for every reviewer there, and `by_agent_in_harness`, one reviewer's own model in one harness. The two readers of a blind-reading guardrail run on different models in every harness, or `engine-review write-reviewers` refuses to write them. On OpenCode every reviewer runs on `moonshotai/kimi-k3.1-pro`, except the second explain-back reader, `guard-explain-back-reader-b`, on GLM-5.4 (`zhipuai/glm-5.4`). Both IDs are in the model catalog OpenCode reads (models.dev, providers `moonshotai` and `zhipuai`, read 2026-12-08T10:30:00Z). No session has run either.
