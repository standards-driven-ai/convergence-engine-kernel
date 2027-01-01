---
guideline_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8
guideline_slug: shapes-and-migrations
title: "Shapes and Migrations"
record_schema_version: 2
standing: active
governed_by:
  - {record_kind: decision, record_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, record_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
  - {record_kind: decision, record_uuid: d968e273-7645-411c-a1e4-86c8c37a5cf3, record_title: "Retired names are listed beside the record kinds, and lint refuses them in any record for 30 days"}
---

# Shapes and Migrations

How the shape of a machine-read file or a record field changes, how the kernel's readers treat a file in another shape, and how a repository moves to the shapes a new kernel pin reads. Read it before adding, renaming or changing the meaning of a key in any file a tool reads, or before moving a kernel pin. Why: `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations`, `decision:2026-12-09-retired-names-are-listed-and-lint-refuses-them`.

## Changing a Shape

1. **A new type or meaning is a new key name.** A key never changes type or meaning under the same name, in a machine-read file or a record field. So a file's shape is told from its keys alone, and a migration step recognises the old shape without a format number in the file (a record's schema version, below, says which version of its kind's schema it was written to).
2. **No format number in a machine-read file other than a record.** No such file carries an integer that counts its shape; a standard module manifest may name the kernel version it was written for. A local cache, which is never committed, carries its own format mark and is thrown away and rebuilt on a mismatch.
3. **Each record kind has a schema version.** A kind's definition in `record-kinds.yaml` carries `record_schema_version`, a whole number from 1. Raise it, in the same change as the kind's template (which states the same number) and the kind's migration step, whenever the kind's schema changes.
4. **Each record states the version it was written to**, as `record_schema_version` in its header, after its title; `engine-record` writes the kind's current version. A record that states none, or a version its kind never had, is a finding (`RECORD_SCHEMA_VERSION`); a record behind its kind's current version warns and names the migrate command (`RECORD_SCHEMA_BEHIND`).
5. **A record's version changes only when that record is migrated**, by its kind's migration step through `engine-migrate`. Never raise records' versions in a sweep because a kernel, an engine or a standard released; a record nobody migrates keeps the version it was written to and stays readable.

## Retired Names

1. **A renamed key's old name is retired.** In the same change as the rename, add it to `retired_names` in the declaration that declares the kinds it belonged to: the kernel's `record-kinds.yaml` for a kernel name, an engine's own `record-kinds.yaml` or a standard module's declaration for a name of its own. Each entry holds the old name, its replacement, `retired_on` (the date of the rename) and, optionally, `prose: true` (rule 3). A rename made before the list existed is added when it is found.
2. **Each list applies where its declaration is in force.** Lint reads the kernel's list in every repository, and beside it the list of every declaration in force in the repository it checks: each selected standard module's, each standard module the repository holds, and the repository's own (with the root's, in a project). So a name the kernel retired cannot return in an engine or the standards repository, and a name a standard module retired cannot return in any repository that selects it. A name that is still a field of a kind in force cannot be retired (`EXTENSION_DECLARATION` for an extension's declaration).
3. **Lint refuses a retired name in a record** (`RETIRED_NAME`, blocking): as a header key at any depth, or as a code span in the body (`` `name` `` or `` `name: value` ``). A compound name, one holding `_` or `-`, cannot be an ordinary word, so it is refused in the body's plain prose as well, whatever its case, unless a longer name holds it. A single word passes in prose unless its entry says `prose: true`; state that only when the word is unambiguous, never for an ordinary English word. A fenced code block is not checked.
4. **A ratified sealed record is not checked.** It is history, frozen by its mark, and may name what was current when it was signed or the rename it records; a draft is checked.
5. **A retired name is checked for 30 days from its `retired_on`**, long enough for every repository to root it out at its next pin move, and then no longer, so the list never makes lint check old names forever. The entry stays in the list as the record of the rename. Expiry only ever removes a finding, so this is the one lint check that reads the date: a change that passes never starts failing as days go by.

## Reading a File

1. **Readers are strict.** A key a reader does not know is refused, never ignored, and every refusal of a file in an older shape names the migrate command (`uv run --frozen engine-migrate`; `task migrate`).
2. **The merged result is checked.** Every machine-read file and every record validates against the shape the pinned kernel reads, on the result of the merge: continuous integration runs `engine-lint` on a pull request's merge with its base, which catches a file in an old shape added on one branch while another branch migrated the rest (`SHAPE_CURRENT`, and each reader's own check).

## Migrating

1. **A migration is a kernel step**: a pure function from a file's text in one shape to its text in the next (for a record, from one version of its kind's schema to the next, raising the `record_schema_version` it states), in `convergence_engine_kernel.migrations.steps`, oldest first, with a before and an after fixture in `tests/fixtures/migrations/{step_slug}/`.
2. **Running the chain twice changes nothing.** A step leaves a file that is not in its old shape exactly as it was.
3. **A pin move runs the chain.** When a repository moves its kernel pin, `engine-migrate` runs in the same pull request, as one Change marked as a correction. `engine-migrate --check` changes nothing and exits 1 while any file is in an older shape.
4. **A record whose kind's home changed is moved first.** Before any shape step, `engine-migrate` moves such records and rewrites every path reference to them, repository paths and relative Markdown links alike, so a pin move leaves no reference behind. The kernel's one move today: each Decision into its scope's `decisions/{YYYY}/{MM}/` folders, by its date (`decision-month-folders`; `guideline:writing-records` § Decisions). `--check` names each record still to move.
