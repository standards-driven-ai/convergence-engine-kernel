---
change_uuid: 01a2cb58-5d86-762c-8b07-8351cddf3fd0
change_slug: a-default-that-adds-friction-discloses-it
title: "A default that adds friction gives the friction-disclosure notice where the friction is first met"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [repository-structure]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, effect: altered}, {document_uuid: 77b5a85d-5353-431b-a66c-522aeab4ce5e, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A default that adds friction gives the friction-disclosure notice where the friction is first met

## Change

`guideline:configuration` gains § Defaults That Add Friction: a friction-adding key's row states its friction and the risk of turning it off; the friction-disclosure notice, in one stated form, is given when the friction is first met; a tool gives it in the message that imposes the step, every time, and an agent passes it to the member the first time in its session. The draft Decision `decision:2026-12-31-a-default-that-adds-friction-says-how-to-change-it-and-the-risk` backs the section, named with `backs_section` in the guideline's `governed_by`.

`convergence_engine_kernel.friction_notices` holds the one function that writes the notice, and the predicate that finds a row naming its friction without its risk. Tests: the notice's form, each part reaching it, and the predicate both ways.

## Rationale

The request ruled that the kernel defines the notice in the configuration guideline, with its Decision: that it says a default can be changed in settings, states the risk of turning it off, and is given when the friction is first met. The other settings built in this round refer to it, so the form is written once, in the guideline and in one function. The Decision follows `guideline:writing-documents` § Decisions, recording a directive.

## Consequences

- Tools that impose a default's step end their message with the notice; the rows of `registry:configuration-keys` are held to state both halves.
- An agent tells a member once per session, so the member learns the step is a choice without hearing it at every turn.
