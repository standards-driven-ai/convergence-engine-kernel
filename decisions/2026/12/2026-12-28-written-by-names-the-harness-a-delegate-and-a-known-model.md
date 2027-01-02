---
decision_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c
decision_slug: 2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model
title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [vocabulary, sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 761cbdd8-aad2-412d-8ef5-abecec1c423a, document_title: "A document names what made it: an agent definition at a version and the model, or a member", section: "Decision"}
cites_decisions:
  - {document_kind: decision, document_uuid: 9ebdf23f-a631-44a4-bcfc-675d342788bf, document_title: "A member named as the one who acted counts only under that member's signed statement"}
  - {document_kind: decision, document_uuid: 21ae2058-2913-4cf6-af43-bb775503f00b, document_title: "A document leaves out fields that hold nothing"}
  - {document_kind: decision, document_uuid: 96e29958-62cb-4163-8571-bc576c083c5f, document_title: "Agent definitions are living documents, and a reviewer cites its guardrail at a version"}
---

# A document names its harness, its effort, a delegate and a known model, or why what made it is not known

## Challenge Statement

`decision:2026-12-22-a-document-names-what-made-it` gave `written_by` two forms, an agent's and a member's, read from two variables. A review of what the field held found it untrue in places and brittle in others. Every value on the kernel's branch was the same, `agent-definition:engine-lead` on `claude-opus-5-5`, because an empty agent name was recorded as the main session whoever ran the command, and subagents started with a one-off brief had no definition to name. An agent that left the model variable unset could write as any member. A model was checked against the pins in force, so the first pin move would fail every document made by the model that left, and a model a definition names in `harness_models` was refused. No value said which harness ran the agent, or at what effort, though both harnesses expose them. Documents made before the field had no true value, and leaving the field out reads "none" (`decision:2026-12-19-a-document-leaves-out-fields-that-hold-nothing`). Rules 1, 3, 4 and 7 of that Decision, and the registry's sentence that the harness sets the variables, were untrue as written. The rulings were given as points in the maintainer's request (C9-Q1 to C9-Q8), and four more after a second review (Q-C9-1, Q-C9-2, Q-C9-3 and Q-C9-5), with the backfill's effort and the effort key's name. Three more followed (RB-1 to RB-3): no untested model could ever become tested, since the kernel refused the documents that would test it; three models sessions had long used counted as untested; and sixteen documents subagents made before the request were held as the main session's. The briefs of official-repository work were then ruled to go to the member's own workspace, named in local configuration.

## Decision

