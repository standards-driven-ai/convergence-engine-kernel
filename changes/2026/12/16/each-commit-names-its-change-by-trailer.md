---
change_uuid: 01a27cea-dbe7-7324-a5d6-ce704d957424
change_slug: each-commit-names-its-change-by-trailer
title: "Each commit names its one Change by trailer: the hook, the repair and the range checks"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
covers_documents: [{document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, effect: added}, {document_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, effect: added}, {document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, effect: added}, {document_uuid: 5f9f2d1b-4859-42c0-9da2-4dfdb027db2d, effect: added}, {document_uuid: 1bb37259-c1cf-4103-aa27-93796b09cea0, effect: added}, {document_uuid: 708df53b-36c5-486a-bbaf-9c69d9425f5a, effect: added}, {document_uuid: a2f3e875-c2d8-406d-93cb-8121208bebe8, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
conforms_to:
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits", version: v1+957424}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Each commit names its one Change by trailer: the hook, the repair and the range checks

## Change

Every commit names its one Change in a `Change-UUID` trailer, added by the `commit-msg` hook by a fixed rule; `guideline:changes-and-commits`, added here, states the rule, merges, squash merging, the repair and the range checks.

- **No Change needed:** a commit whose every path is a backlog item or a run log needs no trailer, even with a Change selected unless an open Change claims what it touches, and a pull request made only of such commits records no Change. A commit with no Change touching a backlog item is no disagreement for `engine-versions agreement` or `check-changes`.
- **Backlog-only ranges:** the guideline's § Backlog-Only Changes defines a backlog-only range: every path, run logs aside, is a backlog item or the record of a Change covering only backlog items the range changes. Several such Changes keep a range backlog-only; one Change covering any other path does not. One predicate, `convergence_engine_kernel.backlog_only`, gives the answer for a commit's paths and for a range, for the review battery to read too.
- **The repair:** `add-missing-change-trailers` trailers unpushed commits by the same rule and never rewrites pushed ones. It signs a signed commit again with the key git is configured to sign with, and where git cannot sign it is refused and rewrites nothing; an unsigned commit stays unsigned.
- **Squash merging:** where it is allowed, a Change stores its `branch_commits`, its commits as full hashes, oldest first, beside its `changed_paths` (`engine-record write-changed-paths`).
- **Range checks:** `engine-lint commits` checks a range. In a pull request, `CHANGE_RECORDS_IN_COMMITS` reads what a Change declares from its record at the head. `engine-versions check-changes` reads each Change at the head through the same pull-request reading, so neither reports a Change's first draft or an edit to its record before it merges. `CHANGED_PART_BACKED`, built under `change:a-change-shows-the-sections-it-altered`, asks that a part of a standard the range changes be named by a Decision the range adds; its draft Decision is named for § The Checks in `backs_section`.
- **Hooks:** a `pre-push` hook runs the range checks over what a push sends, reading a pushed branch from the default branch as CI does. The kernel and new engines install both hooks and a `commits` workflow.

The guideline's § What a Change Names says a Change names the standards it applied only in `conforms_to`, the records it creates in `covers_records`, and what made it (`change:a-change-names-its-request-and-recording-engine`, `change:a-record-names-what-made-it`). The three draft Decisions it rests on, `backlog:change-and-commit-deferrals` and `backlog:changes-required-in-every-repository` are added. `backlog:four-record-kinds` now says which of its deferred parts are built. The backlog items it adds or changes were raised to schema version 3 by `engine-migrate` (`change:a-record-names-what-made-it`).

The guideline's row for `CHANGED_PART_BACKED` states that a part only corrections changed needs no Decision.

Later in this pull request, the hook stopped crediting a commit to the one Change claiming its paths while another Change is selected in the worktree: it refuses the commit, naming the claiming Change, the trailer and `engine-record select-change`. Before, the claiming Change won silently over the selection whenever every path was claimed. `guideline:changes-and-commits` § Which Change a Commit Belongs To, steps 2 and 4, and the Decision's refusal point say so.

Later still, § Assumption Trailers states how a commit names the Assumptions its files rest on in a `Relies-On-Assumption-UUID` trailer, read from the trailer block alone: only files resting on every Assumption named, never on a merge or a squash, added before a push by `engine-record add-assumption-trailers`; § Squash Merging states that a Change stores `assumption_paths` beside `changed_paths`; § The Checks gains `ASSUMPTION_TRAILER_RESOLVES` and `ASSUMPTION_TRAILER_RELIED_ON` and widens `CHANGE_PATHS_POLICY` and `CHANGE_PATHS_MATCH_SQUASH` to `assumption_paths`. The mechanism is `change:an-assumptions-files-come-from-its-commits-and-it-names-its-gap`; the guideline's `governed_by` names `decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap` in `backs_section` for the three parts (`CHANGED_PART_BACKED`).

Later again, § Assumption Trailers says how a pushed trailer is corrected: a later commit, which may change nothing else, carries `Repairs-Assumption-Path` for a file to add or `Releases-Assumption-Path` for a file to drop, one per file, several commits may carry trailers for one Change or Assumption, and under squash merging `write-changed-paths` folds a Change's own corrections into its `assumption_paths` (`decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap`); § The Checks lists `ASSUMPTION_TRAILER_REPAIR` and the lock's range checks, `ASSUMPTION_LIVE_KEPT`, `ASSUMPTION_OVERTURN_ASKED`, `ASSUMPTION_FILL` and `ASSUMPTION_STANDARDS_GAP` (`decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`).
**Commit dates.** § Commit Dates states that commits are dated in UTC, or a group's own zone in its workspaces, how agents and people commit in it, that the pre-commit hook refuses another offset with the fix and the friction-disclosure notice, and that a rebase, merge or cherry-pick is made with `TZ` set; `decision:2026-12-31-commits-are-dated-in-utc-unless-a-group-names-its-zone` is named for the section in `backs_section`.

## Rationale

The maintainer asked for full support for Change records and commit trailers, signing included, tested enough to switch on in every repository. A repaired commit is signed again rather than left with its signature lost, as the trailer Decision records. The maintainer later ruled that commits of only backlog items and run logs need no Change, and then that a pull request whose only Change covers only backlog items is still backlog-only and that a backlog-only edit raises no version, and later still that a backlog item takes no version whatever else its Change covers; the draft Decision `decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`, added here, carries them all. Where squash merging is on, a Change stores its commits so a squash does not lose them to it.

## Consequences

`changes_required` is on by default, in the kernel too; an engine meets it in the pull request that moves its kernel pin, which installs the hooks and records its first Change (`backlog:changes-required-in-every-repository`). The remaining deferrals are in `backlog:change-and-commit-deferrals`.
