---
decision_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6
decision_slug: 2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations
title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [change-control, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"}
---

# A file's shape changes only by new key names, readers are strict, and the kernel migrates

## Challenge Statement

Machine-read files and documents change shape as the kernel and the engines grow: the document-kind declaration, the engine identity file, configuration, and, in the standard modules work, the standard module manifest, the selection and the lock. Several of them carried an integer counting their shape, which two branches can each raise from 1 to 2 for different changes: in a test the reader code and both migration steps merged cleanly, and only a three-line fixture conflicted. A stray file in an old shape also reaches the default branch through a clean merge: one branch moves the kernel pin and migrates every file, another adds a file in the old shape, and git merges them without complaint. The kernel had no migration mechanism of its own.

With one rule, that a key never changes type or meaning under the same name, a strict shape check caught every stray file (50 of 50 in each old generation) and a migrator driven by shape alone was correct and repeatable on all 300 files, with no integer anywhere. Without that rule, shape alone misread every file whose key had changed meaning in place. What an integer still buys is a plain message when a reader is older than the file. Documents add a need a key name does not meet: a kind's schema changes while thousands of documents written to the old one stay valid history, and a reader, a migration step and a person all need to know, per file, which schema it was written to, without the file changing merely because a kernel, engine or standard released.

## Decision

This Decision rules the rename rule, strict readers, the merged-result check and kernel migrations for every machine-read file and document, and a schema version for documents. Whether a machine-read file other than a document carries a format integer stays unruled.

- **The rename rule.** A new type or meaning is a new key name, in every machine-read file and every document field.
- **Readers are strict.** Unknown keys are refused, and every refusal of an older shape names the migrate command.
- **The merged result is checked**: every machine-read file and every document validates against the shape the pinned kernel reads, on a pull request's merge with its base.
- **Migrations are kernel steps**, each a pure function with a before and an after fixture; running the chain twice changes nothing. Moving a kernel pin runs it, in one Change marked as a correction.
- **Each document kind has a schema version, and each document states the version it was written to.** A kind's definition carries `document_schema_version`, a whole number from 1, raised when the kind's schema changes. Each document's header states `document_schema_version`, the version of its kind's schema it was written to. Lint reports a document that states none or one its kind never had (`DOCUMENT_SCHEMA_VERSION`), and warns on a document behind its kind's current version, naming the migrate command (`DOCUMENT_SCHEMA_BEHIND`). A kind's template states its current version.
- **A document's version changes only when that document is migrated**, by a kernel migration step for its kind run through `engine-migrate`, never in a sweep because a kernel, an engine or a standard released. Documents written before versions existed are at 1, and a migration step stamps them so.
- **No format integer in any other machine-read file for now.** Whether a file crossing between separately released parties carries one is not yet ruled; until it is, none counts its own shape, though a standard module manifest may name the kernel version it was written for. A local cache, never committed, keeps its own mark and is rebuilt on a mismatch. `provider_api_version` is the number of an interface and stays under semver.
- **An engine's rule that its configuration's schema number rises on any key change** is superseded by this standard when that engine moves to the kernel's migrations, and its chained migrate command is the pattern the kernel's follows.

How each rule is applied: `guideline:shapes-and-migrations`.

## Rationale

The perspective is that a file's shape should be told from the file itself, by a rule that cannot collide under parallel work. An integer counting a file's shape is a number raised by a request, the same thing the versioning Decision removed from documents, and it collides the same way. The rename rule removes the need for it: if a key never changes meaning under its name, the keys present say which shape a file is in, a migration step can recognise its input, and a strict reader can name exactly what it does not know. Strict readers and the check on the merged result together close the one hole a clean merge leaves, the stray file in an old shape. Steps written as pure functions with fixtures are trivially testable and safe to run twice, which is what lets a pin move run the whole chain without asking which steps a repository needs.

The integer has one real use: when writer and reader share no pin, no tests and no review, it lets a reader say plainly that a file is newer than it understands. Documents are the case where that use is constant: a document outlives many releases of its kind, moves between repositories with different pins, and is read by tools, migration steps and people who each need to know which schema it was written to. So a document states its kind's schema version, and the collision risk the integer carries elsewhere is contained by the rule that only migrating a file changes its number: a release raises the kind's version once, in the kind's definition and its template, and each document keeps the version it was written to until a migration step moves it, so no sweep rewrites unchanged documents and two branches never race to restamp the same files. For other machine-read files the question is still open, so none carries a format integer until it is decided; the rename rule, strict readers, the merged-result check and the migrations stand under every answer to it.

**When to revisit:** when the integer question for other files that cross between separately released parties is ruled; when a kind's schema first changes and documents behind it need a migration step; when a reader older than a file it reads is first reported in practice.

## Options Considered

### Rename rule, strict readers, merged-result check and kernel migrations, no integers (chosen for now)

**Advantages**

- Nothing in a file is raised by a request, so two branches cannot collide on it.
- Shape is told from the keys alone, so migrations are driven by the file and safe to repeat.
- The stray file merged cleanly from another branch is caught before it reaches the default branch.

**Disadvantages**

- A reader older than a file gives a message about unknown keys, not "this file is newer than you".
- Every shape change costs a new key name, never a quiet change of meaning.

### A schema version per document kind, stated in each document and changed only by migrating it (chosen for documents)

**Advantages**

- A reader, a migration step and a person see from the file alone which schema it was written to, even after the kind's schema has changed.
- A document behind its kind is found by lint and names the migrate command; nothing is lost when a kind changes.
- A release changes one number in a kind's definition, never every document, so history is not rewritten in sweeps.

**Disadvantages**

- One more header line in every document.
- Two branches that each change one kind's schema both raise its version; the kind's definition and template conflict, which is where the conflict belongs.

### No version in documents; the shape is told from the keys alone

**Advantages**

- Nothing to state or keep.

**Disadvantages**

- A field whose content changed form, rather than its name, cannot be told apart, so a document's schema is guessed from its keys.

### An integer in every machine-read file, with the same rules

**Advantages**

- Every reader can say which shape a file claims to be in.

**Disadvantages**

- Two branches that each change a shape both raise 1 to 2 and merge without a conflict.
- A second statement of what the keys already show, which can disagree with them.

### An integer only in files that cross between separately released parties

**Advantages**

- A plain message exactly where writer and reader share no pin.
- Few files, each rising on every shape change, with one step file per integer so that two branches adding the same step conflict.

**Disadvantages**

- Still a number raised by a request, in the files where it is kept.
- Not yet ruled.

### No rule against changing a key's meaning in place

**Advantages**

- Fewer key names over time.

**Disadvantages**

- Shape alone misread every file whose key had changed meaning, so migrations would need a number to know what they read.

## Consequences

- `engine-migrate` (`task migrate`) runs the chain; `--check` reports without changing anything. Its first step removes `declaration_version` from a document-kind declaration.
- Every kind the kernel declares is at `document_schema_version: 1`; its steps `record-kinds-with-record-schema-version` and `records-with-record-schema-version` stamp declarations and documents written before versions existed at 1, and the kernel's own documents are stamped so. A sealed record is stamped only before a fresh history starts (`decision:2026-11-27-drafts-warn-at-merge-and-no-migration-edits-sealed-records`).
- `engine-lint` reports a file still in an older shape (`SHAPE_CURRENT`), and the document-kind declaration's reader refuses unknown keys naming the migrate command.
- The standard modules work drops the integers its manifests, selection and lock carry, with a migration step each.
- The pin-update tool, when built, runs `engine-migrate` in the pin move's Change (`backlog:kernel-pin-update`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
