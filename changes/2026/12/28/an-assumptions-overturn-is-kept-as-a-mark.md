---
change_uuid: 01a2bde3-523d-7678-823c-7df84467cb0b
change_slug: an-assumptions-overturn-is-kept-as-a-mark
title: "An Assumption's overturn is kept as a mark"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
covers_documents: [{document_uuid: ba321dd1-142b-4a07-a463-95ee4c07a9ab, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: aeae9424-3d8c-472d-9b4b-d91c83391e5c, document_title: "Assumptions, Objections and Waivers", section: "Assumptions", version: v1+efcbf5}
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification", section: "Signed Statements", version: v1+935a29}
  - {document_kind: guideline, document_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, document_title: "Shapes and Migrations", version: v1+136a42}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# An Assumption's overturn is kept as a mark

## Change

The Assumption kind gains `overturned`, a structure field `{member_uuid, agreed: true, stated_at, applies_to_change}` declared `attested_by_named_member`, so where members and grants govern it counts only under the member's signed statement. Lint checks its shape and that the Change it names is one in the repository, under its title (`ASSUMPTION_OVERTURN`). `engine-record overturn-assumption PATH --member-uuid … --stated-at … --change UUID` writes it, the time in UTC, replacing an overturn not yet merged and refusing one merged to the default branch; `without_mark` in the ratify module now takes the field it removes. The Assumption's template names the field. The Assumption stays at schema version 2. `decision:2026-12-28-an-assumptions-overturn-is-kept-as-a-mark` is added.

`guideline:assumptions-objections-and-waivers` § Assumptions and `artifact-types/registry.md` § Assumption, Objection and Waiver say the same; one Change alters each of those records in this pull request, so that text is carried by `change:waivers-and-run-logs-type-their-values` and `change:a-change-names-its-request-and-recording-engine`.

Later in the request, the Decision's text states that `agreed: true` marks only that the member agreed the overturn may proceed and accepts nothing, that `engine-record overturn-assumption PATH --remove` takes off an overturn not yet merged, that the context tool shows the mark beside a listed Assumption's standing, and that when to ask is `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`; its When to revisit names the checks and the statement author's mark the overturn may then need. `--remove` and the display are built by `change:a-live-assumption-is-locked-and-its-asks-are-kept`; one Change alters this Decision in the request, so its text is carried here.

## Rationale

The request ruled that an overturn of an Assumption, an ask and its answer, is always kept as a mark, not words: the member's UUID, a mark that the overturn was agreed, `stated_at`, and the Change it applies to, built on the Assumption kind the way ratification marks work, and that the policy on when to ask is left to a separate ruling (AC15). Like a ratification mark it is a structured field a tool writes, lint checks and the member's statement covers (`guideline:members-and-grants` § Signed Statements); unlike one it names no capability and checks no grant, since who may overturn belongs to that separate policy. The Assumption rose to schema version 2 on this branch and has not shipped, so the new optional field joins that rise, and no record carries it, so `guideline:shapes-and-migrations` needs no step.

## Consequences

An agent that asks a member about an Assumption and is answered otherwise records the answer with the tool, beside the Change that applies it, and the member signs a statement for it where members and grants govern. An overturned Assumption's computed standing is unchanged until the policy on asking says otherwise.
