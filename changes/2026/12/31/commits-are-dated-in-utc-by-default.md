---
change_uuid: 01a2cb5d-6faf-760e-bed8-5691b6e6afdf
change_slug: commits-are-dated-in-utc-by-default
title: "Commits are dated in UTC by default: agents' harness settings set it, a group may name its zone, and the commit hook refuses another"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 424482e2-51fd-42a4-b7fe-30ed87952d77, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Commits are dated in UTC by default: agents' harness settings set it, a group may name its zone, and the commit hook refuses another

## Change

Adds the draft Decision `decision:2026-12-31-commits-are-dated-in-utc-unless-a-group-names-its-zone` and builds it:

- **The zone.** `convergence_engine_kernel.commit_timezone` gives the zone commits are dated in: UTC in an official repository, and in a workspace its group's `other.commit_timezone`. It reads the author and committer dates git will write on the commit being made (`git var`), and names each whose offset is not the zone's at its moment, daylight saving included.
- **The hook.** `engine-lint commit-timezone` refuses such a commit, says how to make it again (`TZ={zone} git commit …`, `--reset-author` for an amend, `--reset-author-date` for a rebase) and ends with the friction-disclosure notice. The kernel's pre-commit hook and the engine repository template's run it.
- **The harness.** `engine-harness install` writes `env.TZ`, set to that zone, in Claude Code's `.claude/settings.json`, owning that one entry and keeping every other; the kernel's own settings file carries it.
- **An open value.** The group configuration reader accepts an option whose Values cell names an open kind, today an IANA time zone name, beside the values it lists; setup and the file check take any value of that kind.

Tests: the zone's offset at a moment across daylight saving; each mismatching date named, a kept author date included; the refusal's fix and notice; an official repository's UTC and a workspace's group setting; `git var` giving the dates set; the subcommand passing and refusing; the settings file's `env` by default, with a group's zone and with other variables kept, and one of another shape refused; and an open kind's values accepted and refused, in the parser, the file check and setup.

## Rationale

The request ruled UTC commits the engines' default: rendered harness settings set `TZ=UTC` for agents, a group-managed setting names the commit zone, the commit hook refuses a commit whose offsets do not match it and says how to fix that, and the friction-disclosure notice is applied. Official repositories stay in UTC whatever a group sets, as an official repository already reads no group's setting for what it stores. Group-managed settings are kept in `group-configuration.yaml` on this branch; they move with the rest when this pull request takes the setting classes. The Decision follows `guideline:writing-documents` § Decisions, recording a directive, and cites a test of git where its documentation is silent.

## Consequences

- An agent in Claude Code commits in the zone without being told; elsewhere, the hook refuses and names the fix.
- OpenCode's configuration page names no key that sets its shell's environment (opencode.ai, "Config", https://opencode.ai/docs/config/, read 2026-12-31), so there the hook alone holds the rule.
- Git's documentation names none of the kernel's hooks (pre-commit, commit-msg, pre-push) for a rebase (githooks, Git project, https://git-scm.com/docs/githooks, § pre-commit, § commit-msg and § pre-push, git 2.98.0, read 2027-01-01), so a session rebasing sets `TZ` and `--reset-author-date` itself.
