---
backlog_item_uuid: 2f7497cf-f811-40a1-b35b-f0835a648256
backlog_item_slug: found-during-activities-as-a-vocabulary
title: "A closed vocabulary for the activity that found a backlog item"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-23
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "a query, measure or review needs to group or filter backlog items by the activity that found them; or on request"
concerns: [vocabulary]
cites_decisions:
  - {document_kind: decision, document_uuid: 761cbdd8-aad2-412d-8ef5-abecec1c423a, document_title: "A document names what made it: an agent definition at a version and the model, or a member"}
---

# A closed vocabulary for the activity that found a backlog item

## What

A backlog item's "Found during: …" note says, in free text, the activity whose work turned the item up. The activities recur (planning, a consideration, a review battery run, an audit or review, building a change, a ruling, a measurement), but each note names its own in its own words, so nothing can read them. A closed vocabulary of those activities, a registry the note or a field draws from, would let a tool group and filter items by how they were found.

## Why It Matters

Without one, a question such as which items the review battery found, or how many came from planning rather than from building, needs a person to read all 98 notes in the kernel's backlog (counted 2026-12-23), and the same activity is named several ways ("Planning, 2026-11-27", "The kernel's early planning"; "Review battery on …", "The review battery's re-run over …"). The cost of leaving it is small while nothing asks such questions; it grows with each item recorded in free text, since each would need classifying later.

## Context to Resume

Found during: The maintainer's rulings on the change that names what made a document.

- `decision:2026-12-22-a-document-names-what-made-it` replaced a backlog item's free-text `discovered_by` with `written_by`, which names the agent and model or the member that made the document, not the activity; the step `records-name-what-made-them` moved the old text into § Context to Resume as "Found during: …", since it named no agent, model or member.
- `discovered_by_document` (`registry:kept-relationship-field-names`) already names the document whose work found an item, where one exists; an activity often has no record of its own (planning, a session on direction), which is why a vocabulary would sit beside it rather than replace it.
- The notes in the kernel today fall into a handful of activities: planning; a consideration; a review battery run; an audit or review of existing work; building or migrating a change; a ruling; a measurement; a session's own direction. Some notes carry a date, some a subject, some both.
- Open questions: whether the activity becomes a header field (a schema change to `backlog_item` under `guideline:shapes-and-migrations`, with a migration step classifying existing notes, or leaving them unclassified) or stays in the body with a fixed leading word; whether other kinds that record where they came from would share the vocabulary; and who classifies the existing notes, since a step cannot infer an activity from free text reliably.

## Intended Shape

A registry in `registries/` listing the activities, each with its meaning, and a way for a backlog item to name one: most likely an optional header field drawing from it, written by `engine-document new backlog`, with the free-text note kept for the detail (date, subject). Existing notes would be classified by a person or left as they are, never guessed by a migration step.
