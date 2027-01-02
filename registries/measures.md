---
registry_uuid: ae34c0f7-3af0-4c9c-a1be-b271cc45b826
registry_slug: measures
title: "Measures"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, document_title: "Measurement that costs tokens or time is an advanced opt-in"}
  - {document_kind: guideline, document_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, document_title: "Configuration"}
  - {document_kind: decision, document_uuid: d32bf388-83f1-419a-b777-612071c43cf5, document_title: "A live Assumption is locked, and overturning it is asked"}
---

# Measures

The measures of intake, review, standards use and asks, each with how it is recorded and the switch that turns it on; `engine-measure report` computes all eight, and nothing recorded leaves the machine (`decision:2026-11-26-measurement-is-an-advanced-opt-in`). Each switch is an option under `advanced.measurement` in `group-configuration.yaml` (`registry:configuration-keys`; `guideline:configuration` § Measurement Settings), off by default; a member turns on the measures they want in their own `members.{member_uuid}` section, and `engine-measure --member-uuid` records and reports only those.

| Value | Measures | Recorded from | Switch |
| --- | --- | --- | --- |
| `intake-attestations` | Each session's intake attestation (full, partial or none), how often a guardrail had to prompt it, beside the battery runs and the intake guardrail's catches | `engine-measure record intake`; run logs | `advanced.measurement.intake_attestations`: records each session's intake attestation and whether a guardrail had to prompt it |
| `requests-and-outcomes` | The separate requests in each session, each done, deferred or declined; whether a deferral or decline was flagged at the start or found at the end; findings a run where intake ran in full against where it did not | `engine-measure record request`, one per request; run logs | `advanced.measurement.requests_and_outcomes`: records each request a session receives and what became of it |
| `questions-standards-answered` | Questions put to a person that a standard already answered, by the standard | `engine-measure record question` | `advanced.measurement.questions_standards_answered`: records each question asked of a person that a standard already answered, naming the standard |
| `decisions-sent-for-ratification` | New Decisions by week, and how many are ratified | Each Decision's `decided_on` and ratification mark | `advanced.measurement.decisions_sent_for_ratification`: reports new Decisions over time from the records themselves; records nothing |
| `review-send-backs` | Work review sent back on each branch: violations and escalations caught, and battery runs a branch | Run logs | `advanced.measurement.review_send_backs`: reports what review sent back from the run logs; records nothing |
| `blind-reader-agreement` | How often the two blind readers agree | `engine-measure record blind-readers`, once per blind-reading comparison | `advanced.measurement.blind_reader_agreement`: records whether the two blind readers agreed each time they are compared |
| `unused-standards` | Guidelines and registries the context tool never gave and no other file cites | The context tool's call logs in every worktree; tracked files | `advanced.measurement.unused_standards`: reports standards nobody loaded or cited, from the call logs; records nothing |
| `assumption-asks` | Asks put about gaps and overturns and how they were answered: asks each Assumption drew (repeat asks), answers by kind (a range and a standard handed the choice among them), asks the six losses raised before a gap was first filled, asks where the agent would have gone ahead and the answer changed the outcome, and Assumptions naming a loss | Ask and Assumption records | `advanced.measurement.assumption_asks`: reports how members are asked about Assumptions and how they answer, from the records themselves; records nothing |
