---
change_uuid: 01a29fd5-390f-72b1-9d5e-171071ad5ece
change_slug: model-pinning-cites-claude-codes-subagent-documentation
title: "Model pinning cites Claude Code's documentation on subagent models"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing]
covers_documents: [{document_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9, effect: corrected}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
conforms_to:
  - {document_kind: guideline, document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, document_title: "Sourcing and Citation", version: v1+509997}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Model pinning cites Claude Code's documentation on subagent models

## Change

`guideline:model-pinning` replaces its two `TODO(verify)` markers with citations of Claude Code's documentation: § Agent Definitions cites "Create custom subagents" on how a subagent's model is chosen, and § Availability and Fallback cites "Model configuration" on there being no documented way to read a plan's models before a request.

## Rationale

The request asked that the vendor citation in § Agent Definitions be found or its gap recorded, with no `TODO(verify)` left. The documentation was read on 2026-12-22. It also showed that the earlier wording overstated the rule: a definition's `model` pins a version, while the model Claude passes when it starts a subagent takes only an alias and wins over the definition, and `CLAUDE_CODE_SUBAGENT_MODEL` sets one model for subagents whose definition names none. The text now says so.

## Consequences

A reader can check both statements at their source. No rule changed.
