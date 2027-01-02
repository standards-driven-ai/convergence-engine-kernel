---
decision_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674
decision_slug: 2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel
title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-02
concerns: [standard-modules, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [aab1832e87c314e7a2cc172d491247f2f9f3103b, 29047b4f08f2713f09b3e3d9bc4d73621da22ff1, f38b704d565f3293ae23fa44ddc4152f5a9b7e18, efca4edebc2fe204a29ce7a12b757623a9bbcf0d, 5b8e906ac93b5e8bdf3c557fe4a9a65ce71f9499, 5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, document_title: "Standard modules are selected and composed by each group"}
  - {document_kind: decision, document_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, document_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
  - {document_kind: decision, document_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, document_title: "Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks"}
---

# Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache

## Challenge Statement

The kernel's Decisions say that a group selects standards (`decision:2026-11-25-standard-modules-are-selected-and-composed`), that a standard module extends the document kinds by declaration and `engine-lint` loads its checks (`decision:2026-11-26-document-kinds-are-extended-by-declaration`), and that a document may target a pinned standard module's documents by UUID (`decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards`). None of them says what a standard module's manifest holds, how a repository pins a standard module, or how the tools load one, and none of it was built, so no engine could pin a standard module properly. The first real standard module, `use-case` in the standards repository, keeps a provisional manifest and ships its rule-based checks as a Python package; an engine that uses it cites it by path and version because it cannot pin it (that engine's backlog item `framework.gap.pin-the-use-case-definition`, read 2026-12-02). Work on organizing standards had already agreed that a standard module is wherever its `module.yaml` is, is named by UUID and slug and never by path, is retired and never deleted, and is fetched only when selected. A workspace may also hold several projects, such as three platforms on three technology stacks, whose standards conflict with one another.

The kernel's standard modules let one standard module fill a slot at the root and in each project, and nothing more. A slot was any slug a manifest wrote, with no definition, so two publishers could name one job two ways, or one name two jobs. Some jobs take several standards together (test coverage: unit and mutation testing), and some take one per stack (how code is written: one standard for Python, one for Rust), and both were refused as conflicts. An engine could not say which slots it cannot work without, so a workspace could drop a standard an engine depends on and leave the engine unusable, and nothing would notice. And an engine's defaults were one standard module per slot, so a set of standards tested together could not be published or selected as one. All four were already planned in the work on selecting standards that followed the first ruling on standard modules.

## Decision

Standard modules are declared by a manifest, selected at a repository's root and varied per project, pinned exactly in a committed lock closed over their requirements, fetched only when selected, and loaded from a local cache. Slots are registered jobs with a stated cardinality, an engine names the slots it requires, and a tested set of standard modules is published as a bundle. In outline:

- **A manifest per standard module**, wherever it sits, named by UUID and slug and never by path, never deleted, only superseded or retired.
- **A version only in the release tag**; no file carries one.
- **One selection at the root, varied per project**, holding only each project's differences.
- **An exact pin in a committed lock**, out of date only when a selection it was built from changes.
- **The lock closed over `requires` when written**, and the closed lock checked in one pass; nothing reads `requires` at use time.
- **Depth reported, not capped**, until a real standard module needs a limit (`backlog:module-depth-limit`).
- **A selecting repository disagrees by an override of its own**, never by ending a document inside a standard module it selects.
- **What a release altered is found by comparing** the old and new cached states; the publisher only marks corrections (`backlog:release-correction-carrier`).
- **The repository that holds a standard module lints it** where it is written.
- **Slots registered with what each takes**, engines' required slots, bundles as published selections, and engines' defaults that reach a workspace only as pins in its selection.
- **Resolution fails loudly**, and the tools load only from the cache, never from the network.
- **Check providers are code in a standard module**, never an installed distribution, run only where listed.

The rules that carry this out are the standards: the fields, commands, checks and failures in `artifact-types/registry.md` § Standard Module Manifest, § Statements, § Slots, § Bundles and § Standard Module Selection and Lock, and § Engine Identity for an engine's slots and defaults; how standard modules are written, released, required and cited in `guideline:standard-modules`.

## Rationale

The aim is that an engine pins its standards exactly and follows only what was selected, wherever the standards come from and whatever form they take. Every commit and document is to show exactly which pins it was made under, so a pin must name a fixed set of files, cannot move without a reviewed change, and must cover text an agent obeys as well as code. Git already pins the kernel itself (by commit, `registry:terms`, `kernel`), and a commit plus a tree identifier says exactly which files were selected; a pin through a package manager would leave out text-only standard modules and workspaces, which are not Python projects.

Exactness runs through the rest. The lock is committed because a tag can be moved silently; with the commit recorded, a moved tag stops `lock` instead of changing what an engine follows. A version number written in the manifest or the selection protected only its own consistency: of the nine refusals that used it, the one that compared it with anything independent compared the selection's copy with the manifest's, so with the number in the release tag alone there is nothing left for it to guard, while the commit and the content digest still catch a moved tag or a changed cache. Restricting `rev` to the standard module's own release tag closes the one hole that removal opened, a pin by another standard module's tag. A requirement names no version because the selecting repository pins both standard modules exactly; a version range protects nothing below 1.0.0 and can hold a shared standard back.

Closing the lock when it is written is what makes requirements usable. Without it, a member adds one standard module per command in the one order that works, and every `add` resolves everything again: 51 standard modules in a chain took 51 commands and five and a half minutes, growing with the square of the count (measured on 2026-12-04 on synthetic standard modules). Walking the manifests once, level by level, takes one command and one source call per level; a generated catalog would save calls but is a committed generated list, which these standard modules exclude. Once the lock is closed, depth costs no time: loading 100 standard modules took 0.16 s at any depth. What a deep chain costs is what a session is handed (14 statements at depth 1, 331 at depth 50), so depth is reported where it is written and a limit waits for a real case. Taking a required standard module at the requiring standard module's commit would make a refusal the normal case as soon as two standards released at different times share one required standard module; taking the pinned or newest release and then checking that every cited identifier resolves needs no version numbers or ranges and refuses only real breaks. Reading the lock at use time, never `requires`, is a matter of correctness and isolation rather than speed: a loader that walked `requires` was as fast, but in the trial 442 citations pointed at cached standard modules nobody had selected. Following citations to the end inside the lock answered every request exactly; one hop was wrong on 51% to 83% of them.

A document inside a selected standard module belongs to its publisher; letting a selecting repository supersede or retire it would end a document for every reader of that repository while the publisher's copy stays in force, so disagreement is written as an override of the repository's own. Comparing statements on the consumer's side needs no carrier and works for a pin by commit, so the publisher's carrier shrinks to the one thing only the publisher knows, which changes are corrections. The holding repository's lint reads its own standard modules' kinds because nothing else lints those parts where they are written: planted faults in four kinds of part passed unseen when tried. A lock is out of date only when a file it was built from changes, so ordinary work never rewrites locks, and only a change to what is selected calls for a new one. The digest in each lock catches what git would otherwise merge silently, two valid changes to a selection making an invalid one: on synthetic pin changes tried on 2026-12-03, git accepted 165 of 200 such pairs without a digest, and stopped 25 of 25 with it.

Projects come from the same aim applied to one workspace. A workspace may build three platforms on three stacks, and an engine working on one of them must not be handed another's standards, which would conflict with its own. Conflicting standards may therefore be downloaded side by side, so long as no two conflicting ones are in force in one project, and the tools read only the lock in force for the path being worked on. A project holds only its differences from the root, so a fix made at the root reaches every project and like projects cannot drift apart one unreviewed copy at a time; that drift is the case against complete selections per project. Combining happens once, when the lock is written, so each tool still reads one flat lock.

Finding a standard module by its directory's name needs only directory entries, so a repository of thousands of standard modules is searched without downloading their files, and a regrouping changes no reference. Reading every manifest to find a UUID is kept for the one case it is needed: telling a person that a standard module was renamed. Measured on 2026-12-02 on one machine (git 2.39.5, local disk, one run each) against a synthetic repository of 2,000 standard modules: locking one took 1.1 s and 1.0 MB, where a full clone took 3.6 s and 20.4 MB.

Some engines need a standard to start from, so an engine may carry defaults; but an engine that loaded its own would follow standards the workspace never selected, so a default reaches the engine only by becoming a pin in the workspace's selection, where it is reviewed and changed like any other. A slot makes this decidable: two standards in one slot is a conflict a program can find, and a default pinned exactly, rather than by a version range, becomes a pin with no lookup whose answer depends on the date.

Standard modules are folders pinned to a commit, not Python packages, and never will be. One rule for every check provider, the kernel's own fixtures and every engine's alike, means one loading path to build and test; a second path for engines that install a provider as a distribution would be exercised less, would let an engine's checks run from code the lock does not pin, and is where something would break. Loading from the cache only, checked against the lock's digest, makes lint's result depend on the lock and the tree, not on the network or on what happens to be installed. Running a provider only when listed keeps lint from running code nobody chose, as the declaration Decision already required.

Slots, cardinalities, required slots and bundles answer one need: a workspace selects standards from many publishers and must end with exactly the standards each engine needs, no two of them conflicting, and every engine able to work. Since all four pieces were planned, building them together cost less than building one now and reshaping it for the others later.

A definition and a membership test give a slot one meaning that two sessions apply alike, so two publishers cannot name one job two ways or one name two jobs, and holding the registry in a standard module lets a publisher ship it with the standards that fill its slots, which require it. Cardinality is a property of the job, not of a standard module, so it sits in the registry and is declared once. A stack is one value of a domain's sub-classification, and most standards will have none, so a slot that takes one per variant also admits one general one: one general standard and one per language, without letting two standards for one language in unnoticed, which "many" would allow. A standard module tied to several variants counts for each. The values are registered by the publisher, beside the domains they belong to, and checked where the standard module is written, since a selecting repository holds no registry of them.

An engine must never be left unusable by what a workspace selects, so an engine that needs a slot filled says so in its own identity file, the one place it owns; the selection records the engines working under it because the engine's file is not in the workspace, and the list is rewritten whenever `defaults` runs again.

Standards are available one by one, but most people will start from a recommended set, per technology stack or per engine, and official lists set the pattern that unofficial and private lists follow. A bundle is such a set, tested together and published, referenced at a tag so it changes only when the selection's tag changes in a reviewed change; a person may still replace any member with a standard of their own, because the selection's own line wins. The lock stays flat, so every tool still reads one list. Git holds history, so a bundle carries no version number of its own that could disagree with the tag that pins it.

**When to revisit:** the first standard module from an outside publisher, which needs trust rules before its code runs (`backlog:module-trust`); finding a standard module by slug taking more than about 3 seconds, which calls for an index per standard module; a shared standard reaching 1.0.0, which may justify version ranges, which would name tags; a provider needing a dependency the kernel does not have; the first workspace whose projects repeat the same differences from the root; the first real standard module whose request returns more than a session should be handed; the check that cited identifiers resolve run on standard modules released at different tags; when two projects repeat the same engines and bundles often enough that a selection per group of engines would pay; when a bundle needs to name another bundle; when a slot needs a cardinality other than these three.

## Options Considered

### A manifest, a selection with projects and a committed lock, fetched by partial clone (chosen)

**Advantages**

- One mechanism for engines and workspaces, for text-only standard modules and standard modules with checks, and for every check provider, so there is one loading path to test.
- Every pin names an exact commit and tree, and a moved tag, a renamed, ended or mismatched standard module, or another standard module's tag is caught before anything follows it.
- A workspace pins its standards at the root and varies them per project, so projects on different stacks each get their own standards and no engine is handed two conflicting ones; a fix at the root reaches every project.
- A lock changes only when a selection changes, so ordinary commits and merges never rewrite it, and a merge that would combine two selection changes unchecked is stopped.
- Nothing unselected is downloaded, and a repository of thousands of standard modules is searched by directory names alone.
- Lint and review run offline from the cache, so their result depends only on the lock and the tree.

**Disadvantages**

- A second lock beside `uv.lock` in an engine, with its own command, and a lock beside each project.
- A change to the root's selection file makes every project's lock out of date until `engine-module lock` writes them again.
- Partial fetching depends on the host supporting git's object filter; without it a commit is fetched whole.

### A version number in the manifest, the selection and the lock

`module_version` in each, compared at every step.

**Advantages**

- A reader sees the version without reading the tag.

**Disadvantages**

- A version in a file must be kept equal to the tag by hand, and the comparisons guard only that equality.
- It is a number a program could derive, written where people must maintain it.

### Requirements resolved by the member, one `add` at a time

**Advantages**

- Nothing is fetched that the member did not name.

**Disadvantages**

- The member must find the one order that works; 51 standard modules took 51 commands and minutes, growing with the square of the count.

### A catalog file of every standard module's requirements

**Advantages**

- Four source calls instead of one per level.

**Disadvantages**

- A generated list committed on the default branch, which drifts from the manifests and which these standard modules exclude.

### A required standard module taken at the requiring standard module's commit

**Advantages**

- The pair is known to have been released together.

**Disadvantages**

- Two standards released at different times that share one required standard module would be refused as the normal case.

### A cap on depth now

**Advantages**

- Long chains cannot form.

**Disadvantages**

- No measurement supports a number: depth costs no time once the lock is closed, and the first ten standards already reach 3.

### One selection at the root only

A repository, engine or workspace selects and pins standard modules at its root, and that is all.

**Advantages**

- One selection and one lock per repository; nothing to combine.

**Disadvantages**

- A workspace that holds projects on different stacks would have one set of standards for all of them, so an engine working on one platform would be handed the standards of the others, which conflict with its own.
- Pins change over time per project, and a single selection cannot let one project move while another stays.

### Named selections, each complete, that a project points at

A workspace holds several complete selections, and each project names one.

**Advantages**

- Nothing is combined; one lookup per project.

**Disadvantages**

- Two projects that differ in one standard repeat every other pin, so a fix to a shared standard is made in each selection, and the copies drift apart unreviewed.
- A workspace cannot pin at its root and allow variation within it.

### A lock that is out of date after any change at the root or any merge

**Advantages**

- Simpler to state and to check: any change at the root rewrites the locks.

**Disadvantages**

- Locks would be rewritten constantly for changes that touch no selection, adding churn to every change and every merge.
- A lock depends only on the selection files it was built from, so nothing is gained by invalidating it for anything else.

### Each standard module as a Python distribution, pinned in `pyproject.toml`

The shape the declaration Decision implied, and the standards repository's own backlog item for packaging the use-case standard module.

**Advantages**

- uv already pins and locks git dependencies (Astral, uv docs "Managing dependencies" § Dependency sources, Git, https://docs.astral.sh/uv/concepts/projects/dependencies/, read 2026-12-08; that the lock records the resolved commit, TODO(verify)); entry points are a standard way to find a provider.

**Disadvantages**

- A workspace, and a standard module that holds only text, would need Python packaging to be selected, though neither is a Python project.
- The pin would store the standard module's path inside its repository, so a regrouping breaks it.

### Providers in standard modules, except one an engine installs as its own distribution

The kernel's own rule for selected standard modules, with an exception left for an engine that ships its checks as an installed Python distribution, as the declaration Decision allowed.

**Advantages**

- An engine that already packaged its checks would not move them.

**Disadvantages**

- Two rules for the same thing, one the kernel follows and another it allows others, so two loading paths to build, test and keep working, and the less used one is where something breaks.
- An installed distribution is not pinned by the lock, so lint's result would depend on what happens to be installed.
- Standard modules are not Python packages and are not meant to become them.

### A full clone of each source

**Advantages**

- Simplest to build.

**Disadvantages**

- Downloads every standard module of a source to use one; 20.4 MB against 1.0 MB in the measurement above, growing with the repository.

### Copies of the selected standard modules committed in the selecting repository

**Advantages**

- Nothing to fetch.

**Disadvantages**

- An engine would bundle standards its users never selected, and every copy drifts from its source.

### Registered slots with a cardinality, required slots per engine, bundles referenced at a tag (chosen)

**Advantages**

- A slot means one thing wherever it is filled, because its definition and membership test are written once and shipped with the standards that fill it.
- Several standards can share a job where the job allows it, and one per stack where it does not, so test coverage and per-language coding standards are no longer refused as conflicts.
- An engine is never left without a standard it cannot work without.
- A tested set of standards is published and selected as one, still read as one flat lock, and any member can be replaced by the selection's own pin.
- Built together, the four pieces fit one another from the start, with no rework when the later ones arrive.

**Disadvantages**

- A standard module that fills a slot needs the registry's standard module selected beside it.
- A selection records each engine's required slots, so they are refreshed by running `defaults` again when an engine changes them.

### Slots as free slugs, one standard module each

**Advantages**

- Nothing new to define.

**Disadvantages**

- Two names for one job, or one name for two jobs, with nothing to tell them apart.
- Jobs that take several standards, or one per stack, refused as conflicts.
- Nothing stops a workspace from leaving an engine without a standard it needs.

### Bundles copied into the selection when chosen

**Advantages**

- No bundle to resolve at lock time.

**Disadvantages**

- The selection no longer says which pins came from which bundle, and a fixed bundle reaches nobody who chose it.

### Bundles carrying a version number

**Advantages**

- A reader sees at a glance which release of a bundle is selected.

**Disadvantages**

- The number is a second statement of what the tag already pins, and the two can disagree; git already holds the bundle's history.

## Consequences

- New: `engine-module` (`add`, `defaults`, `lock`, `sync`, `list`, `which`); the `MODULE_MANIFEST` check; `extensions:` in `.engine-lint.yaml`; `scope` accepts a standard module's slug for a document inside that standard module; `fills_slots` in a manifest; `standards_slots` in `engine.yaml`. The engine repository templates ignore `.engine-modules/`, and an engine's `task lint` syncs its standard modules first.
- The use-case standard module is the worked example in the kernel's tests, as a fixture copy with its manifest in this shape and a provider for its `use-case-check` tool.
- An engine with checks of its own moves them into a standard module in its own repository.
- The agreed proposals on organizing standards are followed: a standard module is wherever its manifest is; references by UUID and slug; no committed generated lists (the lock is a pin, not a list of contents); retired, never deleted; download only what is selected; a standard module that requires another names it by UUID and slug and carries no version of it.
- Slot registries, slots that take several standard modules or one per technology, required slots, bundles and engines' default bundles followed.
- The manifest, the selection and the lock change shape, each with a migration step (`engine-migrate`): `module_version` and `technology` leave; `classifications`, `provides_types`, `fulfils_types` and `retired_statements` arrive; a lock entry gains `required_by`. `engine-module add` takes several standard modules, `lock` reports notices and altered statements, and `types` is new. Lint gains `MODULE_REQUIRES`, `STATEMENT_CITATION`, `MODULE_CLASSIFICATION` and the notice `MODULE_DEPTH`, and reads a holding repository's own standard module kinds.
- Procedures shipped by standard modules are loaded as `guideline:engine-extensions` § Procedures From a Standard Module says.
- Not built, each waiting on a ruling or a trigger: `engine-review` reading a project's guardrails (it reads the root's); version ranges; trust rules for outside publishers (`backlog:module-trust`); an index per standard module; a depth limit (`backlog:module-depth-limit`); the costs of `lock` and of loading (`backlog:module-lock-and-load-costs`).
- New: `registry:slot-cardinalities`; the variants in a standard module manifest's `classifications`; `bundles`, `engines` and a root `without` in a selection; `bundles` and `from_bundle` in the lock, so every lock is written again; `required` and `standards_default_bundle` in `engine.yaml`; the `BUNDLE_MANIFEST` check.
- The standard module holding a slot registry comes into a workspace's lock with the standard modules that require it, or the workspace defines the slots in its own `registries/slots.md`.
- Not built: a bundle checked against the slot rules by itself where it is published (today the selection that names it is checked when it is locked).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
