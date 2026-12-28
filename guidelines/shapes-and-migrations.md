---
guideline_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8
guideline_slug: shapes-and-migrations
title: "Shapes and Migrations"
record_schema_version: 2
standing: active
governed_by:
  - {record_kind: decision, record_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, record_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
---

# Shapes and Migrations

How the shape of a machine-read file or a record field changes, how the kernel's readers treat a file in another shape, and how a repository moves to the shapes a new kernel pin reads. Read it before adding, renaming or changing the meaning of a key in any file a tool reads, or before moving a kernel pin. Why: `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations`.

## Changing a Shape

1. **A new type or meaning is a new key name.** A key never changes type or meaning under the same name, in a machine-read file or a record field. So a file's shape is told from its keys alone, and a migration step recognises the old shape without a format number in the file (a record's schema version, below, says which version of its kind's schema it was written to).
2. **No format number in a machine-read file other than a record.** No such file carries an integer that counts its shape; a standard module manifest may name the kernel version it was written for. A local cache, which is never committed, carries its own format mark and is thrown away and rebuilt on a mismatch.
3. **Each record kind has a schema version.** A kind's definition in `record-kinds.yaml` carries `record_schema_version`, a whole number from 1. Raise it, in the same change as the kind's template (which states the same number) and the kind's migration step, whenever the kind's schema changes.
4. **Each record states the version it was written to**, as `record_schema_version` in its header, after its title; `engine-record` writes the kind's current version. A record that states none, or a version its kind never had, is a finding (`RECORD_SCHEMA_VERSION`); a record behind its kind's current version warns and names the migrate command (`RECORD_SCHEMA_BEHIND`).
5. **A record's version changes only when that record is migrated**, by its kind's migration step through `engine-migrate`. Never raise records' versions in a sweep because a kernel, an engine or a standard released; a record nobody migrates keeps the version it was written to and stays readable.

## Reading a File

1. **Readers are strict.** A key a reader does not know is refused, never ignored, and every refusal of a file in an older shape names the migrate command (`uv run --frozen engine-migrate`; `task migrate`).
2. **The merged result is checked.** Every machine-read file and every record validates against the shape the pinned kernel reads, on the result of the merge: continuous integration runs `engine-lint` on a pull request's merge with its base, which catches a file in an old shape added on one branch while another branch migrated the rest (`SHAPE_CURRENT`, and each reader's own check).

## Migrating

1. **A migration is a kernel step**: a pure function from a file's text in one shape to its text in the next (for a record, from one version of its kind's schema to the next, raising the `record_schema_version` it states), in `convergence_engine_kernel.migrations.steps`, oldest first, with a before and an after fixture in `tests/fixtures/migrations/{step_slug}/`.
2. **Running the chain twice changes nothing.** A step leaves a file that is not in its old shape exactly as it was.
3. **A pin move runs the chain.** When a repository moves its kernel pin, `engine-migrate` runs in the same pull request, as one Change marked as a correction. `engine-migrate --check` changes nothing and exits 1 while any file is in an older shape.
4. **A record whose kind's home changed is moved first.** Before any shape step, `engine-migrate` moves such records and rewrites every path reference to them, repository paths and relative Markdown links alike, so a pin move leaves no reference behind. The kernel's one move today: each Decision into its scope's `decisions/{YYYY}/{MM}/` folders, by its date (`decision-month-folders`; `guideline:writing-records` § Decisions). `--check` names each record still to move.
5. **Copied record templates take the pinned kernel's guidance.** A repository's copies of the kernel's record templates (`templates/records/`, under the kernel's template names) are kernel-owned. After the shape steps, `engine-migrate` replaces each copy's guidance, its front-matter lines starting `#`, with the pinned kernel's, written as the last lines of its front matter, and changes nothing else in the copy (`template-guidance-refresh`). It is not a step: a step is frozen when released, and guidance follows the kernel. `--check` names each copy whose guidance differs, and so does `engine-lint` (`SHAPE_CURRENT`). Every standardized kernel update to a record template reaches an engine as a whole copy, through `engine-scaffold refresh` (§ Moving the Kernel Pin). Bringing existing records to a new template is agents' work, done just in time, when a record is next edited, unless the repository chooses otherwise (6). Why: `decision:2026-12-15-copied-record-templates-take-the-pinned-kernels-guidance`.
6. **A pin move may bring the records to an updated template in the same run.** By default records follow an updated template just in time, when each is next edited. With `--existing-records-follow-templates`, `engine-migrate` compares each copied template with the pinned kernel's before refreshing it, and for each template the kernel updated lists what each living record of its kind still needs: a section the template now has or no longer has, a field it now offers or no longer has. A sealed record is never listed. Mechanical changes are the shape steps, which run on every record with or without the flag; what is listed needs judgement. Each item prints as a `work` line, tab-separated: `work`, the record's path, what it needs. The run exits 3 while any item is listed, and `--check` with the flag lists the same items without changing anything. The session applies every item, in the same pull request as the pin move, before marking it ready; run `--check` first and keep its output, since the guidance refresh in a plain run removes the differences that list the fields. The choice is the flag's, made for each run; it moves into the unified settings system when that is built. Why: `decision:2026-12-15-copied-record-templates-take-the-pinned-kernels-guidance`.

