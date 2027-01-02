---
backlog_item_uuid: 8f6c7b76-bd18-43d4-8b21-9ae167dddac1
backlog_item_slug: engine-review-template-names-whose-selection-it-starts-from
title: "The engine review template's starting selection does not cite its owner"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The next change to templates/engine-repository/dot-engine-review.yaml.tmpl"
concerns: [sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 10937579-5e30-42bf-afdb-15a37b226512, document_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
---

# The engine review template's starting selection does not cite its owner

## What

`templates/engine-repository/dot-engine-review.yaml.tmpl` introduces its guardrail selection with the comment "The kernel's selection for its own repository, as a starting point; select what applies here." The comment states a fact about another file, the kernel's own `.engine-review.yaml`, without citing it, so a reader of a generated engine cannot tell where the selection came from or check that it still matches.

## Why It Matters

`decision:2026-12-08-statements-about-the-outside-world-are-cited-to-their-owner` puts configuration comments under the sourcing standard. Once the kernel's selection changes, an engine's copy says it is the kernel's selection when it no longer is.

## Context to Resume

Found during: A kernel session, on a maintainer's direction, 2026-12-09.

- The comment sits above `guardrails:` in the template, so every engine scaffolded from it carries the comment.

## Intended Shape

The comment cites its owner, the kernel's `.engine-review.yaml` at the kernel commit the engine was scaffolded from (or says the selection is a starting point the kernel's scaffold chose, citing the scaffold), so the statement stays true after the kernel's selection changes.
