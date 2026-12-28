---
name: migrate-to-kernel-version
description: Migrate this repository onto a newer kernel version in one pull request. Move the kernel pin and relock, refresh the scaffold files, migrate every file and record, and apply the template work list. Settle each file both sides changed yourself, checking that every change still goes through. Commit it all under one Change and open the pull request. Anything you cannot settle is listed in the draft pull request by ID and asked, one question each, of whoever asked for the migration in your report. The pin is held until they answer. Takes the new kernel commit's full hash.
---

# Migrate to a Kernel Version

Migrates the repository onto the kernel commit you are given, following `guideline:shapes-and-migrations` § Moving the Kernel Pin in the kernel. Run every command from the root of a new worktree. You own delivering this migration. That means you are answerable for every change it needs reaching the repository: the kernel's changes, and the repository's own changes that the kernel's must not undo. Never settle anything by guessing.

## Steps

1. **Worktree and Change.** Create a worktree on its own branch, named for the commit:
   - Run `git worktree add .claude/worktrees/kernel-version-{first 12 characters} -b chore/kernel-version-{first 12 characters}`.
   - Create the migration's one Change: `task record -- new change --slug kernel-version-{first 12 characters} --title "Migrate to kernel {first 12 characters}" --concern change-control --changed-path pyproject.toml --changed-path uv.lock`. Every commit of this pull request belongs to it.
   - As later steps change paths, add each one to `changed_paths`.
   - Add each record they change to `covers_records` with `effect: corrected`: a migration is a correction (`guideline:versioning` § A Record's Number).
2. **Move the pin.** Run `uv run --frozen engine-scaffold move-pin --kernel-rev {the commit}`, and note the commit it prints after `from`.
   - A kernel older than the one that adds `move-pin` has no such command. Then, under `[tool.uv.sources]` in `pyproject.toml`, note the `rev` of the `convergence-engine-kernel` line, set it to the new commit, and run `uv lock`.
   - Then run `task install`, so the environment holds the new kernel.
3. **Take the work list.** Run `task migrate -- --check --existing-records-follow-templates` and save its output to `.claude/guard-reports/kernel-version-{first 12 characters}.work.txt`.
   - Do this before step 4 rewrites the record template copies: the list is computed from the copies as they are now.
   - Each `work` line names a record and what it still needs from a template the kernel updated.
4. **Refresh the scaffold files.** Run `uv run --frozen engine-scaffold refresh --from-kernel-rev {the commit from step 2} --check`, then the same command without `--check`.
   - The command rewrites each file the repository left as the old kernel wrote it, adds each file the new kernel ships, and removes each one the kernel dropped. It prints one line per file.
   - An `unresolved` line names a file with no clear path forward. The refresh leaves that file as it is.
   - Where both the repository and the kernel changed a file, the line ends with a proposal: a three-way merge written under `.claude/guard-reports/kernel-version-proposals/`, never applied. It also says how many conflicts the proposal marks.
5. **Settle each proposal yourself.** For each file with a proposal:
   - Find what each side's change was for. The kernel's change is in its history between the two commits, for that file's template under `templates/engine-repository/`. The repository's change is in this repository's history for the file (`git log -p -- {file}`).
   - Read the proposal line by line, and resolve any conflict it marks.
   - Apply it once every change each side needed is still there and does what it was for. Then run what the file drives (a hook, a task, the workflow's commands) to see it still works.
   - If you cannot tell what a change was for, or the two cannot both hold, do not choose. Carry the file to step 11 as a question about intent.
   - A file a refresh line reports as removed by one side and changed by the other is carried to step 11 the same way, unless its history shows the removal or the change was made by mistake.
6. **Migrate.** Run `task migrate`. It moves records whose home changed, brings every file to its current shape, and refreshes the copies' guidance. Exit 3 means `work` lines are owed.
7. **Apply each work line.** For each line from step 3, open the record and the kernel's updated template (`templates/records/`, now the new kernel's), and make the change the line names:
   - add a section the template now has, where it applies;
   - place the content of a section it dropped where the template now puts it;
   - set or remove a field.
   - Do not choose where a line has more than one reasonable reading, where the content has no place in the new template, or where the record is not yours to edit. Carry it to step 11.
8. **Re-run until nothing is left.**
   - Run `task migrate -- --check --existing-records-follow-templates` again, and repeat steps 6 and 7 until it exits 0 or every remaining line is carried to step 11.
   - Then run `task review -- write-reviewers` and `task harness -- install`, so the generated agent files and the harness follow the new kernel.
9. **Check and commit.**
   - Run `task pre-commit`. Fix anything it reports that this migration caused, and carry anything else to step 11.
   - Commit under the Change, with every path listed in it.
   - Record in the Change's Rationale each proposal you applied and how you checked it.
10. **Open the pull request.** Push the branch and open the pull request with the Change's title. The description lists:
    - the commits moved from and to;
    - each refreshed, added and removed file;
    - each proposal applied;
    - the applied work lines, by record.
11. **If anything is left unsettled**, give each unsettled file or work line a stable ID (`PIN-1`, `PIN-2`, …).
    - In the description, under **Unsettled**, list each ID as a fact: the file or record, and what each side's change was meant to do, as far as the history shows. The description carries no questions.
    - In your report to whoever asked for the migration, ask one question per ID. Each asks only about intent, never about code: what the change should achieve. They bring it to the member who can answer.

    Keep the pull request a draft: the pin is held until every question is answered. Stop there. When answers come, apply each one, record it in the Change's Rationale, and re-run from step 6. Mark the pull request ready only when nothing is left.
