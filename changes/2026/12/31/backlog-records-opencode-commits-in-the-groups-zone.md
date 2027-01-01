---
change_uuid: 01a2cc71-8209-739c-9778-358720f965cf
change_slug: backlog-records-opencode-commits-in-the-groups-zone
title: "The backlog records OpenCode sessions committing in the group's zone through a plugin or a wrapper"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: fe710def-4afb-42a0-bf42-1291533f28de, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "Backlog Item", version: v9+0291ef}
  - {document_kind: guideline, document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, document_title: "Sourcing and Citation", section: "Citation Form", version: v3+509997}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The backlog records OpenCode sessions committing in the group's zone through a plugin or a wrapper

## Change

The backlog gains `backlog:opencode-sessions-commit-in-the-groups-zone`: an OpenCode session's commits dated in the group's commit zone by default, as a Claude Code session's are, through a plugin the harness installer writes or, failing that, a wrapper. It cites OpenCode's configuration page, which has no key for a shell's environment, and its server plugin page, whose shell hook `create.before` may set one.

## Rationale

The request ruled that OpenCode's parity with Claude Code on commit dates be recorded as a backlog item, through a plugin or a wrapper, citing OpenCode's configuration documentation as read. Reading the plugin documentation as well found the hook that makes a plugin the likely route, so the item records it with its source and marks it untested. It follows `artifact-types/registry.md` § Backlog Item, and Sourcing and Citation § Citation Form for each page read.

## Consequences

Nothing changes in the tools: an OpenCode session's commits are still caught by the commit hook alone until the item is built.
