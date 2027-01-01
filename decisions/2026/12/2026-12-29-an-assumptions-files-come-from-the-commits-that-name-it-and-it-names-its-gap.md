---
decision_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634
decision_slug: 2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap
title: "An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-29
concerns: [decision-records, change-control, session-conduct]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z", corrected_in: [bced71adb972646ab714b5a409f2d737f8f7386b, bbf50ad55cd84eaa40e236babc38054845981a68, b878944b772258bc2c6416595f6067c9fe8da27c, 70cdb5930908dc18830be8b18d5939f516351ac1]}
cites_decisions:
  - {document_kind: decision, document_uuid: d32bf388-83f1-419a-b777-612071c43cf5, document_title: "A live Assumption is locked, and overturning it is asked"}
  - {document_kind: decision, document_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, document_title: "Each commit names its one Change by trailer, chosen by a fixed rule"}
  - {document_kind: decision, document_uuid: fcee6b00-3492-493a-bb92-6bc199cbabe5, document_title: "The context tool follows files to the Changes that made them, and answers many subjects in one normalized call"}
  - {document_kind: decision, document_uuid: b650260b-f840-42f7-b564-26a30f73d99c, document_title: "A document cites another in a field named for the cited kind, and no field holds a relationship generically"}
---

# An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is

## Challenge Statement

An Assumption records a gap an agent filled without the member who owns the answer, and a live one is overturned only after its owner is asked (`decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`). Whoever overturns one has to find what rests on it, and a danger setting of that Decision is read on those files, but nothing said which files they are. A Change lists the Assumptions it relies on, so the files of every relying Change were a starting set; a large Change can touch a hundred files where an Assumption rests on three, and the starting set only grows along a chain of overturns. The guideline also asked that an Assumption be cited in the code and tests that depend on it, which a document or a data file has no place for and nothing checks. And an Assumption said in prose where its gap was, so nothing could lead from a standard to the Assumptions that fill its silences, or show that the standard had changed since. A measurement of the trailer against a stored list and the starting set then set out the cases a trailer read straight from the commits gets wrong, each of which these rules answer (`change:an-assumptions-files-come-from-its-commits-and-it-names-its-gap` § Measurement records it).

## Decision

