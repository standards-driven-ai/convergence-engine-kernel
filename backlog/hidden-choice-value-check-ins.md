---
backlog_item_uuid: 95479971-2ac6-4e63-a8cf-12a78307ccc5
backlog_item_slug: hidden-choice-value-check-ins
title: "Check whether the hidden-choice guardrail adds value"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
trigger: "2026-12-22, then 2027-01-05"
concerns: [change-control]
cites_guardrails:
  - {record_kind: guardrail, record_uuid: 858a7878-9979-4474-927f-dd6ae620d901, record_title: "Hidden Choice"}
---

# Check whether the hidden-choice guardrail adds value

## What

Two check-ins on whether `guardrail:hidden-choice` adds value: on 2026-12-22 and again on 2027-01-05.

## Why It Matters

The guardrail runs a model on every unsigned Change, so it costs tokens and time on each one. If it rarely or never changes a change, that cost buys nothing and it should be disabled; if it catches choices a person owns, it earns its place.

## Context to Resume

Found during: the launch round's review of the guardrails.

`decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned` sets when it runs and that it is proposed for disabling if it never changes a change. Its run logs (`guard-log/`) record each verdict and whether it changed the change (`catches`).

## Intended Shape

At each check-in: count its runs, verdicts and catches since it began running on unsigned Changes, read a sample of its findings for false alarms, and record the result here. After the second, keep it, adjust its checklist, or propose disabling it.
