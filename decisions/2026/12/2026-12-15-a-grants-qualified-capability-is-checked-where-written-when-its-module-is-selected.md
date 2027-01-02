---
decision_uuid: 8380415d-1699-4136-93e2-310cebaca7d9
decision_slug: 2026-12-15-a-grants-qualified-capability-is-checked-where-written-when-its-module-is-selected
title: "A grant's qualified capability is checked where it is written when its module is selected there, and warned of otherwise"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [decision-records, standards-packages]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {record_kind: decision, record_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052, record_title: "A grant names a standard module's capability qualified by its slug", section: Decision}
related_records:
  - {record_kind: guideline, record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, record_title: "Members, Grants and Ratification"}
---

# A grant's qualified capability is checked where it is written when its module is selected there, and warned of otherwise

## Challenge Statement

A grant may name a standard module's capability qualified by the module's slug, `{module_slug}/{capability}` (`decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug`). That Decision checked only the name's shape where the grant is written, and listed the cost among its disadvantages: a misspelt qualified name is accepted where it is written and found only when relied on. `engine-record new grant` accepted a misspelling such as `use-case/confirm-usecase` silently (tested in this change), even in a repository that selects the use-case module, whose one signed kind is signed by `confirm-use-case` (its `record-kinds.yaml`, `convergence-engine-standards` at commit a859ace424392fd0897f892cd8052146a0cde5da). Such a grant entitles nothing, and the mistake would surface only when a member tried to ratify a record and was refused, after the grant had been reviewed and signed.

## Decision

1. **Where the module is selected, the name is checked and a wrong one refused.** When `engine-record new grant` is given a qualified capability whose module is selected in the repository it writes to, the capability must be one that module's kinds are signed by (`signed_by`); otherwise the grant is refused, naming the capabilities the module does sign with.
2. **Where it is not selected, the grant is written with a warning.** The members-and-grants workspace usually selects no module, so there the name cannot be checked. The grant is written, and the tool warns that the name was not checked and entitles nothing unless the module of that slug selected where it is relied on signs a kind with it.
3. **Where the grant is relied on, nothing changes.** A qualified name still entitles only a mark on a kind that the selected module of that slug declares with that `signed_by`.

The rule: `guideline:members-and-grants` § Grants, 5.

## Rationale

The perspective that decided it is the kernel's fail-closed rule, applied as far as the facts reach. Where the module is selected, the tool knows the name entitles nothing in that repository, so writing the grant would only defer a certain failure to a worse moment: after review and signing, at a ratification. Refusing there costs nothing a group needs. Where the module is not selected, refusing would break the arrangement the earlier Decision made on purpose, letting the group's members-and-grants workspace grant a module's capability without selecting the module; that check still fails closed where the grant is relied on, so a warning adds a cue for the person writing it without opening anything.

**When to revisit:** if grants come to be written where a different release of a module of the same slug is selected than where they are relied on, so that a name refused at writing would have been right where it is used; or when the kernel can read a module's declaration without selecting it (a cached release, or the catalog), which would let the warning become a check.

## Options Considered

### Refuse where the module is selected, warn where it is not (chosen)

At creation, a qualified name whose module is selected there is checked against that module's `signed_by` and refused when it is not among them; one whose module is not selected is written with a warning on standard error.

**Advantages**

- A misspelt name is refused at the moment it is typed wherever the tool can know it is wrong, before review and signing.
- The members-and-grants workspace keeps granting module capabilities without selecting the modules.
- The warning names exactly what was not checked and where it will be.

**Disadvantages**

- In a workspace that selects nothing, which is where most grants are written, a misspelling is still only warned of, and a warning can be ignored.
- A grant written where an older release of the module is selected cannot name a capability only a newer release signs with.

### Warn in every case

At creation, any qualified name that the module selected there does not sign with, or whose module is not selected, is written with a warning; nothing is refused.

**Advantages**

- No grant is ever refused for a module's capability, so writing never depends on what is selected where it is written.
- A grant written where an older release of a module is selected can still name a capability only the newer release, selected where it is relied on, signs with.

**Disadvantages**

- A name the tool knows entitles nothing here is still written, against the fail-closed rule.
- A warning is easily missed in a tool's output, so the misspelling still tends to surface only at ratify, after review and signing, which is the cost this Decision exists to remove.

### Refuse whenever the name cannot be checked

At creation, a qualified name is written only when its module is selected there and signs with it; any other is refused.

**Advantages**

- No unchecked name is ever written, so every grant is known good where it is written.
- One rule, with no warning to read or ignore.

**Disadvantages**

- The members-and-grants workspace, which selects no module, could grant no module's capability, undoing the earlier Decision.
- Making that workspace select every module whose capabilities it grants is the option the earlier Decision rejected, for tying the group's authority records to every member workspace's selections.

## Consequences

- `engine-record new grant` refuses a qualified capability the selected module of its slug does not sign with, and warns on standard error for one whose module is not selected; the grant is still written in that case.
- Lint (`GRANT_STATEMENTS`) still checks only the shape of a qualified name: a grant edited by hand is not checked against a selected module until it is relied on.
- The earlier Decision's disadvantage, that a misspelt qualified name is accepted where it is written, now holds only where its module is not selected.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
