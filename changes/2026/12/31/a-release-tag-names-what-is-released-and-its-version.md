---
change_uuid: 01a2cc69-5fcf-7561-8851-1a60c3309c2c
change_slug: a-release-tag-names-what-is-released-and-its-version
title: "A release tag names what is released and its version, and only such a tag ends the time before a first release"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 6777f180-6749-4e44-9290-3dd3dd83cfa1, effect: added}, {document_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, effect: altered}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: 07f8b66f-fcf7-4f50-bdff-f74b8adef425, effect: altered}, {document_uuid: b11ead33-0643-4957-91a0-a56eea34905f, effect: altered}, {document_uuid: 95e347b3-c817-430a-8a9a-51bbfd0c1970, effect: altered}, {document_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v4+509997}
  - {document_kind: guideline, document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, document_title: "Sourcing and Citation", section: "Citation Form", version: v3+509997}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A release tag names what is released and its version, and only such a tag ends the time before a first release

## Change

Adds the draft Decision `decision:2026-12-31-a-release-tag-is-the-released-slug-and-its-version` and the section it backs, `guideline:versioning` § Release Tags: a release tag is `{released_slug}-v{MAJOR.MINOR.PATCH}`, whose semantic version is the part after the `v`, with no pre-release suffix or build metadata, annotated, and never moved; a standard module's release tag is this form; a repository is before its first release while it holds no tag in it; and a release version is displayed as `v{MAJOR.MINOR.PATCH}` wherever a reader sees it. It builds the form:

- **One definition.** `releases.RELEASE_TAG_PATTERN` holds the form, its groups `released_slug` and `version`; the module tools' own pattern in `modules.manifest` gives way to it, and `release_version` reads a standard module's tag through it, giving the bare semantic version.
- **The `v` everywhere.** A standard module's tag is `{module_slug}-v{MAJOR.MINOR.PATCH}` in the module tools, their messages, `guideline:standard-modules`, `artifact-types/registry.md` § Standard Modules, `registry:configuration-keys` and `backlog:curated-compositions-of-standard-modules`; `decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance` names the form. `releases.displayed_version` gives a version as a reader sees it, and `engine-module` shows a pinned release with it (`use-case v0.1.0`).
- **The signal.** `releases.before_first_release` counts only tags in the form, so a tag in another form no longer ends the foundation-work allowance; it still fails closed, as released, when git cannot list the tags.

Tests (`tests/test_releases.py`, moved from `tests/test_retitle.py` and extended): the form's slugs and versions, a slug ending in a number included; a bare `v1.2.3`, a bare version, a tag with no `v`, a capital or doubled `v`, a short or zero-led version, a pre-release suffix, build metadata, capitals, an underscore and a plain label are each refused; a repository with no tag, or with tags none of which is in the form, is before its first release; a tag in the form, a repository's own or a standard module's, lightweight or annotated, ends it; and a directory git cannot read fails closed; a displayed version carries its `v`. The module tools' tests tag and pin in the `v` form, and read `v0.1.0` where a pin is shown.

## Rationale

The request ruled that the before-first-release signal stays any release tag, and that a standard release-tag form be defined. Defining it once lets the signal tell a release from a label tag, where it counted every tag, and the maintainer's approval of the Decision asked that a release version be prefixed with `v` where it is displayed, since the `v` tells a person the number is a version. Semver's FAQ (https://semver.org/spec/v2.0.0.html#is-v123-a-semantic-version, read 2027-01-01) describes the `v` as that common mark, with the semantic version the part after it, so the tag carries it and the stored version does not. Writing Documents § Decisions was applied: the options weighed, with the reasons for each. Sourcing and Citation § Citation Form was applied to Semantic Versioning 2.0.0 and git's tag documentation, each with its URL, the part relied on and the day read.

## Consequences

- A repository's own release is tagged with its slug, as `convergence-engine-kernel-v0.1.0`; a `v1.0.0` tag, or one with no `v`, is not a release.
- None of the organisation's 16 repositories holds a tag yet (`gh repo list` for the organisation, then `git ls-remote --tags` on each, 2027-01-01), so no tag is moved or renamed.
- The standards repository's module release tags are release tags of this form, so its first one ends the foundation-work allowance there.
- A bundle's tag form stays open, in `backlog:curated-compositions-of-standard-modules`.
