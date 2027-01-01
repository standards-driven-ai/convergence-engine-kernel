---
decision_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f
decision_slug: 2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates
title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-27
concerns: [guardrails, privacy]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails", section: Rationale}
  - {document_kind: decision, document_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, document_title: "Measurement that costs tokens or time is an advanced opt-in"}
---

# Hybrid guardrails ask closed questions, behind two gates on what may be sent

## Challenge Statement

Every guardrail runs as an agent that reads the change and decides each item itself. Most items in a change are routine, and an agent spends most of its tokens confirming them, on every pull request. Closed questions can answer the routine items instead: code finds each item and asks one narrow question with a fixed answer set, a service answers with probabilities, and the guardrail's agent adjudicates only what the answers leave uncertain. No open decision stands in the way of the kernel providing this to every engine. Whatever is sent to the service leaves the machine, and how long it is kept is the provider's decision, so privacy gates must decide what may be sent, and they have to work in repositories whose layout the kernel cannot know.

## Decision

- **A hybrid guardrail plans in code and concludes from typed answers.** Code settles what it can and asks one closed question per remaining item; a confident answer becomes a finding or a pass, and an uncertain, failed or withheld one goes to the guardrail's own agent, never to silence.
- **Three battery modes**, `registry:battery-modes`: `agentic`, `hybrid` and `shadow`. In `shadow` the agents' findings alone gate the pull request; the hybrid findings are compared beside them.
- **Two gates, both fail-closed, before anything is sent.** A repository with a lint configuration is framework content and may be sent; any other is treated as a workspace and is sent only with its owner's recorded permission, the member's mark (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`). Whatever the repository, a request carrying any forbidden string, committed or private, is withheld, and the string is never reported.
- **The service is a realization behind a vendor-neutral client.** One standard module per provider; the configured model ID chooses it. The API key never comes from a committed file.
- **The kernel ships the mechanism and its own hybrid guardrails.** An engine with Python of its own passes its hybrid guardrails beside the kernel's to the same run.
- **A standard module declares closed-question guardrails through a provider API**, code in the standard module under the one rule every check provider follows (`decision:2026-11-26-document-kinds-are-extended-by-declaration`): a planner that asks one yes-or-no question per item, and a conclusion that turns settled answers into findings.
- **Every standard module check also has a review-agent form**, its question with what a review agent does to answer it, so it runs for every group, including one with no local model for closed questions and no account with credits for the service. The service answers where it is configured and the gates permit; the check's review agent answers otherwise, and answers every uncertain, failed or withheld item. The tool never starts that agent itself: each such item is reported as owed to the check's review agent, a subagent of the session, and recorded as work the session owes, which the stop guard and the battery treat as owed, never as a pass.
- **A document is checked the same way whoever wrote or supplied it.** The gates decide only whether its content may go to the service; when it may not, its checks run as review agents.

How a hybrid guardrail runs, what may be sent and the configuration it reads are stated in `guideline:review-battery` § Battery Modes and § Standard Module Closed-Question Guardrails, and the provider API in `artifact-types/registry.md` § Standard Module Manifest; each key is described in `registry:configuration-keys`.

## Rationale

The perspective is that judgment should be spent only where judgment is needed. Work that recurs on every pull request and that code or a cheap typed answer can settle reliably should be settled that way, and the agent's reading saved for what is uncertain. Typed answers with probabilities make each routine item cheap and make the line between settled and uncertain explicit. An answer from a separate service is a genuine check, because the session that drafted the change is not the one judging it.

Cheapness may never cost coverage. Sending uncertain, failed and withheld items to the agent keeps every item reviewed, so the worst outcome is the agentic cost, never a silent pass; this is what separates the chosen option from agents alone, which are safe but pay full price on every item, and from an ungated service, which is cheap but can lose content to a third party with no way back.

The gates exist because what is sent leaves the group's control, and a mistake cannot be undone once a request is sent, so private data must never reach the service. How long it is kept depends on the provider. The first provider realized, TypeSafe, states no fixed period: its privacy policy keeps personal data, prompts included, "for as long as reasonably necessary to provide you with the Services", and its customer agreement licenses it to use customer data "in perpetuity" to derive telemetry and to monitor for fraud and abuse, while it "may delete Customer Data at any time" (https://typesafe.ai/privacy, § Retention; https://typesafe.ai/legal/mca, §§ 4.1 and 10.3; read 2026-12-08). Zero data retention is offered to its enterprise customers (https://docs.typesafe.ai/legal.md, read 2026-12-08). Whether that provider keeps a given request indefinitely is therefore not established, and another provider's terms may differ; the gates assume the worst case for every provider. The repository's own marker decides whose content it is because the kernel cannot know another repository's layout, and treating everything unmarked as a workspace fails closed. Whether a workspace's content may be sent is its owner's call, so it needs the owner's recorded permission. Reusing the forbidden strings as the personal-detail check keeps one private list rather than two, and the private part of that list is never committed.

A standard module's checks are the standard module's to state, not each engine's, so a standard module declares them, and the kernel keeps what must hold for every standard module alike: the gates, the threshold, retries, and where an unanswered item goes. A check that only the service could answer would not run for a group without it, so each check carries the same question in a form a review agent answers; the service then only makes a check cheaper, never possible. An item nobody answered is recorded as owed work rather than passed, because a silent pass is the failure the battery exists to prevent.

Which guardrails can safely move from agents to closed questions is not known in advance and has to be shown by evidence. Shadow mode lets the hybrid guardrails earn trust against the agents before any guardrail relies on them, and measuring each hybrid run gives the figures to judge it by. Building it now, rather than waiting, follows from nothing standing in its way: work no open decision impedes is done, not deferred.

**When to revisit:** when a hybrid guardrail has matched its agents in shadow runs often enough to drop the agent's full pass; when a standard module's check has been measured against its review agent in shadow runs; when a second judgment provider is wanted; when a workspace needs a gate finer than all or nothing.

## Options Considered

### Hybrid guardrails in the kernel behind two gates (chosen)

The kernel ships the hybrid mechanism, the three battery modes, the two fail-closed gates and a vendor-neutral client, and every engine can use them.

**Advantages**

- Every engine can cut the cost of routine items: code settles what it can, a closed question settles most of the rest for a fraction of an agent's reading, and the agent reads only what stays uncertain.
- The line between settled and uncertain is explicit, as a probability against a stated threshold, instead of being left to each agent's judgment.
- An answer from a separate service counts as a check, because the session that drafted the change does not judge it.
- No item is lost: uncertain, failed and withheld items all go to the agent, so the worst case costs what agents alone cost.
- One gate implementation guards every engine, and both gates fail closed, so content whose owner never permitted sending, and any private name, stay on the machine.
- One private list of forbidden strings serves both the review context and the personal-detail gate.
- Shadow mode and per-run measurement show, guardrail by guardrail, whether a hybrid guardrail can be trusted before anything relies on it.
- A vendor-neutral client lets a second provider be added as one standard module, without changing the guardrails.

**Disadvantages**

- An external service dependency, with an API key to hold and a price to track.
- Each guardrail's questions need tuning before its hybrid form can be trusted, and shadow runs cost both an agent's pass and the service's.
- Content that passes the gates is kept for as long as the service's provider decides; the gates decide what may go, not what happens to it after.

### A standard module's checks through a provider API, each with a review-agent form (chosen, for standard module checks)

A standard module names a planner and a conclusion in its manifest; the kernel asks the service where permitted, and the check's review agent otherwise.

**Advantages**

- The standard module states its checks once, versioned with the standard they enforce, and every repository that selects it runs the same checks.
- The gates, threshold and retries stay in the kernel, so no standard module can send what the gates would refuse.
- Every check runs for every group, service or no service; an unanswered item is owed, never passed.

**Disadvantages**

- A second provider API beside the lint providers' to keep stable.
- Without the service, each check costs a review agent's reading.

### A standard module's tool imports the kernel's closed-question client and runs on a file

**Advantages**

- The standard module's own tool runs every check, with no kernel run in between.

**Disadvantages**

- The standard module depends on the kernel's code, and every standard module re-implements where uncertain, failed and withheld items go.
- The gates must be reached from outside the battery by each standard module, where a mistake sends content the owner never permitted.

### A standard module's checks run only as a guardrail's agent until they prove reliable

**Advantages**

- Nothing new to build; no content goes to the service.

**Disadvantages**

- Every item costs an agent's reading until the move, and no shadow evidence accumulates to justify it.

### Agents only

Every guardrail stays an agent that reads the change and decides every item itself.

**Advantages**

- No external service and no key; nothing leaves the agent harness.
- Nothing to tune per guardrail.

**Disadvantages**

- Every routine item costs an agent's reading, on every pull request, in every engine.
- No figures to show which guardrails could be run more cheaply.

### Hybrid guardrails without gates, trusting each caller

The kernel ships the hybrid mechanism, and each caller is trusted to send only what may be sent.

**Advantages**

- Simpler: no marker, permission or forbidden-string check before a request.

**Disadvantages**

- One mistaken run could send a person's content or a private name to a service whose provider may keep it as long as it decides; the failure is open where the harm cannot be undone.
- Whether a workspace's content may be sent is decided by whoever runs the check, not by the workspace's owner.

## Consequences

- `engine-review run-hybrid`, `compare` and `evaluate` exist; `.engine-review.yaml` gains `default_mode` and `closed_questions`.
- A hybrid run is measured as it runs (requests, tokens, an estimated cost), which the run log's `cost` block can carry; measuring agents stays an advanced opt-in (`decision:2026-11-26-measurement-is-an-advanced-opt-in`).
- Engines with their own guardrails keep them in their own code until they switch to the kernel's run (`backlog:review-battery-remaining-tools`).
- `engine-review closed-questions` runs a standard module's closed-question guardrails on documents; the kernel's procedure `answer-owed-closed-questions` records what is owed to a review agent; a standard module manifest may list `closed_question_providers`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
