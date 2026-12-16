---
decision_uuid: 4d8d9934-2c72-4f5a-a6c9-20214fd34478
decision_slug: 2026-12-15-never-merge-covers-the-default-branch-only
title: "Never merge covers the default branch only"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [change-control]
decision_form: directive
related_records:
  - {record_kind: guideline, record_uuid: caa73328-4f82-42eb-a609-68ee87951f18, record_title: "Repository Routing"}
  - {record_kind: guideline, record_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, record_title: "Session Conduct"}
---

# Never merge covers the default branch only

## Challenge Statement

`guideline:repository-routing` § When and Where to Push told every session "Never merge", without saying into what. Work split across several pull requests is often gathered on an integration branch first and reaches the default branch in one pull request. Read literally, the rule forbade an agent to merge into that integration branch too. That kept every step of such work waiting on the maintainer, though nothing reaches the default branch, and so nothing goes into force, by that merge.

## Decision

1. **"Never merge" covers the default branch only.** An agent does not merge into a repository's default branch unless the maintainer directs it, for each merge, for now.
2. **An agent may merge into an integration branch:** a branch that gathers work for one later pull request into the default branch. That pull request still waits for the maintainer.
3. **Every merge an agent makes deletes the merged branch in the same command** (`decision:2026-12-15-an-agent-that-merges-a-pull-request-deletes-its-branch-in-the-same-command`).

Configurable auto-merge into the default branch is left to the steward engine to build: `{record_kind: backlog_item, record_uuid: e68d6b76-43a4-4bf2-b6ba-a310686d805e, record_title: "Auto-merge to a default branch as a configurable option"}` in `steward-convergence-engine`, not yet merged, so cited by identity alone.

The rule: `guideline:repository-routing` § When and Where to Push; `guideline:session-conduct` § Merging. The scaffold's `CLAUDE.md` carries it to new engines.

## Rationale

The default branch is where records come into force and what other repositories pin, so a merge there is the step a person must control. An integration branch is still work in progress: merging into it changes nothing anyone relies on, and the pull request from it to the default branch is reviewed as a whole. Keeping the maintainer on the one merge that matters keeps control where it counts without holding every intermediate step.

**When to revisit:** when the steward offers configurable auto-merge; or when an integration-branch merge is found to have hidden a change from review.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:repository-routing` § When and Where to Push and `guideline:session-conduct` § Merging say "the default branch".
- The scaffold's `CLAUDE.md` template says the same, so new engines carry it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
