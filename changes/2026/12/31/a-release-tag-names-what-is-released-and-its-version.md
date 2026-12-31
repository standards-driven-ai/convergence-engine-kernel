---
change_uuid: 01a2cc69-5fcf-7561-8851-1a60c3309c2c
change_slug: a-release-tag-names-what-is-released-and-its-version
title: "A release tag names what is released and its version, and only such a tag ends the time before a first release"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 6777f180-6749-4e44-9290-3dd3dd83cfa1, effect: added}, {document_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v4+509997}
  - {document_kind: guideline, document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, document_title: "Sourcing and Citation", section: "Citation Form", version: v3+509997}
---

# A release tag names what is released and its version, and only such a tag ends the time before a first release

## Change

Adds the draft Decision `decision:2026-12-31-a-release-tag-is-the-released-slug-and-its-version` and the section it backs, `guideline:versioning` § Release Tags: a release tag is `{released_slug}-{MAJOR.MINOR.PATCH}`, with no `v` prefix, pre-release suffix or build metadata, annotated, and never moved; a standard module's release tag is this form; and a repository is before its first release while it holds no tag in it. It builds the form:

- **One definition.** `releases.RELEASE_TAG_PATTERN` holds the form, its groups `released_slug` and `version`; the module tools' own pattern in `modules.manifest` gives way to it, and `release_version` reads a standard module's tag through it unchanged.
- **The signal.** `releases.before_first_release` counts only tags in the form, so a tag in another form no longer ends the foundation-work allowance; it still fails closed, as released, when git cannot list the tags.

Tests (`tests/test_releases.py`, moved from `tests/test_retitle.py` and extended): the form's slugs and versions, a slug ending in a number included; a `v` prefix, a bare version, a short or zero-led version, a pre-release suffix, build metadata, capitals, an underscore and a plain label are each refused; a repository with no tag, or with tags none of which is in the form, is before its first release; a tag in the form, a repository's own or a standard module's, lightweight or annotated, ends it; and a directory git cannot read fails closed.

## Rationale

The request ruled that the before-first-release signal stays any release tag, and that a standard release-tag form be defined. Defining it once lets the signal tell a release from a label tag, where it counted every tag, and leaves the module tools' tags valid unchanged. Writing Documents § Decisions was applied: the options weighed, with the reasons for each. Sourcing and Citation § Citation Form was applied to Semantic Versioning 2.0.0 and git's tag documentation, each with its URL, the part relied on and the day read.

## Consequences

- A repository's own release is tagged with its slug, as `convergence-engine-kernel-0.1.0`; a `v1.0.0` tag is not a release.
- The standards repository's module release tags are release tags of this form, so its first one ends the foundation-work allowance there.
- A bundle's tag form stays open, in `backlog:curated-compositions-of-standard-modules`.
