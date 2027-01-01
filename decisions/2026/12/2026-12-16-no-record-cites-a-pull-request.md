---
decision_uuid: 03e14bfb-2f58-48d1-a694-7cc710f45e84
decision_slug: 2026-12-16-no-record-cites-a-pull-request
title: "No record cites a pull request, and a record not yet merged is cited by identity alone"
record_schema_version: 1
scope: repository
decided_on: 2026-12-16
concerns: [sourcing, decision-records]
decision_form: directive
revises:
  - {record_kind: decision, record_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, record_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release", section: Decision}
related_records:
  - {record_kind: pattern, record_uuid: 6ef58f89-2e4c-42b6-9b8d-21fe91e359e8, record_title: "A Citation"}
  - {record_kind: guideline, record_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, record_title: "Versioning"}
---

# No record cites a pull request, and a record not yet merged is cited by identity alone

## Challenge Statement

Records had begun to cite pull requests: a backlog item pointed at another engine's pull request, by its number and a branch commit, for a guideline that pull request adds, and two Decisions named another engine's record by the pull request that adds it. A pull request is not a record. It is a place where changes to records are proposed and discussed, on a hosting service the kernel does not own, and its number means nothing outside that service. The records it changes already have an identity of their own. A citation through the pull request sends the reader to a page of comments and diffs to find the record, ties the record's meaning to one vendor's numbering, and goes stale or misleading once the pull request is merged, closed or replaced. `pattern:citation-form` gave the forms a citation takes but did not say a pull request is none of them, and nothing checked it.

Citing a record that is not yet merged raised a second question. `guideline:versioning` § Citations cites a record by its UUID and a merged commit it was read at, or, for a record changed in the same request, by that request's Change. A record on another repository's unmerged branch has neither: its branch commits may never reach the default branch. How such a version is cited is not yet decided.

## Decision

1. **No record cites a pull request.** A pull or merge request, by its URL, its number or `owner/repository#number`, is never a citation. A record cites the records the pull request changes, directly, in the forms of `pattern:citation-form` § Shape. A sentence about pull requests in general names none and is not a citation.
2. **`engine-lint` refuses one** (`PULL_REQUEST_CITATION`, blocking), in every record the change under review adds or edits, and in every record when lint checks the whole repository. A ratified sealed record is never checked, since it can never be edited to remove one; a sealed record is checked until it is ratified.
3. **A record not yet merged is cited by identity alone**, for now: its reference object, with no read-at commit and no version. This holds until the form for citing an unmerged version is decided; a record changed in the same request keeps the form `guideline:versioning` § Citations, 4 gives it.

The rules: `pattern:citation-form` § Shape; `guideline:versioning` § Citations, 8.

## Rationale

The perspective that decided it is that a citation names what a statement rests on, and what a statement about the framework rests on is a record. A pull request only carries records toward the default branch. Citing the record keeps the citation valid whatever becomes of the pull request, and keeps the vendor's numbering out of the records, as every other part of the record header already does. Checking what the change adds or edits follows the title check's precedent. Leaving ratified sealed records out follows from their being sealed: refusing one would leave a finding nobody may fix, and an unratified one is refused before the mark is written. Citing an unmerged record by identity alone says no more than is known: the record and its UUID exist, while which of its versions will reach the default branch does not yet.

**When to revisit:** when the form for citing an unmerged version is decided, which replaces item 3; or if a kind of record is found whose only owning source is a pull request's own text, such as a ruling given only in a pull request comment, which `pattern:citation-form` § A member's statement already says to record before it is cited.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `pattern:citation-form` § Shape says a pull request is never a citation; `guideline:versioning` § Citations, 8 gives the interim form for an unmerged record.
- `engine-lint` gains `PULL_REQUEST_CITATION`. It finds a pull request by its URL (`/pull/`, `/pulls/`, `/merge_requests/`), by "pull request" or "merge request" followed by a number, by "PR" followed by a number, and by `owner/repository#number`.
- CI passes lint the pull request's base, so the check covers every record the request changes there too, not only at each commit: the workflow checks out two commits deep and runs `task pre-commit -- --lint-since HEAD^1`, and the pre-commit hook passes that to `engine-lint --since`. Git still runs the hook with no arguments, so a commit is linted since `HEAD`.
- The records of this pull request that cited pull requests now cite the records themselves, by identity alone where those records are not yet merged.
- A sealed Decision merged before this rule that names a pull request, `decision:2026-12-09-a-record-owns-the-files-it-lists-in-a-workspace`, keeps its text: it is ratified and sealed, so lint does not check it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
