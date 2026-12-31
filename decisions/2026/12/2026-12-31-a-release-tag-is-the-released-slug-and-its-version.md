---
decision_uuid: 6777f180-6749-4e44-9290-3dd3dd83cfa1
decision_slug: 2026-12-31-a-release-tag-is-the-released-slug-and-its-version
title: "A release tag is the slug of what is released and its version, annotated and never moved"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [change-control]
decision_form: weighed
cites_decisions:
  - {document_kind: decision, document_uuid: b11ead33-0643-4957-91a0-a56eea34905f, document_title: "Until a repository's first release tag, the document tools carry out the foundation-work allowance"}
---

# A release tag is the slug of what is released and its version, annotated and never moved

## Challenge Statement

Tags are for releases only (`guideline:versioning` § Semver and Releases, 4), and a repository is before its first release while it holds no release tag (`decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance`). The kernel named a form for one kind of release only, a standard module's (`{module_slug}-{MAJOR.MINOR.PATCH}`, `guideline:standard-modules`); nothing said how a repository tags a release of its own engine or package, so the signal could only count any tag at all, and a stray label tag would end the foundation-work allowance in a repository that had released nothing. A form every repository uses lets a tool tell a release tag from any other tag, and lets a reader tell what a tag released.

Sources, read 2026-12-31:

- Semantic Versioning 2.0.0 (https://semver.org/): § 2, "A normal version number MUST take the form X.Y.Z where X, Y, and Z are non-negative integers, and MUST NOT contain leading zeroes"; § 9 and § 10 add an optional pre-release (after a hyphen) and build metadata (after a plus sign); the FAQ answers that "v1.2.3" is not a semantic version, a `v` prefix being only a common way to mark a version number.
- git-tag (https://git-scm.com/docs/git-tag, the page for git 2.55.0): "Annotated tags are meant for release while lightweight tags are meant for private or temporary object labels", and `git describe` ignores lightweight tags by default; `--list` takes a shell wildcard pattern; § On Re-tagging says git does not change a tag behind users' backs, and that a tag published wrongly is best corrected under a different name.

## Decision

1. **A release tag is `{released_slug}-{MAJOR.MINOR.PATCH}`**: the slug of what is released, lowercase words joined by hyphens, a hyphen, and its version as a Semantic Versioning normal version. What is released is the repository's own engine or package, or a standard module it publishes; a standard module's release tag, `{module_slug}-{MAJOR.MINOR.PATCH}`, is this form.
2. **It carries no `v` prefix, pre-release suffix or build metadata.**
3. **It is an annotated tag, and it never moves**: a release found wrong is released again under the next version.
4. **Only a tag in this form is a release**: a repository is before its first release while it holds none, whatever it released.

The rules in full: `guideline:versioning` § Release Tags.

## Rationale

One form for every release keeps the question "has this repository released?" a single test that needs no list of what each repository releases, and keeps a standard module's tags, which the module tools already read, valid unchanged. Naming what is released in the tag lets one repository release several things, as the standards repository does, without their versions colliding. The version is semver's normal form alone because every 0.x.x is already a pre-release (`guideline:versioning` § Semver and Releases, 3) and the tagged commit carries what build metadata would. Git means annotated tags for releases, and a tag that never moves is one a reader can trust.

**When to revisit:** if a release must carry a pre-release label semver tools act on, or if a host or package registry the engines publish to requires another tag form.

## Options Considered

### One form, `{released_slug}-{MAJOR.MINOR.PATCH}`, for every release (chosen)

**Advantages**

- A tool tells a release tag from any other tag by its name alone, in every repository.
- A standard module's existing tag form needs no change, and the module tools' pattern becomes the one definition.
- A repository that releases several things tags each without collision, and each tag says what it released.

**Disadvantages**

- It differs from the common `v1.2.3` habit, so a person tagging by habit makes a tag that is not a release.
- A repository's own release tag repeats its name, which the repository already says.

### `v{MAJOR.MINOR.PATCH}` for a repository's own release, beside the module form

**Advantages**

- It matches a widespread habit and the default of many release tools.

**Disadvantages**

- Two forms to recognise, and the standards repository would need both rules.
- Semver's own FAQ says `v1.2.3` is not a semantic version.

### The full semver grammar, pre-release and build metadata included

**Advantages**

- Any semver a package tool accepts could be tagged.

**Disadvantages**

- A hyphenated pre-release suffix reads as part of the slug before it, so the tag no longer parses one way.
- It adds a second pre-release label beside 0.x.x, which the guideline rules out.

## Consequences

- `releases.RELEASE_TAG_PATTERN` is the one definition of the form; the module tools read a standard module's tags through it, and `releases.before_first_release` counts only tags in it.
- In the standards repository, a standard module's first release tag is its first release, so it ends the foundation-work allowance there.
- A tag in another form is not a release, and is not made (§ Semver and Releases, 4).
- A bundle's tag form is still open (`backlog:curated-compositions-of-standard-modules`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
