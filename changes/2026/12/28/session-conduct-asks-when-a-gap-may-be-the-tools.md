---
change_uuid: 01a2bde0-5bd1-73d9-a055-af0b3b793f6e
change_slug: session-conduct-asks-when-a-gap-may-be-the-tools
title: "Session conduct: an agent asks when a gap may be the tool's, and questions stay with the session that raised them"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [session-conduct]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
covers_documents: [{document_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, effect: altered}, {document_uuid: f786046c-8cd6-4575-b570-348b4993ef6c, effect: added}, {document_uuid: 95e60498-bf97-4e93-ad1e-639354733694, effect: added}, {document_uuid: da59c052-d7f8-4e8d-89a4-e8e7621b70d5, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Session conduct: an agent asks when a gap may be the tool's, and questions stay with the session that raised them

## Change

`guideline:session-conduct` gains § Standards and Tools: what a tool does not support yet is a gap in the tool, never a reason to change a standard, and an agent that cannot tell whether a gap belongs to the standard or the tool asks the person directing the work rather than choosing for itself. The part is backed by the draft Decision `decision:2026-12-28-an-agent-asks-when-a-gap-may-be-the-standards-or-the-tools`, added here, named in the guideline's `governed_by` with `backs_section`, so the part is in force once that Decision is ratified.

The guideline also gains § Questions: a question belongs to the session that raised it; the steward brings questions to the appropriate member, and so does an engine a member works with directly; interfaces, the planned graphical one and those shared fleets of agents use, bridge sessions to a common view; and a pull request description carries no questions. The part is backed by the draft Decision `decision:2026-12-28-questions-belong-to-the-session-and-interfaces-bridge-sessions`, added here and named with `backs_section`. The backlog gains `backlog:session-outputs-reach-the-group-through-any-interface`, a standard way any interface organises a session's outputs for the group, related to the steward's member interface backlog item, which it cites by repository and path.

## Rationale

The maintainer ruled, for this request, that tools follow standards and that an agent asks when in doubt. The standards repository drafted the same asking rule and placed it in the kernel's session conduct, but its Decision is not merged, so the kernel backs the part with a Decision of its own and names the standards repository's draft as its source in prose. The Decision is a directive, and its standing rule is a line in the guideline for its subject, as `guideline:writing-documents` § Decisions, 10, requires.

The maintainer then ruled where questions belong: with the session, carried to the member by the steward or by the engine the member works with, and gathered by interfaces into a common view, never in a pull request description. That is session conduct too, so it joins the same guideline under this Change, the one altering it in this pull request; how an interface reads a session's outputs is not settled, so it is a backlog item.

## Consequences

Every session in the kernel and in every engine that pins it reads the rule at its start once its engine moves the pin. Sessions keep their questions and put them to members themselves; pull request descriptions stop carrying them. When the standards repository's principle is in force and selected, the guideline may cite it in place of restating the first point.
