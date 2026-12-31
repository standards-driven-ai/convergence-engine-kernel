---
backlog_item_uuid: 3eb332d9-8e05-4f7b-9f22-c7d43cb8f89e
backlog_item_slug: review-standards-for-facets
title: "Every pre-existing standard is reviewed for facets"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The facets framework merges into the kernel"
concerns: [standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: 6410e4fe-75a8-4dd3-8e4a-ffab63839199, document_title: "Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force"}
---

# Every pre-existing standard is reviewed for facets

## What

Review every standard written before facets existed for conditions its core silently assumes: every standard module in the standards repository, and every engine-held guideline and pattern in each engine repository (software design, software implementation, software product, steward, writing, content release, correspondence, career development, video production, visual identity). For each, move what holds only for one facet instance into a conditional part keyed to it, define the facet types and instances it needs in a facet registry held by a module that asserts none, add `asserts_facet_instances` where selecting the module means the instance occurs, and reclassify by the core alone. Alternatives a module offers (cursor or offset paging) become instances of one facet type.

## Why It Matters

Until each is reviewed, a module selected for one project hands that project rules for conditions it does not have (a DynamoDB rule to a Postgres project, an API Gateway rule to a container service), and a shared rule can be reached only by selecting a module about something else. The framework makes the split possible; only the review makes the existing standards composable.

## Context to Resume

Found during: Adding facets to the kernel.

- What a facet type, a facet instance and a conditional part are, and how to write them: `guideline:standard-modules` § Facets; the shapes: `artifact-types/registry.md` § Facets and Conditional Parts; why: `decision:2026-12-09-facets-make-standard-modules-composable`.
- Where to look first: every `## When …` section of a guideline or pattern (each is a conditional part already in all but form), every example given "in JSON" or for one product, and every statement naming a product its module is not about.
- The test for where a statement belongs: would it still bind if this module were not selected and the facet instance were in force? Then it belongs to the module that governs the instance's product.
- Known starting set: the http-apis, events-and-messaging and dynamodb-item-design modules being restructured alongside this framework hold 7 `## When …` sections under 4 conditions (JSON payloads, AWS Lambda handlers, a DynamoDB consumer store, EventBridge transport).
- `guardrail:standard-form` asks of each changed document in a module whether its core assumes a facet instance; this review covers the documents no change has touched.

## Intended Shape

One pull request per repository, each listing every document reviewed with its outcome (core already stands alone; parts split out to which facet instances; statements moved to another module, with that module's backlog item). Done when every module and engine-held standard in the list above has been reviewed once, and the facet registries in force define every facet instance a part is keyed to.

- **Target:** the review above, complete across the standards repository and every engine repository.
- **Trigger:** this framework merging into the kernel, then each repository moving its kernel pin to a commit that has it.
- **Gap meanwhile:** standards keep conditions in their cores and in `## When …` sections, so selecting a module may hand a project rules for conditions it does not have; `guardrail:standard-form` catches it only in documents a change touches.
