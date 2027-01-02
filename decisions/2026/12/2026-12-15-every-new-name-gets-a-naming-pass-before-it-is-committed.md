---
decision_uuid: 784ebe60-98d3-47a9-aadb-5cba8b0af0c5
decision_slug: 2026-12-15-every-new-name-gets-a-naming-pass-before-it-is-committed
title: "Every new name gets a naming pass before it is committed"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [vocabulary, session-conduct]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
related_records:
  - {record_kind: guideline, record_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, record_title: "Session Conduct"}
---

# Every new name gets a naming pass before it is committed

## Challenge Statement

The kernel's names are its interface: commands, tools, options, fields, record kinds, registries and standard types are typed by people and agents, read in records, and cited for years. A name, once committed and cited, is costly to change: it needs a migration step or a rename across every citing record (`guideline:shapes-and-migrations`). No kernel guideline requires a new name to be checked before it is committed (searched 2026-12-15: the guidelines, Decisions, templates and `artifact-types/registry.md`; the standards repository holds naming patterns for event and HTTP path names only). So a name is as good as the first draft that coined it.

## Decision

1. **Every new name gets a naming pass before it is committed:** each new command, tool, option, field, record kind, registry and standard type.
2. **The pass checks four things.**
   - **Self-description:** a reader knows what it names without a person or a glossary.
   - **Precision:** it names exactly that thing, not a broader or neighbouring one, and states what is rather than what should happen.
   - **Concision:** no word that adds nothing.
   - **No vendor names:** no product, vendor or transport identity, except in a field that exists to record provenance.
3. **A name that fails is renamed before the commit**, not explained in a comment.

The rule: `guideline:session-conduct` § Naming.

## Rationale

A naming pass costs minutes before a commit; a rename after a name is cited costs a migration and every citing record. Checking at the point of coining is where the cost is lowest. The four tests are the ones that keep a name usable without its author: a name that needs explaining, names too much, carries noise, or ties the domain to a vendor fails a later reader.

**When to revisit:** when names keep reaching review that the pass should have caught, which would call for a guardrail that checks new names in a diff; or when a standard module states naming rules of its own that conflict with these.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:session-conduct` § Naming states the rule.
- The review battery does not yet check new names; a session runs the pass itself before committing.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
