---
guideline_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8
guideline_slug: shapes-and-migrations
title: "Shapes and Migrations"
record_schema_version: 2
standing: active
governed_by:
  - {record_kind: decision, record_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, record_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
  - {record_kind: decision, record_uuid: 420d3dda-0e38-4ab4-bdc7-b9c533adcbfc, record_title: "Every review run records what it reviewed, its size and its full cost"}
---

# Shapes and Migrations

How the shape of a machine-read file or a record field changes, how the kernel's readers treat a file in another shape, and how a repository moves to the shapes a new kernel pin reads. Read it before adding, renaming or changing the meaning of a key in any file a tool reads, or before moving a kernel pin. Why: `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations`.

## Changing a Shape

1. **A new type or meaning is a new key name.** A key never changes type or meaning under the same name, in a machine-read file or a record field. So a file's shape is told from its keys alone, and a migration step recognises the old shape without a format number in the file (a record's schema version, below, says which version of its kind's schema it was written to).
2. **No format number in a machine-read file other than a record.** No such file carries an integer that counts its shape; a standard module manifest may name the kernel version it was written for. A local cache, which is never committed, carries its own format mark and is thrown away and rebuilt on a mismatch.
3. **Each record kind has a schema version.** A kind's definition in `record-kinds.yaml` carries `record_schema_version`, a whole number from 1. Raise it, in the same change as the kind's template (which states the same number) and the kind's migration step, whenever the kind's schema changes. One exception: an event kind written only by its tool and never edited once committed, such as the run log, has no template and no migration step, since nobody writes one by hand and no committed one is changed (`decision:2026-12-16-every-review-run-records-its-scope-size-and-full-cost`).
4. **Each record states the version it was written to**, as `record_schema_version` in its header, after its title; `engine-record` writes the kind's current version. A record that states none, or a version its kind never had, is a finding (`RECORD_SCHEMA_VERSION`); a record behind its kind's current version warns and names the migrate command (`RECORD_SCHEMA_BEHIND`). A record with no title states it right after its UUID. Under rule 3's exception, a record that states none was written before its kind had a version: it is at version 1, valid as written, and never stamped; its kind's own check reads it by the version it states (`RUN_LOG`).
5. **A record's version changes only when that record is migrated**, by its kind's migration step through `engine-migrate`. Never raise records' versions in a sweep because a kernel, an engine or a standard released; a record nobody migrates keeps the version it was written to and stays readable.

## Reading a File

1. **Readers are strict.** A key a reader does not know is refused, never ignored, and every refusal of a file in an older shape names the migrate command (`uv run --frozen engine-migrate`; `task migrate`).
2. **The merged result is checked.** Every machine-read file and every record validates against the shape the pinned kernel reads, on the result of the merge: continuous integration runs `engine-lint` on a pull request's merge with its base, which catches a file in an old shape added on one branch while another branch migrated the rest (`SHAPE_CURRENT`, and each reader's own check).

## Migrating

1. **A migration is a kernel step**: a pure function from a file's text in one shape to its text in the next (for a record, from one version of its kind's schema to the next, raising the `record_schema_version` it states), in `convergence_engine_kernel.migrations.steps`, oldest first, with a before and an after fixture in `tests/fixtures/migrations/{step_slug}/`.
2. **Running the chain twice changes nothing.** A step leaves a file that is not in its old shape exactly as it was.
3. **A pin move runs the chain.** When a repository moves its kernel pin, `engine-migrate` runs in the same pull request, as one Change marked as a correction. `engine-migrate --check` changes nothing and exits 1 while any file is in an older shape. A kind under § Changing a Shape rule 3's exception is not migrated; where its records lack what a later kernel measures, the pin move adds it beside them: a repository whose run logs predate schema version 2 backfills each whose transcripts survive with `engine-review backfill-run-log`, in the same pull request (`pattern:run-log` § A Backfill).
4. **A record whose kind's home changed is moved first.** Before any shape step, `engine-migrate` moves such records and rewrites every path reference to them, repository paths and relative Markdown links alike, so a pin move leaves no reference behind. The kernel's one move today: each Decision into its scope's `decisions/{YYYY}/{MM}/` folders, by its date (`decision-month-folders`; `guideline:writing-records` § Decisions). `--check` names each record still to move.
