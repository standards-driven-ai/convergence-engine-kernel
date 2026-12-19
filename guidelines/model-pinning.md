---
guideline_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9
guideline_slug: model-pinning
title: "Model Pinning"
record_schema_version: 2
standing: active
governed_by:
  - {record_kind: decision, record_uuid: d517ab6a-f9d0-4432-97b9-66f1ae3e966a, record_title: "The consideration process is a kernel procedure, and models are pinned by discipline and capability grade"}
  - {record_kind: decision, record_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, record_title: "An experiment's subjects receive only what the experiment gives them"}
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

Kimi K3.1 Pro is named through the `moonshotai` provider. Its ID is in the model catalog OpenCode reads (models.dev, provider `moonshotai`, read 2026-12-08T10:30:00Z); no session has run it. Its grade against the others is not yet measured.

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

- **A person lists what their plan or provider lacks** in the git-ignored `.engine-harness.local.yaml`, at the main checkout's root (a worktree's own file adds to it): `unavailable_models: {claude-code: [claude-fable-5-2]}`. Claude Code's settings and model-configuration documentation describes no way to read a plan's models before a request (TODO(verify): the pages searched and the date are not recorded).
- **A grade with nothing available falls to a more capable grade first**: to each grade above it in turn, nearest first, then to each below it. `proficient` without Sonnet runs on `advanced`; `frontier`, with nothing above it, runs on `advanced` without Fable. A group that would rather spend less sets `advanced.grade_fallback_order` in `group-configuration.yaml` to `less-capable-first`, which tries the grades below first, then those above (`registry:configuration-keys` § group-configuration.yaml). When no grade offers a model, install stops and names what to pin.
- **Every fallback is recorded.** `engine-harness install` names it in its output and in the rendered file's front matter; `engine-harness models` prints each grade's models and any fallback, for the run to record (a procedure records its step `completed-on-fallback-model`). A delegation that fails because a model is missing is a fallback found late: list the model, install again and record the step again.

## Agent Definitions

An agent definition in `.agent-definitions/agents/` (or the kernel's `.kernel-agent-definitions/agents/`, rendered in every repository that pins the kernel) names one of:

- `model_grade`: a grade or `standard`, with `discipline` when its work belongs to one, and `lead_chooses_model: true` to render one more copy, `{name}-{model}`, for each further model the grade offers;
- `model`: one model by the kernel's ID;
- `harness_models`: a harness's own name for the model it runs this agent on there, which wins over the other two in that harness.

A definition whose model is named by whoever starts it names none of these: the kernel's `experiment-subject`, whose model each experiment's frame names (`guideline:consideration` § Roles and Grades).

`engine-harness install` renders each into every harness's agent file. In Claude Code a subagent runs on a pinned version only through its agent definition (TODO(verify): code.claude.com/docs/en/sub-agents).

## Guardrail Reviewers

Reviewers are pinned in `.engine-review.yaml` (`agent_models`): `default`, `by_agent`, `by_harness`, a harness's own model for every reviewer there, and `by_agent_in_harness`, one reviewer's own model in one harness. The two readers of a blind-reading guardrail run on different models in every harness, or `engine-review write-reviewers` refuses to write them. On OpenCode every reviewer runs on `moonshotai/kimi-k3.1-pro`, except the second explain-back reader, `guard-explain-back-reader-b`, on GLM-5.4 (`zhipuai/glm-5.4`). Both IDs are in the model catalog OpenCode reads (models.dev, providers `moonshotai` and `zhipuai`, read 2026-12-08T10:30:00Z). No session has run either.
