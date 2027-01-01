---
decision_uuid: bda7b6b3-0567-4c60-8e59-ea4f3543d601
decision_slug: 2026-12-15-a-members-observations-are-sources-in-a-workspace-and-restated-in-general-terms-elsewhere
title: "A member's observations are sources in a workspace, and are restated in general terms elsewhere"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [sourcing]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
related_records:
  - {record_kind: guideline, record_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, record_title: "Sourcing and Citation"}
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records"}
  - {record_kind: decision, record_uuid: 10852014-be03-46ea-a24b-6b36679cad0d, record_title: "A record may reference a record in another workspace"}
---

# A member's observations are sources in a workspace, and are restated in general terms elsewhere

## Challenge Statement

Members tell sessions what they have seen: how a tool behaved, what a customer said, what went wrong in a run. Such observations are often the only evidence for a change. Nothing said where they may be kept or cited. A session either left the evidence out or cited a session in an official repository (the kernel, an engine, the standards), which no reader there can open and which may carry private detail. A Decision that quotes a member's words carries the same risk and ties the record to one conversation.

## Decision

1. **An observation a member provides may become a source in a workspace**, kept and cited like any other source there.
2. **It is citable only within adjoined workspaces:** the workspace that holds it, and the workspaces allowed to reference it, those whose every reader can also read it (`decision:2026-11-26-a-record-may-reference-another-workspace`).
3. **An official repository never cites a session observation.** It restates the point in general terms that stand without the observation.
4. **A Decision carries a member's points, never the member's words verbatim.**

The rules: `guideline:sourcing-and-citation` § Observations; `guideline:writing-records` § Decisions, 4.

## Rationale

An observation is real evidence, so a workspace, which its members can read, is where it can be kept and checked. An official repository is read by people who cannot see the session or the workspace, so a citation there would either not resolve or expose what the member did not mean to publish. Restating the point generally keeps what a reader needs, the reason, and drops what only the member and the session share. A member's exact words are a transcript, not a reason. Writing the point in the record's own prose keeps the record readable on its own and keeps the member's words out of it.

**When to revisit:** when the source record kind is built (`backlog:source-records`), which may give observations a form of their own; or when "adjoined" needs a definition beyond the readability rule.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:sourcing-and-citation` § Observations states rules 1 to 3; `guideline:writing-records` § Decisions, 4 states rule 4.
- The external-claims and privacy guardrails can apply these rules as written; no checklist changes here.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