1. **A commit names each Assumption its files rest on** in a `Relies-On-Assumption-UUID:` trailer, one for each, beside its one `Change-UUID` trailer, read from the message's trailer block alone, never from words elsewhere in it. The committer writes it at the commit that makes a file rest on the Assumption. A commit naming an Assumption holds only files resting on every Assumption it names, and a merge or a squash takes none. The `commit-msg` hook keeps the trailer, and refuses one that names no Assumption record, one on a merge or a squash, and one on a commit holding a Change or Assumption record, which never rests on an Assumption; that a file rests on each Assumption named is the committer's to judge. The Change whose commit carries one lists that Assumption in `relies_on_assumptions`.
2. **The answer is the files committed under the Assumption, not every file that rests on it:** every path changed by a commit carrying its trailer, Change and Assumption records left out, each from the first such commit and shown present, moved (renames followed) or gone. It is derived from the commits, so it only grows: a file that stops resting stays listed, and one never changed under the trailer is not. The tool's answer and the overturn's instructions say so.
3. **Where squash merging is on, the relying Change stores each Assumption's paths** in `assumption_paths`, under the policy of `changed_paths` and written by the same command, since a squash keeps none of the branch's trailers. One reader, the context tool's index, takes both sources: the trailers, and, where squash merging is on, the stored paths a commit changes. While the pull request's commits are present, `engine-lint commits` checks that the stored paths are those the trailer commits change (`CHANGE_PATHS_POLICY` where missing, `CHANGE_PATHS_MATCH_SQUASH` where different).
4. **A trailer is added only before a push, and corrected by a later commit.** `engine-document add-assumption-trailers COMMIT=ASSUMPTION` adds one to an unpushed commit and never rewrites a pushed one. A pushed trailer that is wrong is corrected by a later commit, which may change nothing else, carrying a repair trailer, `Repairs-Assumption-Path: {assumption_uuid} {path}`, for a file that rests on the Assumption and no commit named, or a release trailer, `Releases-Assumption-Path: {assumption_uuid} {path}`, for a file named that does not rest on it. A repaired file is committed under the Assumption from the repairing commit; a released one leaves the answer until a later commit names it again. Several commits may carry trailers for one Change or one Assumption. The hook refuses a correction on a merge or a squash, naming no Assumption record, or repairing a file not in the tree or a Change or Assumption record; `engine-lint commits` refuses one naming no Assumption record at the range's tip, or releasing a file no earlier commit holds under it (`ASSUMPTION_TRAILER_REPAIR`). Where squash merging is on, the relying Change's `assumption_paths` take the corrections its own commits make, and squash merging keeps that path.
5. **The checks.** `engine-lint commits` refuses a trailer that names no Assumption record at the range's tip (`ASSUMPTION_TRAILER_RESOLVES`) and one whose commit's Change does not list the Assumption in `relies_on_assumptions` (`ASSUMPTION_TRAILER_RELIED_ON`).
6. **The context tool shows it in answers it already gives, with no separate view:** a file's answer (`gather artifact`) gives the Assumptions it was committed under, each with its first commit; an Assumption's answer (`gather edit-document`) gives its files, each with its first commit and whether it is present, moved or gone; `gather change` gives the Assumptions each commit names.
7. **A danger setting** of the lock Decision is read on the files of rule 2 that are present or moved; where no commit names an Assumption a Change relies on, on the paths of the relying work, as before.
8. **No citation is asked of content.** An Assumption is not cited in code, documents or tests; a comment that names one is allowed. Agents ask the context tool once, up front, for every file the work will touch, in one call for all of them; they ask again only for files added later, naming the earlier call so that only what is new comes back (`guideline:finding-context`).
9. **An Assumption names where its gap is** in `gap_in`: reference objects in the form `conforms_to` uses, each naming a document and, where one applies, a section or a part, at the version read. A gap can sit in a document of any kind a standard module declares, so the name is kept in `registry:kept-relationship-field-names`. It is required for every gap kind; where no single document holds the gap, it names the nearest document that would, in the standard module expected to settle it. A member may make it optional for their own Assumptions (`advanced.assumptions.gap_in_optional`).
10. **A member creating standards may have gaps proposed as changes to the standard** (`advanced.assumptions.gaps_proposed_as_standard_changes`, off by default): on, an agent that meets a standards gap proposes the standard's change in place of recording an Assumption. Signalling a gap to the repository that owns the standard is a backlog item (`backlog:signal-standards-gaps-to-the-repository-that-owns-the-standard`).

The rules a session follows are `guideline:assumptions-objections-and-waivers` § Assumptions and `guideline:changes-and-commits` § Assumption Trailers; the fields in `artifact-types/registry.md` § Change and § Assumption, Objection and Waiver; the settings in `registry:configuration-keys`.

## Rationale

The author knows, at the moment of the commit, which files rest on the choice; in a measurement of small work, every author named them whole and exactly (`change:an-assumptions-files-come-from-its-commits-and-it-names-its-gap` § Measurement). A trailer keeps that knowledge where the work is made, in the commit, without writing any path: the paths come from git, as a Change's do. It is narrower than the relying Changes' files wherever a Change's commits do more than the Assumption reaches, and it gives the state each file started at, which a list of paths would not. It costs one line per Assumption per commit and nothing in any document, so the repetition measured for a list of paths written into each gap's record does not arise (`change:an-assumptions-files-come-from-its-commits-and-it-names-its-gap` § Measurement).

Pushed commits are never rewritten, so a wrong trailer is corrected by a later commit carrying a repair or a release trailer, which keeps the correction in history beside the link it corrects, with no second store to keep in step; an otherwise empty commit serves where no file changes. The answer still says what it is, the files committed under the Assumption, so that no reader takes it for every file that rests on it. A squash loses the trailers, so where squash merging is on the Change stores the paths, as it already stores `changed_paths` for the same reason, and a check holds the two sources together while both exist. The committing rule keeps a commit's paths honest where the hook cannot judge rest: it refuses what never rests, and the merge that would name a whole branch. Keeping the reading in one place, the index, keeps a later switch to another arm cheap: a stored list or a derived starting set would change what the index reads, not what the tool or the settings ask.

