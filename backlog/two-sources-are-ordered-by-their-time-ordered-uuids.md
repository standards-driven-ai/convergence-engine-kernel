---
backlog_item_uuid: f5a75e94-8a4b-4645-bec0-5312dc7d3250
backlog_item_slug: two-sources-are-ordered-by-their-time-ordered-uuids
title: "Two sources are ordered by their time-ordered UUIDs when one supersedes the other"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
trigger: "a source is found superseding one saved after it, or the maintainer rules on supersedes between sources"
concerns: [sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 8d5184cc-5833-47d8-9829-ca540035f1b4, document_title: "A source's standing is computed from later records, and a source that is not current fades from usual answers"}
---

# Two sources are ordered by their time-ordered UUIDs when one supersedes the other

## What

A source names the earlier source it replaces in `supersedes` (`decision:2027-01-02-a-sources-standing-is-computed-from-later-records-and-a-source-not-current-fades`). Nothing checks that the superseding source is the later of the two. `RELATION_ORDER` orders records by their decided day, and a source has none, so a source can name one saved after it and the earlier reading then stands as current.

## Why It Matters

A source's standing decides whether the context tool shows it. A superseding link that runs backwards fades the newer reading and keeps the older one, the opposite of what was meant, and nothing says so.

## Context to Resume

Recorded on 2027-01-02 with source standing. A source's UUID is time-ordered and its saving moment is read from it (`artifact-types/registry.md` § Source), so the order is already held without a new field.

**Known gap meanwhile:** a source superseding one saved after it passes lint.

## Intended Shape

`RELATION_ORDER`, or a check beside it, compares the moments of the two sources' time-ordered UUIDs and reports a source that supersedes a later one, with positive and negative tests.
