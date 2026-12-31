---
registry_uuid: 2c9dcde9-6a61-49d3-b1f3-4598c4181cad
registry_slug: roles
title: "Roles"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
---

# Roles

Named bundles of capabilities, so a group can start without configuring grants (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`; `guideline:members-and-grants`). A grant may name the role it was issued from in `role_slug`, but always lists its capabilities in full, so a later change to a role never changes what a past grant proved. An engine or standard module registers its own roles in its declaration.

The Capabilities column is what the kernel registers and a grant issued from the role lists. The last column names capabilities an engine registers that the role also bundles once that engine is installed. The steward's request-prioritization, urgent-marking and stall-lifting capabilities go by default where the group's posture sets: under `restrictive`, to the group's ratifier, the member holding `standards-maintainer`; under `permissive`, to every member, by a grant setup writes to each (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` § Decision, Checking a grant).

| Value | Capabilities | With the steward |
| --- | --- | --- |
| `standards-maintainer` | `ratify-decision`, `ratify-standard`, `grant-capability`, `raise-objection` | `prioritize-requests`, `mark-urgent`, `lift-stall` (under the `restrictive` posture) |
