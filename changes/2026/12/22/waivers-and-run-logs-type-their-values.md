---
change_uuid: 01a29fe4-02f3-75e5-b97e-f4a9edefcbf5
change_slug: waivers-and-run-logs-type-their-values
title: "A waiver names what it waives by reference or check ID, and waiver and run-log values are typed"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [vocabulary, guardrails]
covers_records: [{record_uuid: 2150fe1d-6081-4c1d-82fd-62468b0fc999, effect: added}, {record_uuid: aeae9424-3d8c-472d-9b4b-d91c83391e5c, effect: altered}, {record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, effect: corrected}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
conforms_to:
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations", version: v1+136a42}
  - {record_kind: pattern, record_uuid: 31b1eafb-17a1-4f48-9445-67ebcfcb7ab0, record_title: "A Relationship Field's Name", version: v1+509997}
  - {record_kind: registry, record_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, record_title: "Record Kinds and the Record Header", section: "The Record Header", version: v1+0291ef}
---

# A waiver names what it waives by reference or check ID, and waiver and run-log values are typed

## Change

A waiver names what it waives in `waives_guardrail`, a reference to the guardrail record, or `waives_lint_check`, of the new field type `lint_check`, exactly one of them; `waives_check` is retired. Its `applies_to_path`, `content_sha256` and `finding_fingerprint` take the new types `path`, `sha256` and `fingerprint`, and a run log's `reviewed_head` and `reviewed_since` take `commit`. Lint checks each form once, by its type (`FIELD_VALUE`), and `WAIVER_TARGET` keeps only the faults no type states. `engine-record new waiver --check` resolves `guardrail:{slug}` to the guardrail record and checks a lint check ID before writing. The context tool indexes a field of the single `path` type, a waiver's `applies_to_path`, as a link, as it does a `paths` field. A waiver may name any guardrail in force, the pinned kernel's, a selected standard module's or the repository's own; lint, the creator and the migration step read them from one place (`records/guardrails_in_force.py`, which replaces `records/held_guardrails.py`), and refuse a slug two sources hold as ambiguous. The waiver's schema rises from 2 to 3 with the migration step `waivers-name-what-they-waive`; the run log's does not rise. Ruled in `decision:2026-12-22-a-waiver-names-what-it-waives-and-its-hashes-and-paths-are-typed`; `guideline:assumptions-objections-and-waivers` § Waivers and `guideline:review-battery` § Run Log follow it.

In the same request the guideline's Assumption and objection parts say that each names what made it in `recorded_by` (`decision:2026-12-22-a-record-names-what-made-it`); one Change alters that guideline in the pull request, so that text is carried here.

Later in the same request, § Assumptions states that an overturn of an Assumption is kept as a mark, `overturned`, written by `engine-record overturn-assumption` and counted only under the member's signed statement; the mechanism is `change:an-assumptions-overturn-is-kept-as-a-mark`, and one Change alters this guideline in the request, so its text is carried here.

Later still, § Assumptions is restated as fifteen rules: an agent states a gap's line and the six losses it could cause before filling it, records the Assumption with `--loss-if-wrong`, treats an Assumption as in flight until it merges and locked once it has, overturns a locked one only by a member's answer to an ask kept as an ask record, offers the answers of `registry:ask-answers`, asks again when a reason is replaced or revised but not when one is only added, says when `advanced.assumptions.no_view_revisions` tells in place of asking and what friction its default brings, takes the smallest step a standard allows, and points to `engine-context assumptions-since` and to the overturned mark beside a listed Assumption's standing; the mechanism is `change:a-live-assumption-is-locked-and-its-asks-are-kept`, and its text is carried here for the same reason.

Later still, § Objections says a member records an objection from their own terminal, outside any harness, since the tools refuse `--member-uuid` inside one, or states it to an agent, which records it for them with `raised` naming the member (`change:a-record-names-what-made-it`); its text is carried here for the same reason.

The guideline's `governed_by` names, in `backs_section`, the Decisions this request adds for the parts it changed: § Assumptions, by `decision:2026-12-28-an-assumptions-overturn-is-kept-as-a-mark`, `decision:2026-12-22-a-record-names-what-made-it`, `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked` and `decision:2026-12-28-an-ask-and-its-answer-are-kept-with-the-agents-own-text`, and § Objections, by `decision:2026-12-22-a-record-names-what-made-it` and `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model` (`CHANGED_PART_BACKED`).

## Rationale

The steward's request carried the ruling that a waiver's check becomes a typed reference to what it waives, its path uses the kernel's path type, and its hashes and the run log's commits get typed values with a format check. `guideline:shapes-and-migrations` was applied to each field: renaming `waives_check` is a schema change, so the waiver rises and migrates (§ Changing a Shape, 1 and 3; § Migrating, 1); the run log's two fields already had to hold full, lowercase commit hashes (`RUN_LOG`), so the set of valid run logs is unchanged, no file is in an old shape for a step to recognise, and its schema does not rise. `waives_guardrail` is named by `pattern:relationship-field-names`: the verb `waives` and the one kind it points to. The new types are listed wherever field types are listed: `declarations.py`, the comment at the top of `record-kinds.yaml`, `artifact-types/registry.md` § The Record Header and `guideline:record-kind-standard` § What Every Kind Meets (the last two under the Changes that already alter them in this request). `applies_to_path` is one `path`, not a `paths` list as the ruling's wording read literally, because a waiver binds one file's content by one digest. The maintainer then ruled that a waiver may name any guardrail its reference resolves to, the kernel's and standard modules' included, and that a slug two sources hold is refused as ambiguous unless a precedent says otherwise; the precedent agrees, since the review battery refuses two guardrails under one slug (`merge_guardrails`). The maintainer also ruled that the Decision keeps `revises`.

## Consequences

A guardrail waiver resolves by the guardrail record's UUID, so lint and the context tool follow it and it survives a renamed slug. `engine-migrate` exits 2, naming the waiver, when a guardrail waiver names no guardrail in force or an ambiguous slug, and migrates the other files; it reads the guardrails in force, which loads the selected standard modules, only when a waiver names a guardrail. Lint now reads the kernel's and the standard modules' guardrails when it checks waivers, so a waiver naming one of them is no longer reported. No waiver exists on any default branch and every run log already held full hashes, so the migration changed nothing in the kernel.
