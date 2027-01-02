---
change_uuid: 01a2bff0-0668-76b1-a5c7-408752e9ca9f
change_slug: token-efficiency-checks-decisions-for-noise
title: "Token efficiency checks each changed Decision for a passage it loses nothing without"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, guardrails]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 308708dc-a816-4efe-95c2-7a16070cb644, effect: altered}, {document_uuid: 06f5f420-868a-41df-bb34-18fc19554550, effect: added}, {document_uuid: 8390e387-6e18-4442-8665-c6957c90fca6, effect: altered}, {document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Token efficiency checks each changed Decision for a passage it loses nothing without

## Change

`guardrail:token-efficiency` gains a checklist item: a changed Decision holds no passage it loses nothing without, tested by removing the passage and asking whether the Decision keeps its purpose, its clarity, its ruling, every reason for or against an option and the weighing between them. A passage is judged by what it does wherever it sits, under an option, in the Rationale or in the Decision section: one that records how a view was formed or an act already done, and bears on nothing in the ruling, is noise; evidence a reason rests on, such as a trial result or a measurement, never is. A passage that fails the test is a `violation`; the guardrail's other findings stay `advisory`. Its reviewer, `agent-definition:guard-token-efficiency`, is rewritten by `engine-review write-reviewers` and installed. The draft directive `decision:2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut`, added here, backs it and revises the earlier Decision behind `guideline:writing-documents` § Decisions, 7; the guideline's sharpened rule 7 is committed under `change:a-living-standard-takes-its-standing-from-its-decisions`, that guideline's altering Change in this pull request.

Later in the request, the checklist gains three sub-items under that item: history is cut, an instruction for a one-time act already done included, even in the Decision section; nothing is restated, each section building on those before it with detail in the section its type belongs to and context first; and a cut leaves no dangling reference, a sentence a later name or heading refers back to being kept or rewritten. The `violation` finding names history and restatement. A later pass gives history the example of a spent pre-release rename, defines restatement as the same detail or explanation given again with the copy named by the section that owns the detail and the passages that are never restatement listed, and adds a sub-item cutting an unsupported reason that carried no weight; the Decision's first two points and Rationale are sharpened to match. A further pass adds the Rationale clause that repeats the Challenge Statement's context or the ruling (restatement where it repeats their detail, a permitted mention where it only names the point) and makes explicit that no clause inside an option's advantages or disadvantages is flagged, in the checklist and the Decision alike. The reviewer is rewritten again. The Decision is extended to match: point 1 gains the done instruction and the sentence referred back to, a new point 2 makes restatement noise and says how a Decision's sections build on one another, and its Rationale gives why. The restatement sub-item also says that a Consequences bullet stating a fact does not own the reason that fact gives an option: the Rationale or option clause giving the reason is its only copy and is never flagged as restating the bullet; Decision 06f5f420's point 2 and Rationale say the same. The history and restatement sub-items gain the same two cases (history as a narrative of how the Decision came to be, so a Consequences bullet stating what the Decision brings about is never history, whether or not its change has landed; a Rationale clause repeating an option's own reason), and Decision 06f5f420's points 1 and 2 and its Rationale state them.

The Decision is then made `weighed`, with the options set aside recorded beside those chosen: for its points on spent instructions and sentences referred back to, leaving rule 7 as it was; for restatement, an `advisory` finding under the padding item rather than a `violation`. Each option carries its advantages and disadvantages, and the Rationale says why the chosen ones won.

A pass after removal test run 7 settles four cases in `guideline:writing-documents` § Decisions, rules 7 and 8, the checklist and the Decision alike: rule 8 no longer lists a migration among the history to leave out, so a consequence stays whether or not its change has landed; where one sentence holds a spent instruction and a standing rule, only the spent part is cut, and a Rationale copy of a ruling is cut only where the Decision section states it; a cost weighed against a benefit of the chosen course is weighing even with no rival option, and a comparison made twice within the Rationale is restatement; and a sentence in the Decision section that explains why is a reason, which moves to the Rationale.

## Rationale

The maintainer ruled that Decisions are kept lean by a removal test and that an existing guardrail reviewing changed Decisions asks it at violation severity, with no new guardrail. Token efficiency already reviews records for bloat, so the item joins its checklist.

The item and the Decision's first point were reworded after a blind trial of the first wording, which listed the Decision's sections as what may be lost: it missed noise that sat in those sections and flagged evidence a reason rested on. The maintainer later ruled that an instruction for a one-time act already done is history, that a sentence a later name or heading refers back to is kept or rewritten, and that restatement is noise at `violation` severity, with a rule on how a Decision's sections work together; each is a case of the removal test, so the same item and Decision carry them.

## Consequences

Each review battery run asks the test of every changed Decision. Existing Decisions meet it when next changed.
