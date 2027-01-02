---
decision_uuid: 761cbdd8-aad2-412d-8ef5-abecec1c423a
decision_slug: 2026-12-22-a-document-names-what-made-it
title: "A document names what made it: an agent definition at a version and the model, or a member"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-22
concerns: [vocabulary, sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, document_title: "A Change names the documents it covers, what asked for it and the engine that wrote it, and its sign-off is read from the tree that merged it", section: "Decision"}
  - {document_kind: decision, document_uuid: d47f9844-f1c1-4ef7-9ad7-41132eab3a91, document_title: "An Assumption records a gap filled without its owner, and its standing is computed", section: "Decision"}
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields", section: "Decision"}
extends:
  - {document_kind: decision, document_uuid: 96e29958-62cb-4163-8571-bc576c083c5f, document_title: "Agent definitions are living documents, and a reviewer cites its guardrail at a version"}
---

# A document names what made it: an agent definition at a version and the model, or a member

## Challenge Statement

Four kinds of document are made in the course of work: an Assumption, a Change, an objection and a backlog item. Each said who or what made it in its own way, or not at all. A Change named only the engine that wrote it (`written_by_engine_uuid`); an Assumption named an agent by free text (`assumed_by_agent_name`) or a member (`assumed_by_member_uuid`); a backlog item said in free text what found it (`discovered_by`); an objection said nothing. None named the model that ran the agent, and none named the instructions it ran under at a version, so a reader auditing a document could not tell whether a later change of model or instructions might have changed it. An Assumption's `assumed_on` held a day, so two Assumptions made the same day could not be ordered. The rulings for this were given as points in the maintainer's request (AS-3, AS-4 and AS-5).

## Decision

1. **One field, two forms.** An Assumption, a Change, an objection and a backlog item name what made them in one structure field, `written_by`, holding exactly one of: made by an agent, `{engine_uuid, agent_definition, model}`, where `agent_definition` is a reference object to the agent definition at the version citing it gives when the document is made, and `model` is a model ID the pins of `guideline:model-pinning` list; or made by a member, `{engine_uuid, member_uuid}`. `engine_uuid` names the engine that wrote the document, and is left out where none did. Lint checks it (`WRITTEN_BY`); the forms are stated in `artifact-types/registry.md` § What Made a Document.
2. **It replaces** a Change's `written_by_engine_uuid` (a grant's `within.written_by_engine_uuids` now matches `written_by.engine_uuid`), an Assumption's `assumed_by_agent_name` and `assumed_by_member_uuid`, and a backlog item's `discovered_by`; a backlog item keeps `discovered_by_document`, now optional on its own. An objection gains it. `answer_owned_by_member_uuid` is unchanged.
3. **The tools write it from the harness, never from the agent.** `engine-document new assumption|change|objection|backlog` reads the agent's name and model from `ENGINE_AGENT_NAME` and `ENGINE_AGENT_MODEL`, set by the harness for each command an agent runs; an empty name is a plain main session, which runs under `agent-definition:engine-lead`. The tool resolves the definition document, cites it at its current version, and checks the model against the pins. A member gives `--member-uuid`, refused while the harness names an agent. With neither, the document is refused. `--discovered-by` and `--written-by-engine-uuid` are removed; `--engine-uuid` defaults to the repository's own.
4. **`written_by` is required on an Assumption and a Change**, whose schemas rise to 2 in the same kernel and have no records made before it outside this branch. **On an objection and a backlog item it is optional in the kind**, since a document made before the field existed has no basis to fill it; every new one carries it.
5. **An Assumption is stamped to the second.** `assumed_on` becomes `assumed_at`, a UTC time (`YYYY-MM-DDTHH:MM:SSZ`), stamped by the creator from a clock tests can replace; its date part names the slug's date and the `{YYYY}/{MM}` folder. Assumption UUIDs stay version 4.
6. **Migration.** The step `records-name-what-made-them` moves a Change's writing engine and an Assumption's member into `written_by`, raises an objection and a backlog item from 2 to 3, and moves a backlog item's `discovered_by` text into its § Context to Resume as "Found during: …". It invents nothing: an Assumption's agent name and day stay for lint to report and a person to fill.
7. **The harness gap.** No harness sets the two variables yet, and a Claude Code hook could set them only by rewriting the command, which changes what permission rules match; the kernel ships no such hook, and the gap is stated in `guideline:harness-support` § What Made a Document.

## Rationale

A document that names what made it lets a reader judge it the way a citation lets a reader judge a claim: by going to the source as it stood. The agent definition is the source of an agent's conduct, so it is cited as a document at a version (`decision:2026-12-22-agent-definitions-are-living-documents`), and the model is named because the same instructions run on another model may fill a gap differently. One field with two forms keeps the question "what made this" in one place across the four kinds, so one check, one writer and one migration serve them all; the fields it replaces each answered part of it, in a shape of its own.

The engine joins either form under the parent key rather than as a sibling field, following the rule that related fields are grouped under a parent key; it is optional because a person's own document in a workspace is written by no engine, as a person's own Change was before. The agent and model come from the harness, never the agent's arguments, because an agent naming itself is the kind of unchecked claim the field exists to replace; failing closed when the harness says nothing follows the rule that a check fails closed by default. A member may name themself with `--member-uuid`, but not while the harness names an agent, so an agent cannot claim to be a member.

Requiring the field on a Change and an Assumption costs nothing, since both kinds are raised in this kernel and every such record is on this branch, where they were filled. Requiring it on an objection or backlog item would make every document made before it fail lint with nothing true to fill it with, so the kind leaves it optional and the creators always write it. Moving `discovered_by`'s words into the body keeps what they said, where it came from, in the section meant for it, rather than inventing an agent or a model.

**When to revisit:** when a harness can set both variables for each command without rewriting it, so the gap in rule 7 closes; or if documents made outside a harness turn out to need a third form.

## Options Considered

### One `written_by` field with an agent form and a member form (chosen)

The field and forms of rule 1, written by the tools from the harness.

**Advantages**

- One field, one check, one writer and one migration answer "what made this" for every kind that is made in the course of work.
- The agent definition is cited at a version and the model by ID, so a later change to either can be told from the document.
- A document cannot name an agent or model the harness did not report, nor a model the pins do not list.

**Disadvantages**

- Until a harness sets the two variables, an agent-made document fails closed unless the person running the session sets them.
- Documents written before the field cannot be filled honestly, so the field stays optional on two kinds.

### Keep the per-kind fields, and add the model beside each

Add a model field to each kind's own way of naming its maker.

**Advantages**

- No migration of existing fields.

**Disadvantages**

- Four shapes for one question, each checked and written separately; an Assumption's agent would still be named by free text with no version.
- A backlog item and an objection would still name no agent at all.

### Let the agent name itself in arguments

Take the agent's name and model from `engine-document` arguments.

**Advantages**

- Works in every harness today, with no gap.

**Disadvantages**

- The document would hold the agent's own claim, which nothing checks; the field would carry no more trust than the free text it replaces.

## Consequences

- An engine's Changes, Assumptions, objections and backlog items change shape at its next pin move, through `engine-migrate`; Assumptions with an agent name, and every document made by an agent where the harness sets nothing, need a person to fill `written_by` or set the variables.
- `artifact-types/registry.md`, `guideline:assumptions-objections-and-waivers`, `guideline:members-and-grants`, `guideline:harness-support` and the four templates state the field.
- Grant coverage reads the writing engine from `written_by.engine_uuid`; the grant key `written_by_engine_uuids` and a mark's `covered_as.written_by_engine_uuid` are unchanged.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
