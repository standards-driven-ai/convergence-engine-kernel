---
change_uuid: 01a29fdd-eba0-7304-aa0c-dcc7eb95da8a
change_slug: agent-definitions-are-living-records
title: "Agent definitions are living records, and the main session has one"
record_schema_version: 2
scope: repository
concerns: [repository-structure, vocabulary]
covers_records: [{record_uuid: 96e29958-62cb-4163-8571-bc576c083c5f, effect: added}, {record_uuid: d9bb34fd-2dbb-40c7-b2c5-23b3ea669408, effect: altered}, {record_uuid: 7670a294-7ca8-4258-8759-7f0dbcb3c809, effect: altered}, {record_uuid: 6762184e-f919-4d75-93be-675d8ab99b40, effect: corrected}, {record_uuid: d02b10e0-f842-4daf-9f92-5e7e3ff78e80, effect: added}, {record_uuid: bcefcb3c-2d95-40fd-9309-2eacef287618, effect: added}, {record_uuid: 0d64035e-b26f-4c8f-b7e8-4e98a698536e, effect: added}, {record_uuid: b442dc1a-045e-4568-bcbb-954caa342c2e, effect: added}, {record_uuid: 4e3ce16d-bb4d-41de-b5d6-1b47c902ad30, effect: added}, {record_uuid: 1ab113c7-3c8c-43c0-b461-ff8807e93c70, effect: added}, {record_uuid: 6f892529-7439-4aa2-8c62-e6c748f6032a, effect: added}, {record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, effect: added}, {record_uuid: 547b7564-fa9d-4c48-a27f-8459f8822275, effect: added}, {record_uuid: baff4ef4-f583-4492-8f10-b1eec3923d8d, effect: added}, {record_uuid: 34db04c8-e60f-4478-902b-e2aa3e7fa1e8, effect: added}, {record_uuid: ddf9647e-ee94-41a7-9382-e39005900fdd, effect: added}, {record_uuid: 2451fd4a-0237-46f2-b61b-7d8fbdff4493, effect: added}, {record_uuid: 1dc0951f-b0dd-4d4b-af15-547f5496781a, effect: added}, {record_uuid: d8cb43b9-6acc-444f-bf1c-e124534f3b89, effect: added}, {record_uuid: 0eee0a4c-8b95-40a0-b1fc-3a2565d0dc13, effect: added}, {record_uuid: 6f8c47f4-8b78-4dc5-9e22-91d375f97537, effect: added}, {record_uuid: f99232d2-c560-4412-81a8-1928dec1b56b, effect: added}, {record_uuid: e55798d0-ebf2-4e66-8306-81cddfd8279b, effect: added}, {record_uuid: 6ffc9abf-b555-4c8e-aa5f-60da94dd98a8, effect: added}, {record_uuid: 4009fe65-90e6-459f-8e38-517403563aaf, effect: added}, {record_uuid: 8390e387-6e18-4442-8665-c6957c90fca6, effect: added}, {record_uuid: 38affd2b-60f4-4944-8424-5c6cb7c085a7, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5}
conforms_to:
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations", version: v1+136a42}
  - {record_kind: guideline, record_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, record_title: "Versioning", version: v1+0291ef}
  - {record_kind: pattern, record_uuid: 31b1eafb-17a1-4f48-9445-67ebcfcb7ab0, record_title: "A Relationship Field's Name", version: v1+509997}
---

# Agent definitions are living records, and the main session has one

## Change

Agent definitions become records of a new living kind, `agent_definition`, in `.agent-definitions/agents/` and the kernel's `.kernel-agent-definitions/agents/`: each header opens with `agent_definition_uuid`, `agent_definition_slug` (in place of `name`) and `title`, and each body with its title as the H1. `engine-harness install` reads the header and renders the same files as before; lint reaches record homes under dot-directories and checks each definition's fields (`AGENT_DEFINITION`). `engine-review write-reviewers` writes each reviewer as a record that keeps its UUID across rewrites and names its guardrail in `applies_guardrail` at the version `engine-versions cite` gives. The kernel's consideration agents become records through the new migration step `agent-definitions-as-records`, its reviewers are rewritten, and `agent-definition:engine-lead` is added for the main session. `pattern:agent-definition-source` and `guideline:harness-support` § Agent and Skill Definitions state the new shape; `guideline:consideration` and the consideration lead cite the definitions by kind. Lint reports a citation version it cannot check only for a record this repository holds, so a reviewer citing a guardrail held by the pinned kernel needs no history, and it does not read a reviewer's body, its guardrail's text, for relations stated in prose. `guideline:harness-support` § What Made a Record states that no harness yet names the agent and model running a command, and why the kernel ships no hook for it (`change:a-record-names-what-made-it`).

## Rationale

The request ruled that agent definitions become a living, versioned record kind, that reviewers cite their guardrail at its version, and that the main session gets a definition named `agent-definition:engine-lead` (AS-2; `decision:2026-12-22-agent-definitions-are-living-records`). A record that names what made it cites the definition at a version, which needs the definition to be a record first. `applies_guardrail` is named by `pattern:relationship-field-names`: the verb the reviewer does to the guardrail, then the one kind it names. The version written is the one `guideline:versioning` § Citations gives for a citation made now. The migration step follows `guideline:shapes-and-migrations` § Migrating, except that it mints a UUID; that exception is stated there and raised as a question.

## Consequences

Every engine's hand-written agent definitions change shape at its next pin move, and its reviewers are rewritten by `write-reviewers` in the same pull request. `write-reviewers --check` now reads the version index, so a reviewer file becomes stale when its guardrail's version moves. Prose naming an agent by its slug cites it as `agent-definition:{slug}`.