## Moving the Kernel Pin

A repository migrates onto a new kernel version in one pull request, under one Change, which is a correction: each record it changes is in `covers_records` with `effect: corrected`. The kernel's `migrate-to-kernel-version` skill runs the steps. The agent running it owns delivering the migration: it answers for every change the migration needs reaching the repository, the kernel's and the repository's own alike. Why: `decision:2026-12-16-a-kernel-pin-move-refreshes-only-what-the-engine-left-unchanged-and-stops-at-anything-unclear`.

1. **Move the pin and relock.** `engine-scaffold move-pin --kernel-rev {commit}` rewrites the kernel's `rev` under `[tool.uv.sources]` in `pyproject.toml`, runs `uv lock`, and prints `from` and the commit it replaced. A kernel older than the one that adds `move-pin` has no such command, so the move onto this kernel edits the `rev` and relocks by hand. `task install` then puts the new kernel in the environment.
2. **Take the work list before the copies change.** `engine-migrate --check --existing-records-follow-templates` (§ Migrating, 6) compares the record template copies, still the old kernel's, with the new kernel's. Its `work` lines are kept for step 5.
3. **Refresh the scaffold files.** `engine-scaffold refresh --from-kernel-rev {the replaced commit}`, run in the new kernel's environment, compares each file the engine repository templates and record templates write, three ways: as the old kernel writes it, as the engine has it, and as the new kernel writes it. The old kernel's templates are fetched at the replaced commit (`--kernel-source`, the kernel's URL by default). Both renderings use the engine's identity, its pinned commit and its resolver cut-off, so they differ only where the templates do. `engine.yaml` is never refreshed.
   - The engine has it as the old kernel wrote it: `refresh`, rewritten as the new kernel writes it.
   - The new kernel ships it and the engine has none: `add`. A UUID the template mints is minted then.
   - The new kernel no longer ships it and the engine has it as the old kernel wrote it: `remove`.
   - The kernel did not change it: left as the engine has it, whatever that is.
   - Anything else: `unresolved`, with why. The file is left alone, and the run exits 4. Where both sides changed the file, `refresh` also writes a three-way merge of the kernel's change into the repository's file under `.claude/guard-reports/kernel-version-proposals/`, never applied, and names it on the line with its count of conflicts.
   - A copied record template's guidance lines (§ Migrating, 5) are not counted as the engine's change.
   - `--check` changes nothing and exits 1 while anything is to do.
4. **Migrate.** `engine-migrate` (§ Migrating, 3 to 5).
5. **Apply the work list**, then re-run steps 2 and 4 until nothing is left. Then `engine-review write-reviewers` and `engine-harness install` rewrite the generated agent and harness files.
6. **The delivering agent settles what it can, checking every change.** For each proposal, it finds what each side's change was for, from the kernel's history for the template and the repository's history for the file. It resolves any marked conflict, and applies the proposal only once every change each side needed is still there and does what it was for. It then runs what the file drives. The same holds for a work line with one reasonable reading.
7. **Nothing is guessed; what is left is asked, one question each.** A file or work line the agent cannot settle gets a stable ID (`PIN-1`, `PIN-2`, …). The draft pull request lists each ID as a fact, naming the file or record and what each side's change was meant to do, and carries no questions. The agent asks one question per ID in its report to whoever asked for the migration, who brings it to the member who can answer. Such an item is one whose purpose the history does not show, where both changes cannot hold, or where content has no place in the new template. The question asks about intent, what the change should achieve, never about code: the person who asked for the work may not have read the code. The pull request stays a draft, and the pin is held, until every question is answered. Each answer is applied and recorded in the Change's Rationale.
8. **Only an engine is refreshed.** `refresh` renders the engine scaffold and refuses a repository with no `engine.yaml`. Another repository moves its pin with steps 1, 2, 4 and 5.

