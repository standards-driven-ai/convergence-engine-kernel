---
decision_uuid: 1a37cb35-0951-4b92-ad35-0e31bcabe26e
decision_slug: 2026-12-08-a-waiver-lets-one-finding-pass
title: "A waiver lets one lint or guardrail finding pass, signed, with an optional expiry"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [guardrails, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T00:03:36Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
---

# A waiver lets one lint or guardrail finding pass, signed, with an optional expiry

## Challenge Statement

Some findings are right to override, and an override nobody can trace silently removes a guarantee. `decision:2026-11-26-the-kernel-document-kinds-and-their-fields` settles that a waiver is a kind of its own, covers a guardrail's finding as well as a lint finding, is signed by a member holding `waive-check` with a reason, and may carry an optional expiry; it leaves its fields, home and checks to this Decision. Until waivers exist, a finding that must be overridden can only be argued in a pull request, where no tool reads it.

## Decision

- **Fields:** `waiver_uuid`, `waiver_slug` (dated), `title`, `scope`, `waived_on`; `waives_check`, a lint check ID or `guardrail:{slug}`; `applies_to_path`; optional `finding_fingerprint`, naming one finding; `content_sha256`, the file's hash when signed; optional `expires_on`, the last day it holds in UTC; `ratified`, the member's mark under `waive-check`. Sections: Finding, Reason. Sealed, in Markdown like every signed kind.
- **Home:** `waivers/{YYYY}/{MM}/`, in the repository that holds the file it covers.
- **Effect:** a signed waiver turns each finding it covers into a notice naming it (`WAIVED`). It covers nothing once the file differs from what was signed (`WAIVER_LAPSED`), and must name a check and a file that exist (`WAIVER_TARGET`).
- No default expiry, and no finding for a waiver without one. Lint never reads today's date; an expired waiver is reported by a query that passes the date.
- The rules are `guideline:assumptions-objections-and-waivers` § Waivers.

## Rationale

A waiver should cover exactly what its signer saw and nothing more. The content hash makes that so: a change to the file brings the finding back, so a waiver signed for one version never silently covers the next. The fingerprint narrows a waiver to one finding where a check reports several at one path. Reporting a waived finding as a notice, rather than dropping it, keeps the override visible every time lint runs. Keeping the clock out of lint keeps lint deterministic, so an unrelated pull request never fails because a date passed; an optional expiry serves overrides meant to be temporary without forcing a term on permanent ones. Markdown, rather than the YAML the first design proposed, lets a waiver carry its reason as prose and be checked, indexed and signed by the same machinery as every other signed kind.

**When to revisit:** if waivers accumulate past their expiry unresolved; if a reviewer needs lint itself to refuse expired waivers.

## Options Considered

### Its own kind, bound to the file's content, expiry reported outside lint (chosen)

**Advantages**

- A waiver never covers more than was signed.
- Lint stays deterministic; expiry is available where wanted.
- One signing, indexing and checking path, shared with every other signed kind.

**Disadvantages**

- Any edit to the file, even one far from the finding, lapses the waiver and needs a new signature.
- Expiry is reported, not enforced, by lint.

### A waiver as an entry on a Change

**Advantages**

- One fewer kind.

**Disadvantages**

- A guardrail's finding outside a Change could not be waived.

### Expiry required by default

**Advantages**

- Nothing is waived forever by accident.

**Disadvantages**

- Forces a term on overrides meant to be permanent, which are then re-signed for no reason.

## Consequences

- The kind is declared in `document-kinds.yaml`; `waive-check` is in use; `engine-document new waiver` writes one, computing its hash and fingerprint.
- The review battery reporting a guardrail's waived finding automatically, and a report of expired waivers, are deferred with their triggers in `backlog:four-record-kinds`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
