---
decision_uuid: 33621a65-1e50-4cb4-aa01-01ae28733608
decision_slug: 2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance
title: "Guardrails are rule-based, closed-question or model-run, never the drafter's own; posture replaces stance"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-02
concerns: [vocabulary, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [c41d0a5185a98b2d13959ea9ca56ba69c1233d00, 5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, document_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"}
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Guardrails are rule-based, closed-question or model-run, never the drafter's own; posture replaces stance

## Challenge Statement

The names in use for the framework's checks did not say how a check runs: "typed judgment" for the service that answers closed questions, "agentic checks" for checks a model runs, and "judgement checks" as a proposed replacement. Standards-Driven AI's own published account says these checks do not leave open-ended judgement to agents, so a name with "judgement" in it says the opposite of what the checks exist to show. Nor was it settled what counts as a guardrail at all: a drafting model that applies a test to its own draft could report that as one. And "check" and "guardrail" were both used for a named review unit, so a reader could not tell whether two names meant two things. Separately, the term "stance", for a person's default way of working, sat beside the near-synonym "posture", which products and requests also need.

## Decision

- **One name: guardrail.** A named review unit is a guardrail everywhere: in the kernel, in engines and in standard modules, in code, folders and prose. "Check" names only one lint check, or one closed question inside a guardrail.
- **What counts as a guardrail.** A guardrail is run by something other than the agent that drafted the work: a program, a closed-question service, or a different model or subagent. The drafting model applying a test to its own draft is not a guardrail.
- **Names.** `rule-based checks` are programs, each one lint check. `closed-question guardrails` ask a model closed questions with fixed answers; "closed question" names one such question. `model-run guardrails` covers every other guardrail a model runs, and the wider framing. More precise names for kinds of model-run guardrails may come later.
- **Rule-based checks everywhere.** The kernel's rule-based checks are Python and ship with the kernel, so they are available in every engine.
- **Posture.** `posture` replaces `stance` everywhere.
- **Postures are a kernel concept for every engine.** Any engine may ship postures, not only one. Every posture has one shape, held in the kernel: a value, a name, a goal, a rationale, what it does and what it does not do, advantages and disadvantages, where it excels and where it falls short. A workspace may override a shipped posture whole or add its own, never loosening a rule an engine holds in every posture. What a posture applies to, and how one is selected, are each engine's own standards (`guideline:postures`).

## Rationale

A guardrail is worth something only as independent evidence, and its name should say how it is run without contradicting the claim it supports. Both halves follow from that. A model grading its own draft shares the draft's blind spots, so only a guardrail run by something else counts. One name for the review unit, with "check" kept for the single test inside it, lets a folder, a class and a sentence all say the same thing, so nobody looks for a difference that is not there. And since the published account of the framework says judgement is not left to agents, every name with "judgement" in it fails, however short or familiar; the chosen names each describe how the guardrail runs (by a program, by fixed-answer questions, by a model) and none claims judgement. "Rule-based checks" also matches the term the published site already uses. "Model-run" is broad, but it is accurate for the wider framing, and finer names can be added when the kinds of model-run guardrails are clearer.

Rule-based checks are only independent evidence where they can run, so they ship with the kernel in Python, which every engine already has.

The same test of fit decided between posture and stance. The cost of renaming is not a reason to keep a name, and renaming across the repositories is work agents can do in one pass; a name is kept only if it is the better one. Posture is: it fits a product's or a request's default way of working as well as a person's, and lets someone hold a default approach (building scalable, reliable products, say) while varying it for a quick experimental app. Stance fits a person's position better than a product's, and a stance is itself a kind of posture.

A default way of working is not particular to one discipline: a group may want an experiment's results published quickly or a lasting product designed with care, whichever engine does the work. Holding the posture shape in the kernel lets every engine ship postures in one form that every session reads the same way, and lets a workspace override any engine's postures by one rule, instead of each engine defining its own shape that then drifts from the others.

**When to revisit:** when the kinds of model-run guardrails are named more precisely (`backlog:precise-names-for-model-run-guardrails`).

## Options Considered

### Rule-based, closed-question and model-run (chosen)

**Advantages**

- Each name says how the guardrail is run, and none claims judgement, so the names support the published claim that judgement is not left to agents.
- "Rule-based checks" is the term the published site already uses, so the framework and the site agree.
- "Closed question" names the bound itself, a fixed set of answers, in plain English.
- Excluding the drafter's own test keeps every guardrail independent evidence.
- One name for the review unit everywhere: an engine's own guardrails sit in `guardrails/`, beside its guardrail documents.

**Disadvantages**

- "Model-run" is broad until it is subdivided into more precise kinds.
- The rename touches every repository that used the earlier names, including an engine's `checks/` folder.

### Keep "check" for code that runs and "guardrail" for the document

**Advantages**

- No rename of code or folders already written.

**Disadvantages**

- Two names for one unit: a reader cannot tell whether a check and a guardrail differ, and every new tool must choose between them.

### Judgement checks

**Advantages**

- Short.

**Disadvantages**

- Contradicts the published claim that open-ended judgement is not left to agents, which is the claim the checks exist to support.

### Typed judgment

**Advantages**

- The service's own name, already in use.

**Disadvantages**

- Names the service rather than how the guardrail runs, and says "judgment", with the same contradiction.

### The posture shape in the kernel (chosen)

The kernel's `guideline:postures` holds the shape and the override rule; each engine ships its postures in it and says what they apply to.

**Advantages**

- One shape and one override rule for every engine's postures, so a session reads any of them the same way.
- An engine in any discipline can ship postures without inventing a form.

**Disadvantages**

- The kernel holds a shape no kernel tool reads yet.

### Each engine defines its own posture shape

**Advantages**

- Each engine shapes its postures for its own discipline.

**Disadvantages**

- Shapes drift apart, and a workspace overriding postures of two engines follows two rules.

### Keep stance

**Advantages**

- Already in use, so nothing needs renaming.

**Disadvantages**

- Avoiding the rename is not a reason to keep a name.
- Fits a person's position better than the default way of working of a product or a request, which engines also need to name.

## Consequences

- `guideline:postures` holds the posture shape and the override rule; an engine's postures registry follows it and cites it.
- A review that finds a drafter grading its own work reports it as no guardrail at all.
- An engine's own guardrails live in `guardrails/` (`decision:2026-12-07-an-engines-own-guardrails-live-in-its-guardrails-package`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
