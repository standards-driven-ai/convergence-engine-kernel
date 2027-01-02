---
change_uuid: $change_uuid
change_slug: $change_slug
title: $title_yaml
record_schema_version: 1
scope: repository
concerns: $concerns_yaml
changed_paths: $changed_paths_yaml
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# Sign-off, one of the two once the Change is ready to merge; without either, a draft (CHANGE_UNSIGNED). Which one: `engine-review scope` names the requirement its changed paths resolve to (change_signer, cascading by directory, each path by its own setting).
# ratified: {member_uuid: <the signer's member_uuid>, capability: ratify-change, ratified_on: YYYY-MM-DD, stated_at: YYYY-MM-DDTHH:MM:SSZ}   (the time the member stated the approval in session; never a session's ID, never a pull request) the member's signature, written by `task record -- ratify changes/$change_slug.md …`, which checks the grant; required where the paths require sign-off
# guardrail_passed: {guardrails: [hidden-choice], passed_at: YYYY-MM-DDTHH:MM:SSZ, source: guard-log/<the run log added with this Change>.yaml}   in place of a signature, only where no changed path requires one: the guardrails for unsigned Changes passed it, at the run log's ran_at, in UTC
# relies_on_assumptions: [{record_kind: assumption, record_uuid: <…>, record_title: "<…>"}]   each Assumption the change relies on, recorded beside it (`task record -- new assumption`)
# resolves_objections: [{record_kind: objection, record_uuid: <…>, record_title: "<…>"}]   each objection this change resolves, upheld or dismissed, with why in its Rationale
# related_records: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   records cited without changing them
# related_paths: [docs/some-file.md]   repository paths cited without being changed
---

# $title

## Change

{The one change that was made, to one thing, stated declaratively.}

## Rationale

{Why it was made: the request it serves and the reasoning that connects the request to this change.}

## Governing Standards

{Each standard, Decision or ruling that derives the change, by citation, and how it was applied here.}

## Consequences

{What changes for readers, tools and later work; what it costs; what it makes possible or harder.}
