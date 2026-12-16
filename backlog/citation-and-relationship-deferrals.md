---
backlog_item_uuid: 6ec580ef-ddfe-4f10-88c3-e94d44153424
backlog_item_slug: citation-and-relationship-deferrals
title: "The deferred parts of typed citations and the since-cited view"
record_schema_version: 2
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "Building typed relationship fields and the since-cited view, 2026-12-15"
trigger: "Each deferral's own trigger, listed below"
concerns: [vocabulary, change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: b650260b-f840-42f7-b564-26a30f73d99c, record_title: "A record cites another in a field named for the cited kind, and no field holds a relationship generically"}
  - {record_kind: decision, record_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2, record_title: "The context tool shows what changed in a living record since it was cited"}
---

# The deferred parts of typed citations and the since-cited view

## What

Parts of typed citations (`pattern:relationship-field-names`) and of the since-cited view (`guideline:finding-context`) left out when they were built, each until its trigger, and the ruling still awaited that they depend on.

## Why It Matters

Each leaves a known gap; listing them keeps a trigger from passing unnoticed.

## Context to Resume

- Typed citations: `decision:2026-12-15-a-record-cites-another-in-a-field-named-for-its-kind`; the view: `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-record-since-it-was-cited`.

## Intended Shape

1. **Irregular plurals in a field name.** `kind_plural` knows only the regular English rules, so a kind such as `acceptance_criterion` cannot be named `…_acceptance_criteria`. Intended: an optional `plural` key on a kind's declaration. Trigger: the first kind whose plural is irregular. Gap: such a kind's relationship fields fail `RELATIONSHIP_FIELD_NAME`.
2. **Kernel records cited from an engine.** The view answers only for records this repository's history holds. Intended: an engine reads its pinned kernel's history for them; the maintainer asked for it to be solved once the version form is ruled. Trigger: the citation's version form is ruled. Gap: the view says the record is held elsewhere.
3. **The citation's version form.** The maintainer approved read points but said "This doesn't seem final. We have more work to do", questioning numbers against Change UUIDs. `read_at_commit` and `read_after_change_uuid` stay as they are, read by `versions.queries.cited_commit` alone, which is all a new form changes; a citation written as a plain ID in prose stays unversioned until then. Trigger: the form is ruled. Gap: the current form stands.
4. **The standards repository's technical design names its standards in `conforms_to`.** The maintainer ruled that the technical design's `made_under` becomes `conforms_to`, the field a Change uses (`decision:2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it`). The standards repository makes that change, with its own migration, on its own pull request. Trigger: it pins this kernel. Gap: until then the two names differ.
