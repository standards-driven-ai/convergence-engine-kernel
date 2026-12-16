---
backlog_item_uuid: 457af5e9-4046-4486-9287-98ca0b954c32
backlog_item_slug: restating-keeps-the-scope-stated
title: "An agent restating a member keeps the scope stated, and accuracy outranks any format"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-07
discovered_by: "General points harvested from reasons given for writing edits"
trigger: "The next change to guideline:writing-records or to the kernel's session-conduct guidance"
concerns: [session-conduct, sourcing]
related_records:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records"}
---

# An agent restating a member keeps the scope stated, and accuracy outranks any format

## What

Three related failures recur when an agent restates what a member said, in a record, a draft or any result:

1. **Widening or narrowing the scope.** A restatement says more or less than the member did: "no file may be shared" where the member said only that no draft may.
2. **Summarizing into inaccuracy.** Compressing a statement to fit a length or format introduces a claim the member did not make ("the release was delayed by a week" where the member said only that one feature was).
3. **Expanding without understanding.** Brief remarks are written out as full prose by guessing at the blanks, without first learning enough about the situation to state its relationships and conditions correctly.

The rule: a restatement keeps exactly the scope stated; accuracy takes precedence over any length, word count or format, and lines are never blurred to fit one; brief remarks are researched before they are expanded, and a blank that research cannot fill is asked about, never invented.

## Why It Matters

Every engine restates its members: rulings into Decisions, facts into records, directions into results. A widened or narrowed restatement changes what binds, and an inaccuracy introduced for format reaches results that others rely on.

## Context to Resume

- Source: reasons given for three edits correcting an over-broad paraphrase, an over-summarized claim and prose expanded from brief remarks.
- Further evidence, 2026-12-09: in one of the two routing Decisions the steward engine ratified that day (`{record_kind: decision, record_uuid: 72ed89d3-23a7-4520-84d5-5ce9acd0ee91, record_title: "The steward routes automatically from the first and reports each route so it can be corrected"}` and `{record_kind: decision, record_uuid: c1ba09d4-a998-4924-b1e3-04196f434075, record_title: "Sharing an ask's restatement with the member is an option, off by default, and never holds routing"}`, both in `steward-convergence-engine`), an agent turned a rule the maintainer stated into a ratified Decision whose meaning the maintainer did not intend (TODO(verify): record the maintainer's statement that the meaning was not intended, and cite it here). Under `state-to-an-agent` the statement counts as the ratification (`guideline:members-and-grants` § Ratifying a Record), so the mark was written without the process requiring the member to read the restated text.

## Intended Shape

Statements in the kernel's guidance on how records and results are written: keep the scope stated; accuracy outranks format; research before expanding, ask before inventing. A guardrail that compares a restatement with its source could check the first. For a stated ratification: before the mark is written, the agent reads the drafted rule back to the member (the Decision's Decision section, or the record's text where it has none) and writes the mark only once the member confirms that the text says what they meant; `engine-record ratify --stated-at` could ask for that confirmation's time.
