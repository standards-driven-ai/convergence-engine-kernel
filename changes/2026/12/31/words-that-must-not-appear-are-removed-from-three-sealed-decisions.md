---
change_uuid: 01a2ce8b-90d9-77ef-946c-dad81519aec1
change_slug: words-that-must-not-appear-are-removed-from-three-sealed-decisions
title: "Words that must not appear are removed from three sealed Decisions"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [privacy]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, effect: corrected}, {document_uuid: 4f4c563e-3406-403c-bd45-4d76a1a2731d, effect: corrected}, {document_uuid: 33621a65-1e50-4cb4-aa01-01ae28733608, effect: corrected}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Words that must not appear are removed from three sealed Decisions

## Change

Three sealed Decisions no longer hold words the kernel's list of strings that must not appear in `decisions/` names: `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` in its Challenge Statement, `decision:2026-11-27-every-engine-acts-on-confirmed-intent` in its Challenge Statement, Decision and an option, and `decision:2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance` in its Decision, a Consequence and its Rationale. Each passage now names an engine or a discipline in general words; what each Decision rules is unchanged.

## Rationale

The words had reached the default branch before the list named them. A sealed Decision is edited only to correct a plain error, and a word the repository must not hold is one; the history keeps the old text, as for the earlier removal of personal data.

## Consequences

- The forbidden-strings scan finds none of these words in the kernel's tree.
- Each Decision's ratification mark stands: the correction changes no ruling, so `corrected` gives each a version that makes no citation out of date.
