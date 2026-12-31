---
backlog_item_uuid: 457af5e9-4046-4486-9287-98ca0b954c32
backlog_item_slug: restating-keeps-the-scope-stated
title: "An agent restating a member keeps the scope stated, and accuracy outranks any format"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-07
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The next change to guideline:writing-documents or to the kernel's session-conduct guidance"
concerns: [session-conduct, sourcing]
cites_guidelines:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents"}
---

# An agent restating a member keeps the scope stated, and accuracy outranks any format

## What

Three related failures recur when an agent restates what a member said, in a document, a draft or any result:

1. **Widening or narrowing the scope.** A restatement says more or less than the member did: "no file may be shared" where the member said only that no draft may.
2. **Summarizing into inaccuracy.** Compressing a statement to fit a length or format introduces a claim the member did not make ("the release was delayed by a week" where the member said only that one feature was).
3. **Expanding without understanding.** Brief remarks are written out as full prose by guessing at the blanks, without first learning enough about the situation to state its relationships and conditions correctly.

The rule: a restatement keeps exactly the scope stated; accuracy takes precedence over any length, word count or format, and lines are never blurred to fit one; brief remarks are researched before they are expanded, and a blank that research cannot fill is asked about, never invented.

## Why It Matters

Every engine restates its members: rulings into Decisions, facts into documents, directions into results. A widened or narrowed restatement changes what binds, and an inaccuracy introduced for format reaches results that others rely on.

## Context to Resume

Found during: General points harvested from reasons given for writing edits.

- Source: reasons given for three edits correcting an over-broad paraphrase, an over-summarized claim and prose expanded from brief remarks.
- Further evidence, 2026-12-09: in "Route asks: steward-route, two ratified routing rules, status claims removed" (`steward-convergence-engine` pull request #1, owned by the standards-driven-ai organization, https://github.com/standards-driven-ai/steward-convergence-engine/pull/1, read 2026-12-09), an agent turned a rule the maintainer stated into a ratified Decision whose meaning the maintainer did not intend (TODO(verify): record the maintainer's statement that the meaning was not intended, and cite it here). Under `state-to-an-agent` the statement counts as the ratification (`guideline:members-and-grants` § Ratifying a Record), so the mark was written without the process requiring the member to read the restated text.

## Intended Shape

Statements in the kernel's guidance on how documents and results are written: keep the scope stated; accuracy outranks format; research before expanding, ask before inventing. A guardrail that compares a restatement with its source could check the first. For a stated ratification: before the mark is written, the agent reads the drafted rule back to the member (the Decision's Decision section, or the document's text where it has none) and writes the mark only once the member confirms that the text says what they meant; `engine-document ratify --stated-at` could ask for that confirmation's time.
