---
decision_uuid: 04ab2a95-94d7-434e-9d8b-302d09d45cca
decision_slug: 2026-12-08-clearance-and-personal-data-are-kernel-kinds-held-only-in-workspaces
title: "Clearance and personal data are kernel kinds, held only in workspaces"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [privacy, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T00:08:00Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, document_title: "Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks"}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 6f8adcee-bd6b-4530-baf4-62f524a4183b, document_title: "A privacy check for engine repositories that fails closed"}
---

# Clearance and personal data are kernel kinds, held only in workspaces

## Challenge Statement

Two kinds of document touch other people's information, and every engine that writes for or about people meets both. A **clearance** is permission from a party outside the group to use or disclose particular information. **Personal data** is identifying and contact data about one person. `guideline:repository-routing` § Where a Change Belongs already says nobody may release another person's private or proprietary information without that person's documented permission, yet no record documents such a permission and no check reads one, so the rule has no effect a tool can see. Personal data, for its part, is read by the kernel's own privacy tools: the disclosure gate today, and a fail-closed privacy check for engine repositories planned (`backlog:privacy-check-for-engine-repositories`). Where the two kinds are declared decides whether those tools can rely on them, and where their documents may sit decides whether personal data can leak into a repository meant to be public. A kind's `repository` value says where its documents belong, but nothing enforces it yet.

## Decision

1. **`clearance` and `personal_data` are kernel kinds.** A clearance records what an outside party permitted: when, until when, on what basis, the exact terms or records cleared, the uses allowed, and the source that holds the permission; it is sealed and signed, has no status field (expiry follows from its date, and a withdrawal is a later clearance that retires it), and a member's own permission stays a mark in configuration. A personal data document holds one person's identifying and contact data and the strings that must never appear outside it; its title and slug are never a name.
2. **Their documents sit only in workspaces**, declared `repository: workspace`, and personal data only in a workspace that permits it (`personal_data_permitted`). A document about a person who is not a member needs a clearance from that person, as `decision:2026-11-26-private-details-are-used-for-their-purpose-and-never-stored-or-published` allows nothing stored that ties back to an individual otherwise; without one, a contact is held by role and relationship alone.
3. **They are built after the kernel enforces where a kind's documents may sit**, so that a document of either kind in an engine, kernel or standards repository is refused rather than read. The clearance kind is built with its reader: a disclosure check that skips an item only when an unexpired clearance covers that term for that use.
4. **A clearance is its own record, apart from a waiver.** Whether the check that skips a covered item reads clearances and waivers through one mechanism is left to whoever builds both; a clearance does not wait for the waiver kind.

## Rationale

The home test in `guideline:document-kind-standard` puts a kind in the kernel when a kernel tool reads its fields or every repository needs it. Personal data passes the first limb: the kernel's privacy tools read its values, and a fail-closed check cannot depend on a standard module having been selected, since a workspace that did not select it would leave the check nothing to read and it would pass. Clearance passes on a different ground: no kernel tool reads one yet, but the kernel's own routing guideline demands documented permission, and a demand the kernel makes needs a record the kernel defines, with a check that gives it effect. Keeping both in one place gives every engine and workspace the same enforcement.

Holding the documents only in workspaces follows from what they are: other people's information, and the permissions to use it, belong with the content of the person or group that holds them, never in repositories released to the public. Building the kinds only after the `repository` value is enforced is what makes that hold: declared first, a personal data document placed in an engine repository would be read and checked like any other document, and nothing would refuse it.

A clearance and a waiver both let something pass a check, which suggests one mechanism, but they change for different reasons and are written by different parties: a waiver records that the group tolerates a finding from its own check, after the finding; a clearance records what an outside party permits, and is read before anything is written. Folding one into the other would tie two different change cadences together.

**When to revisit:** when a standard module needs fields on personal data of its own, such as a relationship, which needs field extensions; when a kernel tool turns out never to read clearances; when waivers and clearances are both built and their checks prove to be one.

## Options Considered

### Both kernel kinds, documents only in workspaces, built after the kernel enforces where documents sit (chosen)

**Advantages**

- Personal data sits where the kernel's privacy tools read it, so they can fail closed.
- The kernel's own demand for documented permission gets its record and its check.
- Enforcement is in one place for every engine and workspace.

**Disadvantages**

- Two more kernel kinds.
- The kernel must take care not to invite engines to store data about third parties.
- The clearance check has to be written before the kind is useful.

### A disclosure standard module in the standards repository

**Advantages**

- Keeps the kernel smaller.
- Changes on the standards repository's cycle.

**Disadvantages**

- The kernel's privacy tools would depend on the standard module being selected.
- A workspace that did not select it would have no home for a permission the kernel's own rule demands.

### Clearance as a form of the kernel's waiver

**Advantages**

- One exception mechanism.

**Disadvantages**

- A waiver changes when the group changes what it tolerates from its own check; a clearance changes when an outside party changes what it permits. Different events with different authors.
- A clearance is read before anything is written, not after a finding.

## Consequences

- No document of either kind exists until the kernel refuses a workspace kind's document outside a workspace; until then the agent guide's rule against personal data in engine repositories and the forbidden-terms check stand.
- `backlog:clearance-and-personal-data-kinds` holds the build, with its trigger.
- The planned privacy check for engine repositories reads the guarded terms of personal data documents.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
