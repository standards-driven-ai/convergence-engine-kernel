---
decision_uuid: b11ead33-0643-4957-91a0-a56eea34905f
decision_slug: 2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance
title: "Until a repository's first release tag, the document tools carry out the foundation-work allowance"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [decision-records, change-control]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: 559cbc59-43c8-447a-92b3-f8fe5d4b7981, document_title: "Until release, foundation work may edit Decisions and kept evidence to match changed structure and names"}
---

# Until a repository's first release tag, the document tools carry out the foundation-work allowance

## Challenge Statement

The foundation-work allowance lets a session edit a merged Decision in place, to bring its structure and names up to date, until the first release (`decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence`). The document tools' `--foundation-work` carries that edit out when a Decision is retitled or reslugged, and its rules were written into the Decision on retitling, which states a standing rule that holds after the release as well. The tools told the first release by the installed kernel's version, 0.x.x: a signal about the kernel package, read in every repository, where the allowance concerns the documents each repository holds.

## Decision

1. **A repository is before its first release while it holds no release tag**: no tag in the release-tag form, `{released_slug}-v{MAJOR.MINOR.PATCH}` (`guideline:versioning` § Release Tags), so any release tag ends the allowance there, whatever it released. The tools fail closed: where git cannot list the tags, the allowance is refused.
2. **Under the allowance, `engine-document retitle --foundation-work` retitles a sealed Decision that has merged in place**, rewriting the copies of a title that sealed Decisions hold with the rest; a sealed record of any other kind keeps its copies.
3. **Under the allowance, `--foundation-work` reslugs a merged document**, a sealed Decision included, rewriting every citation of it the repository holds, sealed Decisions' among them. It refuses where a sealed record it may not edit, such as a merged Change, cites the slug, and says that other repositories citing the old slug change it at their own pin move.
4. **Once the repository holds a release tag, `--foundation-work` is refused**, and the flag is removed when every repository has released.

## Rationale

The allowance exists so the documents that ship carry one structure and the names that ship; the tool doing the edit a session may already make by hand keeps a renamed Decision's copies exact rather than leaving them to drift. Its rules are an exception that ends, so they live apart from the retitling rule that stands, which names this Decision for the exception. A release is something each repository does, marked by its own tag, so the tag answers the question for the repository whose documents are edited, where the kernel's version answered it for the kernel alone; and reading tags needs nothing installed.

**When to revisit:** at each repository's first release tag, when the allowance ends there; or if the release-tag form changes.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- The retitling Decision states the standing rule only, and names this Decision for the exception.
- `kernel_data.before_first_release` and `is_pre_release` give way to `releases.before_first_release`, which reads the repository's tags.
- A repository's first release tag, a standard module's included, ends the allowance in that repository; a tag in another form does not.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
