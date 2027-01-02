---
decision_uuid: 424482e2-51fd-42a4-b7fe-30ed87952d77
decision_slug: 2026-12-31-commits-are-dated-in-utc-unless-a-group-names-its-zone
title: "Commits are dated in UTC unless a group names its zone, and the commit hook refuses a date in another"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [change-control, privacy]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-31, stated_at: "2026-12-31T23:11:01Z", corrected_in: [bced71adb972646ab714b5a409f2d737f8f7386b, bbf50ad55cd84eaa40e236babc38054845981a68]}
---

# Commits are dated in UTC unless a group names its zone, and the commit hook refuses a date in another

## Challenge Statement

Git stores each commit's author and committer dates as a moment and "a positive or negative offset from UTC" (git-scm.com, "git-commit" § Date Formats, Git internal format, https://git-scm.com/docs/git-commit#_date_formats, read 2026-12-31). The page does not say where the offset comes from; tested on 2026-12-31 with git 2.39.5, a commit made with `TZ=America/New_York` was dated `-0500` and one made with `TZ=UTC` `+0000`, and in a pre-commit or commit-msg hook `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT` printed the dates and offsets the commit then took, an amended commit's kept author date included. An agent's shell takes the machine's local zone, so commits across the engines carried local offsets until each session was told to set `TZ=UTC` by hand. A local offset says where a committer is, which no official repository should publish, and a history whose commits carry several offsets reads in several zones. The instruction was in briefs alone, so a session that missed it, or a rebase made without it, wrote local dates.

## Decision

1. **Commits are dated in UTC by default.** A group-managed setting, `other.commit_timezone` in `group-configuration.yaml`, names another zone for a group that wants one; an official repository's commits are always dated in UTC, whatever a group sets.
2. **The kernel's rendered harness settings set `TZ` to that zone for agents**: in Claude Code, the `env` block of the project's committed `.claude/settings.json`.
3. **The commit hook refuses a commit whose author or committer offset is not the zone's at that moment**, says how to make the commit again, and ends with the friction-disclosure notice.
4. The rule a session follows is `guideline:changes-and-commits` § Commit Dates.

## Rationale

The offset is personal data an agent writes without meaning to, and the default that keeps it out must hold without anyone remembering it: the harness setting makes agents' commits right by default, and the hook catches any commit the setting did not reach, such as one made from a person's own terminal or in a harness with no such setting. Official repositories are shared by every group, so no one group's zone governs their history. A group's own workspace is its own, so the group may choose a zone, knowingly, through the notice.

**When to revisit:** if a harness the kernel supports gains a project setting for its shell's environment, which the installer should then write; or if commits made outside hooks, by a rebase or a host's merge button, are found carrying local offsets, which would call for a check over a range.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `registry:configuration-keys` gains `other.commit_timezone`, `UTC` or any IANA time zone name, with its friction and risk; the group configuration reader accepts an option whose values are a named open kind.
- `engine-harness install` writes `env.TZ` in `.claude/settings.json`; OpenCode's configuration has no key that sets its shell's environment (opencode.ai, "Config", https://opencode.ai/docs/config/, read 2026-12-31), so there the hook alone holds the rule.
- Every repository's pre-commit hook runs `engine-lint commit-timezone`; a rebase, for which git's documentation names none of the kernel's hooks (pre-commit, commit-msg, pre-push) (githooks, Git project, https://git-scm.com/docs/githooks, § pre-commit, § commit-msg and § pre-push, git 2.98.0, read 2027-01-01), is made with `TZ` set and `--reset-author-date`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
