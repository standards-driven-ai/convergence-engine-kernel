---
backlog_item_uuid: f98fa1b5-0eb5-4399-80da-9018529b1128
backlog_item_slug: configuration-administration-log
title: "An optional log of changes to settings, grants and management"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-19
discovered_by: "Requiring a grant to turn on a setting that needs one"
trigger: "When a group asks who changed a setting or a grant, and when, without reading the git history"
concerns: [change-control, decision-records]
related_records:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
---

# An optional log of changes to settings, grants and management

## What

An optional, append-only log of administrative changes: a setting changed, a grant made or ended, a member added or leaving, who signed each, and when. It records administration, never what a tool does at run time.

## Why It Matters

Today the answer to "who turned this on, and when" is in the git history of several files and in the marks that permit a setting. A log would answer it in one place for a group that wants that.

## Context to Resume

- Raised when turning on a setting that loosens a rule came to require a member's grant, with the mark recording it (`decision:2026-12-19-every-configuration-key-is-read-through-one-layered-resolver-from-one-configuration-directory`).
- Optional: a group that does not turn it on loses nothing; the git history and the marks stay the record.
- Open: where it lives (the group workspace is likely), whether it is written by the tools that make each change or derived from the history, and whether it is a measure under `measurement`.

## Intended Shape

- A switch the group sets, off by default.
- One entry per change: what changed, the member and grant that made it, the commit, the time.
- Lint checks that it agrees with the history it was derived from.
