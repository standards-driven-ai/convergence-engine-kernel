---
decision_uuid: d4c9d072-a77e-4299-918e-c32e40c1cdcb
decision_slug: 2026-12-15-copied-record-templates-take-the-pinned-kernels-guidance
title: "Copied record templates take the pinned kernel's guidance on every migration, outside the frozen steps"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [change-control, documentation]
extends:
  - {record_kind: decision, record_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, record_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
related_records:
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations"}
  - {record_kind: backlog_item, record_uuid: 3da42025-4b58-4100-b6a5-3540106c5562, record_title: "Moving an engine to a newer kernel commit"}
---

# Copied record templates take the pinned kernel's guidance on every migration, outside the frozen steps

## Challenge Statement

The scaffold copies the kernel's record templates into each engine's `templates/records/`, where people and agents read them; `engine-record` renders from the pinned kernel's own (`read_template` in `src/convergence_engine_kernel/kernel_data.py`). A template's guidance, its front-matter lines starting `#`, tells a writer which optional fields exist and what each holds, and the kernel changes it as fields are added. The migration chain treated a copied template as a record: its steps raised the copy's `record_schema_version` line, but nothing ever re-copied its guidance, so engines' copies drifted. On 2026-12-15 the copies of `templates/records/decision.template.md` in two engine repositories, read 2026-12-15, lacked guidance lines the kernel's template carries (`decision_form`, `resolves_objections`, `principles`, `principles_set_aside`), so a reader of an engine's template did not learn of fields it could use. A step could not fix it: each step is a pure function of a file's text with a before and an after fixture (`guideline:shapes-and-migrations` § Migrating, 1; `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations`), so a step cannot read the pinned kernel's current templates, and the kernel keeps a released step's output unchanged (the note on `_KIND_GOVERNING_DECISIONS` in `src/convergence_engine_kernel/migrations/steps.py`).

## Decision

1. **A repository's copies of the kernel's record templates are kernel-owned.** A copy is a file directly in the root's `templates/records/` under the name of one of the pinned kernel's record templates.
2. **`engine-migrate` brings each copy's guidance to the pinned kernel's on every run**, after the shape steps: the copy's front-matter lines starting `#` are replaced by the kernel's, written as the last lines of its front matter, and nothing else in the copy changes (`template-guidance-refresh`). It is a pass beside the steps, not a step: it reads the pinned kernel's templates, so its output follows the kernel rather than being frozen.
3. **`--check` and `engine-lint` report a stale copy**, the latter under `SHAPE_CURRENT`, naming the migrate command.
4. **Records follow an updated template just in time, unless a run asks for the same run.** By default a record is brought to an updated template when it is next edited. With `--existing-records-follow-templates`, `engine-migrate` lists, for each template the kernel updated, what each living record of its kind still needs, and exits 3 while anything is listed; the session applies the list in the pin move's pull request. Mechanical changes are the shape steps, which run with or without the flag; the list holds what needs judgement. A sealed record is never listed. The choice is a command-line flag, not a configuration file, until the unified settings system holds it.

The rules: `guideline:shapes-and-migrations` § Migrating, 5 and 6.

## Rationale

The perspective that decided it is that a copy exists to be read, so it is useful only while it says what the pinned kernel says. The steps' freezing protects a record's text from changing meaning after the fact; guidance is not record text, it is the kernel's instruction to a writer, and it should change exactly when the pin moves. Running the refresh inside `engine-migrate` puts it where a pin move already runs (§ Migrating, 3), so no new command is needed, and limiting it to the guidance lines keeps every other line of the copy, including an engine's own additions and the version line the steps raise, as it was. Reporting under `SHAPE_CURRENT` makes a stale copy visible in every lint run, which is where a merged copy from another branch would otherwise go unseen.

Bringing every record to an updated template at once is sometimes worth its cost: a group that wants its records uniform, or one about to publish them, would rather spend a session on the pin move than leave records to drift until each is edited. Leaving it to each repository keeps the cheaper default for everyone else. Splitting the work between the shape steps and a listed work list follows the line the steps already draw: what code can do without judgement is a step, frozen and tested; whether a record needs a new section, and what it would hold, is a writer's call. The list is printed, and the run fails, so it cannot be skipped silently.

**When to revisit:** when the template bodies also need to follow the kernel (`guideline:shapes-and-migrations` § Moving the Kernel Pin, which rewrites a copy only where the engine left it unchanged and stops at one it changed); or if a kernel template's guidance ever stops being the last lines of its front matter (a test guards this).

## Options Considered

### A pass in `engine-migrate` that refreshes the guidance lines only (chosen)

After the shape steps, `engine-migrate` replaces a copy's `#` front-matter lines with the pinned kernel's and changes nothing else in it.

**Advantages**

- Fixes the drift where it arises, at the pin move, with the command that already runs then.
- Changes nothing an engine wrote: only the `#` lines are replaced.
- Lint reports drift on every commit, not only when someone runs `--check`.

**Disadvantages**

- The template bodies (placeholder sections) are brought forward by a pin move's refresh (`guideline:shapes-and-migrations` § Moving the Kernel Pin), where the engine left its copy unchanged. Every standardized kernel update to a template then reaches an engine as a whole copy. Bringing existing records to a new template stays agents' work, done just in time, when a record is next edited, unless the pin move's run passes `--existing-records-follow-templates`, which lists that work for the session to apply then.
- A second mechanism beside the steps, with its own rule that it is not frozen.

### A migration step per guidance change

Each change to a kernel template's guidance ships as a new migration step, with its before and after fixtures, written as text frozen into the step.

**Advantages**

- One mechanism: everything `engine-migrate` does is a step with fixtures.
- Each guidance change is visible as its own step, with fixtures showing exactly what a copy gains.

**Disadvantages**

- Every guidance edit in the kernel would need a new step and fixtures, a cost each time for a change no reader's tool depends on.
- A step that read the kernel's current templates instead would not be a pure function of the file's text, breaking the step rule.

### Replace the whole copy with the kernel's template

`engine-migrate` overwrites each copy with the pinned kernel's template whole, then the steps raise nothing, since the copy is already current.

**Advantages**

- Bodies follow too; nothing drifts.
- Simplest code: no need to find where the guidance sits in a copy.

**Disadvantages**

- Overwrites anything an engine added to its copy, with no way yet to tell an intended change from drift; a pin move's refresh stops at a copy the engine changed (`decision:2026-12-16-a-kernel-pin-move-refreshes-only-what-the-engine-left-unchanged-and-stops-at-anything-unclear`).

## Consequences

- With `--existing-records-follow-templates`, a pin move that updates a template is not done until its `work` lines are applied. The list is computed from the copy as `engine-migrate` finds it, so a process that overwrites the copies whole (`engine-scaffold refresh`, `guideline:shapes-and-migrations` § Moving the Kernel Pin) must take the list before it does. A plain run refreshes the copies' guidance, after which the fields that guidance offers no longer differ, so the session keeps the list the first run printed, or runs `--check` first.
- `engine-migrate` has a third phase after moves and steps; `--check` names each stale copy as needing `template-guidance-refresh`.
- An engine whose pin moves sees a `SHAPE_CURRENT` finding on each stale copy until it runs the migrate command.
- A guidance line an engine changed on purpose in its copy is overwritten: guidance is the kernel's, and an engine's own guidance belongs in its own templates, under names the kernel does not use.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
