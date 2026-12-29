---
decision_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634
decision_slug: 2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap
title: "An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-29
concerns: [decision-records, change-control, session-conduct]
cites_decisions:
  - {record_kind: decision, record_uuid: d32bf388-83f1-419a-b777-612071c43cf5, record_title: "A live Assumption is locked, and overturning it is asked"}
  - {record_kind: decision, record_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, record_title: "Each commit names its one Change by trailer, chosen by a fixed rule"}
  - {record_kind: decision, record_uuid: fcee6b00-3492-493a-bb92-6bc199cbabe5, record_title: "The context tool follows files to the Changes that made them, and answers many subjects in one normalized call"}
  - {record_kind: decision, record_uuid: b650260b-f840-42f7-b564-26a30f73d99c, record_title: "A record cites another in a field named for the cited kind, and no field holds a relationship generically"}
---

# An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is

## Challenge Statement

An Assumption records a gap an agent filled without the member who owns the answer, and a live one is overturned only after its owner is asked (`decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`). Whoever overturns one has to find what rests on it, and a danger setting of that Decision is read on those files, but nothing said which files they are. A Change lists the Assumptions it relies on, so the files of every relying Change were a starting set; a large Change can touch a hundred files where an Assumption rests on three, and the starting set only grows along a chain of overturns. The guideline also asked that an Assumption be cited in the code and tests that depend on it, which a document or a data file has no place for and nothing checks. And an Assumption said in prose where its gap was, so nothing could lead from a standard to the Assumptions that fill its silences, or show that the standard had changed since. The rulings for this were given as points in the maintainer's request.

## Decision

1. **A commit names each Assumption its changes rest on** in a `Relies-On-Assumption-UUID:` trailer, one for each, beside its one `Change-UUID` trailer. The committer writes it at the commit that makes a file rest on the Assumption. The `commit-msg` hook keeps it, refuses one that names no Assumption record and one on a clean merge, and carries the trailers of the commits a squash folds in. The Change whose commit carries one lists that Assumption in `relies_on_assumptions`.
2. **The files an Assumption relates to, and the state each starts at, are derived, never stored:** every path changed by a commit carrying its trailer, Change and Assumption records left out, each starting at the oldest such commit that changed it. No record lists them.
3. **A trailer is added only before a push.** `engine-record add-assumption-trailers COMMIT=ASSUMPTION` adds one to an unpushed commit and never rewrites a pushed one; a file found later to rest on the Assumption is named by the next commit that changes it.
4. **The checks.** `engine-lint commits` refuses a trailer that names no Assumption record at the range's tip (`ASSUMPTION_TRAILER_RESOLVES`) and one whose commit's Change does not list the Assumption in `relies_on_assumptions` (`ASSUMPTION_TRAILER_RELIED_ON`).
5. **The context tool shows it.** `gather artifact` gives the Assumptions each file rests on; `gather change` gives the Assumptions each commit names; `gather assumption` gives an Assumption with the Changes that rely on it and its files, each with the commit it starts at.
6. **A danger setting** of the lock Decision is read on the files of rule 2.
7. **No citation is asked of content.** An Assumption is not cited in code, documents or tests, and no notice is given when one goes uncited; a comment that names one is allowed. Agents ask the context tool once, up front, for every file the work will touch, in one call for all of them; they ask again only for files added later, naming the earlier call so that only what is new comes back (`guideline:finding-context`).
8. **An Assumption names where its gap is** in `gap_in`: reference objects in the form `conforms_to` uses, each naming a record and, where one applies, a section or a part, at the version read. A gap can sit in a record of any kind a standard module declares, so the name is kept in `registry:kept-relationship-field-names`. It is required for every gap kind; where no single record holds the gap, it names the nearest record that would, in the standard module expected to settle it. A member may make it optional for their own Assumptions (`advanced.assumptions.gap_in_optional`).
9. **A member creating standards may have gaps proposed as changes to the standard** (`advanced.assumptions.gaps_proposed_as_standard_changes`, off by default): on, an agent that meets a standards gap proposes the standard's change in place of recording an Assumption. Signalling a gap to the repository that owns the standard is a backlog item (`backlog:signal-standards-gaps-to-the-repository-that-owns-the-standard`).