1. **Three forms** (revises rule 1). `written_by` holds exactly one, each with `engine_uuid` where an engine wrote it: an agent's, `{agent_definition, model, harness, effort}`, with `brief` for a delegate where the repository records it and `attested_in` where a member's attestation supplied the values; a member's, `{member_uuid}`; or `{not_known_because: predates-field | predates-named-agents}`, written only by migration. The field is required on all four kinds (revises rule 4); an objection and a backlog item rise from 4 to 5. The forms are stated in `artifact-types/registry.md` § What Made a Document; lint checks them (`WRITTEN_BY`).
2. **A delegate is an identity.** `agent-definition:engine-delegate` names a subagent a session starts with a one-off brief, as `agent-definition:engine-lead` names the main session. The `agent_definition` kind declares `identity: true` for both: an identity takes its conduct from the repository's instructions and, for a delegate, the brief, and citing it names what kind of agent ran, not a text it ran under. An agent that writes a document runs as `agent-definition:engine-lead`, `agent-definition:engine-delegate` or a recorded definition; a variation is a definition plus a brief.
3. **What a delegate's document holds of its brief** is the workspace's setting `advanced.recording.delegate_brief`: `off` (the default), `purpose-summary` (one line, `brief.purpose`) or `full-brief`. A full brief is stored once, as `briefs/{sha256}.yaml`, and each document cites it by digest (`brief.sha256`), so a brief reused across documents costs one file and its reuse is visible: lint reports each brief cited by more than one document as a candidate definition (`BRIEF_REUSED`). A stored brief may hold no forbidden term, and, where the repository holds no personal data, no path on one machine and no email address (`BRIEF_STORED`); the creator refuses such a brief before storing it. An official repository reads no group's setting for what it stores. Its delegates' briefs go to the member's own workspace: where the member's git-ignored `.engine-harness.local.yaml` names a workspace by its `workspace_uuid` (`delegate_briefs_workspace_uuid`), found through this machine's workspace directory, a delegate's document there holds the full brief's digest and the brief is stored as `briefs/{sha256}.yaml` in that workspace's checkout, checked against that workspace's rules; with none named, the document holds nothing of its brief. No committed file of an official repository names or points to the workspace: the digest says which brief, not where it is kept, and lint there never reads a workspace, so a cited digest with no brief in the repository is not a finding, and `BRIEF_REUSED` still counts the documents citing each digest. A workspace that cannot be found is refused before anything is written.
4. **What the tools take and refuse** (revises rule 3). The harness is read from its own marker (`CLAUDECODE`, `OPENCODE`), from the vocabulary of harnesses the kernel already names. Inside a harness the agent's name is required in full (the main session names the slug of `agent-definition:engine-lead`), the model variable must be set, and `--member-uuid` is refused; outside one the agent form is refused, so a member writes from their own terminal. Effort is Claude Code's `CLAUDE_EFFORT` or OpenCode's `#variant`, `not-reported` where the harness reports none, and `not-known` only on a backfill; never absent.
5. **Known models** (revises rule 1's pins). `written_by.model` is checked against a list that only grows: the kernel's `known-models.yaml` and a repository's own `known_models` in `.engine-harness.yaml`. Pins and an agent definition's `model` and `harness_models` draw from it (`KNOWN_MODELS`); each harness's model string is normalised to a listed ID first. A model is tested only once a recorded run has used it: the kernel's list gives it `tested_since`, the day of the first document in the kernel whose `written_by` the harness wrote naming it (the agent form without `attested_in`), and `KNOWN_MODELS` checks in the kernel that each tested model has one. That document is the run the kernel already keeps: a procedure run, a run log and an experiment frame name no model, and a backfill or a pin shows no run. Pinning a model does not test it. A model sessions used before any document in the kernel named it counts as tested on the member's statement: its entry says `tested_basis: member-statement`, `tested_since` is the day of the statement, and `KNOWN_MODELS` asks no document of it; so Claude Fable 5.2, Claude Sonnet 5.5 and Claude Haiku 5.5 are tested from 2026-12-29 beside `claude-opus-5-5`. An untested known model may be run for evaluation: the branch that holds the run's documents gives the model `tested_since` in the kernel's list, so the creator and lint accept those documents there, and the documents show the run; until a formal evaluation process exists (`backlog:a-formal-model-evaluation-process`), adding a model this way is ad hoc. For now the maintainer directs which models agents use. Kimi K3.1 Pro stays untested and OpenCode's default meanwhile, so an OpenCode session on the default pin makes no document of the four kinds, and so no commit, in an official repository except in a run for evaluation. A repository's additions are never tested. An official repository's documents name tested models; a workspace's any known model. A model or a cited agent definition is never removed, since the documents citing it would then fail; a document stays valid whatever later happens to the pins.
6. **Documents nobody recorded the maker of.** The migration step `recorded-by-is-required` fills each document of the four kinds that has no value, holds only its engine, or holds the agent form without `harness` and `effort`. Where the repository holds an attestation (a new kind: a member's statement of a fact no document holds, signed under `attest-facts`), each takes the agent form it states, with `attested_in` naming it, so the statement is written once and cited, not repeated. An attestation states groups, each an agent form and the documents it applies to, by UUID, or `remaining`, every document no other group lists; a value written from a draft attestation follows its later groups when the step runs again. The kernel's attestation names `agent-definition:engine-delegate` for each document a subagent made during the request that built this field, and for the sixteen backlog items subagents made on 2026-12-09, found the same way in the session's transcripts, and `agent-definition:engine-lead` for the rest; the main session ran at effort `medium`, that request's own main session at `high`, and the delegates it launched were briefed at `medium`. Elsewhere nothing is invented: the document says `predates-named-agents` for the old agent form, `predates-field` otherwise. The attestation's `attested_by_member_uuid` is declared `attested_by_named_member`, so in a workspace the member's signed statement covers it (`decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement`); in an official repository, where `sign-statement` refuses, it stands on the member's `ratified` mark, written by a person with write access, and on GitHub's permissions and signed commits. Until it is signed lint reports it pending (`ATTESTATION_UNSIGNED`).
7. **An agent records an objection for a member.** `guideline:assumptions-objections-and-waivers` § Objections no longer requires the member's own terminal. A member may state an objection to an agent, which records it with `written_by` in the agent's form and `raised: {member_uuid, stated_at}`: the member who raised it and when they stated it, in UTC, on the day it is raised. `raised` is declared `attested_by_named_member`, so in a workspace the member's signed statement covers it; it is required on an objection an agent records and refused on a member's own, which names them in `written_by` (`OBJECTION_RAISED`). An agent never writes the member form of `written_by`. The field follows the Assumption's overturn, a structure naming the member under `member_uuid` with `stated_at`, the shape the kernel's naming rules allow for a field naming a member as actor with a time.
8. **`effort` is the vendor-neutral name.** Read on 2026-12-28: Anthropic's API sets `output_config.effort`, "The effort parameter lets you control how many tokens Claude spends when responding to requests" (platform.claude.com, "Effort", https://platform.claude.com/docs/en/build-with-claude/effort); OpenAI's Responses API sets `reasoning.effort` and Chat Completions `reasoning_effort`, "The `reasoning.effort` parameter guides the model on how much to think when performing a task" (developers.openai.com, "Reasoning models" § Reasoning effort, https://developers.openai.com/api/docs/guides/reasoning); OpenRouter normalises every provider to `reasoning.effort` or `reasoning.max_tokens` (openrouter.ai, "Reasoning Tokens" § Reasoning Effort Level, https://openrouter.ai/docs/use-cases/reasoning-tokens); OpenCode selects effort as a model's `#variant` and sets it as `reasoningEffort`, "Variants are named options for one model, often used for reasoning effort or token budgets" (opencode.ai, "Models" § Variants, https://opencode.ai/docs/models). The gap: Gemini's own API names it `thinking_level` (`thinking_budget` for Gemini 2.5), "You can control this behavior using the `thinking_level` parameter" (aistudio.google.com, "Gemini thinking" § Controlling thinking, https://aistudio.google.com/docs/thinking), though its OpenAI compatibility layer takes `reasoning_effort` and maps it to them (aistudio.google.com, "OpenAI compatibility" § Thinking, https://aistudio.google.com/docs/openai). So the key stays `effort`, and a harness's own name for the value is read into it.
9. **The harness gap** (revises rule 7). The two agent variables are still set by the session, not by the harness, so a value remains the agent's claim until a hook writes it; the harness and its effort come from variables the harness sets itself. `guideline:harness-support` § What Made a Document states the gap and the design to build when a harness supplies the values.

## Rationale

The field exists so a reader can judge a document by what made it. A value that says the same thing for every document, whoever ran the command, fails that purpose worse than an honest "not known", so the empty name is refused and the delegate gets a name of its own that is true without claiming instructions the document does not hold. A delegate's instructions are its brief, so the brief is what a group that wants the instructions half of the field records; storing it once by digest keeps a document's cost to one line however often a brief is reused, and makes reuse, the sign that a brief should become a definition, a count rather than a search.

The harness and the effort are the values a harness sets itself today; recorded now they cost one key each, and documents made without them could never recover them. Requiring the field on all four kinds is cheap only before the kernel pull request merges, which is also why the "not known" form is added now: it gives every older document a true value, so a missing field is always a finding.

Checking models against the pins tied a document's validity to today's configuration; a list that only grows ties it to what was known when the document was made, which never changes. Defining "tested" as a recorded run having used the model makes the word mean what it says: a pin is a choice, made before any session runs the model, while a document the harness wrote shows an agent ran on it. It uses a document the kernel already keeps, and gives the standing a date that never moves. An objection is the member's, so who raised it is the member, and the agent that wrote it down is named as the agent; the forgery guard that covers a member named as actor covers `raised` as it covers the overturn. The refusals close the holes the variables leave open as far as variables can: a person in a harness's own shell is refused as a member and uses another terminal, which is the accepted cost.

A rule that only a recorded run tests a model, in a repository that refuses documents from untested models, left no way for a model to become tested. A run for evaluation on its own branch, which gives the model its date beside the documents that show the run, opens that way while keeping the date tied to a run; nothing reaches the default branch unless the branch merges. Models sessions had used for weeks were not untested in fact, only unrecorded, so the member's statement stands as their basis and says so in the list, rather than a document nobody made. A delegate's brief for official-repository work is the member's, so it is kept where the member's documents already live; citing it by digest alone keeps the official document free of any pointer to that workspace.

The attestation follows the maintainer's statement of fact for the kernel's own history: one record, signed by the member, cited from each document it backs, rather than a member UUID and prose repeated in each. It reuses the statement gate rather than adding a mechanism.

**When to revisit:** when a harness hook or plugin can write the field for each tool call (the backlog item on a harness writing `written_by`); when official repositories come under members and grants; or when the delegates recorded show a better classification.

## Options Considered

### Three forms, delegates as identities, a growing list of models, and an attestation for history (chosen)

The rules above.

**Advantages**

- Every value is true or says why it cannot be; no default stands in for an unknown agent.
- A document stays valid through pin moves and new harness models.
- History is backfilled once, on a member's signed statement, cited by reference.

**Disadvantages**

- More keys, a new kind and two lint checks in a late round.
- Values still come from variables an agent sets, so they remain claims until a harness writes them.

### Tested means the kernel pinned it

**Advantages**

- Already built; every pinned model is tested on the day it is pinned.

**Disadvantages**

- Calls a model tested that no session has run, Kimi K3.1 Pro among them.

### A run log names each reviewer's model, so a review run tests it

**Advantages**

- A run log is never refused, so a review run on a new model is the recorded run the rule names.

**Disadvantages**

- A run log shape rise and a change to `engine-review`, for one way of testing a model among several.

### Untested models stay untested until a document shows them

**Advantages**

- Every tested model has a run in the kernel behind it.

**Disadvantages**

- Models sessions had long used could make no document in an official repository, and with the refusal in place no document could ever show them.

### An objection only from the member's own terminal

**Advantages**

- The member form alone names the raiser; no new field.

**Disadvantages**

- A member who states an objection to an agent has to leave the session to record it, so objections go unrecorded.

### Keep the two forms and the pins, fixing only the empty name

**Advantages**

- Smallest change.

**Disadvantages**

- The first pin move fails earlier documents; older documents keep no true value; harness and effort are lost for documents made meanwhile.

### Name the harness's own agent type instead of a delegate identity

**Advantages**

- States what the harness reports.

**Disadvantages**

- A vendor's name that resolves to no document, and a vocabulary of built-in types to keep.

### Backfill history as the main session without a member's statement

**Advantages**

- No new kind.

**Disadvantages**

- Records what nobody stated as fact; the backfill mark would rest on nothing.

## Consequences

- Each engine migrates at its next pin move with its own attestation, or none, in which case its older documents say why their maker is not known.
- Sessions name `agent-definition:engine-lead` by its slug in full; subagents given a brief name `agent-definition:engine-delegate`.
- Claude Fable 5.2, Claude Sonnet 5.5 and Claude Haiku 5.5 are tested on the member's statement. Until a run for evaluation has used them, Kimi K3.1 Pro and GLM-5.4 make no document of the four kinds in an official repository; an OpenCode session on its default pin works there on a tested model, in a run for evaluation, or in a workspace.
- An objection an agent records names the member in `raised`; the guideline's rule that only a member's own terminal records one is lifted.
- A member who wants the briefs of official-repository work names their workspace in their local file; every delegate's document there then needs its brief. A backlog item tracks a formal process for evaluating a model.
- Five backlog items carry the deferred parts: a harness writing the field, a mark on harness-written values, the chain of launchers and the harness's version, a check that a cited version exists, and a definition that loads no repository instructions; two more track promoting reused briefs and reviewing the delegates recorded.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
