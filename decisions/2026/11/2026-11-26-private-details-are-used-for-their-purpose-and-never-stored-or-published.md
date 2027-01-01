---
decision_uuid: 5099ed48-0527-485c-ac91-165afc1eb69b
decision_slug: 2026-11-26-private-details-are-used-for-their-purpose-and-never-stored-or-published
title: "Private details in supplied material are used for their purpose in session, never stored or published, and kept from the closed-question service"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [privacy]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 6f8adcee-bd6b-4530-baf4-62f524a4183b, document_title: "A privacy check for engine repositories that fails closed"}
---

# Private details in supplied material are used for their purpose in session, never stored or published, and kept from the closed-question service

## Challenge Statement

Members supply material that mentions other people: a meeting transcript behind a work-history story, an email thread. Dropping such material because it holds private details is friction that future users may find excessive, and it loses what the member supplied it for. Storing or publishing those details is not acceptable. The closed-question service keeps what it receives indefinitely, so anything sent there is effectively stored outside the group's control. Names tied to a member's private work, such as the session names of another app the member builds, have also surfaced in repositories that will become open source.

A member sometimes supplies material that names other people, such as a meeting transcript behind a work-history story. Extraction and import instructions told agents to skip a whole source that contained private details, which drops material the member supplied for a purpose and reads as though any block of text with private information is blocked from all processing. The earlier ruling that such material is used for its purpose meant use in session where that helps; it was not meant to overhaul how privacy is handled. The rules against publishing or storing private information still hold, and any change to how they are applied needs to be stated exactly so that no mistake is made.

## Decision

- The rules against publishing or storing private information hold.
- Material a member supplies that carries private details is usable in session for its purpose. Agents refer to the people in it by role or relationship, not by name. Nothing stored ties back to an individual; often only aggregates are needed.
- Text carrying personal details is not sent to the closed-question service; workspace text needs a redaction step before it is sent there.
- Names tied to a member's private work (for example another app's session names) never enter a repository that will become open source. They may go in that member's personal workspace.

**Private details in supplied material are used in session for their purpose, and nothing stored ties back to individuals.**

- Extraction and import instructions stop telling agents to skip a whole source because it contains private details. Agents use the material in session where that helps its purpose, referring to people by role or relationship rather than by name.
- What is stored follows the existing rules unchanged: nothing stored ties back to an individual, and where only an aggregate is needed, only the aggregate is kept.
- What counts as private, and every existing privacy check, stay as they are.

## Rationale

Privacy is protected by what is kept and where it goes, not by refusing to read. Material read in session for the purpose it was supplied serves the member and leaves nothing behind, provided agents refer to people by role or relationship and nothing stored ties back to them. Refusing any material that names someone protects nothing further, since nothing private would have been stored anyway, and it costs the member the work they asked for.

The two other rules follow from where text ends up. A provider that keeps what it receives is a store, so the line against storing private details applies to it, and only redacted text may go there. A repository that will become open source is a publication, and a private name published there cannot be taken back; the member's personal workspace is where such names belong, since it is private and theirs.

This is a course correction, not an overhaul. The protection for people named in supplied material lies in what is stored, and the storage rules stay exactly as they were: nothing kept ties back to an individual, and often only an aggregate is needed, so individual details never had to be kept. Reading the material in session adds no risk under those rules, while skipping a whole source because one person is named costs the member the work they supplied it for. Changing only the instruction to skip, and stating that change exactly, removes the friction without loosening anything that protects privacy.

**When to revisit:** when the model-privacy consideration's Decision binds sending to model routes; it may revise the closed-question point; if material used in session is found to leak into a stored document or a model that keeps it.

## Options Considered

### Use in session, store and publish nothing private (chosen)

Supplied material is worked with in session for its purpose, with people referred to by role or relationship; nothing stored or published identifies them.

**Advantages**

- A member's material works for the purpose it was supplied, such as turning a meeting transcript into a work-history story, without the friction of having it refused.
- Other people's privacy holds, because the protection sits where it matters: nothing stored or published ties back to them.
- Where only aggregates are needed, no individual detail is kept at all.

**Disadvantages**

- Agents must refer to people by role or relationship consistently, in everything they write from the material.
- A redaction step is needed before workspace text goes to the closed-question service.

### Refuse material carrying private details

Any source that names or describes another person is skipped whole.

**Advantages**

- Nothing private is ever processed.

**Disadvantages**

- Excessive friction: a member who supplies a transcript about their own work loses the whole of it because someone else is named in it, and future users would find that frustrating.
- Adds no protection beyond the storage and publication rules, since nothing private would have been kept anyway.

### Send text to the closed-question service unredacted

Treat the service like any in-session reader.

**Advantages**

- No redaction step.

**Disadvantages**

- The service's provider keeps what it receives for as long as it decides (`decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates` § Rationale), so this would store private details outside the group's control.

### Use in session, store nothing tied to individuals (chosen)

Agents read supplied material for its purpose, refer to people by role or relationship, and store only what the existing rules allow.

**Advantages**

- The member's material serves its purpose, such as a work-history story drawn from a meeting transcript, instead of being dropped.
- Storage rules are unchanged, so the protection for the people named is exactly what it was.
- Where only aggregates are needed, individual details are never kept at all.
- The change is small and exact: one instruction stops, and nothing else about privacy moves.

**Disadvantages**

- An agent must keep names out of everything it writes from the material, and refer to people by role or relationship consistently.

### Skip any source with private details

Keep the instruction to drop a whole source that names anyone.

**Advantages**

- Nothing private is read.

**Disadvantages**

- Excessive friction: whole materials a member supplied for a purpose are lost.
- Adds no protection beyond the storage rules, since nothing tied to an individual would be stored either way.

### Rework privacy handling more broadly

Revisit what counts as private and the checks that enforce it.

**Advantages**

- Could address other friction at the same time.

**Disadvantages**

- Changes protections that are working, when only the instruction to skip whole sources was at fault, and risks mistakes in rules that must not loosen.

## Consequences

- The privacy check keeps a local list of forbidden strings for private names (`backlog:privacy-check-for-engine-repositories`).
- Engines that import a member's sources update their extraction and import instructions to this rule.
- Which models may receive private details at all is a separate question, still under consideration.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
