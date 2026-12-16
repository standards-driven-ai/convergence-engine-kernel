---
decision_uuid: da097983-fd37-4d60-9be3-18ca5ee9012d
decision_slug: 2026-12-15-an-agent-that-merges-a-pull-request-deletes-its-branch-in-the-same-command
title: "An agent that merges a pull request deletes its branch in the same command, in every engine"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [change-control, session-conduct]
decision_form: directive
related_records:
  - {record_kind: guideline, record_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, record_title: "Session Conduct"}
---

# An agent that merges a pull request deletes its branch in the same command, in every engine

## Challenge Statement

When an agent merges a pull request and deletes its branch in a separate step, the second step can be forgotten or cut short. Merged branches then pile up on the remote, where they are mistaken for live work and invite commits that will never merge. The steward engine made this rule for itself (`{record_kind: decision, record_uuid: 88317a4a-07be-4db3-aef2-84cc84bbab28, record_title: "An agent that merges a pull request deletes its branch in the same command"}` in `steward-convergence-engine`, not yet merged, so cited by identity alone), and named the kernel as its home once the rule was wanted in every engine. Every engine meets the same failure, so the rule belongs in the kernel, which every engine runs on.

## Decision

1. **An agent that merges a pull request deletes its branch in the same command**, in every repository that runs on the kernel: `gh pr merge N --merge --delete-branch`, with `--squash` or `--rebase` in place of `--merge` where the repository uses that method.
2. **This rule says how an agent merges, not when it may.** When it may: `decision:2026-12-15-never-merge-covers-the-default-branch-only`.

The rule: `guideline:session-conduct` § Merging. The scaffold's `CLAUDE.md` carries it to new engines.

## Rationale

Doing both in one command leaves no moment in which the branch is merged but still present. The steward's Decision gives the reasons and reads `gh pr merge --help` for the flags; this Decision extends the rule to every engine and does not reweigh it.

**When to revisit:** when a repository needs a merged branch kept, such as one a release is cut from; or when the steward's Decision is revised.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:session-conduct` § Merging states the rule, and the scaffold's `CLAUDE.md` template says it beside "Never merge: the maintainer merges".
- The steward's own rule can cite this one once both are merged.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
