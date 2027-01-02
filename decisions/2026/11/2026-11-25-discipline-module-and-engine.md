---
decision_uuid: 063c559d-026d-4e13-9cac-4caaadcb911a
decision_slug: 2026-11-25-discipline-module-and-engine
title: "Discipline, standard module and engine"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [vocabulary, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [da5c65098fce506c99e46bda0730e2cad24755c8]}
---

# Discipline, standard module and engine

## Challenge Statement

Seven engine repositories exist or are about to, and capabilities such as releasing, naming and writing are needed by many disciplines. Work keeps arriving that could go to an existing engine, to a standard module shared by several, to a program, to a reviewer, or to an engine that does not exist yet. Engines are told apart by discipline, yet discipline had no exact definition, so nobody could say what becomes a standard module and what becomes an engine. Without one definition and one test, two sessions place the same work differently, and engines duplicate or contest one another's results. The definitions were worked through with two blind trials, in which 27 and 28 of 32 uses agreed. A further blind trial compared the outcome labels: the short labels scored 32 of 32 on both models, and labels in the "a job for …" form scored 28 and 32.

## Decision

The terms are defined in `registry:terms` (`discipline`, `module`, `engine`, `kernel`, `domain`). An engine covers exactly one discipline.

Five ordered questions classify one use of a skill into one of six outcomes, the first question that decides deciding. The questions, the outcomes, their stored values and the short labels agents use are in `registry:discipline-test-outcomes`. A label never carries "a job for …"; that phrase only explains the family.

## Rationale

The test exists to decide who does a piece of work, and it must decide it the same way in every session, so both the definitions and the labels are judged by whether independent agents converge on them. A discipline is drawn around who makes a result binding, who needs it, how it is checked and what its agents may touch, because those are exactly what an engine keeps that a standard module cannot: one actor on an outside surface, one holder of access, and a separate role to sign. Everything else costs the same wherever it runs, so it is done in place and shared as a standard module. A fully formed standard module carries its standards and guardrails into any engine, which saves a trip through the steward and with it response time and tokens; the disk space it duplicates across engines is the lesser cost. Ownership does not suffer either: a writing standard module owns every word just as a writing engine would. The two rejected ways of drawing lines fail from opposite sides. A subject area, such as marketing or personal assistance, holds results with different ratifiers and effect classes, so one engine would span several disciplines. A dedicated engine for every shared capability is one rule that is easy to follow, but it routes light work, such as a three-sentence message that touches several capabilities, through several engines at a cost of minutes and tokens. The six outcomes name who does the work, which is the question the test exists to answer, and splitting review into guardrail and separate signer names two things that are built and signed differently. The labels are bare nouns because their readers are agents: a label that agents recognise and converge on outweighs one that reads well aloud. "A job for …" on every label reads as a claim about who could do the work, which is often true of more than one outcome, and every miss in the trial moved toward "a job for an existing engine". Text meant for people takes a different approach, which is why the family may still be explained as "a job for …". The stored values match the labels for the same reason: engine documentation is written for agents, so consistency outweighs how readable `separate-signer` and `results-maker` are to a person.

**When to revisit:** if a trial on 50 uses with three models shows a question misapplied, or agreement falls with the short labels.

## Options Considered

### Define by result, ratifier, checks and effect class (chosen)

A discipline is a body of work whose results share one set of ratifying roles, are required by work other than their maker's, are held to one set of checks and sit in one effect class; five ordered questions apply the definition to one use of a skill.

**Advantages**

- Decides by facts about a result, not by subject or job title, so two sessions given the same use reach the same placement.
- Separates what needs an engine (a binding result of its own, access to an outside surface, a separate signer) from what can run in place, so a capability many disciplines need, such as naming or writing, can travel as a standard module.
- A standard module dropped into an engine whole, with its standards and guardrails, cuts coordination through the steward, which gives faster responses and lower token cost; the disk space duplicated across many engines is the lesser cost.
- Light work that touches several disciplines is done in place by the result's maker, instead of crossing several engines and spending minutes and tokens on a message whose content is already known.
- Tested blind twice; the remaining splits trace to misreadings the wording now addresses.

**Disadvantages**

- Agreement is not yet reliable enough to sign without a larger run: the two trials of the definitions agreed on 27 and 28 of 32 uses.
- A standard module's files are duplicated in every engine that uses it.

### Define engines by subject area

**Advantages**

- Familiar; maps to job titles and to how a person thinks about the help they want, such as a personal assistant.

**Disadvantages**

- A subject spans several results with different ratifiers and effect classes, so one engine would hold several disciplines: marketing, for one, splits that way.
- A broad subject such as personal assistance reaches into many disciplines, so its engine would overlap every engine it touches.

### A dedicated engine for every capability many disciplines need

Releasing, naming, writing and other shared capabilities each become an engine that other engines reach through the steward.

**Advantages**

- One general rule is easier to follow than a test.
- Each shared capability has one owner.

**Disadvantages**

- Every use crosses the steward, adding response time and token cost to work that could be done in place, and light work touching several capabilities pays that cost several times.
- The ownership it secures is kept by a standard module too: a writing standard module owns every word as fully as a writing engine.

### Labels in the "a job for …" form

"a job for a program", "a job for a guardrail", and so on.

**Advantages**

- Reads best aloud; each label says who does the work.

**Disadvantages**

- In the blind trial one model scored 28 of 32 with them against 32 of 32 with the short labels, and every miss moved toward "a job for an existing engine".
- The phrase reads as a claim about who could do the work, which is often true of more than one outcome, so it pulls agents away from the first question that decides.
- The labels are read by agents, for whom convergence matters more than how a label sounds.

### Keep the earlier five outcomes

**Advantages**

- No change to learn.

**Disadvantages**

- "Review" hid two forms, a verdict the result's own ratifier accepts and one a different role must sign, which are built and signed differently.
- The earlier labels read poorly alone and aloud.

## Consequences

- Each engine repository states its discipline in one sentence (`engine.yaml`, `engine_purpose`).
- A capability several engines need is shared as a standard module and done in place by the result's maker.
- Work that comes out as a new engine is brought to the maintainer; nothing invents an engine on its own, and until the engine exists a person supplies the result.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
