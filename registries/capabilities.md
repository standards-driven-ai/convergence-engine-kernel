---
registry_uuid: b14073cc-d642-4cb3-a193-5e6118c97477
registry_slug: capabilities
title: "Capabilities"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
---

# Capabilities

The capabilities a member may be granted, each a verb on an object, named in a mark's `capability`, a kind's `signed_by` and a grant statement's `capabilities` (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`; how a grant is checked: `guideline:members-and-grants`). An engine registers its own in its declaration. A standard module's is registered only by the `signed_by` of its kinds (`guideline:standard-modules` § Signing a Standard Module's Kinds) and known where the module is selected (`guideline:members-and-grants` § Grants; why: `decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug`). The grant checks do not yet read the rest: `backlog:declared-capabilities-reach-the-grant-checks`.

| Value | Meaning |
| --- | --- |
| `ratify-decision` | Sign a Decision into force |
| `ratify-standard` | Sign a standard into force where a repository signs its standards apart from their Decisions. The kernel's standards are governed by their Decisions and are never signed themselves |
| `ratify-result` | Sign an engine's result into force; a statement narrows it by `result_kinds` |
| `ratify-change` | Sign a Change into force. Separate from `ratify-decision`, so authority over Changes never implies authority over Decisions |
| `grant-capability` | Sign a grant to another member, giving only capabilities the signer holds, within the signer's own reach. The only way authority is delegated |
| `attest-facts` | Sign an attestation: state, as the member it names, a fact no document holds, such as what made documents made before the kernel recorded it; the documents citing it stand on it |
| `raise-objection` | Record an objection to a document in force |
| `accept-assumption` | Accept an Assumption that a Change relies on, as the person who owns its answer |
| `waive-check` | Waive one finding, from lint or from a guardrail, with a reason |
| `relocate-members-and-grants` | Name a different workspace to hold the group's members and grants |
| `permit-workspace-content` | Permit a workspace's content to be sent to the closed-question service |
| `allow-unasked-overturns` | Turn on a setting that lets agents overturn live Assumptions without asking their owners (`advanced.assumptions.unasked_overturns`, `advanced.assumptions.unasked_overturns_of_accepted`) |
