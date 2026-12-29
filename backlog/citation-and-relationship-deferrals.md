---
backlog_item_uuid: 6ec580ef-ddfe-4f10-88c3-e94d44153424
backlog_item_slug: citation-and-relationship-deferrals
title: "The deferred parts of typed citations and the since-cited view"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "Each deferral's own trigger, listed below"
concerns: [vocabulary, change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: b650260b-f840-42f7-b564-26a30f73d99c, record_title: "A record cites another in a field named for the cited kind, and no field holds a relationship generically"}
  - {record_kind: decision, record_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2, record_title: "The context tool shows what changed in a living record since it was cited"}
---

# The deferred parts of typed citations and the since-cited view

## What

Parts of typed citations (`pattern:relationship-field-names`) and of the since-cited view (`guideline:finding-context`) left out when they were built, each until its trigger. The citation's version form and kernel records cited from an engine were built once the form was ruled (`decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change`).

## Why It Matters

Each leaves a known gap; listing them keeps a trigger from passing unnoticed.

## Context to Resume

Found during: Building typed relationship fields and the since-cited view, 2026-12-15.

- Typed citations: `decision:2026-12-15-a-record-cites-another-in-a-field-named-for-its-kind`; the view: `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-record-since-it-was-cited`.

## Intended Shape

1. **The standards repository's technical design names its standards in `conforms_to`.** The maintainer ruled that the technical design's `made_under` becomes `conforms_to`, the field a Change uses (`decision:2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it`). The standards repository makes that change, with its own migration, on its own pull request. Trigger: it pins this kernel. Gap: until then the two names differ.
2. **Two flags become settings.** Numbering pending citation versions with the migration (`engine-migrate --number-pending-citations`, off by default) and the path of a local kernel clone for the since-cited view (`--kernel-clone`) are flags until unified settings land; the first is listed there as `records.number_pending_citations`. Trigger: unified settings land in the kernel. Gap: each run must pass the flag.
3. **Pending versions of records held in another repository.** Lint checks, and `engine-versions number-citations` rewrites, only versions of records this repository holds, since only its own history says whether a Change merged. A citation of a pending version in another repository (the pinned kernel included) stays `v{base}+{tag}` until rewritten by hand. Intended: read the holder's history, as the since-cited view does with `--kernel-clone`. Trigger: the first cross-repository citation of a pending version. Gap: such a citation is neither reported nor rewritten here.
