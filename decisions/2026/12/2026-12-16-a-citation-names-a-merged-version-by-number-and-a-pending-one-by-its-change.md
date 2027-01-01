---
decision_uuid: 9867779f-ed75-4379-9b3a-ad0267db1940
decision_slug: 2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change
title: "A citation names a merged version by its number, and a pending one by the end of its Change's UUID"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-16
concerns: [change-control, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z", corrected_in: [bced71adb972646ab714b5a409f2d737f8f7386b, bbf50ad55cd84eaa40e236babc38054845981a68]}
revises:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release", section: Decision}
cites_guidelines:
  - {document_kind: guideline, document_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, document_title: "Versioning"}
---

# A citation names a merged version by its number, and a pending one by the end of its Change's UUID

## Challenge Statement

A citation of a living document names the version it read (`guideline:versioning` § Citations). Until now it did so by a read point: the merged commit it was read at (`read_at_commit`), or the Change of the same request that changed the document (`read_after_change_uuid`). Neither shows a reader where the version stands. A 40-character hash says nothing about which of two citations is newer, and costs about 20 to 25 tokens each time a session reads it (an estimate, not measured). `decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages` kept numbers out of files: a number was worked out for display and never stored.

Work in several repositories now cites documents whose Changes have not merged yet: a Change in one pull request cites another pull request's version, in its own repository or another one. A number cannot name such a version, because the number a Change gives a document is fixed only when it merges, and two open pull requests against the same version would both predict the same number. `read_after_change_uuid` named only a Change of the same request, so a citation across requests had no form. No document used it.

Three forms were weighed, from a survey of how other systems cite versions that are not final yet (surveyed 2026-12-16 across RFC 7322 and the IETF's publication process, Changesets, Gerrit Change-Ids, Jujutsu, Alembic and Wikipedia's permanent links; the pages, each read again 2027-01-01: "RFC Style Guide", RFC 7322, RFC Editor, https://www.rfc-editor.org/rfc/rfc7322, § 4.8.6.4; "changesets", Changesets project, https://github.com/changesets/changesets; "Change-Ids", Gerrit Code Review, https://gerrit-review.googlesource.com/Documentation/user-changeid.html; "Glossary", Jujutsu, https://docs.jj-vcs.dev/latest/glossary/, § Change ID; "Tutorial", Alembic, https://alembic.sqlalchemy.org/en/latest/tutorial.html, § Create a Migration Script; "Help:Permanent link", Wikipedia, https://en.wikipedia.org/wiki/Help:Permanent_link). None solves exactly this, and the IETF prevents a dangling citation by blocking publication (the RFC Editor Queue holds a document under "Reference Not Received" while a normative reference it cites is not yet in the queue: RFC Editor Queue, RFC Editor, https://queue.rfc-editor.org/about/, read 2027-01-01), which is the dependency chain this work avoids.

## Decision

1. **A citation names the version it read in `version`.** A merged version is `v{n}`, the document's number (`guideline:versioning` § A Document's Number). Each `v{n}` names exactly one state, the n-th version: the n-th commit on the default branch's first-parent line that changed the document's text (`decision:2026-12-31-a-documents-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land`). This revises the earlier rule that numbers are never stored: a citation's version is the one number written into a file, and nothing else is.
2. **A version whose Change has not merged is `v{base}+{tag}`.** The tag is the end of the Change's UUID: a version 7 UUID begins with a timestamp, so its random end tells Changes apart. It is six characters at least, and longer where another Change covering the same document ends the same, as git lengthens an abbreviated hash. The base is the number the Change was written against. It is a hint only: tools resolve a pending version by its tag alone. `engine-versions cite` prints the form to write.
3. **A tag names one Change among those covering the cited document.** Lint refuses a tag that names several, and a number the document never had (`CITATION_VERSION`). It reports a pending version while its Change is open, and once the Change has merged (`CITATION_PENDING`, a warning). It refuses one whose Change is nowhere, here or merged: a Change abandoned, or one not merged when the citing document merged (`CITATION_UNRESOLVED`).
4. **Once the Change merges, a tool writes the number**: `engine-versions number-citations` replaces each pending version with `v{n}`. The Change that carries the rewrite covers each citing document as `migrated`, so the rewrite makes a version of it but no citation of it out of date. Running it automatically is a setting, off by default; until unified settings land it is `engine-migrate --number-pending-citations`.
5. **Same-repository dependencies are bundled** into one pull request where they can be. A citation across requests cites the Change.
6. **No version needs a Change to be cited.** A document's first landing on the default branch is `v1`, and a state made before Change records existed is a version with no Change. Nothing in the form assumes every version has a Change.
7. **A read-at commit is retired** (`read_at_commit`), on a citation and on a result: lint refuses it (`READ_AT_COMMIT`), and `engine-migrate` rewrites each one as the version it named, leaving any it cannot tell for a person to settle. `read_after_change_uuid` is retired too: no document used it, and the pending form replaces it.

The rules a session follows are in `guideline:versioning` § Citations. This revises `decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages` § Decision, where a citation was the document plus the commit it was read at and no number was stored.

## Rationale

Readers rank two things highest: a citation that costs few tokens, and one that shows where a version stands at a glance. A number does both for every merged version, which is nearly every citation a reader meets. The pending form keeps the same `v` grammar and adds a short tag only while the version is really unsettled. So the suffix is information, not noise, and it goes away on its own once the Change merges.

The price is the rewrite. Each pending citation needs a commit once its Change merges, in every repository that cites it, and so more requests. What that costs is not yet known; it should be measured once the rewrite runs. Batching the rewrite into the next migration, which the setting allows, keeps that to the requests a repository already makes. If the rewrite proves hard in practice (it fails to run, or the extra requests cost too much), the fallback is option 3, short Change tags with no numbers, which never rewrites.

Collisions differ between the two. In option 1 a tag lives only until its Change merges and the tool replaces it, so a collision is transient. Lint finds one when a new Change covering the document ends like an existing tag, and the fix is to lengthen the tag. In option 3 a tag is permanent, so a collision must be prevented when the Change is created, because a citation written short cannot later be told apart from the newcomer. Scoping tags to the Changes covering one document makes collisions rare in both: with six hex characters (24 bits) and a hundred Changes covering a document, the chance of any two sharing a tag is about 3 in 10,000 (birthday bound, k² / 2²⁵).

**When to revisit:** when the rewrite fails in practice or its requests cost more than the readability is worth (fall back to option 3); when reads go through a resolving tool so routinely that raw files are rarely read (option 2 becomes cheap); or when a document is cited across repositories often enough that the rewrite runs in many of them per merge.

## Options Considered

### 1. Numbers stored; pending versions as `v{base}+{tag}`, rewritten to `v{n}` after merge (chosen)

**Advantages**

- About 2 tokens per merged citation and about 6 to 8 per pending one (estimates); pending citations are few and short-lived.
- Progression at a glance: `v3` and `v5` say which is newer, in raw files, diffs and `grep`, with no tool.
- The suffix appears only while the version is unmerged, which is real information for the reader.
- Parallel pull requests never wait on merge order: the tag alone names the version, and the base is only a hint.
- Versions made before Change records keep their numbers, with nothing invented.
- A collision is transient, found by lint, and fixed by lengthening one tag.

**Disadvantages**

- A tool must rewrite each pending citation after merge, in every repository that cites it: extra commits and requests, at a cost to be measured once it runs.
- The rewrite must not make a citation of the citing document out of date; it is `migrated`, which makes a version of it (`decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text`).
- The base can go stale when another pull request merges first, so it must be read as a hint.

### 2. A Change reference stored always; every tool renders `v{n}`

**Advantages**

- No ordering and no rewriting.
- One form in storage.

**Disadvantages**

- About 20 to 25 tokens stored, or 4 to 6 with short tags; about 2 only when read through a resolving tool.
- Agents, diffs and `grep` read raw files, where the long form shows no progression: it moves the inconsistency from "number or UUID" to "rendered or raw".
- Every version made before Change records needs an invented identifier or a fallback to a commit hash.

### 3. Short Change tags only, no numbers in citations (the fallback)

**Advantages**

- About 4 to 6 tokens, always.
- No ordering, no rewriting, no rendering: no extra commits or requests after merge.

**Disadvantages**

- No progression unless a tool is asked.
- A tag is permanent, so a collision must be prevented when the Change is created, never repaired later.
- Versions made before Change records need invented tags.

## Consequences

Citations get shorter and readable, and a citation across requests has a form. Each repository that cites an unmerged Change carries a pending warning until the rewrite runs, and a citation to an abandoned Change blocks the default branch's lint, which is the backstop the survey found necessary without blocking merges. The setting moves into unified settings when they land. `read_after_change_uuid` is removed from the reference object.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
