---
decision_uuid: 6a97513e-22cb-4216-9aa7-67e581626dcb
decision_slug: 2026-11-27-a-chain-of-engines-may-cycle-only-optionally
title: "A chain of engines may cycle only optionally; a chain that must cycle is refused"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-27
concerns: [repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, document_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
---

# A chain of engines may cycle only optionally; a chain that must cycle is refused

## Challenge Statement

Engines form chains by need: one engine's result kind is another's input. A chain can loop back, for example when a downstream engine finds a gap in an upstream result and reports it upstream. Nothing said whether a loop is allowed. A loop that a chain may take when feedback is needed lets a downstream engine correct an upstream result; a loop that every run must take has no exit and would never finish, spending without end.

## Decision

- A chain may cycle optionally, where feedback is needed, such as a gap report sent back upstream.
- A chain that must cycle to complete is a bug: it is refused and does not run.
- The check runs over the declared dependencies between result kinds, which mark which edges are required.

## Rationale

The line is drawn between a loop a chain may take and a loop it cannot avoid. Feedback is how a downstream engine corrects an upstream result, so forbidding every cycle would force a gap found late to be carried by hand or ignored. A required loop is different in kind: nothing in it can complete without going round again, so a run never ends. Refusing such a chain before it runs costs nothing that works, since a chain that must cycle could never produce a result; it only stops a chain that would spend without end. Telling the two apart needs each dependency to say whether it is required, which is the one cost of the rule.

**When to revisit:** if a legitimate chain is found that needs a bounded required loop.

## Options Considered

### Optional cycles only (chosen)

A chain may loop back through optional edges; a cycle made only of required edges is refused.

**Advantages**

- Feedback upstream works, so a downstream engine can report a gap to the engine that made the result.
- No chain can loop forever, since a required cycle is refused before it runs.
- Refusing a must-cycle chain loses nothing, as it could never complete.

**Disadvantages**

- The check must tell optional edges from required ones, so every dependency declares which it is.

### No cycles at all

Any loop in a chain is refused.

**Advantages**

- The simplest check: any cycle in the dependency graph fails.

**Disadvantages**

- Forbids feedback upstream, so a gap found downstream cannot be sent back through the chain.

### Any cycle allowed

Chains may loop freely, relying on runs to stop themselves.

**Advantages**

- No check to build.

**Disadvantages**

- A chain that must cycle runs forever and keeps spending, with nothing to catch it before it starts.

## Consequences

- Result-kind dependencies declare which edges are required, so the check can find a required cycle.
- The check runs with the check on long chains, over the declared dependencies.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
