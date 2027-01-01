---
decision_uuid: f6d405ed-53de-48f2-a8bc-d4b7b172ec33
decision_slug: 2026-11-26-decision-slugs-are-a-date-and-words
title: "A Decision's slug is its date and words, and it is filed by scope, year and month"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [decision-records, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
---

# A Decision's slug is its date and words, and it is filed by scope, year and month

## Challenge Statement

A Decision's slug was `{scope-label}-{YYYY-MM-DD}-{words}`, with the scope and the date held only in the slug. The labels had drifted three ways: one engine and its workspace used different labels for the same thing, a repository-wide scope; the kernel's lint hard-coded one label for package Decisions while the standards repository keeps packages under a different root; and a package literally named `repository` would collide with the repository-wide value. Once `scope` became a field of its own (`repository` or a package slug) and the date became `decided_on`, the slug's first two segments repeated two fields, and the existing labels did not conform to the new scope vocabulary. About 150 slugs, with their prose citations, would have to be renamed to conform, and nothing has been released yet.

## Decision

- A Decision's slug is `{YYYY-MM-DD}-{words}`: the date it was decided, then words in the naming rules' form. It is unique within its repository.
- `scope` is a field: `repository`, or the slug of the package the Decision belongs to. `repository` is reserved and is never a package slug.
- `decided_on` equals the slug's date; lint checks that they agree.
- A Decision sits in its scope's `decisions/` folder, then in folders for the year and month of its date: `decisions/{YYYY}/{MM}/{slug}.md`. Each scope keeps its own Decisions: the kernel and each engine in its repository's `decisions/`; in the standards repository, Decisions about the standards overall in its `decisions/` and a standard module's own in that standard module's `decisions/`; in a workspace, workspace-wide Decisions in `decisions/` and a project's in `projects/{project}/decisions/`. Lint flags a Decision outside its year and month folders (`MONTH_FOLDER`), and `engine-migrate` moves an existing repository's Decisions into them and rewrites every reference by path.
- The slug carries no kind prefix and no scope label.
- A published slug is not renamed. If one ever must be, that is a new Decision.

The final form of the words follows the naming rules. The slug's form, for usual work: `artifact-types/registry.md` § Decision.

## Rationale

The perspective that decided this is that a one-time cost paid before release beats a permanent one paid after it. Keeping the existing slugs would have avoided renaming about 150 slugs and their citations, but only by taking on a grandfathered scheme that every engine would have to keep managing indefinitely: a table of labels mapping to scopes, held equal to the `scope` field by a check, and growing as package roots are added. The existing labels did not conform to the scope vocabulary, and renaming them drops no work, because the rename is a scripted migration and the UUID of every Decision never changes, so references by UUID survive.

With scope and date in their own fields, a scope label in the slug is a second home for one fact, and the labels had already drifted three ways. The date stays in the slug anyway, because it does something the field alone cannot: it keeps related Decisions next to each other in a directory listing and gives a reader their order at a glance.

Decisions sit in year and month folders because one flat folder does not scale with the group. A group with thousands of members can write more Decisions than even a folder per day keeps small, if every Decision lived in one place. Separating Decisions by scope first (a project, a workspace, one standard, the standards overall, an engine, the kernel) divides that volume among many small folders, so inside one scope a folder per month is enough, and the year and month come from the Decision's own date, so no tool has to be told where one lives. The slug's date still orders the Decisions within a month.

A kind prefix was weighed for grouping kinds when people browse, and declined. The engines' documents are optimized for agents rather than for browsing by people, and the dated form already shows people which Decisions were made close together. A prefix would help only if Decisions of different kinds or layers shared one directory, and they do not: kinds live in their own directories, kernel Decisions in the kernel and workspace Decisions in the workspace, and shared standards in the standards layer.

No former slug is kept in a field. References go by UUID, so a record of former slugs would linger without value and suggest that slugs may be renamed, which they are not.

**When to revisit:** if two Decisions in one repository need the same date and words; if browsing across kinds in one listing becomes common; if one scope's month folder grows past a few hundred Decisions.

## Options Considered

### Rename to `{YYYY-MM-DD}-{words}` once, before release, with scope as a field (chosen)

**Advantages**

- One home for scope and for the date; nothing to drift.
- No label table to maintain and no reserved-label collisions in the slug.
- The date first keeps related Decisions together in a listing and shows their order.
- The cost is paid once, by a scripted migration, before anyone outside these branches depends on a slug; references by UUID are unaffected.

**Disadvantages**

- Every existing Decision is renamed once, before release, with every prose citation of it.

### Keep the existing slugs and map the labels

Each existing label maps to `repository` or to a package; a package Decision is `{package-root-label}-{slug}`.

**Advantages**

- No renames; nothing in history changes.

**Disadvantages**

- Scope lives in the slug and in the field, held equal by a check.
- A grandfathered scheme every engine must learn and keep managing indefinitely, with new labels as package roots are added.
- The labels do not conform to the scope vocabulary, and one of them collides with a possible package slug.

### Decisions in their scope's year and month folders (chosen)

**Advantages**

- Each folder holds one scope's Decisions of one month, small enough to browse and well under the host's recommended folder size however large the group grows.
- The folder is worked out from the Decision's date, so it can never disagree with the record and no tool is told where a Decision lives.
- Scope already divides the volume, so a month is fine-grained enough; a folder per day would add a level and leave most folders holding one or two Decisions.

**Disadvantages**

- Two more path levels in every path citation of a Decision; citations by ID are unaffected.
- An existing repository's Decisions move once, by `engine-migrate`, with every path reference to them.

### All of a repository's Decisions in one flat folder

**Advantages**

- The shortest paths, and a whole repository's Decisions in one listing.

**Disadvantages**

- A group with thousands of members can produce more Decisions than one folder, or even a folder per day, keeps manageable when all live in one place.
- Moving them later, once many exist, touches every citation by path.

### Decisions in year, month and day folders, as Changes are

**Advantages**

- The same folder depth as Change records.

**Disadvantages**

- Within one scope Decisions arrive far more slowly than Changes, so most day folders would hold one or two Decisions, and the extra level adds length without keeping any folder smaller in practice.

### Rename with a kind prefix

`decision-{YYYY-MM-DD}-{words}`.

**Advantages**

- Groups kinds together when several are listed side by side, for people browsing.

**Disadvantages**

- Repeats what the directory already says, since every kind has its own directory and every layer its own repository.
- Adds length to every citation.
- Serves browsing by people, which the documents are not optimized for.

### Rename, keeping each former slug in a field

**Advantages**

- An old mention in a commit message or pull request could still be resolved.

**Disadvantages**

- References go by UUID, so a former slug resolves nothing a reader needs.
- The field would linger without value and invite renames later.

## Consequences

- `engine-document` names new Decisions in the new form, and lint checks the slug's grammar, uniqueness within the repository, and `decided_on` against the slug's date.
- Package-scoped Decisions sit under their package's root and carry `scope: {package slug}`.
- `engine-migrate` moves every existing Decision into its year and month folders and rewrites every path reference to it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
