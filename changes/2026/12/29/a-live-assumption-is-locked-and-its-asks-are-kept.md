---
change_uuid: 01a2bff1-d952-71cd-94d6-755f70de2a71
change_slug: a-live-assumption-is-locked-and-its-asks-are-kept
title: "A live Assumption is locked, its asks are kept, and each Assumption names the losses a wrong fill risks"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, session-conduct]
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_records: [{record_uuid: d32bf388-83f1-419a-b777-612071c43cf5, effect: added}, {record_uuid: 7934639c-7232-4ade-870b-862920e29611, effect: added}, {record_uuid: 538f5f2e-7703-4402-b56c-6b54c567fbf6, effect: added}, {record_uuid: 889f43c0-3c60-4c06-82db-ada67e2b344b, effect: added}, {record_uuid: ae34c0f7-3af0-4c9c-a1be-b271cc45b826, effect: altered}, {record_uuid: a596b981-203d-4532-98d2-ab64ff7308a3, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {record_kind: guideline, record_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, record_title: "Configuration", section: "Measurement Settings", version: v1+509997}
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations", version: v1+136a42}
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records", section: "Decisions", version: v1+237837}
  - {record_kind: guideline, record_uuid: 3e81f040-7705-4ef7-bfac-20cf26673242, record_title: "The Standard for a Record Kind", version: v1+509997}
---

# A live Assumption is locked, its asks are kept, and each Assumption names the losses a wrong fill risks

## Change

`decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked` and `decision:2026-12-28-an-ask-and-its-answer-are-kept-with-the-agents-own-text` are added, with `registry:loss-kinds` and `registry:ask-answers`. The Assumption kind gains `losses_if_wrong`, required, a list of `registry:loss-kinds` holding the losses found or `none` alone, and `supersedes`, limited to Assumptions; `engine-record new assumption` takes `--loss-if-wrong` (repeat). The code for the ask kind is added: `engine-record new ask`, writing `asked_at`, `recorded_by`, `asked_member_uuid`, `gap_kind`, `losses_if_wrong`, `agent_view` and an optional `shown_commit`, and `engine-record answer-ask`, writing the `answered` mark once. Lint gains `LOSSES_IF_WRONG`, `ASK_AGENT_VIEW` and `ASK_ANSWERED`. `engine-record overturn-assumption PATH --remove` takes off an overturn not yet merged and refuses one merged. The context tool shows `overturned` beside an Assumption's standing wherever it lists one, and `engine-context-retrieval assumptions-since [COMMIT]` lists the Assumptions added, changed or removed since a commit, storing nothing. `registry:measures` gains `assumption-asks`, which `engine-measure report` computes from the ask and Assumption records.

Later in the same request, the lock Decision's rule 7 asks before dropping an overturn the owner's own request directed, since dropping it leaves the request unmet, and tells otherwise; and its rule 12 reads a danger setting on the files committed under the Assumption that are present or moved, falling back to the relying work's paths where no commit names the Assumption. The mechanism is `change:an-assumptions-files-come-from-its-commits-and-it-names-its-gap`, and the text is carried here because this Change adds the Decision.

`backlog:standards-cohesion-check` gains what makes a statement fit to settle a value without asking, which the lock Decision's rule 11 relies on, and a way to run that test with several independent agents on written cases.

The ask kind's declaration, its template and `artifact-types/registry.md` § Ask, and the two Assumption settings and the measure's switch in `registry:configuration-keys`, are carried by `change:a-change-names-its-request-and-recording-engine`, which alters both records in this pull request; the guideline's rules by `change:waivers-and-run-logs-type-their-values`; the overturn Decision's own text by `change:an-assumptions-overturn-is-kept-as-a-mark`.

## Rationale

The request folded the drafted Decision on locked Assumptions, the rulings on when a member is asked again and which choices may be assumed, and the ruling that the context tool shows an overturn, into this pull request, and ruled that the judgement of the six losses is built now, on every Assumption. Each ruled behaviour a tool can carry is built: the judgement as a required field written both ways, so a wrong "none" can be seen; the ask as a record, since the agent's own text of each ask is to be kept; a dropped overturn taken off only before merge, by the test that already refuses replacing a merged one; and a measure of asks, so whether ranges, standards handed the choice and the six losses cause excess friction is read from the records, as the request asked. The Assumption is at schema version 2 on this branch and unreleased, so its fields join that rise; no Assumption record exists in any repository, so `guideline:shapes-and-migrations` needs no step, and a judgement is never invented for one made earlier. Both settings and the measure follow `guideline:configuration`, advanced and described; each Decision follows `guideline:writing-records` § Decisions; the ask kind is declared as `guideline:record-kind-standard` requires.

## Consequences

An agent records the losses a wrong fill risks on every Assumption, keeps each ask it puts as a record with its own text and the answer as a mark, and can show a member the Assumptions changed since they last looked. The fill setting, the two danger settings and the lock's own checks are left to the group's settings mechanism and a later change, as the Decision's Consequences say.
