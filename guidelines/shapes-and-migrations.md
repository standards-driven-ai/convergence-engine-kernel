---
guideline_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8
guideline_slug: shapes-and-migrations
title: "Shapes and Migrations"
record_schema_version: 3
standing: active
governed_by:
  - {record_kind: decision, record_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, record_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
  - {record_kind: decision, record_uuid: 21ae2058-2913-4cf6-af43-bb775503f00b, record_title: "A record leaves out fields that hold nothing", backs_section: "Changing a Shape"}
  - {record_kind: decision, record_uuid: 53e27b18-c0e1-46d7-938e-f050b7b20cbe, record_title: "Before release, a key may change type under its name in one kernel-wide migration", backs_section: "Changing a Shape"}
  - {record_kind: decision, record_uuid: cb8962c2-6175-4cd8-9f48-ca88abfb07db, record_title: "A record's scope names the part of the repository it governs or is about", backs_section: "Migrating"}
---

# Shapes and Migrations

How the shape of a machine-read file or a record field changes, how the kernel's readers treat a file in another shape, and how a repository moves to the shapes a new kernel pin reads. Read it before adding, renaming or changing the meaning of a key in any file a tool reads, or before moving a kernel pin. Why: `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations`.

## Changing a Shape

1. **A new type or meaning is a new key name, once the kernel is released.** After the first release, a key never changes type or meaning under the same name, in a machine-read file or a record field. So a file's shape is told from its keys alone, and a migration step recognises the old shape without a format number in the file (a record's schema version, below, says which version of its kind's schema it was written to). Before release, a key may keep its name across a change of type made in one kernel-wide migration, whose step moves every file in the same change and tells the old shape by its value (`records-state-structured-scopes` tells a `scope` written as a word from one written as a mapping); a change of meaning still takes a new name (`decision:2026-12-28-a-key-may-change-type-under-its-name-before-release`; the rule itself is revisited by `backlog:revisit-the-rename-rule`).
2. **No format number in a machine-read file other than a record.** No such file carries an integer that counts its shape; a standard module manifest may name the kernel version it was written for. A local cache, which is never committed, carries its own format mark and is thrown away and rebuilt on a mismatch.
3. **Each record kind has a schema version.** A kind's definition in `record-kinds.yaml` carries `record_schema_version`, a whole number from 1. Raise it, in the same change as the kind's template (which states the same number) and the kind's migration step, whenever the kind's schema changes.
4. **Each record states the version it was written to**, as `record_schema_version` in its header, after its title; `engine-record` writes the kind's current version. A record that states none, or a version its kind never had, is a finding (`RECORD_SCHEMA_VERSION`); a record behind its kind's current version warns and names the migrate command (`RECORD_SCHEMA_BEHIND`).
5. **Leaving out a field that holds nothing changes no meaning**, since leaving a field out states "none" (`decision:2026-12-19-a-record-leaves-out-fields-that-hold-nothing`). Such a step is not a schema change: it raises no `record_schema_version`.
6. **A record's version changes only when that record is migrated**, by its kind's migration step through `engine-migrate`. Never raise records' versions in a sweep because a kernel, an engine or a standard released; a record nobody migrates keeps the version it was written to and stays readable.

## Reading a File

1. **Readers are strict.** A key a reader does not know is refused, never ignored, and every refusal of a file in an older shape names the migrate command (`uv run --frozen engine-migrate`; `task migrate`).
2. **The merged result is checked.** Every machine-read file and every record validates against the shape the pinned kernel reads, on the result of the merge: continuous integration runs `engine-lint` on a pull request's merge with its base, which catches a file in an old shape added on one branch while another branch migrated the rest (`SHAPE_CURRENT`, and each reader's own check).

## Migrating

1. **A migration is a kernel step**: a pure function from a file's text in one shape to its text in the next (for a record, from one version of its kind's schema to the next, raising the `record_schema_version` it states), in `convergence_engine_kernel.migrations.steps`, oldest first, with a before and an after fixture in `tests/fixtures/migrations/{step_slug}/`.
2. **Running the chain twice changes nothing.** A step leaves a file that is not in its old shape exactly as it was.
3. **A pin move runs the chain.** When a repository moves its kernel pin, `engine-migrate` runs in the same pull request, as one Change whose `covers_records` lists each record the chain rewrote as `migrated`, which the version index ignores (`registry:change-effects`). `engine-migrate --check` changes nothing and exits 1 while any file is in an older shape.
4. **A file another command writes is rewritten by that command in the same pin move.** After `engine-migrate`, `engine-review write-reviewers` rewrites each reviewer's agent definition; the step `agent-definitions-as-records` turns only a hand-written agent definition into a record, its `name` becoming `agent_definition_slug` beneath a minted UUID and a title taken from the name's words, and leaves a reviewer's file to `write-reviewers` (`decision:2026-12-22-agent-definitions-are-living-records`). It is the one step that mints, so the one step that is not a pure function of the text; it runs once, since a record no longer holds `name`.
5. **A record whose kind's home changed is moved first.** Before any shape step, `engine-migrate` moves such records and rewrites every path reference to them, repository paths and relative Markdown links alike, so a pin move leaves no reference behind. The kernel's one move today: each Decision into its scope's `decisions/{YYYY}/{MM}/` folders, by its date (`decision-month-folders`; `guideline:writing-records` § Decisions). `--check` names each record still to move.
6. **Each repository moves its own kinds at its pin move.** The kernel's steps raise only the kernel's kinds. A repository that declares kinds of its own (an engine, the standards repository for its standard modules, a workspace) raises each one a kernel shape change reaches, its schema version in its declaration and its template, in the same pull request as the pin move, and adopts the new shape there. Today that is the structured `scope`: `engine-migrate` rewrites every record's scope, its own kinds' included, and the repository raises each of its kinds that declares `scope`; a record whose `scope` held another meaning is corrected first, or that meaning moved to a field of its own (`decision:2026-12-23-a-records-scope-names-the-part-of-the-repository-it-governs-or-is-about`).
