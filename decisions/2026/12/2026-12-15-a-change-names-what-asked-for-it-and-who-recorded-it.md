---
decision_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579
decision_slug: 2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it
title: "A Change names the records it covers, what asked for it and the engine that recorded it, and its sign-off is read from the tree that merged it"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-15
concerns: [change-control]
decision_form: directive
extends:
  - {record_kind: decision, record_uuid: f380b5b6-3310-4dea-a305-a71944883c33, record_title: "The kernel's record kinds and their fields"}
  - {record_kind: decision, record_uuid: f45700cb-86da-4e86-9b20-7ada6937c433, record_title: "A Change records one change to one thing, split by what it concerns"}
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {record_kind: decision, record_uuid: 6c5a68c0-c7a3-44f6-9652-26ce39427a7d, record_title: "A guardrail may run only where nobody signs each Change"}
---

# A Change names the records it covers, what asked for it and the engine that recorded it, and its sign-off is read from the tree that merged it

## Challenge Statement

A Change must be traceable to what asked for it without leaking a private request into a more readable repository, must say which records it covers so the version index can count them, and must be signable by members whose authority covers the engine that recorded it, wherever it lives. The ruling sets the Change fields `covers_records`, `requested_in`, `request_uuid` and `recorded_by_engine_uuid`; that the `ratify-change` capability's `within` gains `recorded_by_engine_uuids`; and that the mode that cleared a Change is read from the tree of the commit that merged it, so nothing about it is stored on the Change. The sign-off setting is the kernel's existing `change_signer` (`person` or `none`).

## Decision

- **`covers_records`** lists each record the Change's commits add, alter, correct, supersede or retire, as `{record_uuid, effect}`, with `effect` one of `added`, `altered`, `corrected`, `superseded`, `retired` and `migrated`; the version index counts `altered` and `migrated`, a migration's mechanical touch, as versions, and only `altered` makes a citation out of date (`decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text`; `decision:2026-12-15-a-record-cites-another-in-a-field-named-for-its-kind`) (`CHANGE_COVERS`, `CHANGE_RECORDS_IN_COMMITS`).
- **`requested_in`** names what asked for the Change: a value of `registry:change-origins`, or a reference object to a record at least as readable as the Change. **`request_uuid`** carries the steward's request UUID and nothing else, only with `requested_in: member-request` (`CHANGE_REQUEST_LINK`).
- **`conforms_to`** lists the standards a Change applied, at their versions; it replaces `cites_decisions` on a Change. A standard comes between a Decision and a Change: no Decision governs a Change directly, except where no standard will carry the rule, as for kernel or engine work no standard covers. So a Decision is listed there only with `no_standard_reason`, stating why no standard will carry its rule (`CHANGE_CONFORMS_TO`). Each entry's version is read by `versions.queries.cited_commit` alone, in the form `guideline:versioning` § Citations gives. The name is kept on any kind (`registry:kept-relationship-field-names`), since standard modules declare their own standard kinds.
- **A Change has no section naming its standards.** The free-text Governing Standards section duplicated `conforms_to` and is removed from the change kind; where how a standard was applied is not obvious from the change, the Rationale says so.
- **A Decision made within a Change is in its `covers_records`, as `added`.** That is a different relationship from conformance, and it is how a Change cites the Decisions created in it, which is worth recording.
- **`recorded_by_engine_uuid`** names the engine that recorded the Change, and is left out on a person's own Change. A grant statement's `within.recorded_by_engine_uuids` matches it; `["*"]` there means recorded by some engine, never a person's own Change. A mark records it in `covered_as`.
- **Review at merge.** `CHANGE_REVIEWED` (`engine-lint commits`) requires each Change opened in the range to carry a member's mark, or, where no path it changes requires one under `change_signer`, a guardrail's pass shown by a run log added in the range. The setting is read from the tree that merges the Change: the pull request's head, or, on the default branch, the commit that brought the Change's record onto the line.

## Rationale

A bare UUID discloses nothing a readability rule protects, so it links a public Change to a private request safely, and the request's list of Changes is derived from it rather than stored twice. Declaring each covered record with its effect is what lets the index count versions per Change. Separating the engine that recorded a Change from the repository that holds it lets a group give authority over the work an engine does in members' workspaces without authority over the engine itself. Reading the sign-off mode from the merging tree keeps it beside the setting that decided it.

**When to revisit:** when a third sign-off mode exists, or a Change's mode cannot be read from the tree that merged it, as in a repository outside the group; when a group's repositories need full reference objects to requests.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `registry:change-origins` and `registry:change-effects` are added; `engine-record new change` takes `--covers-record`, `--requested-in`, `--request-uuid` and `--recorded-by-engine-uuid`.
- The steward's lint is to verify that a `request_uuid` resolves to a request (`backlog:change-and-commit-deferrals`); the kernel's lint checks only its form.
- A grant may name `recorded_by_engine_uuids`; lint warns on it as on any engine-wide key held by a non-root once those warnings are built.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
