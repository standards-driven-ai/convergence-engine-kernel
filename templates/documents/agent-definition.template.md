---
agent_definition_uuid: $agent_definition_uuid
agent_definition_slug: $agent_definition_slug
title: $title_yaml
document_schema_version: 2
description: $description_yaml
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it. The fields and what each harness makes of them: pattern:agent-definition-source.
# model: claude-opus-5-5   one model by the kernel's ID (guideline:model-pinning § Agent Definitions); never beside model_grade
# model_grade: standard   a capability grade (registry:capability-grades) or `standard`, resolved per harness at install
# discipline: <discipline slug>   whose grade pins apply, beside model_grade
# lead_chooses_model: true   beside model_grade: also render one copy per further model the grade offers
# harness_models: {opencode: <provider/model>}   a harness's own name for the model it runs this agent on there
# tools: [read, grep, glob, shell]   some of read, glob, grep, shell, edit, web-fetch, web-search; left out, the harness's default set
# shell_commands: ["git diff *"]   the only shell commands it may run, `*` ending a prefix; needs shell in tools
# omits_instruction_files: true   starts the agent without the repository's and the person's instruction files, where the harness allows
# applies_guardrail: {document_kind: guardrail, document_uuid: <…>, document_title: "<…>", version: v<n>}   a reviewer's guardrail, at the version it was written from; written by `engine-review write-reviewers`
---

# $title

{The agent's instructions: what it does, what it reads, what it may and may not do, and what it reports.}
