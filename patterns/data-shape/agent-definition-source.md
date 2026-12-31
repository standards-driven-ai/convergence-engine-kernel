---
pattern_uuid: d9bb34fd-2dbb-40c7-b2c5-23b3ea669408
pattern_slug: agent-definition-source
title: "An Agent or Skill Definition Source"
record_schema_version: 2
scope: repository
standing: active
pattern_type: data-shape
related_paths: [src/convergence_engine_kernel/harness/definitions.py]
governed_by:
  - {record_kind: decision, record_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, record_title: "An experiment's subjects receive only what the experiment gives them"}
---

# An Agent or Skill Definition Source

## Applies To

The one harness-neutral source of an agent or a skill a repository needs, which `engine-harness install` renders into each harness's own files. Written by hand for an engine's own agents, or by `engine-review write-reviewers` for the battery's reviewers. How it is rendered per harness: `guideline:harness-support` § Agent and Skill Definitions. Why: `decision:2026-12-05-agents-and-skills-are-defined-once-and-rendered-per-harness`.

## Shape

A Markdown file: plain data in YAML front matter, the instructions in the body.

| Source | Fields |
| --- | --- |
| `.agent-definitions/agents/{name}.md` | `name` (the file's name; lowercase words joined by hyphens), `description`, and optionally `model` (one model by the kernel's ID) or `model_grade` (a grade or `standard`, with `discipline` when the work belongs to one, and `lead_chooses_model: true` to render one more copy, `{name}-{model}`, for each further model the grade offers), `harness_models` (a harness's own name for the model it runs this agent on there, which wins over the other two in that harness; which to use: `guideline:model-pinning` § Grades and Disciplines and § Agent Definitions), `tools` (some of `read`, `glob`, `grep`, `shell`, `edit`, `web-fetch`, `web-search`; left out, the harness's default set), `shell_commands` (the only shell commands it may run, `*` ending a prefix; needs `shell` in `tools`) and `omits_instruction_files` (`true` to start the agent without the repository's and the person's instruction files, where the harness allows; left out, `false`) |
| `.agent-definitions/skills/{name}.md` | `name`, `description` |

Any other field is refused, so nothing is lost by a typing slip.

## Example

`.agent-definitions/agents/schema-checker.md`:

```markdown
---
name: schema-checker
description: Checks that each changed item schema follows the engine's item-schema pattern.
model_grade: standard
discipline: software-design
tools: [read, grep, shell]
shell_commands: ["task context -- *"]
---

Read the review context first, then each changed schema file, and report in the shape `pattern:review-findings` states.
```

## Conformance Question

> Does this file's front matter hold `name` (equal to the file's name), `description`, and otherwise only the optional fields this pattern lists, with `shell_commands` only where `tools` includes `shell`, and the agent's instructions in the body? Answer yes or no.
