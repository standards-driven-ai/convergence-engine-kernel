---
decision_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c
decision_slug: 2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model
title: "A record names its harness, its effort, a delegate and a known model, or why what made it is not known"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [vocabulary, sourcing]
revises:
  - {record_kind: decision, record_uuid: 761cbdd8-aad2-412d-8ef5-abecec1c423a, record_title: "A record names what made it: an agent definition at a version and the model, or a member", section: "Decision"}
cites_decisions:
  - {record_kind: decision, record_uuid: 9ebdf23f-a631-44a4-bcfc-675d342788bf, record_title: "A member named as the one who acted counts only under that member's signed statement"}
  - {record_kind: decision, record_uuid: 21ae2058-2913-4cf6-af43-bb775503f00b, record_title: "A record leaves out fields that hold nothing"}
  - {record_kind: decision, record_uuid: 96e29958-62cb-4163-8571-bc576c083c5f, record_title: "Agent definitions are living records, and a reviewer cites its guardrail at a version"}
---

# A record names its harness, its effort, a delegate and a known model, or why what made it is not known

## Challenge Statement

`decision:2026-12-22-a-record-names-what-made-it` gave `recorded_by` two forms, an agent's and a member's, read from two variables. A review of what the field held found it untrue in places and brittle in others. Every value on the kernel's branch was the same, `agent-definition:engine-lead` on `claude-opus-5-5`, because an empty agent name was recorded as the main session whoever ran the command, and subagents started with a one-off brief had no definition to name. An agent that left the model variable unset could record as any member. A model was checked against the pins in force, so the first pin move would fail every record made by the model that left, and a model a definition names in `harness_models` was refused. No value said which harness ran the agent, or at what effort, though both harnesses expose them. Records made before the field had no true value, and leaving the field out reads "none" (`decision:2026-12-19-a-record-leaves-out-fields-that-hold-nothing`). Rules 1, 3, 4 and 7 of that Decision, and the registry's sentence that the harness sets the variables, were untrue as written. The rulings were given as points in the maintainer's request (C9-Q1 to C9-Q8).

## Decision

