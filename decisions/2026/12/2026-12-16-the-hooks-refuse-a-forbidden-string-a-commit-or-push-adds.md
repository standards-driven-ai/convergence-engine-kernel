---
decision_uuid: 0e5325ca-88de-419e-8e63-8e2b45121dc3
decision_slug: 2026-12-16-the-hooks-refuse-a-forbidden-string-a-commit-or-push-adds
title: "The pre-commit and pre-push hooks refuse a forbidden string a commit or a push adds"
record_schema_version: 1
scope: repository
decided_on: 2026-12-16
concerns: [privacy, guardrails]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
related_records:
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
  - {record_kind: decision, record_uuid: 5099ed48-0527-485c-ac91-165afc1eb69b, record_title: "Private details in supplied material are used for their purpose in session, never stored or published, and kept from the closed-question service"}
  - {record_kind: backlog_item, record_uuid: 6f8adcee-bd6b-4530-baf4-62f524a4183b, record_title: "A privacy check for engine repositories that fails closed"}
---

# The pre-commit and pre-push hooks refuse a forbidden string a commit or a push adds

## Challenge Statement

Forbidden strings, the names that must never appear in a repository, were checked only by the review battery: its review context lists each match for `guardrail:privacy-and-forbidden-names`, and its gates withhold a request carrying one from the closed-question service (`guideline:review-battery` § Selecting Guardrails, § Battery Modes). The battery runs once, when work is ready to merge. A commit is pushed long before: a draft pull request is opened early and pushed as commits land, so a string committed early is public on the branch, and in its history, days before any reviewer reads it. Removing it in a later commit does not remove it from the history already pushed. The list itself is private: most strings live in the git-ignored `.engine-review.local.yaml`, read from the main checkout so one file serves every worktree, and nothing but the battery read it.

## Decision

1. **The pre-commit and pre-push hooks run a mechanical forbidden-string check**, with no model: `engine-review check-forbidden-strings --staged` and `--pushed`, in the kernel's hooks and in those the scaffold writes for every engine.
2. **It reads the strings exactly as the battery does**: the base commit's, then the working tree's configuration's, then the local files of the main checkout and of the worktree.
3. **It checks only what is added**: the staged changes of a commit; every commit of a push that no remote-tracking ref holds, each against its first parent.
4. **A match blocks** and is reported by the string's number and location, never its text; a list or configuration that cannot be read blocks too.

The rule in full: `guideline:review-battery` § Forbidden Strings in the Hooks.

## Rationale

The perspective that decided it is that a forbidden string has done its harm once it leaves the machine, so the check belongs at the last two points the machine controls, the commit and the push, and cannot wait for a review that runs at merge. A check of literal strings needs no judgement, so it runs without a model, in a second or two, on every commit. Reading the strings the battery reads keeps one list and one meaning of "in force": a worktree sees the main checkout's private list, and a change cannot drop a string its base commits. Checking only added lines keeps the hook from refusing a commit for text it did not write, which `backlog:forbidden-strings-in-unchanged-lines` leaves to a later decision. Checking each pushed commit, not only the push's end state, follows from what a push publishes: every commit, including one whose string a later commit removes. Reporting by number keeps the hook's own output, which may be pasted into a session or a log, from disclosing what it guards.

**When to revisit:** if the hook's time on a large commit becomes noticeable; when unchanged lines are scanned (`backlog:forbidden-strings-in-unchanged-lines`); or when the unified settings system holds where a private list lives.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `engine-review` gains `check-forbidden-strings`. The pre-commit hook runs it first; the new pre-push hook runs only it. `task install` already points git at `.githooks`, so both hooks apply once a repository moves its kernel pin and refreshes its scaffold files.
- `forbidden_string_matches` takes the changed files themselves, so the battery and the hook share one matcher.
- In CI, which has no local file and no staged changes, the check runs and passes; the battery and the closed-question gates are unchanged.
- It answers part of `backlog:privacy-check-for-engine-repositories`: a check that holds no terms itself and refuses a commit it cannot check. Its terms still come from a local list, not from a named workspace, and an empty list passes.
- Some battery runs reported no forbidden strings configured. The local-file lookup was checked and is sound: those runs came before the engines' main checkouts held a local file, and later runs in the same repositories count their strings.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
