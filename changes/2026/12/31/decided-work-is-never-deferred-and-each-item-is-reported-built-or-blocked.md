---
change_uuid: 01a2cc80-540f-7286-80a9-ffb82c781e01
change_slug: decided-work-is-never-deferred-and-each-item-is-reported-built-or-blocked
title: "An agent never recommends deferring decided work, and reports each brief item as built or blocked"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [session-conduct]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 5f9e08fb-8516-49c0-98b5-67442a77a9a4, effect: added}, {document_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# An agent never recommends deferring decided work, and reports each brief item as built or blocked

## Change

`guideline:session-conduct` gains § Finishing the Work, 5: an agent never recommends deferring decided work, and where something blocks an item it names the blocker and the smallest step that clears it, takes that step where it is in its area, and builds everything else. § Memory and Reporting gains a rule that a report marks every item of its brief as built, or as blocked with the blocker and the smallest step that clears it; the rule after it moves from 3 to 4. Both parts are backed by the draft directive `decision:2026-12-31-an-agent-never-recommends-deferring-decided-work-and-reports-each-item-built-or-blocked`, added here and named with `backs_section` for each. `agent-definition:engine-delegate` is an identity, which adds no instructions of its own (`artifact-types/registry.md` § Agent Definition), so the rule reaches a delegate through the repository's instructions: the kernel's `CLAUDE.md` and the engine template's `CLAUDE.md.tmpl` each gain a working agreement pointing to it. The kernel holds no report template, so nothing else carries it.

## Rationale

The maintainer ruled this a kernel rule. Session conduct is where an agent's planning, running and reporting are governed, and its § Finishing the Work already bars postponing work that can be finished now, so the rule joins it. A delegate starts from a harness's general agent with a brief and the repository's instructions, so those instructions are where it reads the rule.

## Consequences

Every agent session, delegates included, reports item by item. An existing engine gains the working agreement when it next takes the templates.
