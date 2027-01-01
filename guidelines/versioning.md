---
guideline_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616
guideline_slug: versioning
title: "Versioning"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"}
  - {document_kind: decision, document_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, document_title: "A Change names the documents it covers, what asked for it and the engine that wrote it, and its sign-off is read from the tree that merged it"}
  - {document_kind: decision, document_uuid: 9867779f-ed75-4379-9b3a-ad0267db1940, document_title: "A citation names a merged version by its number, and a pending one by the end of its Change's UUID"}
  - {document_kind: decision, document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, document_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them"}
  - {document_kind: decision, document_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, document_title: "A Change names the documents it covers, what asked for it and the engine that wrote it, and its sign-off is read from the tree that merged it", backs_section: "A Document's Number"}
  - {document_kind: decision, document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, document_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them", backs_section: "A Document's Number"}
  - {document_kind: decision, document_uuid: 9867779f-ed75-4379-9b3a-ad0267db1940, document_title: "A citation names a merged version by its number, and a pending one by the end of its Change's UUID", backs_section: "Citations"}
  - {document_kind: decision, document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, document_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them", backs_section: "Citations"}
  - {document_kind: decision, document_uuid: 9867779f-ed75-4379-9b3a-ad0267db1940, document_title: "A citation names a merged version by its number, and a pending one by the end of its Change's UUID", backs_section: "Names"}
  - {document_kind: decision, document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, document_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them", backs_section: "The Index"}
  - {document_kind: decision, document_uuid: 875fee2e-6f2e-4302-8d8d-edeb83fe8f24, document_title: "A migration that changes a document makes a version of it, and the tools show what a Change did to a document and a part's last ratified text", backs_section: "A Document's Number"}
  - {document_kind: decision, document_uuid: 875fee2e-6f2e-4302-8d8d-edeb83fe8f24, document_title: "A migration that changes a document makes a version of it, and the tools show what a Change did to a document and a part's last ratified text", backs_section: "Citations"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "A Document's Number"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "Citations"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "The Index"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "Old Release Lines"}
  - {document_kind: decision, document_uuid: 89e87d36-d5e1-4329-bd53-6c181a8708fb, document_title: "Every governed file is a document, and a record is an account written at the time", backs_section: "Variants"}
  - {document_kind: decision, document_uuid: 6777f180-6749-4e44-9290-3dd3dd83cfa1, document_title: "A release tag is the slug of what is released and its version, annotated and never moved", backs_section: "Release Tags"}
---

# Versioning

What names a state and what names a thing, how a document's number is worked out, how a result cites what it was built on, how several live versions and old release lines are kept, and where semver applies. Read it before citing a document, before releasing, or when a change may alter a document's intent. Why: `decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages`, `decision:2026-12-08-the-kernel-keeps-a-local-version-index`.

## Names

1. **A commit names a state. A UUID names a thing. Nothing else is written.** A state is cited by its full commit hash; a thing by its kind's UUID: version 4 for what stands as itself, version 7 for records sorted by time (`artifact-types/registry.md` § The Document Header). Numbers, dates and "7th version" are worked out for display and never stored, except the version a citation names (§ Citations).
2. **Write the full hash**, never a shortened one: the shortest unique form grows as history does.
3. **The default branch at a date** is the newest commit on its first-parent line committed by then (`task versions -- at-date`). Every command that means "the default branch at a date" walks first parents, so a side-branch commit, or a commit dated long before it merged, is never returned.

## A Document's Number

1. **Git holds history.** Write no version number into a file except a citation's version (§ Citations), generate no manifest of versions, and keep no copies or archive of old versions.
2. **A version is a state of the document that reached the default branch.** Each commit on its first-parent line that changed the document's text makes one, read against its first parent. A pull request lands by merge commit (`guideline:changes-and-commits` § Merge Policy), so the merge's result is the state: a merged pull request makes at most one version of each document, however many commits it holds. A move alone changes no text and makes none; the document is followed by its UUID across paths. A document's first landing is `v1`, whatever Changes took part, so a document made before Change records needs no special case. A correction and a migration make versions too.
3. **Each version names one text and lists the Changes whose commits made it**, each with the effect it declares on the document, one of `registry:change-effects`; when it is unclear whether intent changed, it is `altered`. They are the Changes named by the commits the merge brought onto the line that touched the document; after a squash, the Changes it adds that cover the document. A merge among them that resolved conflicts adds, for each document it resolved, each Change its trailers name whose commits touched that document (`guideline:changes-and-commits` § Merges, Squashes and Rebases), with the effect that Change declares, beside the Changes the merged commits bring; a Change merged earlier is listed again there, since the merge rewrote its text. A clean merge names no Change, so adds none. A state before Change records lists none. Several Changes may alter one document in one pull request: each keeps its own scope, and the version they make lists them all. `task versions -- list UUID` shows each version, whether a Change in it altered the document, and its Changes; `task versions -- parts UUID` which Change made which part, read from its commits or, after a squash, from what it stored (`guideline:changes-and-commits` § Squash Merging), and for a Change a resolving merge names, the sections that merge left differing from both its sides; `task versions -- diff UUID CHANGE` the diff each commit of a Change made to the document, a migration's included (`--base BASE` for one not yet merged).
4. **A backlog item takes no version.** It records work found, not a change to what the repository does, so no state of it is a version and no Change is listed against it, whatever else the Change covers and whatever effect it declares; the other documents a Change covers take their versions as any document does. Editing only backlog items needs no Change (`guideline:changes-and-commits` § Backlog-Only Changes). A citation of a backlog item names no version (§ Citations).
5. **The number is how many versions the document has had** up to a commit on the default branch's first-parent line (`task versions -- number UUID [--at COMMIT]`). A Change record edited after it merged changes nothing counted (`task versions -- agreement` reports the edit). Numbers never go down: a revert is a new state.
6. **Where a number cannot be worked out.** A shallow checkout, a release archive or an installed standard module has no history, so it shows no number and judges no citation. A number wanted there is stamped when the copy is made, as part of the release.
7. **When the kernel changes what a number counts**, each repository renumbers its citations in the pull request that moves its kernel pin. From a count of altering Changes to a count of states, `engine-migrate --renumber-citations` does it, once: no Change had merged on any default branch under the old count, so every merged version cited was `v1`, the document's state at the tip, and the step writes the document's number now in its place. A pending version is left as it is: its base is a hint, and its tag alone resolves it. It refuses where a Change record has reached the default branch, since an older number there could name any state.

## Citations

1. **A citation is the document's UUID and the version it read**: a reference object (`artifact-types/registry.md` § The Document Header, rule 6) with `version: v{n}`, the document's number (§ A Document's Number). A citation of a backlog item names none, since it takes no version: lint refuses one that does (`REFERENCE_OBJECT`), `task versions -- cite` gives none, `task versions -- stale` reports such a citation as current, and the context tool lists it as unversioned, with its current text. `task versions -- cite UUID` prints what to write. Each `v{n}` names exactly one state, the document's n-th version: the n-th commit on the default branch's first-parent line that changed its text.
2. **A version whose Change has not merged is `v{base}+{tag}`.** This covers a document changed in the same request and one changed by another open request. `tag` is the end of the Change's UUID, six hex characters at least. It is longer where another Change covering the same document ends the same, as git lengthens an abbreviated hash; `task versions -- cite UUID [--change CHANGE]` picks the length. `base` is the number the Change was written against. It is a hint only: every tool resolves a pending version by its tag alone, as the version in which the Change's commits landed. Every open Change of one pull request lands in the same merge, so where several cover the document any of their tags names the same version; `cite` names the one that does more than migrate it where there is exactly one, else the earliest. A document changed in the same repository is bundled into the same request where it can be; nothing says "current" or "next".
3. **Lint checks each version** of a document this repository holds. It refuses a number the document never had and a tag that names several Changes covering the document (`CITATION_VERSION`). It reports a pending version while its Change is open, and once its Change has merged (`CITATION_PENDING`, a warning). It refuses a pending version whose Change is neither in the tree nor merged: an abandoned Change, or one not merged when the citing document merged (`CITATION_UNRESOLVED`). Where history is missing it reports the check as not run (`READ_AT_UNCHECKED`).
4. **Once the Change merges, the number is written**: `task versions -- number-citations [PATH…]` replaces each pending version with `v{n}`, and `--check` lists them. Commit the rewrite under a Change that covers each citing document as `migrated`, which makes a version of each and no citation of it out of date. `engine-migrate --number-pending-citations` runs it with the migration; it is off by default.
5. **A citation names no commit.** `read_at_commit` is retired: `engine-lint` refuses it on a citation or a result (`READ_AT_COMMIT`), and `engine-migrate` rewrites each one as the version it named.
6. **A citation is out of date only when a later version holds a Change that altered the document.** A version made only by corrections or migrations never makes it out of date (`task versions -- stale PATH…`), so a typo fix costs a reader of the citing document nothing: `stale` reports the citation current, and `list` marks which later versions altered. A citation of a variant's arm is also out of date once the variant is concluded against that arm (§ Variants).
7. **Standards are cited through the lock**, which already holds each standard module's commit; the form is the same.
8. **A citation into implementation code** names that repository, the path and the commit.

## The Index

1. **The kernel keeps one local index per clone**, in its shared git directory (`convergence-engine/versions-{format}.sqlite`, named by its format so worktrees running kernels of different formats never delete one another's), so every worktree uses one copy. It is a cache: never committed, deleted at will, and rebuilt from history alone (`task versions -- refresh --rebuild`). Every `task versions` command catches it up with the default branch first; a catch-up costs only the new commits.
2. **Run `task versions -- prepare` once per clone**, at session start. It turns on git's commit-graph with changed-path filters and has every fetch keep them written. Git does not turn the filters on by default (git-scm.com, "git-commit-graph" § Configuration, `commitGraph.changedPaths` "Defaults to unset", https://git-scm.com/docs/git-commit-graph, read 2026-12-08), nor does it write a commit-graph after a fetch (`fetch.writeCommitGraph` "Defaults to `false`", git-config, https://git-scm.com/docs/git-config, read 2026-12-31). A clone copies neither the setting nor, over a transport, the files. A clone from a local path copies everything under the objects directory (git-clone, `--local`, https://git-scm.com/docs/git-clone, read 2026-12-31), the commit-graph files with it; the documentation says nothing of a clone over a transport, or of the settings. Tested on 2026-12-31 with git 2.39.5: in a repository with `core.commitGraph` and `fetch.writeCommitGraph` set and `git commit-graph write --reachable --changed-paths --split` run, `git clone <path>` held the commit-graph chain, `git clone file://<path>` held no commit-graph file, and neither clone had either setting.
3. **What it refuses and how it fails.** It refuses a shallow clone, whose counts would be wrong without an error. In a clone made without file contents it fetches the Change records and documents it needs in one request. A damaged index, or one in another format, is deleted and rebuilt. One session writes at a time; another waits and then finds nothing to add. A question about an older commit is answered from the rows it has and never triggers a rebuild.
4. **Checks read a range and the index**, never all history. A pull request's check (`task versions -- check-changes --base BASE`) reads its range alone and fails closed when the range is not fetched whole.
5. **What disagrees** (`task versions -- agreement`, `check-changes`): a Change declaring a document its commits did not touch, other than one it supersedes; a commit touching a document no Change declares, other than a backlog item edited with no Change; a commit naming a Change no record holds; a Change record edited after it reached the default branch; and a Change record outside its day's folder. Two Changes altering one document is no disagreement. Index registries are left out, since their rows follow the documents they list.

## Variants

Several live versions of one thing at once (an A/B test) are variants, not versions. The form is settled; the renderer and its checks are built at the first real test.

1. **In a prose document,** the baseline text and the variant text sit side by side as two marked arms carrying one variant UUID. Everything outside the marks is shared and exists once.
2. **In a file a program parses,** a variant is a second file: a parser reading two arms of one file silently takes one of them.
3. **One small variant document** states the question, the state, and the date by which it is reviewed for removal. It lists no files; a search by its UUID finds them.
4. **Variant blocks nest or stand apart and never cross**, checked on the merged result. A variant is not concluded while another live variant sits inside the text it would remove. A Change that edits one arm of a live variant says so.
5. **Effects.** Introducing a variant is a correction; keeping its arm is an altering Change; dropping it is a correction. A state with a live variant is the commit plus the arm. Every reader renders the arms before it lints, searches or gathers context.
6. **For running software,** the variant is a feature flag keyed by the variant's UUID, removed when the test ends.

## Semver and Releases

1. **Semver is for interfaces and packages**: anything someone building on or integrating with must change for on a major version, or may have reason to delay on a minor. Engines and standards use it.
2. **A workspace has no version.** Its state is its commit, shown with its date. How someone versions a site or system they build is set by the standards they select.
3. **Every 0.x.x is a pre-release**, with no separate alpha or beta label. A 0.x line may receive patch releases (0.3.1). The major becomes 1 only at the official release. Semver itself calls 0.y.z "initial development" and keeps "pre-release" for a hyphenated suffix, so package tools do not apply their pre-release rules to 0.x.x.
4. **Tags are for releases only.**

## Release Tags

Why: `decision:2026-12-31-a-release-tag-is-the-released-slug-and-its-version`.

1. **A release tag is `{released_slug}-v{MAJOR.MINOR.PATCH}`**: the slug of what is released, lowercase words joined by hyphens, a hyphen, a `v`, and its version as a normal version of Semantic Versioning 2.0.0 (§ 2: three non-negative integers, no leading zeros). What is released is the repository's own engine or package (`convergence-engine-kernel-v0.1.0`) or a standard module it publishes, whose tag `{module_slug}-v{MAJOR.MINOR.PATCH}` is this form (`guideline:standard-modules`).
2. **The `v` marks the version; the semantic version is the part after it.** Semver's FAQ calls a `v` prefix "a common way (in English) to indicate it is a version number", and for `git tag v1.2.3` says "“v1.2.3” is a tag name and the semantic version is “1.2.3”" (https://semver.org/spec/v2.0.0.html#is-v123-a-semantic-version, read 2027-01-01).
3. **No pre-release suffix or build metadata.** Every 0.x.x is already a pre-release (§ Semver and Releases, 3); the tagged commit carries what build metadata would.
4. **Annotate it** (`git tag -a`): git means annotated tags for releases and lightweight ones for private or temporary labels, and `git describe` skips lightweight tags by default (git-tag, https://git-scm.com/docs/git-tag, read 2026-12-31).
5. **A release tag never moves.** A release found wrong is released again under the next version, since git does not change a tag others have already fetched (git-tag § On Re-tagging).
6. **A repository is before its first release while it holds no tag in this form**, whatever it released: in the standards repository, a standard module's first release tag ends it. `releases.before_first_release` reads it, and fails closed, as released, when git cannot list the tags.
7. **A release version is displayed as `v{MAJOR.MINOR.PATCH}`** (`v1.2.3`) wherever a reader sees it, in a tool's output, a message or a document; where it is stored or compared, it is the bare semantic version.

## Old Release Lines

1. **An old line that still gets patches is a maintenance branch of the same repository,** made from the release tag when its first patch is needed. Until then the tag holds the state and no branch exists.
2. **A fix lands on the default branch first and is picked back.** Where the fault no longer exists there, it is fixed on the maintenance branch.
3. **A maintenance branch is never merged upward** into the default branch.
4. **Each backport is its own Change and names the Change it backports.**
5. **Each release states how long its line is patched**: a pick conflicts wherever the line next to the fault has changed since the release, so an old line costs more the further the code has moved.
6. **A separate project only when different people own the old line.**
7. **On a maintenance branch** a patched state is on that branch's first-parent line, not the default branch's, so the index gives it no number; it is named by its release tag and commit.

## Shared Numbers and Lists

1. **Remove shared numbers and lists that cause merge conflicts** where no required function is lost. Registry tables stay, since they are required context; a table that only gains rows is merged by union and checked after the merge (`artifact-types/registry.md` § Registry).
