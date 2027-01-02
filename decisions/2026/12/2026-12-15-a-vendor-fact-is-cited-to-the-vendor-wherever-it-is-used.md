---
decision_uuid: c64fdee2-7737-43f4-bb13-b883bc24dc4d
decision_slug: 2026-12-15-a-vendor-fact-is-cited-to-the-vendor-wherever-it-is-used
title: "A vendor fact is cited to the vendor wherever it is used"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [sourcing]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
related_records:
  - {record_kind: guideline, record_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, record_title: "Sourcing and Citation"}
  - {record_kind: decision, record_uuid: 10937579-5e30-42bf-afdb-15a37b226512, record_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
---

# A vendor fact is cited to the vendor wherever it is used

## Challenge Statement

A fact about a vendor's product (what it does, allows, limits or charges) is cited to the vendor (`guideline:sourcing-and-citation` § The Owning Source). Records began citing another record that carries the vendor citation instead of the vendor. That record may summarize the fact, date it differently, or change later. A reader then checks the fact against the record, not against the vendor, and an error in the record spreads to every record citing it.

## Decision

1. **A vendor fact is cited to the vendor where the fact is used.** This is not waived: no budget, convenience or prior citation elsewhere replaces it.
2. **A record carries the vendor's citation as the fact's home only where it is the fact's natural home**, the record that owns that subject.
3. **Elsewhere, citing a record that carries the vendor citation does not stand in for citing the vendor.** A record using the fact cites the vendor itself, and may also cite the home record.

The rule: `guideline:sourcing-and-citation` § The Owning Source.

## Rationale

The vendor controls the fact, so only the vendor's own documentation confirms it. A record that carries the citation is a discovery channel for anyone reading it, like any other secondhand source. Citing the vendor where the fact is used lets each reader check it at its source and keeps a stale summary from spreading. The natural home may still hold the citation, so one place tracks the fact. Others repeat the vendor citation, not merely a pointer.

**When to revisit:** when a tool can carry a vendor citation from a home record into the records that use it, checked to stay identical, which would remove the cost of repeating it.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:sourcing-and-citation` § The Owning Source states the rule; the external-claims guardrail applies it as written.
- Records that cite a vendor fact only through another record are corrected when next touched.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
