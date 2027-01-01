---
decision_uuid: d97ccb4a-54d5-48a6-b1ca-ee518ad666a1
decision_slug: 2026-12-31-a-migrating-commit-may-reshape-other-open-changes-records-as-the-migration-writes-them
title: "A migrating commit may reshape other open Changes' records as the migration writes them"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z", corrected_in: [70cdb5930908dc18830be8b18d5939f516351ac1]}
revises:
  - {document_kind: decision, document_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, document_title: "Each commit names its one Change by trailer, chosen by a fixed rule", section: Decision}
cites_decisions:
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint"}
---

# A migrating commit may reshape other open Changes' records as the migration writes them

## Challenge Statement

A commit names one Change, and a commit naming one Change may not change another open Change's own record (`decision:2026-12-15-each-commit-names-its-one-change-by-trailer`). A shape change that reaches every document therefore reaches the records of the other open Changes too. Those reshapes had to be committed one record a commit, each under its own Change, and every commit before the last held records in the old shape and failed lint on its own tree. On a kernel branch, such runs made 56 of the 72 commits that failed. A pull request in which every commit passes the hook is wanted, so a fault can be found along the pull request's own commits.

## Decision

1. **A migrating commit may reshape other open Changes' records.** A commit whose Change declares a document `migrated` in `covers_documents` may also change other open Changes' own records. Each such record may change only as the migration chain writes it from the record's text in the commit's parent, and in its citations of what the same commit renames (point 2). Nothing else about the record may change.
2. **Citations of what the commit renames.** A reshape may also rewrite the record's citations of documents and headings the same commit renames to their new names. The renames come from the commit alone. A document is renamed where a path the commit removes and a path it adds hold the same UUID: its citation `{kind}:{former slug}` becomes `{kind}:{new slug}`. A heading is renamed where a document the commit changes holds another heading in its place in the commit than in the parent: its citation `§ {former}`, or a reference's `section` naming it, becomes the new heading. Every difference left after the migration must be such a citation.
3. **Only the records themselves.** The exception never reaches a document another Change covers. That document is still claimed by its Change, as before.
4. **The hook and the range checks agree.** The `commit-msg` hook leaves such records out when it chooses the commit's Change. `CHANGE_COMMIT_TRAILED` runs the chain over each record's text in the parent, reads the commit's renames, and reports a commit whose change goes beyond it, or whose Change migrates nothing. A reshaped record is not listed in the reshaping Change's `covers_documents`, since the version index counts no Change record as a touched document.

## Rationale

The rule of one Change a commit exists so every change is credited to the Change that chose it. A migration's rewrite of another Change's record is no one's choice. It is what the chain writes, and it can be recomputed from the record's earlier text. Checking that it is exactly that keeps the rule's purpose, and lets a shape change land in one commit whose tree passes.

A rename's rewrite of the citations in another Change's record is no one's choice either. Lint refuses a citation of a former name (`REF_FORMER_NAME`), so the record must follow the rename in the same commit. The new name follows from the commit's own renames, so the rewrite too is recomputed exactly.

The narrower alternatives each leave a failing tree. Reordering cannot help: before the migrating commit the kernel reads the old shape, and after it the new one. Committing each record first in the new shape fails the old kernel's lint.

**When to revisit:** when a commit needs to change another Change's record in a way neither a migration step nor the commit's own renames write.

## Options Considered

### A migrating commit may reshape other open Changes' records, checked against the chain (chosen)

**Advantages**

- Every commit of a shape change passes the hook on its own tree.
- The reshape is checked exactly: the range check recomputes it from the parent's text.

**Disadvantages**

- A second path in the rule of which Change a commit belongs to, and a check that runs the migration chain over records in the range.

### Let the migration step rewrite citations in document bodies

**Advantages**

- The exception would stay as narrow as the migration chain.

**Disadvantages**

- The step changes document headers and leaves bodies as written. Engines would get rewrites of body text written at the time when they next move their pin.

### Keep one record a commit

**Advantages**

- No exception to the rule.

**Disadvantages**

- Every commit of the run before the last fails lint on its own tree, so a fault cannot be found along the pull request's commits.

### List each reshaped record in the migrating Change's `covers_documents`

**Advantages**

- The hook's existing rule would accept the commit unchanged, since the migrating Change would claim the records.

**Disadvantages**

- The version index counts no Change record as a touched document, so each entry would be reported as a declaration no commit touched.

## Consequences

- `guideline:changes-and-commits` § Which Change a Commit Belongs To states the exception, § The Checks extends `CHANGE_COMMIT_TRAILED`, and § Commits That Fail Lint on Their Own Tree no longer counts a shape change as a cause.
- The backlog item that recorded this exception is retired.
- A pin move's `engine-migrate` is committed whole, with the other open Changes' records in it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