A citation in content is dropped because nothing reads it, nothing can check it, and most work has nowhere to put it. What it was for, an agent learning which Assumptions a file rests on before changing it, the context tool now answers from the trailers. One call up front for every file costs one answer, where a call per file repeats the same Changes and Assumptions for each; asking again only for files added later, against the earlier call, returns only what is new.

`gap_in` makes the gap a link the tool can follow: from a standard to the Assumptions that fill its silences, and from an Assumption to whether the standard changed since it was read. Requiring it for every kind keeps that link whole; naming the nearest document where no single one holds the gap keeps the requirement possible to meet. A member who finds it friction may turn it off for their own Assumptions, knowingly. A member writing standards gains more from a proposed change to the standard than from an Assumption that only records the silence, so that member may turn on proposing it.

**When to revisit:** when a measurement of the ways to link an Assumption to its files shows that another way finds the files that rest on an Assumption at lower cost; when trailers are found missing or wrong on pushed commits often enough to matter; when a host's merge method drops trailers; or when a gap is found that no document could hold.

## Options Considered

### A trailer on each commit naming the Assumption (chosen)

**Advantages**

- The author's knowledge of which files rest on the choice is kept at the moment it exists, in a few bytes per commit.
- No path is written into any document, so nothing repeats and nothing drifts from git.
- Each file's starting state comes with it.
- Narrower than the relying Changes' files whenever a Change's commits reach beyond the Assumption.

**Disadvantages**

- A pushed trailer is corrected only by a later commit carrying a repair or a release trailer, one line per file.
- A second trailer for the hook and the checks to carry, and, where squash merging is on, a stored list beside it that must agree.

### Nothing stored; the files of every relying Change as the starting set

**Advantages**

- Nothing to write or check.

**Disadvantages**

- Not a link: for a Change of a hundred files it is most of a tree, and it only grows along a chain of overturns.
- A danger setting read on it is nearly all-or-nothing for a repository.

### A list of paths on the Assumption, checked against the Change that adds it

**Advantages**

- One writer, one moment; correctable before merge.

**Disadvantages**

- Each path written again for every gap the work fills; later reliance has no home once the Assumption is locked.

### Corrections stored as a list on the relying Change

**Advantages**

- Would also carry corrections through a squash.

**Disadvantages**

- A second store beside the trailers that must agree with them, and a Change that is already merged cannot hold a later correction.

### No correction after a push

**Advantages**

- Nothing to build.

**Disadvantages**

- A file left out, a file named wrongly or a reverted commit leaves the answer wrong for good.

### The citation in content kept as a requirement

**Advantages**

- Seen by whoever edits the file.

**Disadvantages**

- Unchecked, and impossible in documents and data files.

### `gap_in` required only where a standard is unclear

**Advantages**

- Never asks for a document that does not exist.

**Disadvantages**

- Most Assumptions would carry none, and the link from a standard to its gaps would have holes.

## Consequences

- Git trailers gain `Relies-On-Assumption-UUID`; the hook, `engine-document add-assumption-trailers`, `engine-lint commits` and the context tool's index read it, and `context-recipes.yaml` gains a `committed-files` step in `edit-document`.
- The Change kind gains `assumption_paths`, written by `engine-document write-changed-paths` where squash merging is on and forbidden elsewhere.
- The Assumption kind gains `gap_in`, unreleased at schema version 2, so no step migrates it; `engine-document new assumption` takes `--gap-in`, and lint requires it (`ASSUMPTION_GAP_IN`) unless the owner's setting makes it optional.
- `registry:configuration-keys` gains `advanced.assumptions.gap_in_optional` and `advanced.assumptions.gaps_proposed_as_standard_changes`, each with its friction and its risk.
- The guideline no longer asks an Assumption to be cited in content.
- A squash, by git or by a host, keeps the trailers only in the message body, where they are never read; where squash merging is on, the stored `assumption_paths` stand in for them.
- Git trailers gain `Repairs-Assumption-Path` and `Releases-Assumption-Path`; the hook, `engine-lint commits` (`ASSUMPTION_TRAILER_REPAIR`), `engine-document write-changed-paths` and the context tool's index read them, the index keeping releases in a table of their own.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
