---
change_uuid: 01a2d481-62c0-7352-8502-4726dff5071f
change_slug: session-observation-labels-reverted-until-tests-are-sources
title: "The session-observation labels are reverted until a test is cited as a source"
record_schema_version: 1
scope: repository
concerns: [sourcing]
changed_paths: [backlog/source-support-check-input-size.md, backlog/context-tool-and-uncommitted-drafts.md, backlog/closed-questions-in-a-workspace-selecting-no-module.md, backlog/battery-over-a-workspaces-results.md, backlog/workspaces-extend-concerns-by-declaration.md, ".github/workflows/pre-commit.yml", templates/engine-repository/dot-github/workflows/pre-commit.yml.tmpl]
---

# The session-observation labels are reverted until a test is cited as a source

## Change

The "session observation" labels this branch added are removed from five backlog items and from two comments each in the CI workflow and its engine template. Each passage reads as it did before the labels.

## Rationale

`decision:2026-12-15-a-members-observations-are-sources-in-a-workspace-and-restated-in-general-terms-elsewhere` § Decision, 3, says an official repository never cites a session observation, and the labels named these passages as such. The maintainer ruled that a test one of the group's agents ran, or a reading of a vendor's behaviour, is a test result: it is cited as a `test-result` source, whoever relays it. That form is not yet in this branch's registry, so the passages return to their earlier wording until it is. Each passage will then cite its source.

## Governing Standards

- `decision:2026-12-15-a-members-observations-are-sources-in-a-workspace-and-restated-in-general-terms-elsewhere` § Decision, 3: no official repository cites a session observation.
- `guideline:sourcing-and-citation`: a fact is cited from where it comes.

## Consequences

- The passages again state where each report came from, in the steward's request or GitHub's API, without a label.
- Once the `test-result` form is available, each passage that relies on a test cites its `test-result` source. In the ratified branch-deletion Decision, that citation is a correction, since it keeps the Decision's meaning.
