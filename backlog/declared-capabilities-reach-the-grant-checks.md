---
backlog_item_uuid: 9d2e8263-1993-4cea-ad44-225e851236ba
backlog_item_slug: declared-capabilities-reach-the-grant-checks
title: "Capabilities an engine or standard module declares reach the grant checks"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "An engine's own capability (such as prioritize-requests or ratify-ruling) must be granted, or two selected standard modules sign kinds under one capability name"
concerns: [decision-records]
cites_decisions:
  - {document_kind: decision, document_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052, document_title: "A grant names a standard module's capability qualified by its slug"}
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
---

# Capabilities an engine or standard module declares reach the grant checks

## What

The grant checks know the kernel's capabilities and the `signed_by` of the selected standard modules' kinds (`guideline:members-and-grants` § Grants). Still unknown to them, or unguarded:

- a capability an engine declares (its own kinds' `signed_by`, or one that signs no kind, such as `prioritize-requests`), so no grant can give it and `ratify` refuses a mark on an engine's own sealed kind;
- a capability a standard module would grant that signs no kind: no declaration key registers one;
- a role a standard module registers (`registry:roles`): `engine-document new grant --role` reads only the kernel's roles, and whether a role, or setup's default grants, may give a module's capability, bare or qualified, is unsettled;
- two selected standard modules, or a module and the kernel, signing kinds under one name, which widens every grant that lists the name bare.

## Why It Matters

Until an engine's capabilities are known, its sealed kinds cannot be signed under a grant, and its permissions (the steward's defaults) cannot be granted as `guideline:members-and-grants` § Grants describes. A group that wants a default role confirming use cases has no way to write one. The collision lets selecting a module silently give a member more than their grant was written for.

## Context to Resume

Found during: Review battery on the module-signing change, 2026-12-09.

- Where it came from: the review of `decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug`, which leaves the engine's capabilities and the collision open (Consequences, When to revisit); the review found the other two.
- An engine registers its own capabilities in its declaration (`registry:capabilities`); the kernel does not yet read them for grants, and a declaration has no key for them beyond a kind's `signed_by`.
- A precedent for the collision: a value declared twice in a vocabulary modules add to is refused (`VOCABULARY_EXTENSION`; `guideline:document-kind-standard` § Pattern Types).

## Intended Shape

- The repository's own declaration's capabilities, and an engine's when its documents are checked, join the known capabilities as a selected module's `signed_by` does.
- A declaration key for capabilities and roles an engine or module grants without signing a kind, read where it is selected.
- A role may list a module's capability qualified; which defaults setup writes for one is the group's posture's to decide.
- A capability name declared by two selected standard modules, or by a module and the kernel, is refused where the lock is written, naming both.
