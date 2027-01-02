---
decision_uuid: 78efaa85-8987-479e-aa12-c2cd46be20de
decision_slug: 2026-12-28-a-document-is-retitled-by-the-document-tools-and-reslugged-only-before-it-merges
title: "A document is retitled by the document tools, which rewrite every copy of its title, and reslugged only before it merges; a sealed record keeps the title it was written with"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [repository-structure]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
---

# A document is retitled by the document tools, which rewrite every copy of its title, and reslugged only before it merges; a sealed record keeps the title it was written with

## Challenge Statement

A document's title is copied into every reference object that names it (`document_title`), into its H1 and into its index registry's row; its slug is in its file name and in every `kind:slug` citation. The document tools could create a document but not retitle or reslug one, so each retitle was done by hand and lint reported the copies left behind one by one. Two copies could not be fixed by hand at all: a sealed record that has merged, a Change above all, is never edited again, so retitling or deleting an agent definition that every Change names in `written_by` made each of those Changes fail lint.

## Decision

1. **`engine-document retitle` retitles a document** and rewrites every copy of its title the repository holds: its header and H1, the `document_title` of every reference object naming it, in front matter and YAML files alike, `written_by`'s agent definition included, and its index registry row. `--dry-run` lists every file it would change; `--copies-only` sets the copies to the title of a document held elsewhere, as after a kernel pin move.
2. **A sealed record that has reached the default branch keeps the title it was written with.** The tool leaves it as it is, and lint accepts in a sealed record's reference, `written_by` included, any title the record has held, read from its file's history. A document deleted from use is still found in history for `written_by`, as it already is for a reference. A sealed record that has merged is not retitled itself. The foundation-work allowance's exception for sealed Decisions, until a repository's first release, is its own Decision: `decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance`.
3. **A document is reslugged only where it is safe:** it has not reached the default branch; its kind's slug is no key other files select or run it by (guardrails, registries, agent definitions); its home names only its file after the slug; the new slug fits its kind, a dated slug keeping its date, and is free. The tool then moves the file and rewrites every `kind:slug` citation in the repository's tracked text files. Anywhere else it refuses and says why. The allowance's lifting of the first condition, until a repository's first release, is its own Decision: `decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance`.
4. The rule a session follows is `artifact-types/registry.md` § The Document Header, rule 6.

## Rationale

A title copied by hand drifts, and the drift is found only by lint, a copy at a time; one command that knows every place a title is copied keeps them in step. A sealed record is the account of what was done at the time, so its copy of a title is the title then, and rewriting it would break the seal the version index and the review rely on; accepting a former title only in a sealed record keeps every living copy exact while letting history stand. The exception that holds until a repository's first release ends, so it lives in its own Decision, where this one states the rule that stands. A slug is harder: once a document has merged, it may be cited by slug from sealed records that cannot be rewritten, from other repositories through their pin or a selected standard module, and from history, none of which this repository's tool can reach, and the version index needs nothing since it keys on UUID. Before it merges, nothing outside the branch can cite it, so a reslug is complete.

**When to revisit:** if references come to carry a slug beside the title (`backlog:document-references-by-slug`), which would widen what a reslug rewrites; or if other repositories gain a way to rewrite their slug citations at a pin move, which would make reslugging a merged living document safe.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- Retitling a document is one command; reslugging one after it merges is refused, and a new document with the new slug superseding it is the way when the slug must change.
- Retitling or deleting a cited agent definition no longer makes the Changes that name it fail.
- Other repositories' copies of a kernel document's title are refreshed with `--copies-only` when they move their pin.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
