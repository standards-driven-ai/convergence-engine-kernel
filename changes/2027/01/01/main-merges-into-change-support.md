---
change_uuid: 01a2cf16-4356-742d-b41f-afacdb0196b1
change_slug: main-merges-into-change-support
title: "Main's experiment subject and backlog items are brought to the document shapes"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control, decision-records]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, effect: corrected}, {document_uuid: 10105e3a-590b-40af-a176-1bd6e65789a5, effect: added}, {document_uuid: 6762184e-f919-4d75-93be-675d8ab99b40, effect: corrected}, {document_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9, effect: corrected}, {document_uuid: 0041f62a-cb11-4c82-9264-885655a2f7d8, effect: corrected}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Main's experiment subject and backlog items are brought to the document shapes

## Change

The merge of the default branch brings kernel pull requests #19, #20 and #22 into this request, and brings what they added to the shapes this request defines:

- **The experiment subject.** The default branch wrote the experiment subject's definition in the shape before documents, so the merge leaves it out and the next commit adds it back as an agent definition document, made by `engine-document new agent-definition`, with `omits_instruction_files: true`. The merge itself adds the field to the `agent_definition` kind in `document-kinds.yaml`, its template and `pattern:agent-definition-source`; the parser reads it beside `identity`, and OpenCode's renderer names its gap while keeping the main session's empty body.
- **Citations.** Once the definition is a document, its bare slug in `decision:2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them`, `guideline:consideration`, `guideline:model-pinning` and `guideline:stop-guard` is cited by its kind, in that same commit. A merge names every Change that touched a path it resolved, so the sealed Decision's correction is that later commit, the one commit under this Change alone, and its mark names it (`guideline:members-and-grants` § Ratifying a Record, 4). `backlog:pin-move-checks-review-configuration-against-templates` cites a Decision by its current name and title.
- **In the merge itself.** The merge resolved the rest, which this Change's own commits do not touch, so it does not list them: the default branch's harness notes 20 and 21 of `guideline:harness-support` keep their numbers, which the sealed Decision cites, and this request's note on the agent's name and model becomes note 22; the default branch's five backlog items and `pattern:stop-guard-commands` are raised by `engine-migrate` to the document header; `decisions/registry.md` lists the experiment Decision once, sorted; both rendered OpenCode agents stay ignored. The merge names this Change and each Change whose commits touched a path it resolved (`guideline:changes-and-commits` § Merges, Squashes and Rebases).

## Rationale

The request merges the default branch once, before it merges, so its conflicts are resolved in one place. Each addition keeps its meaning; only its shape, its citations and one note's number change to fit this request's vocabulary.

## Consequences

The experiment subject is rendered and left alone by the stop guard as on the default branch. Kernel #21's setting classes are not on the default branch yet, so none is applied here.
