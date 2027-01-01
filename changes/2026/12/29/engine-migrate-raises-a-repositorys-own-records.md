---
change_uuid: 01a2c019-cda6-7460-834f-a3fd5d1a71c6
change_slug: engine-migrate-raises-a-repositorys-own-records
title: "engine-migrate raises the records of a repository's own kinds to their kind's version"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 78bdf12f-930e-4a9e-9b5d-bca2bf6ea734, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, document_title: "Shapes and Migrations", section: "Migrating", version: v1+136a42}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# engine-migrate raises the records of a repository's own kinds to their kind's version

## Change

`engine-migrate` gains a last step, `records-of-own-kinds-at-their-kinds-version`, given the kinds the repository declares in its own root `record-kinds.yaml`: each record of such a kind whose `record_schema_version` is behind the version its kind declares rises to it once every kernel step has run, provided its header holds exactly the fields that version allows (every required field, none undeclared, one of each required group). A record not in that shape is refused, naming what it lacks or holds beyond it, and `--check` lists every such record. The step is not in the kernel's own chain, which lint runs; `RECORD_SCHEMA_BEHIND` still names the migrate command. The test of a record's fields against its kind moves from lint into the kind (`RecordKind.shape_problems`), which lint's `FIELDS_ALLOWED` and the step both read. The draft Decision `decision:2026-12-28-engine-migrate-raises-a-repositorys-own-documents-with-their-kind` is added; `guideline:shapes-and-migrations` states the rule under `change:records-leave-out-fields-that-hold-nothing`, the Change altering it in this pull request.

## Rationale

The maintainer ruled that the migration raises a repository's own records' versions when their kind's shape rises. The kernel's steps cannot tell another repository's records apart, so the step reads the repository's own declaration, and, since a shape is told from its keys alone (`guideline:shapes-and-migrations` § Changing a Shape, rule 1), raises a record only when its keys fit the new version, so no record states a shape it lacks.

## Consequences

A repository that raises one of its kinds runs `engine-migrate` in the same pull request and its records follow, covered as `migrated`. A project's own declaration is not read yet: a kind a project declares is raised by hand.
