---
decision_uuid: 63848919-76e6-4434-a8d0-80ab2f5d920d
decision_slug: 2026-11-24-spend-is-chosen-by-the-group-and-fast-mode-passes-only-reversible-assumptions
title: "Spend is chosen by the group, fast mode passes only reversible contained assumptions, and a stalled step pauses"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-24
concerns: [efficiency, session-conduct]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# Spend is chosen by the group, fast mode passes only reversible contained assumptions, and a stalled step pauses

## Challenge Statement

Agents spend money through the accounts a group connects, make assumptions to keep work moving, and can loop on a step without converging. A group that connects its systems may not notice that those systems are already linked to payment, so a suggested spending default it accepts with one confirmation can authorize cost nobody intended, and the provider of the engines is then caught between the group and a cost it did not mean to approve. A fast mode that passes every assumption can make an irreversible change unseen. A loop with no stop keeps spending without progress, as a naming run that keeps taking new rounds without converging would; yet a hard stop too early sends work back to a person that one more round would have finished, and some groups want long-running work to run as long as it needs.

## Decision

- **Spend:** there are no suggested spending defaults; the group chooses. Settings exist at three levels: global, by category, and per account or payment point. A per-run cost cap is available, and "no cost cap" is also a valid choice.
- **Fast mode:** passes assumptions that are reversible and contained. An irreversible change, or a major assumption that is not contained, is brought to someone's attention.
- **Stalls:** a step that repeats without progress pauses, and the agents ask for help. The thresholds are configurable tiers held with the steward's prioritization rules.

## Rationale

The common aim is that nobody is surprised by what agents do with a group's money or its systems, while work the group wants done is not cut short. Each part of the ruling draws the line where a surprise would be costly and leaves the rest to run.

For spend, a conservative suggested default was the first idea, so that a newcomer trying the engines could accept it and not be surprised. It fails because accepting takes one confirmation and the connected accounts may already be able to pay: the default would still authorize cost the group never thought about, and the provider would stand between the group and that cost. Having the group choose removes both problems, at the price of one more step at setup. The same principle settles caps: some groups want a cap on each run, others want long-running work to run as long as it needs, so the cap is a choice and "no cost cap" is one of its values. A mandatory cap would impose one group's preference on all.

Fast mode exists to move quickly where a wrong assumption is cheap. An assumption that can be undone and whose effects stay contained costs little if wrong, so fast mode passes it. An irreversible change, or a major assumption whose effects spread, cannot be cheaply undone, so it is the point at which someone is told, whatever mode is on.

A per-run cap bounds spending but not waste: a run under its cap can still circle without progress. Stall detection addresses that directly, pausing when the same step repeats without progress and asking for help, which bounds the cost of a loop without stopping work that is still converging. Configurable tiers let a group set how patient a step is before it pauses.

**When to revisit:** if groups ask for a suggested starting point and feedback shows a conservative default would surprise no one; when the stall tiers prove too tight or too loose in use.

## Options Considered

### No suggested spend defaults; an optional cap; reversible-only fast mode; pause on repeats (chosen)

The group sets its spending at each level, may set a per-run cap or none, fast mode passes only reversible contained assumptions, and a stalled step pauses and asks for help.

**Advantages**

- No cost is authorized that the group did not choose, so nobody is surprised and nobody can blame the provider for a cost it suggested.
- Groups that want caps have them; groups that want long-running work to finish are not stopped by one.
- Irreversible changes and major uncontained assumptions always reach a person, while cheap, reversible ones do not slow fast mode.
- Loops that make no progress stop spending without cutting off work that is converging.

**Disadvantages**

- A new group must set its spending before agents can spend, one more step at setup.
- Fast mode must classify each assumption as reversible and contained or not, and a wrong classification passes something it should not.
- A stall pause sends work back to a person, which costs a feedback cycle when one more round would have converged.

### A conservative suggested spending default

The steward offers a low default that a new group can accept with one confirmation.

**Advantages**

- Faster to start: a newcomer trying the engines can accept and go.
- Can be adjusted from feedback.

**Disadvantages**

- A default accepted without thought can still authorize unintended cost through accounts already connected to payment.
- Puts the provider between the group and a cost the group did not mean to approve.

### A mandatory cost cap

Every run has a cap it cannot exceed.

**Advantages**

- Bounds what every run can spend.

**Disadvantages**

- Stops long-running work a group wants finished.
- Does not catch a loop that circles without progress under its cap.

## Consequences

- The steward's initialization asks for spending choices rather than offering defaults.
- Fast mode classifies each assumption as reversible and contained, or not, before passing it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
