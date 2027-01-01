---
decision_uuid: 73c3c6fc-d4ef-4c3f-ad5a-9ce41f3395c5
decision_slug: 2026-11-23-engines-sign-their-evidence-and-the-steward-verifies-it
title: "Engines produce and sign their evidence; the steward records and verifies it"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-23
concerns: [guardrails, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [da5c65098fce506c99e46bda0730e2cad24755c8]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 976cda7a-d97c-45ae-a20b-3a65d985b01c, document_title: "Release identity: a signed official list of engines and standard modules"}
---

# Engines produce and sign their evidence; the steward records and verifies it

## Challenge Statement

A steward reports work as done on evidence: a pull request link for software work, the address of a published post that can be opened and compared with what was approved. Each kind of engine produces a different kind of result, and only that engine knows exactly what form its evidence takes and how it can be checked. If the steward had to know every engine's evidence and how to verify it, every new kind of engine, such as one that gathers weather data from a device, would need a change to the steward, and every group using that engine would need to update its steward first. The steward also needs a reason to trust that evidence it receives came from the engine that did the work.

## Decision

- Each engine produces the evidence for its own work, in the form it defines, such as a pull request link or the address of a published post.
- The steward takes the evidence in, records it and verifies it. It does not need updating for a new kind of engine.
- The steward trusts an engine's evidence through a trusted channel: the engine signs its evidence and the steward verifies the signature. The signing mechanism is a kernel concern.

## Rationale

Responsibility for evidence follows knowledge of the result. The engine knows what it produced and how that can be checked; the steward only needs to know that an assertion came from the engine that made it. Splitting the work this way keeps the steward general: it records and verifies a signed statement whatever the engine does, so engines can be added without touching any steward, and the knowledge of how each result is checked stays in one home, the engine that owns the result.

The alternative, a steward that checks each engine's evidence itself, avoids signing but turns the steward into a catalogue of every engine's results. It would have to ask an engine what form its evidence takes anyway, and it would fall behind every time an engine is added or changes its output. Signing is the cost of the chosen option, and it is a cost paid once: a signature is a solved problem with proven mechanisms to adopt rather than invent, and because every engine needs it, it belongs in the kernel that every engine shares. On one machine the risk a signature guards against is small, so signing there is optional; it matters across trust boundaries, over a network or between users, which is where the design must make it work.

**When to revisit:** when signing across trust boundaries is designed (`backlog:release-identity`, `backlog:agent-credentials-and-signing`); signing on one machine is optional until then.

## Options Considered

### Engines produce and sign evidence; the steward verifies (chosen)

Each engine states and produces its own evidence and signs it; the steward records the evidence and verifies the signature.

**Advantages**

- The steward stays unchanged as engines are added: a new kind of engine, even one far from software such as a device gathering weather data, needs no steward update, and no group has to update its steward before using it.
- The engine, which knows exactly what form its evidence should take and how it can be checked, is the one that defines it, so the knowledge has one home.
- The steward does not have to ask an engine how to read its evidence; it verifies one signature for every kind of engine.
- A signature gives the steward a trusted channel: it can trust an assertion as coming from the engine, which matters most once stewards reach engines over a network or across users.
- Signing is a shared need of every engine, so building it once in the kernel serves all of them.

**Disadvantages**

- Needs a signing mechanism in the kernel, with open questions about how long keys live and whether a steward and an engine need a handshake.
- Until signing across trust boundaries is built, the trust it gives on one machine is limited, since engines on one device can reach the same keys.

### The steward checks each engine's evidence itself

The steward knows each engine's kind of result and checks it directly.

**Advantages**

- No signing needed.

**Disadvantages**

- The steward must learn every engine's results and how to verify each, and must be updated whenever an engine is added or changes what it produces.
- Every group using a new engine must update its steward before the engine can report done work.
- The knowledge of how a result is checked would live in two places, the engine and the steward, and drift apart.
- The steward would still have no assurance that the evidence came from the engine.

## Consequences

- An engine's manifest or standards state the evidence it produces.
- The kernel gains a way for an engine to sign evidence and a steward to verify it, adopting an existing, proven mechanism.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
