---
pattern_uuid: d9bb34fd-2dbb-40c7-b2c5-23b3ea669408
pattern_slug: agent-definition-source
title: "An Agent or Skill Definition Source"
document_schema_version: 5
scope: {scope_kind: repository-wide}
standing: active
pattern_type: data-shape
governed_by:
  - {document_kind: decision, document_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, document_title: "An experiment's subjects receive only what the experiment gives them"}
---

# An Agent or Skill Definition Source

## Applies To

The one harness-neutral source of an agent or a skill a repository needs, which `engine-harness install` renders into each harness's own files. Written by hand for an engine's own agents, or by `engine-review write-reviewers` for the battery's reviewers. An agent's source is a document of the `agent_definition` kind (`document-kinds.yaml`); a skill's is not. How it is rendered per harness: `guideline:harness-support` § Agent and Skill Definitions. Why: `decision:2026-12-05-agents-and-skills-are-defined-once-and-rendered-per-harness`, `decision:2026-12-22-agent-definitions-are-living-documents`.

## Shape

A Markdown file: plain data in YAML front matter, the instructions in the body. An agent's body opens with its title as the H1, and its instructions follow.

| Source | Fields |
| --- | --- |
| `.agent-definitions/agents/{slug}.md` (the kernel's own: `.kernel-agent-definitions/agents/{slug}.md`) | `agent_definition_uuid` (written by `engine-document new agent-definition`, or by `engine-review write-reviewers` for a reviewer), `agent_definition_slug` (the file's name and the agent's name; lowercase words joined by hyphens), `title`, `document_schema_version`, `description`, and optionally `model` (the kernel's model ID) or `model_grade` (with `discipline` and `lead_chooses_model`), `harness_models` (`guideline:model-pinning` § Agent Definitions), `tools` (some of `read`, `glob`, `grep`, `shell`, `edit`, `web-fetch`, `web-search`; left out, the harness's default set), `shell_commands` (the only shell commands it may run, `*` ending a prefix; needs `shell` in `tools`), `omits_instruction_files` (`true` to start the agent without the repository's and the person's instruction files, where the harness allows; left out, `false`) and, for a reviewer, `applies_guardrail` (the guardrail it applies, a reference object at a version) |
| `.agent-definitions/skills/{name}.md` | `name`, `description` |

`agent-definition:engine-lead` is the main session's definition, told apart by its slug, which `engine-harness install` never renders as a subagent (`guideline:harness-support` § Agent and Skill Definitions); give no other agent that slug. Any other field is refused, so nothing is lost by a typing slip. Lint reports what `engine-harness install` would refuse (`AGENT_DEFINITION`), and the record header's own checks apply.

## Example

`.agent-definitions/agents/schema-checker.md`:

```markdown
---
agent_definition_uuid: <written by engine-document new agent-definition>
agent_definition_slug: schema-checker
title: "Schema Checker"
document_schema_version: 1
description: Checks that each changed item schema follows the engine's item-schema pattern.
model_grade: standard
discipline: software-design
tools: [read, grep, shell]
shell_commands: ["task context -- *"]
---

# Schema Checker

Read the review context first, then each changed schema file, and report in the shape `pattern:review-findings` states.
```

## Conformance Question

> Does an agent's front matter open with `agent_definition_uuid`, `agent_definition_slug` (equal to the file's name) and `title`, hold `description` and otherwise only the optional fields this pattern lists, with `shell_commands` only where `tools` includes `shell`, and does its body open with the title as its H1 followed by the instructions (a skill: `name`, `description`, the instructions)? Answer yes or no.
