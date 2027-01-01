---
decision_uuid: cacb1a55-678c-4f2e-976c-2b91a22b4b9a
decision_slug: 2026-11-27-a-document-addresses-its-reader-by-what-it-is-for
title: "A README speaks to a general reader impersonally, guidance addresses the reader as you, and engines are named only when needed"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-27
concerns: [documentation, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
---

# A README speaks to a general reader impersonally, guidance addresses the reader as you, and engines are named only when needed

## Challenge Statement

The kernel's documents replaced "the professional" with neutral terms. Applied everywhere, that replacement makes how-to text say "the individual" where "you" reads naturally, which grates and lengthens it. Naming a particular engine where any engine would do ties a general rule to one engine, and in documents written while several engines were being built, the engine that prompted a point was often named, sometimes only partly, when the point held without it.

## Decision

- A README speaks to a general reader impersonally.
- Guidance, how-to and explanatory documents address the reader as "you", in its generic sense, not as "the individual".
- A document names a specific engine only when the point needs it; otherwise it uses a generic reference. After release, an engine is named when there is a reason to name it.

How the engine-naming rule is checked: `guardrail:privacy-and-forbidden-names`.

## Rationale

The form of address follows what the document is for. A README introduces something to anyone who arrives, so it speaks to a general reader rather than to a role such as "the professional" or its replacement. Guidance speaks to whoever follows it, and "you" in its generic sense does that directly: it is still impersonal, addressing whoever reads rather than a particular person, so a README may use it too. Writing "the individual" in its place would make every instruction longer and more awkward without saying anything more.

Generic references follow the same logic for engines. A point about the kernel, a document kind or ratification holds for every engine, so naming the engine that first raised it adds nothing and suggests the rule is that engine's alone; a partial mention is worse, since it neither names the engine clearly nor stays general. Mentioning that a kernel was built while creating several engines carries the point without naming any. Once engines are released, one may be named where there is a reason to name it specifically.

**When to revisit:** if a kind of document fits neither form of address.

## Options Considered

### Address by purpose; generic references (chosen)

A README speaks to a general reader; guidance addresses the reader as the generic "you"; engines are named only when the point needs it.

**Advantages**

- Guidance reads naturally and stays short: "you" instead of "the individual" in every instruction.
- A README stays open to any reader rather than speaking to one role.
- Rules stay general: a point that holds for every engine is not tied to the one that raised it.
- No partial or incidental engine names in documents meant for everyone.

**Disadvantages**

- Writers must judge which kind a document is, and whether a point needs a named engine.

### Impersonal everywhere

Every document refers to the reader as "the individual" or a similar neutral term.

**Advantages**

- One rule for every document.

**Disadvantages**

- Grating to read, and it bloats guidance with a longer phrase in every instruction.

### Name the engine a point came from

Documents keep naming the engine whose work raised each point.

**Advantages**

- Shows where a rule came from.

**Disadvantages**

- Ties a general rule to one engine and suggests it applies only there.
- Names engines in shared documents before release, when nothing calls for it.

## Consequences

- Lint or review may flag a named engine in a kernel document where a generic reference would hold.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
