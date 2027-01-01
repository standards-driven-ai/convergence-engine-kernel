---
decision_uuid: cc89ca5f-a407-4149-899d-8c1ee590a097
decision_slug: 2026-11-24-documents-state-their-pins-and-pin-updates-are-a-separate-process
title: "Documents state the pins they used; pin updates are a separate process; the kernel provider tests"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-24
concerns: [change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b, da5c65098fce506c99e46bda0730e2cad24755c8]}
---

# Documents state the pins they used; pin updates are a separate process; the kernel provider tests

## Challenge Statement

Work runs in many parallel requests against one workspace, each under pinned versions of the kernel, engines and standards, while merges happen one at a time. A result is only trustworthy if a later reader knows what was current when it was made and which versions governed it; a document that does not say which versions it was made under cannot be checked again or trusted after a pin moves. Some engines may never stop having work in flight, so pins cannot wait for a quiet moment that never comes, and if every parallel agent also tried to move pins, they would collide. Testing raises a second cost: if every workspace re-ran the review battery on every kernel patch, the runs would multiply with users. At a billion users one patch would mean closer to a trillion battery runs than ten billion, and the power spent on that scale would buy little.

## Decision

- Every commit and document states exactly the pins used to make it.
- Updating pins is its own process, never done by many parallel agents. A group configures it: the steward reports updates and the group decides, or the steward updates on its own, possibly at a quiet time.
- After a pin update merges, work in flight is checked again against the new pins.
- The kernel provider runs the review batteries on the official engines before it releases a kernel update. A workspace may pin a kernel version to test for itself, or stay open to upgrades. An unofficial engine or standard module tests itself before declaring support for a kernel version. Who tests official standard modules is open.
- Results are not given a separate "provisional" state.

## Rationale

The ruling separates recording from updating and puts testing where it is cheapest. Recording the exact pins on every commit and document makes each result reproducible and lets a later check know what governed it, whatever happened to the pins afterwards. Because recording is complete, updating can be a separate step: one process moves pins when a group chooses, so parallel agents never race to change the same pins, and the friction an update causes, rechecking work in flight, can be placed at a time when little work tends to run. A pin update in every agent would trade that friction for collisions on every run.

Testing follows the same reasoning about scale. A battery run in every workspace on every patch catches breaks in a workspace's own content, but its cost grows with every user and every patch, while a run by the kernel provider before release is paid once and protects every workspace using the official engines. The workspace that wants its own assurance keeps it by pinning a kernel version and testing before it moves, so nothing is taken away from the cautious; it simply stops being everyone's default. Where the provider's run would be paid by others, as with unofficial engines and standard modules, the party that declares support pays for the test; who pays for official standard modules depends on funding not yet arranged, so it stays open. A provisional state for results was weighed and set aside: it was neither defined clearly nor shown to be worth its cost against the alternatives, and complete pins on every document already say what a result rests on.

**When to revisit:** when kernel releases carry semantic versions (`backlog:kernel-versioning`); when testing official standard modules needs a funded owner; if a clearly defined provisional result shows a benefit over the alternatives.

## Options Considered

### Stated pins, a separate update process, provider testing (chosen)

Every commit and document states its pins; one configured process updates them; the kernel provider tests official engines before each release.

**Advantages**

- Every document is reproducible: a later check knows exactly which versions governed it, and many parallel requests can work against one workspace with serial merges without confusing what each used.
- One update process means no parallel agents racing to move the same pins, even for an engine whose work never stops.
- A group chooses how updates happen: be told and decide, or let the steward update, possibly at a time when no work tends to run.
- One battery run per kernel release over the official engines replaces a run in every workspace on every patch, which at large numbers of users saves a great deal of power for little lost value.
- A workspace that wants its own assurance can still pin a version and test before moving.

**Disadvantages**

- Work in flight must be rechecked after a pin update merges, which adds friction.
- A break specific to one workspace's content is not caught by the provider's run unless that workspace pins and tests for itself.
- The cost of testing official standard modules has no owner yet.

### Each workspace re-runs the battery when its pins move

Every pin update in every workspace triggers a review battery run.

**Advantages**

- Catches a break in a workspace's own content.

**Disadvantages**

- Cost and power grow with every user and every patch; at a billion users one patch could mean close to a trillion runs.
- Most of those runs repeat the same check the provider can make once.
- A workspace that wants this protection can have it anyway by pinning and testing, so making it the default buys little.

### Every agent updates pins as it works

Each agent moves the pins it finds out of date.

**Advantages**

- Work always runs on the newest versions.

**Disadvantages**

- Parallel agents collide on the same pins, and merges, which are serial, become a source of conflicts.
- A result made mid-update would not say clearly which versions it used.

### Provisional results

A result marked provisional until a later confirmation.

**Advantages**

- Lets work continue before confirmation.

**Disadvantages**

- Not clearly defined: what makes a result provisional, how it is confirmed and what reads it were never settled.
- Not shown to be worth its cost against the alternatives, while stated pins already say what each result rests on.

## Consequences

- The document header and run logs carry the pins used; the pin-update mechanics are `backlog:kernel-pin-update`.
- The kernel's release process includes a battery run over the official engines.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
