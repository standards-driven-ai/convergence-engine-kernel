---
decision_uuid: f656856d-3a9a-4f56-bbbb-b83543aaa627
decision_slug: 2026-11-23-only-decisions-must-be-ratified-and-standards-decisions-always-need-a-sign-off
title: "Only Decisions must be ratified; a Decision that alters the standards layer always needs a sign-off, which may be delegated"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-23
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# Only Decisions must be ratified; a Decision that alters the standards layer always needs a sign-off, which may be delegated

## Challenge Statement

Engines make Decisions, Changes and Assumptions, and the standards layer holds the files that tell sessions how to work. If a person had to review every record and every standards file, work would wait on people for cases the standards already settle; if no one reviewed anything, a new rule could enter the standards unseen. Groups also differ in how much they want to see: some want to confirm everything while an engine is young, some want to slow down for one request and move quickly on another, and some will want a party outside the group, with expertise the group lacks, to sign off on rulings their standards do not cover.

## Decision

- **Only new Decisions must be ratified.** Standards files are not ratified individually; they are governed by the Decisions behind them, and those Decisions are what get ratified (`decision:2026-11-23-a-standard-is-a-ratified-item-in-the-standards-layer`). Changes may be signed, and Assumptions may be approved or overruled, as the group configures.
- **A Change carried out according to standards that clearly define it, with every guardrail passing, needs no human review** unless the group configures one. Whether a person reviews Assumptions is likewise the group's configuration, and it may vary by request, slower for some and quicker for others.
- **A Decision that alters the standards layer always requires a sign-off.** The sign-off may be delegated, including to a party outside the group.
- Ratification itself is the mark defined in `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`.

## Rationale

Human attention should go where it changes the outcome. The Change record exists for work that standards already settle: when the standards define how a case is handled and the work follows them with every guardrail passing, the judgment a reviewer would add is already in the standards and the checks, so reviewing each Change is a choice a group may make rather than a rule. A new Decision is different, because it changes what governs future work; no standard yet covers it, so it always needs a person.

The same reasoning places ratification on Decisions rather than on standards files. A standards file states, in usable form, what its Decisions ruled; ratifying the file as well would repeat the sign-off on the same ruling. Binding authority recorded once, on the Decision, is enough.

Making review of Changes and Assumptions configurable, rather than fixed in either direction, lets each group choose its own balance of speed and oversight, and change it over time: a group can confirm everything while an engine is young and relax once its standards and guardrails have proved themselves. Allowing the sign-off on a Decision to be delegated, including outside the group, serves groups that lack the expertise for a ruling their standards do not cover; it keeps the rule that a person signs while letting the right person sign, and leaves room for a service that verifies a signer's authority and routes Decisions to them.

**When to revisit:** if guardrail-passing Changes are later found to carry rulings that should have been Decisions, or if a delegated sign-off is found not to give the assurance a group's own sign-off would.

## Options Considered

### Ratify Decisions only; review of Changes and Assumptions configurable; delegable sign-off on standards Decisions (chosen)

**Advantages**

- People spend attention on new rules, where judgment changes the outcome, and routine work that the standards settle flows without waiting.
- Authority is recorded once, on the Decision, and standards files never carry a second sign-off that could disagree with it.
- Each group sets its own level of review for Changes and Assumptions, and may vary it per request: slower for a sensitive request, quicker for one that must go out fast.
- A group can start by confirming everything and drop that once its engine is well developed and its guardrails trusted, without any change to the kernel.
- Delegation lets a group without the needed expertise have a qualified party, inside or outside the group, sign off on a ruling, while a person still signs every Decision that alters the standards.
- An outside ratification service could later attach to this model, verifying that signers are authorized for a kind of Decision, routing Decisions to them, keeping agreed response times, and previewing the cost of an approval, priced differently for a private Decision and one shared back publicly as a standard.

**Disadvantages**

- Changes passed without review depend on the guardrails catching what a reviewer would have caught.
- A delegated sign-off depends on the delegate's diligence and authority being verified.

### A person reviews every record

**Advantages**

- Nothing passes unseen.

**Disadvantages**

- Work waits on people for cases the standards already settle, which slows every request.
- Review effort is spread over routine records instead of the new rules that need it.

### Ratify each standards file as well as its Decisions

**Advantages**

- A file's binding status can be read from the file alone.

**Disadvantages**

- The same ruling is signed twice, and the file's mark goes stale each time the file is edited to follow a later Decision.

### No sign-off required for any record

**Advantages**

- The fastest flow of work.

**Disadvantages**

- A new rule could enter the standards layer with no person ever accepting it, so no binding result would trace back to a person.

## Consequences

- Sign-off settings for Changes and Assumptions are group configuration; a group may start by confirming every record and relax that as its engine matures.
- Standards files carry no ratification mark; lint checks each names the Decision behind it.
- Delegation of sign-off is expressed through grants, so an outside party can be given the capability to ratify a kind of Decision.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
