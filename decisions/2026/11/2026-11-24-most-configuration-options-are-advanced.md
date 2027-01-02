---
decision_uuid: c0c5bbfc-f2ed-46b0-9733-90c7ba97c59c
decision_slug: 2026-11-24-most-configuration-options-are-advanced
title: "Most configuration options are advanced: findable, not presented"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-24
concerns: [session-conduct]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# Most configuration options are advanced: findable, not presented

## Challenge Statement

Engines and the steward gain many settings: stall-detection thresholds, cost caps, review preferences, measurement switches, spending. Members differ in what they want from them: one group wants a cap on what a run may cost, another wants long work to run for as long as it needs. So the settings must be adjustable. But presenting every one of them when an engine or a steward is set up buries the few choices that matter at that moment, and puts in front of general users settings many of them would not know what to do with. Hiding them instead would make them impossible to change. Every new setting raises the question again until there is a default answer.

## Decision

- A configuration option is advanced unless a member needs it up front: it exists and can be found, but is not presented by default.
- Fixed safety values, such as stall-detection thresholds, ship with safe defaults and are configurable as advanced options.

## Rationale

The aim is a setup that starts quickly and adds no friction, without taking any control away from those who want it. Making an option advanced serves both halves: the first setup asks only what a member must decide at the start, and every behaviour stays adjustable for a member who looks for it. This is why it wins against presenting everything, which keeps nothing hidden but makes setup long and lets the choices that matter get lost among the rest, and against fixing values outright, which keeps setup short but forces one answer on members whose needs differ. Safety values show the balance most clearly: a fixed stall threshold is a safe default for everyone, yet a member whose work legitimately loops longer can still change it. The approach assumes advanced options can be found when wanted; that depends on each option having a findable home and a description, which `decision:2026-12-06-every-configuration-key-carries-a-description` provides.

**When to revisit:** when members repeatedly miss an advanced option they needed up front.

## Options Considered

### Advanced unless needed up front (chosen)

Every option exists and is documented where it can be found; only those a member must set at the start are presented.

**Advantages**

- The first setup is short, so a member can start working quickly, and the few choices that must be made at the start are not lost among dozens that need not be.
- General users are not shown settings they may not understand or have any use for, so a capability meant for a few adds no friction for everyone else.
- Nothing is locked: members whose needs differ, such as one who wants a cost cap and one who wants long work to run until it is done, each get the behaviour they want by changing an option.
- Safety values such as stall-detection thresholds can ship as fixed, safe defaults while staying open to a member whose work needs another value.

**Disadvantages**

- An option a member needs may be missed because it is never shown; the member has to know, or ask, that it exists.
- Every option needs a findable home and a description, which is work on each new setting.

### Present every option at setup

**Advantages**

- Nothing is hidden: a member sees every choice once and can set each deliberately.

**Disadvantages**

- Setup is long, and the important choices are lost among the rest.
- General users are confronted with settings they may not know what to do with, which adds friction where it buys nothing.

### Fix the values and offer no option

**Advantages**

- The simplest to build and document: there is nothing to find and nothing to describe.

**Disadvantages**

- One answer is forced on members whose needs differ, such as whether a run has a cost cap at all.
- A safety value that suits one kind of work either cuts another short or lets it loop for too long, with no way to adjust it.

## Consequences

- `decision:2026-11-26-measurement-is-an-advanced-opt-in` applies this to measurement.
- Setting up a steward presents only the options a member must set at the start, points to where the rest can be reviewed, and walks a member through them only on request.
- Every option needs a home where it can be found and a description that explains it: `registry:configuration-keys`, under the file that holds it (`guideline:configuration`).
- The group's options each sit in one of three tiers (`registry:configuration-option-tiers`): asked at setup, given a default setup points to, or advanced. `engine-config setup` asks only the first (`decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
