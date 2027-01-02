---
decision_uuid: 7a30c6b1-f46f-4c8d-a34c-8a4416a774df
decision_slug: 2027-01-02-a-session-never-bypasses-a-repositorys-hooks
title: "A session never bypasses a repository's hooks"
record_schema_version: 1
scope: repository
decided_on: 2027-01-02
concerns: [change-control, guardrails]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T03:13:07.424000Z"}
related_records:
  - {record_kind: guideline, record_uuid: caa73328-4f82-42eb-a609-68ee87951f18, record_title: "Repository Routing"}
  - {record_kind: decision, record_uuid: 0e5325ca-88de-419e-8e63-8e2b45121dc3, record_title: "The pre-commit and pre-push hooks refuse a forbidden string a commit or a push adds"}
---

# A session never bypasses a repository's hooks

## Challenge Statement

The kernel and every engine install git hooks that check a commit before it is made and a push before it leaves the machine: lint, the type and style checks, the tests, and the refusal of a forbidden string (`decision:2026-12-16-the-hooks-refuse-a-forbidden-string-a-commit-or-push-adds`). git lets a session skip them, and no record said a session must not. A hook skipped once lets through exactly what it exists to stop, and the forbidden-string refusal has no other line of defence before the push.

## Decision

1. **A session never bypasses a repository's git hooks.** It never commits or pushes with `--no-verify` (`-n` for a commit), never points `core.hooksPath` elsewhere or empties it, and never removes, disables or edits a hook to get past it.
2. **A hook that refuses is answered by fixing what it names.** Where the session cannot fix it, it stops and reports the refusal to whoever asked for the work, never working around it.

The rule: `guideline:repository-routing` § When and Where to Push.

## Rationale

The hooks are the checks that run on every commit and push whoever makes them, so they hold only if no session can opt out. `git commit --no-verify` skips the pre-commit and commit-msg hooks, and `git push --no-verify` skips the pre-push hook (`git help commit` and `git help push`, git 2.39.5). A hook that is wrong is changed by a reviewed change to the hook, not skipped by the session it stops.

**When to revisit:** when a hook must be skipped for a reason no fix can meet, such as a repository's first commit before its hooks are installed; that case would be named here.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:repository-routing` § When and Where to Push states the rule.
- A session that meets a refusing hook it cannot satisfy reports it, so the hook or the rule it enforces can be changed where it is owned.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
