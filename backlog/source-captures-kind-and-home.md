---
backlog_item_uuid: 6cd76369-a913-49e2-9de1-6dc6d5859704
backlog_item_slug: source-captures-kind-and-home
title: "Source captures have a record kind and a home"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "An engine session storing fetched sources, reported through the steward"
trigger: "Built with backlog:source-records, or sooner when a check or a tool first writes a capture"
concerns: [sourcing, repository-structure]
related_records:
  - {record_kind: backlog_item, record_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, record_title: "Source records: a form, a source field, a template per form, and research management"}
  - {record_kind: backlog_item, record_uuid: 9aa99720-e3d1-4d45-8ff9-c62d0356feae, record_title: "Tools that fetch outside material save it as a source record"}
---

# Source captures have a record kind and a home

## What

There is no record kind and no home for a source capture: the bytes of an outside page, file or answer as fetched, with where and when they came from. The use-case module's stored-source reader (`utils/stored_sources.py`, `convergence-engine-standards` at commit a859ace424392fd0897f892cd8052146a0cde5da (read 2026-12-15)) already recognizes one by convention (a file whose header's `source` holds the URL, its text the content, or `content_path` naming the bytes beside it), so a capture can be written wherever a session puts it, in no registered kind, at no registered home, which `CONTENT_OUTSIDE_KINDS` is meant to prevent.

## Why It Matters

The known gap meanwhile: captures land in ad-hoc places with ad-hoc headers; a check finds them only by scanning every file's header; nothing says how large bytes are kept, whether a capture holds personal data, or when it may be pruned.

## Context to Resume

- `backlog:source-records` plans `source` as a kind with a `surface-capture` form, and `backlog:tools-save-fetched-sources` plans one writer every fetching tool calls; this item is the part both need first: the kind's fields for a capture, its home, and how bytes are stored.
- The convention in use: the use-case module's `utils/stored_sources.py`, `convergence-engine-standards` at commit a859ace424392fd0897f892cd8052146a0cde5da (read 2026-12-15) (`source` header, `content_path`).
- Constraint: a capture holding personal data belongs only in a workspace, since personal data never enters the kernel, an engine or the standards repository (`guideline:repository-routing`); whether a capture is also held to the `personal_data` kind's rules (`decision:2026-12-08-clearance-and-personal-data-are-kernel-kinds-held-only-in-workspaces`) is open.
- Which engine session made the report was not recorded with the request; ask the steward, which holds request 01a27cc1-6a21-72aa-b14b-cdf3a0253245, before designing.
- Open question: one `source` kind with a form, or a separate `source_capture` kind the `source` record cites.

## Intended Shape

A capture is a record of a registered kind (or a form of `source`) declared in `record-kinds.yaml`, with a template, a home (for example `sources/captures/`), required fields for the URL or locator, the time read in UTC and a digest, and a rule for the bytes (inline text, or a content-addressed file beside it). Lint checks its shape; the use-case module's reader finds captures by kind and home rather than by scanning; existing captures are moved by `engine-migrate`.
