---
backlog_item_uuid: d5ae6c89-6609-4850-a56e-3946883996fd
backlog_item_slug: forbidden-terms-kept-off-the-repository
title: "Forbidden terms kept off the repository, in this machine's settings"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "The maintainer's review of how private terms are guarded"
trigger: "The first private term a member needs guarded in an official repository, or on-request"
concerns: [privacy, guardrails]
related_records:
  - {record_kind: decision, record_uuid: 9763ff34-76f3-48b7-93af-43bc1e4de430, record_title: "The kernel finds the group workspace from a machine setting, and group files are never written into engine repositories"}
  - {record_kind: backlog_item, record_uuid: ea972498-635c-49e0-82f8-3ce64d67813d, record_title: "Forbidden strings in the unchanged lines of a changed record"}
---

# Forbidden terms kept off the repository, in this machine's settings

## What

Lint's `forbidden_terms` live in the repository's committed `.engine-lint.yaml` (`registry:configuration-keys` § .engine-lint.yaml), so guarding a private term (a person's or a private product's name) by lint would publish the very term it guards. The review battery already reads private forbidden strings from the git-ignored `.engine-review.local.yaml` (`guideline:review-battery` § Selecting Guardrails), but lint, which runs on every commit and in CI, has no private list.

## Why It Matters

The known gap meanwhile: a private term is guarded only by the battery's privacy guardrail and the local review file, which run once per request on one machine; lint, the check that runs on every commit, cannot catch it without disclosing it.

## Context to Resume

- Options to weigh: (a) a list in this machine's kernel settings (`machine.yaml`, beside the workspace directory; `decision:2026-12-09-the-kernel-finds-the-group-workspace-from-a-machine-setting`), read by lint on that machine only; (b) hashed terms committed in `.engine-lint.yaml` (a salted hash of each normalized term, matched against hashes of the text's words and phrases), which guards in CI without disclosing, at the cost of phrase matching and of dictionary attacks on short terms; (c) reuse `.engine-review.local.yaml`'s `forbidden_strings` for lint too.
- Constraints: a finding never repeats the term (report by number and place, as the review context does); a private list missing on a machine must not silently pass a check it should run (say that the private list was not read); normalized as the closed-question gates match strings (`guideline:review-battery` § Battery Modes, What may be sent).
- Related: `backlog:forbidden-strings-in-unchanged-lines`.

## Intended Shape

Lint reads private forbidden terms from a source that is never committed (chosen among the options above), matches them normalized, reports a match by the term's number and location and never its text, and says in its output when no private list was read on this machine. CI either has a hashed form to check or is documented as not covering private terms. Tests cover a match, a near-miss, and a finding that does not disclose the term.