1. **Three forms** (revises rule 1). `recorded_by` holds exactly one, each with `engine_uuid` where an engine recorded it: an agent's, `{agent_definition, model, harness, effort}`, with `brief` for a delegate where the repository records it and `attested_in` where a member's attestation supplied the values; a member's, `{member_uuid}`; or `{not_known_because: predates-field | predates-named-agents}`, written only by migration. The field is required on all four kinds (revises rule 4); an objection and a backlog item rise from 4 to 5. The forms are stated in `artifact-types/registry.md` § What Made a Record; lint checks them (`RECORDED_BY`).
2. **A delegate is an identity.** `agent-definition:engine-delegate` names a subagent a session starts with a one-off brief, as `agent-definition:engine-lead` names the main session. The `agent_definition` kind declares `identity: true` for both: an identity takes its conduct from the repository's instructions and, for a delegate, the brief, and citing it names what kind of agent ran, not a text it ran under. An agent that records runs as `agent-definition:engine-lead`, `agent-definition:engine-delegate` or a recorded definition; a variation is a definition plus a brief.
3. **What a delegate's record holds of its brief** is the workspace's setting `advanced.recording.delegate_brief`: `off` (the default), `purpose-summary` (one line, `brief.purpose`) or `full-brief`. A full brief is stored once, as `briefs/{sha256}.yaml`, and each record cites it by digest (`brief.sha256`), so a brief reused across records costs one file and its reuse is visible: lint reports each brief cited by more than one record as a candidate definition (`BRIEF_REUSED`). A stored brief may hold no forbidden term, and, where the repository holds no personal data, no path on one machine and no email address (`BRIEF_STORED`); the creator refuses such a brief before storing it. An official repository records no brief until the setting's home there is decided.
4. **What the tools take and refuse** (revises rule 3). The harness is read from its own marker (`CLAUDECODE`, `OPENCODE`), from the vocabulary of harnesses the kernel already names. Inside a harness the agent's name is required in full (the main session names the slug of `agent-definition:engine-lead`), the model variable must be set, and `--member-uuid` is refused; outside one the agent form is refused, so a member records from their own terminal. Effort is Claude Code's `CLAUDE_EFFORT` or OpenCode's `#variant`, `not-reported` where the harness reports none, and `not-known` only on a backfill; never absent.
5. **Known models** (revises rule 1's pins). `recorded_by.model` is checked against a list that only grows: the kernel's `known-models.yaml` and a repository's own `known_models` in `.engine-harness.yaml`. Pins and an agent definition's `model` and `harness_models` draw from it (`KNOWN_MODELS`); each harness's model string is normalised to a listed ID first. A model is tested when the kernel's list gives it `tested_since`, the day the kernel first pinned it in `model-grades.yaml`; a repository's additions are never tested. An official repository's records name tested models; a workspace's any known model. A model or a cited agent definition is never removed, since the records citing it would then fail; a record stays valid whatever later happens to the pins.
6. **Records nobody recorded the maker of.** The migration step `recorded-by-is-required` fills each record of the four kinds that has no value, holds only its engine, or holds the agent form without `harness` and `effort`. Where the repository holds an attestation (a new kind: a member's statement of a fact no record holds, signed under `attest-facts`), each takes the agent form it states, with `attested_in` naming it, so the statement is written once and cited, not repeated. Elsewhere nothing is invented: the record says `predates-named-agents` for the old agent form, `predates-field` otherwise. The attestation's `attested_by_member_uuid` is declared `attested_by_named_member`, so in a workspace the member's signed statement covers it (`decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement`); in an official repository, where `sign-statement` refuses, it stands on the member's `ratified` mark, written by a person with write access, and on GitHub's permissions and signed commits. Until it is signed lint reports it pending (`ATTESTATION_UNSIGNED`).
7. **The harness gap** (revises rule 7). The two agent variables are still set by the session, not by the harness, so a value remains the agent's claim until a hook writes it; the harness and its effort come from variables the harness sets itself. `guideline:harness-support` § What Made a Record states the gap and the design to build when a harness supplies the values.

## Rationale

The field exists so a reader can judge a record by what made it. A value that says the same thing for every record, whoever ran the command, fails that purpose worse than an honest "not known", so the empty name is refused and the delegate gets a name of its own that is true without claiming instructions the record does not hold. A delegate's instructions are its brief, so the brief is what a group that wants the instructions half of the field records; storing it once by digest keeps a record's cost to one line however often a brief is reused, and makes reuse, the sign that a brief should become a definition, a count rather than a search.

The harness and the effort are the values a harness sets itself today; recorded now they cost one key each, and records made without them could never recover them. Requiring the field on all four kinds is cheap only before the kernel pull request merges, which is also why the "not known" form is added now: it gives every older record a true value, so a missing field is always a finding.

Checking models against the pins tied a record's validity to today's configuration; a list that only grows ties it to what was known when the record was made, which never changes. Defining "tested" as having been pinned by the kernel uses what the kernel already holds and gives the standing a date that never moves. The refusals close the holes the variables leave open as far as variables can: a person in a harness's own shell is refused as a member and uses another terminal, which is the accepted cost.

The attestation follows the maintainer's statement of fact for the kernel's own history: one record, signed by the member, cited from each record it backs, rather than a member UUID and prose repeated in each. It reuses the statement gate rather than adding a mechanism.

**When to revisit:** when a harness hook or plugin can write the field for each tool call (the backlog item on a harness writing `recorded_by`); when official repositories come under members and grants; or when the delegates recorded show a better classification.

## Options Considered

### Three forms, delegates as identities, a growing list of models, and an attestation for history (chosen)

The rules above.

**Advantages**

- Every value is true or says why it cannot be; no default stands in for an unknown agent.
- A record stays valid through pin moves and new harness models.
- History is backfilled once, on a member's signed statement, cited by reference.

**Disadvantages**

- More keys, a new kind and two lint checks in a late round.
- Values still come from variables an agent sets, so they remain claims until a harness writes them.

### Keep the two forms and the pins, fixing only the empty name

**Advantages**

- Smallest change.

**Disadvantages**

- The first pin move fails earlier records; older records keep no true value; harness and effort are lost for records made meanwhile.

### Name the harness's own agent type instead of a delegate identity

**Advantages**

- States what the harness reports.

**Disadvantages**

- A vendor's name that resolves to no record, and a vocabulary of built-in types to keep.

### Backfill history as the main session without a member's statement

**Advantages**

- No new kind.

**Disadvantages**

- Records what nobody stated as fact; the backfill mark would rest on nothing.

## Consequences

- Each engine migrates at its next pin move with its own attestation, or none, in which case its older records say why their maker is not known.
- Sessions name `agent-definition:engine-lead` by its slug in full; subagents given a brief name `agent-definition:engine-delegate`.
- Five backlog items carry the deferred parts: a harness writing the field, a mark on harness-written values, the chain of launchers and the harness's version, a check that a cited version exists, and a definition that loads no repository instructions; two more track promoting reused briefs and reviewing the delegates recorded.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