The rules a session follows are `guideline:assumptions-objections-and-waivers` § Assumptions and `guideline:changes-and-commits` § Assumption Trailers; the field in `artifact-types/registry.md` § Assumption, Objection and Waiver; the settings in `registry:configuration-keys`.

## Rationale

The author knows, at the moment of the commit, which files rest on the choice; in a measurement of small work, every author named them whole and exactly. A trailer keeps that knowledge where the work is made, in the commit, without writing any path: the paths come from git, as a Change's do. It is narrower than the relying Changes' files wherever a Change's commits do more than the Assumption reaches, and it gives the state each file started at, which a list of paths would not. It costs one line per Assumption per commit and nothing in any record, so the repetition measured for a list of paths written into each gap's record does not arise.

What it cannot do is be corrected after a push, since pushed commits are never rewritten. A file that comes to rest on the Assumption is named by the commit that changes it; one that rests on it without ever being changed again cannot be added. That gap is accepted as the price of keeping the link in history rather than in a record nobody checks against it, and the context tool still lists the relying Changes' files beside it. Keeping the reading in one place, the index, keeps a later switch to another arm cheap: a stored list or a derived starting set would change what the index reads, not what the tool or the settings ask.

A citation in content is dropped because nothing reads it, nothing can check it, and most work has nowhere to put it. What it was for, an agent learning which Assumptions a file rests on before changing it, the context tool now answers from the trailers. One call up front for every file costs one answer, where a call per file repeats the same Changes and Assumptions for each; asking again only for files added later, against the earlier call, returns only what is new.

`gap_in` makes the gap a link the tool can follow: from a standard to the Assumptions that fill its silences, and from an Assumption to whether the standard changed since it was read. Requiring it for every kind keeps that link whole; naming the nearest record where no single one holds the gap keeps the requirement possible to meet. A member who finds it friction may turn it off for their own Assumptions, knowingly. A member writing standards gains more from a proposed change to the standard than from an Assumption that only records the silence, so that member may turn on proposing it.

**When to revisit:** when a measurement of the ways to link an Assumption to its files shows that another way finds the files that rest on an Assumption at lower cost; when trailers are found missing or wrong on pushed commits often enough to matter; when a host's merge method drops trailers; or when a gap is found that no record could hold.

## Options Considered

### A trailer on each commit naming the Assumption (chosen)

**Advantages**

- The author's knowledge of which files rest on the choice is kept at the moment it exists, in a few bytes per commit.
- No path is written into any record, so nothing repeats and nothing drifts from git.
- Each file's starting state comes with it.
- Narrower than the relying Changes' files whenever a Change's commits reach beyond the Assumption.

**Disadvantages**

- A pushed commit cannot be corrected; a file that rests on the Assumption and is never changed again cannot be added.
- A second trailer for the hook, the squash and the checks to carry.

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

### The citation in content kept as a requirement

**Advantages**

- Seen by whoever edits the file.

**Disadvantages**

- Unchecked, and impossible in documents and data files.

### `gap_in` required only where a standard is unclear

**Advantages**

- Never asks for a record that does not exist.

**Disadvantages**

- Most Assumptions would carry none, and the link from a standard to its gaps would have holes.

## Consequences

- Git trailers gain `Relies-On-Assumption-UUID`; the hook, `engine-record add-assumption-trailers`, `engine-lint commits` and the context tool's index read it.
- The Assumption kind gains `gap_in`, unreleased at schema version 2, so no step migrates it; `engine-record new assumption` takes `--gap-in`, and lint requires it (`ASSUMPTION_GAP_IN`) unless the owner's setting makes it optional.
- `registry:configuration-keys` gains `advanced.assumptions.gap_in_optional` and `advanced.assumptions.gaps_proposed_as_standard_changes`, each with its friction and its risk.
- The guideline no longer asks an Assumption to be cited in content.
- A host's squash that does not run the hook keeps the trailers only in the message body, where they are not read; the files are then those of the relying Changes until the host keeps trailers.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
