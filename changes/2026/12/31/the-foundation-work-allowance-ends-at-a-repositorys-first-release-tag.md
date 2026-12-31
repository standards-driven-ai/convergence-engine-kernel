---
change_uuid: 01a2cb70-d4ce-707c-8494-fabc20d7cb19
change_slug: the-foundation-work-allowance-ends-at-a-repositorys-first-release-tag
title: "The foundation-work allowance ends at a repository's first release tag, in its own Decision"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: b11ead33-0643-4957-91a0-a56eea34905f, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
---

# The foundation-work allowance ends at a repository's first release tag, in its own Decision

## Change

Adds the draft Decision `decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance`, which states the record tools' foundation-work rules apart from the retitling Decision, and builds its signal:

- **The signal.** `convergence_engine_kernel.releases.before_first_release(root)` says a repository is before its first release while `git tag --list` gives nothing, and fails closed, as released, when git cannot list its tags. It replaces `kernel_data.before_first_release` and `is_pre_release`, which read the installed kernel's version for 0.x.x.
- **The tool.** `engine-record retitle --foundation-work` asks it of the repository retitled, refuses once that repository holds a tag, saying the allowance ended at its first release tag, and its help names the new Decision.

Tests: a repository with no tag is before its first release; any tag, a standard module's release tag included, ends it; a directory git cannot read fails closed; and the retitle tests' allowance on and off, through the repository's signal.

## Rationale

The request ruled that the before-first-release signal is the absence of any release tag, replacing the 0.x.x signal, and that the retitling Decision keep its title and leave the allowance to a Decision of its own. Tags are for releases only (`guideline:versioning` § Semver and Releases, 4), so a tag is the release, and it is read in the repository whose records are edited rather than from the kernel package. Writing Records § Decisions was applied: one ruling to a Decision, in the directive form, with its revisit.

## Consequences

- The allowance ends separately in each repository, at its first tag; in the standards repository, a standard module's first release tag ends it.
- The retitling Decision is narrowed to its standing rule by its own Change.
- Nothing reads the kernel's version to decide the allowance any longer.
