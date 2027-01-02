---
decision_uuid: c17980da-9413-4770-89df-52a8aa859547
decision_slug: 2026-11-24-a-group-is-described-as-internal-and-external-members-and-responsibilities
title: "A group is described by internal and external parties, members, responsibilities and relationships; agents are named by their engine"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-24
concerns: [vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
---

# A group is described by internal and external parties, members, responsibilities and relationships; agents are named by their engine

## Challenge Statement

The kernel replaces "the professional" with terms that fit any group: a person, a family, a company. Without one organizing principle, each engine would invent its own words for who belongs to a group, who acts for it, and who stands outside it, and functions such as delegated ratification, services provided to others, or contracts between groups would have nothing to attach to. Agents also act for a group alongside the people in it, and the words used must keep the two apart.

## Decision

- A group's organizing terms are **internal** and **external**, **member**, **steward**, **responsibility**, **relationship** and **delegation**. Delegation may be internal or external, and the two are told apart.
- **Internal / external**, not inside / outside. "External party" and "a member of an external group" are correct; "external member" is a contradiction and is not used.
- **Responsible** and **responsibility** name the granular duties a member may hold, which roles or attributes may fold together.
- **Agents are not members.** An agent is referred to by its engine: "the chef agent", "the steward started a chef agent for that". An organization that is a member delegates people to decide for it.
- Not every case is solved now; new functions attach to these terms when needed.

## Rationale

The aim is a clear organizing principle, not a solution to every case before it is met. A small, stable set of generic terms covers the situations a group meets: who is internal to it, who is external, who is a member, which steward leads it, which responsibilities its members hold, what relationships it has with others (a delegated ratifier, someone the group serves, possibly under a contract), and which delegations it makes inside or outside itself. Later functions attach to these terms without renaming anything.

The terms stay generic at the kernel level on purpose. Fixing a set of roles there would force a role-based framework on groups for which it does not fit; granular responsibilities can be folded into roles by a group that wants them, or expressed through attributes by one that does not. Between the candidate words, "internal" and "external" are preferred to "inside" and "outside", and they show why "external member" fails: someone who is a member is internal, so the phrase contradicts itself, while "external party" and "a member of an external group" say exactly what is meant. "Responsible" is preferred to "accountable" because it says more: someone responsible for a thing cares for it, while someone accountable need only be able to give an account of it.

Agents need words that keep them clearly apart from the people in a group, since only people hold authority. Naming an agent by its engine says what it does and reads naturally even when many people use the same engines ("the tax advisor agent is working on the forms"); a generic "agent session" says nothing about the work, and "the chef engine" sounds odd when spoken of as the one acting. Where an agent acting for a group matters in a legal sense, the steward may be called the group's agent.

**When to revisit:** when a second group's relationships need a term these do not cover.

## Options Considered

### Internal and external, member, responsibility, relationship, delegation (chosen)

A small set of generic terms, with granular responsibilities a group may fold into roles or attributes, and agents named by their engine.

**Advantages**

- Gives one organizing principle every engine shares, so functions such as delegated ratification, services and contracts attach later without renaming.
- Generic enough for any group: it does not force a role-based framework where one does not fit, and leaves roles or attributes to the group.
- Free of contradictions: "external party" and "a member of an external group" each say exactly what is meant.
- "Responsible" carries care for the thing, which is what a member's duty means here.
- Naming agents by their engine keeps them distinct from the people who are members and says what each agent does.

**Disadvantages**

- Relationship kinds are left undefined until a group needs one, so the first engine to need a relationship must define it.

### Inside and outside, with "external member"

The same organization in everyday words.

**Advantages**

- Familiar words a reader understands without a definition.

**Disadvantages**

- "External member" contradicts itself: a member belongs to the group, so cannot be external to it.
- "Inside" and "outside" read as places rather than standing in a group.

### Generic roles at the kernel level

The kernel defines a fixed set of roles a member may hold.

**Advantages**

- A group could start with roles ready to assign.

**Disadvantages**

- Forces a role-based framework on every group, where it might not be appropriate for some; granular responsibilities fold into roles anyway for a group that wants them.

### Accountable and accountability

The words common in responsibility-assignment matrices.

**Advantages**

- Common in responsibility matrices, so familiar to many organizations.

**Disadvantages**

- Says only that someone can give an account of a thing, not that they care for it.

### "Agent session", or agents as members

Refer to agents generically, or count them among a group's members.

**Advantages**

- One word for every agent, whatever its engine.

**Disadvantages**

- "Agent session" says nothing about what the agent does; the engine name is more descriptive.
- Counting agents as members blurs who holds authority in the group.

## Consequences

- `registry:terms` gains entries for internal, external, responsibility, relationship and delegation when a document first needs them.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
