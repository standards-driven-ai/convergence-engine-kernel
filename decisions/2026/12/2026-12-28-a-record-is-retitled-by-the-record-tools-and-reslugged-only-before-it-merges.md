---
decision_uuid: 78efaa85-8987-479e-aa12-c2cd46be20de
decision_slug: 2026-12-28-a-record-is-retitled-by-the-record-tools-and-reslugged-only-before-it-merges
title: "A record is retitled by the record tools, which rewrite every copy of its title, and reslugged only before it merges; a sealed record keeps the title it was written with"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [repository-structure]
decision_form: directive
---

# A record is retitled by the record tools, which rewrite every copy of its title, and reslugged only before it merges; a sealed record keeps the title it was written with

## Challenge Statement

A record's title is copied into every reference object that names it (`record_title`), into its H1 and into its index registry's row; its slug is in its file name and in every `kind:slug` citation. The record tools could create a record but not retitle or reslug one, so each retitle was done by hand and lint reported the copies left behind one by one. Two copies could not be fixed by hand at all: a sealed record that has merged, a Change above all, is never edited again, so retitling or deleting an agent definition that every Change names in `recorded_by` made each of those Changes fail lint.

## Decision

1. **`engine-record retitle` retitles a record** and rewrites every copy of its title the repository holds: its header and H1, the `record_title` of every reference object naming it, in front matter and YAML files alike, `recorded_by`'s agent definition included, and its index registry row. `--dry-run` lists every file it would change; `--copies-only` sets the copies to the title of a record held elsewhere, as after a kernel pin move.
2. **A sealed record that has reached the default branch keeps the title it was written with.** The tool leaves it as it is, and lint accepts in a sealed record's reference, `recorded_by` included, any title the record has held, read from its file's history. A record deleted from use is still found in history for `recorded_by`, as it already is for a reference. A sealed record that has merged is not retitled itself. One exception holds until the first release: under the foundation-work allowance (`decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence`), `--foundation-work` retitles a sealed Decision that has merged in place and rewrites the copies of a title that sealed Decisions hold with the rest. A sealed record of any other kind still keeps its copies.
3. **A record is reslugged only where it is safe:** it has not reached the default branch; its kind's slug is no key other files select or run it by (guardrails, registries, agent definitions); its home names only its file after the slug; the new slug fits its kind, a dated slug keeping its date, and is free. The tool then moves the file and rewrites every `kind:slug` citation in the repository's tracked text files. Anywhere else it refuses and says why. Until the first release, `--foundation-work` lifts the first condition under the foundation-work allowance: a record that has merged, a sealed Decision included, is reslugged and every citation of it this repository holds is rewritten, sealed Decisions' among them; the tool refuses where a sealed record it may not edit, such as a merged Change, cites the slug, and says that other repositories citing the old slug change it at their own pin move. The kernel is before its first release while its version is 0.x.x, which `decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages` keeps until the official release; once its major is 1 or more, or no version can be read, `--foundation-work` is refused.
4. The rule a session follows is `artifact-types/registry.md` § The Record Header, rule 6.

## Rationale

A title copied by hand drifts, and the drift is found only by lint, a copy at a time; one command that knows every place a title is copied keeps them in step. A sealed record is the account of what was done at the time, so its copy of a title is the title then, and rewriting it would break the seal the version index and the review rely on; accepting a former title only in a sealed record keeps every living copy exact while letting history stand. Before the first release the allowance already lets a session edit a sealed Decision to bring its names up to date, so the tool does that edit too, title and slug, rather than leaving a renamed Decision to be edited by hand; a reslug then is complete for this repository wherever no sealed record it may not edit cites the slug, and other repositories move at their pin, as the fresh start at release expects; Changes and other sealed kinds stay as written, since the allowance covers Decisions and kept evidence only. A slug is harder: once a record has merged, it may be cited by slug from sealed records that cannot be rewritten, from other repositories through their pin or a selected standard module, and from history, none of which this repository's tool can reach, and the version index needs nothing since it keys on UUID. Before it merges, nothing outside the branch can cite it, so a reslug is complete.

**When to revisit:** if references come to carry a slug beside the title (`backlog:record-references-by-slug`), which would widen what a reslug rewrites; or if other repositories gain a way to rewrite their slug citations at a pin move, which would make reslugging a merged living record safe.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- Retitling a record is one command; reslugging one after it merges is refused, and a new record with the new slug superseding it is the way when the slug must change.
- Retitling or deleting a cited agent definition no longer makes the Changes that name it fail.
- Other repositories' copies of a kernel record's title are refreshed with `--copies-only` when they move their pin.
- `--foundation-work` refuses on its own once the kernel's version leaves 0.x.x, and is removed then.
- A slug that must change before the first release, such as after a retired term, changes with one command, which rewrites every citation the repository holds or refuses.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
