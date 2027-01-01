---
decision_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225
decision_slug: 2026-11-26-measurement-is-an-advanced-opt-in
title: "Measurement that costs tokens or time is an advanced opt-in"
record_schema_version: 1
scope: repository
decided_on: 2026-11-26
concerns: [efficiency, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
---

# Measurement that costs tokens or time is an advanced opt-in

## Challenge Statement

Measuring how well convergence engines perform (audits of transcripts, shadow runs, comparisons of light and full checking, cost tracking) spends tokens or time on every run it touches. Measurement is how the engines are understood and refined: it shows, for example, whether a voice was applied through a whole request and, when it broke down, whether that followed new requests, compaction or a full context window. But most members want the engines' results, not measurements of them, and a measurement that runs by default taxes every one of them. Some measures cost almost nothing, such as noting that a request was routed to the wrong engine, and are worth keeping always. Any measure that leaves a member's machine also discloses what the member did. Each new measure proposed raises the same question of who pays for it and where its switch lives.

Seven measures show where the engines spend a person's attention or tokens without need, so the process can be refined: intake attestations beside guardrail runs, and how often a guardrail has to prompt one; the separate requests in each session and what became of them, with when a deferral was flagged and whether full intake changes the findings; questions put to a person that a standard already answered; new Decisions sent for ratification over time; work sent back by review; how often the two blind readers agree; and standards that are never loaded or cited. Each costs a session a few commands and some time, so each is an advanced opt-in with its own switch. Several of them are facts only the session sees as they happen; others are already in the run logs, the records and the context tool's call logs.

## Decision

- Any measurement of convergence-engine performance that spends tokens or time is off unless a member turns it on.
- Each such measure has its own switch, in an `advanced` section of the member configuration. Member configuration lives in the workspace named when the steward is initialized: the same workspace that holds the group's members and grants.
- Lightweight measures that cost neither tokens nor noticeable time, such as misroutes, are recorded locally by default.
- Nothing is sent anywhere by default. A steward may invite a group to share anonymous activity, such as routing, when that would help improve a capability; sharing happens only when the group opts in.

**The seven measures are recorded locally, from a session's events and what the repository already holds.**

1. **Switched per member.** Each measure has its own switch under `advanced.measurement` in `group-configuration.yaml` (now `measurement.*`, in the group workspace's `.engine-configuration/group-managed/`), off by default, named and described in `registry:measures`; a member turns on the ones they want in their own `members.{member_uuid}` section (now `members/{member_uuid}/measurement.yaml`). `engine-measure --member-uuid` records and reports a measure only when that member's switch is on, and names each one that is off with the switch that turns it on.
2. **Events only where nothing else holds the fact.** A session records four kinds of event with `engine-measure record`: its intake attestation, each request and its outcome, each question a standard already answered, and each blind-reader comparison. The review battery skill says when.
3. **The rest is computed from what exists.** New Decisions come from each Decision's `decided_on` and mark; work sent back from the run logs' catches; unused standards from the context tool's call logs in every worktree and the citations in tracked files.
4. **Local and ignored.** Events go to one log in the main checkout's `.engine-measures/`, which ignores itself, shared by every worktree; nothing is committed or sent.
5. **One report.** `engine-measure report [--since DATE]` prints all seven.

The measures, their sources and their switches: `registry:measures`.

## Rationale

Measurement and use pull in different directions. A member improving the engines needs evidence of how they behave, and every measure taken teaches something that refines them; a member using the engines needs results, quickly and cheaply, and pays for every measure that runs on their work. Running costly measures for everyone would slow every iteration for the sake of a few, so the default serves the many: costly measures are off, and those who want them turn them on.

The rest of the ruling follows from that perspective. One switch per measure lets a member pay for exactly the measurements they use; a single switch would force the costly ones on with the rest. Placing the switches under `advanced` keeps them out of the way of a general member: a setting people look for, rather than one presented to them, so setting up a steward never walks through every measurement. Cheap measures are a different case: they cost nothing to record, and recording them locally means the evidence is already there when someone later asks why work went astray, so they stay on.

Where the switches live follows from who they belong to. Member configuration is the member's, and keeping it in the workspace that already holds the group's members and grants gives it one home that the group controls; scattering it across each engine's configuration would let a member's choices disagree between engines. Sending nothing by default keeps a member's activity on their own machine; anonymous events from real use could someday help improve the system, so a steward may invite a group to share them, but only the group's consent turns sharing on.

The measures are cheap: a handful of commands a session, and reports computed from files already on disk. That keeps each one a small cost, against learning where attention and tokens go, for a member who turns it on, while a member who leaves it off pays nothing. Recording an event only where no record already holds the fact keeps a single home for each fact: a run log already says what review caught, and a Decision already says when it was decided, so the report reads them rather than asking a session to restate them. Keeping events in the main checkout means a worktree's removal never loses them, and keeping them ignored and local follows the rule that nothing leaves a member's machine by default; a request's outcome or a question asked is about how a member works, not something to publish in a repository.

**When to revisit:** if a measure proves cheap enough, or important enough to safety, to run for everyone; if anonymous sharing proves necessary to improve a capability that no group has opted in to; if a measure proves never read; if sessions forget to record events often enough that the counts mislead, in which case a hook or a guardrail records them.

## Options Considered

### Opt-in for costly measures, local recording of cheap ones, nothing sent by default (chosen)

Every measure that costs tokens or time has its own switch under `advanced`, off by default; lightweight measures are recorded locally; nothing leaves a member's machine unless the group opts in.

**Advantages**

- No cost in tokens or time to members who do not measure, so ordinary use stays fast.
- A member improving the engines can turn on every measure and learn from each, refining the engines from evidence.
- One switch per measure lets each member pay for exactly what they use.
- Under `advanced`, the switches stay out of a general member's way and out of the steward's initial setup.
- Cheap evidence, such as misroutes, is kept anyway and is there when someone asks why work went astray.
- No activity leaves a member's machine without the group's consent.

**Disadvantages**

- Costly measurements and shared activity cover only those who opt in, so what is learned reflects their use, not everyone's.
- Each new measure must declare its own switch.

### Measure by default, with an opt-out

**Advantages**

- More data, from every member's use.

**Disadvantages**

- Every member pays tokens and time for measurements they did not ask for, on every run.
- Iterations slow for everyone, which most members would notice before they found the setting to turn it off.

### One switch for all measurement

**Advantages**

- Simpler configuration: one setting to find and set.

**Disadvantages**

- Forces all measurements on together, including the costly ones, so a member who wants one measure pays for all.

### Opt-ins in each engine's own configuration

**Advantages**

- Each engine reads its own settings without the steward.

**Disadvantages**

- A member's choices are scattered across engines and can disagree.
- Configuration that belongs to the member would live with the engines rather than with the group's members.

### Record events locally where needed, compute the rest (chosen)

**Advantages**

- Every measure is available at once, at the cost of a few commands a session.
- No fact is stored twice; the report reads the records that own each one.

**Disadvantages**

- Four measures depend on a session remembering to record, guided only by the review battery skill.
- Events from different machines are never combined.

### Record every measure for every member, with no switch

**Advantages**

- Nothing to configure, and every session adds to the measures.

**Disadvantages**

- Every member pays a session's commands and time for measures they may never read, which this Decision's opt-in rules out.

### Commit the events with the change

**Advantages**

- Measures from every machine meet in the repository.

**Disadvantages**

- Publishes how a member works with each push, which this Decision rules out without the group's consent.

### A guardrail infers the events from the pull request description

**Advantages**

- No command for a session to remember.

**Disadvantages**

- Costs a reviewer's tokens on every run to recover facts the session already knows.

## Consequences

- Each measurement the engines add declares its switch under `advanced.measurement` in the group's `group-configuration.yaml` (now `measurement.*`, in the group workspace's `.engine-configuration/group-managed/`), off by default, unless it is lightweight and local. The first is `advanced.measurement.battery_costs` (now `measurement.battery_costs`), which `engine-review report-costs` reads before it reports (`guideline:configuration` § Measurement Settings).
- Each measure's switch is an option of `group-configuration.yaml` (now a `measurement.*` setting of the group workspace's `.engine-configuration/group-managed/`; `registry:configuration-keys`); a member who wants the measures turns them on in their own section.
- A steward that invites sharing states what is shared and that it is anonymous, and records the group's opt-in in the same workspace.
- `engine-measure report` computes only the measures switched on for the member, and names the rest with their switches.
- The review battery skill gains a step that records the events.
- A session working without the battery records nothing, so the event measures cover only reviewed work.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
