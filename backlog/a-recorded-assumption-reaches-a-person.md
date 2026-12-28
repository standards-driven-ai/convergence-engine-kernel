---
backlog_item_uuid: 5ae25f4f-5710-4805-9d4e-3bae949c3e83
backlog_item_slug: a-recorded-assumption-reaches-a-person
title: "Where a request is silent, an agent asks or records an assumption by the group's preference, and a recorded assumption reaches a person"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-07
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The Assumption record or member configuration is built"
concerns: [session-conduct, decision-records]
cites_decisions:
  - {record_kind: decision, record_uuid: 63848919-76e6-4434-a8d0-80ab2f5d920d, record_title: "Spend is chosen by the group, fast mode passes only reversible contained assumptions, and a stalled step pauses"}
---

# Where a request is silent, an agent asks or records an assumption by the group's preference, and a recorded assumption reaches a person

## What

No request says everything, and there are usually many ways to do what it asks. Where a request is silent on something that matters, an agent either stops and asks a person or records an assumption and goes on, as the group's configured preferences say. A recorded assumption is not filed away unseen: it raises a signal a person sees, so the person can confirm it, overrule it, or turn it into a standard.

## Why It Matters

- Recording an assumption nobody ever sees helps nobody; the value is that a person can act on it.
- Saying only that agents record assumptions suggests agents go off and do what they like, which turns people away; the configured choice between asking and recording keeps the person in control of how closely they guide the work beyond what the request stated.
- The fast-mode rule (`decision:2026-11-24-spend-is-chosen-by-the-group-and-fast-mode-passes-only-reversible-assumptions`) says which assumptions may pass, but not that a passed assumption must still reach someone, nor that the choice to ask or to record is a group's configured preference.

## Context to Resume

Found during: General points harvested from reasons given for writing edits.

- Source: reasons given for edits that turned a fixed "the assumption is recorded" into a configurable choice between asking and recording, and required a recorded assumption to reach a person.
- The Assumption kind exists (`guideline:assumptions-objections-and-waivers` § Assumptions); what remains is the configured choice between asking and recording, and surfacing each recorded Assumption to a person.
- Related kernel items: `guideline:configuration` § Group Configuration (where the preference would live), `backlog:assumptions-test-project`.

## Intended Shape

A rule beside the fast-mode Decision: each silent point is asked or recorded per the group's configured preference; every recorded assumption is surfaced to a person (in the pull request, a digest or a message), and none is left only in a file.
