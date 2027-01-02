---
decision_uuid: c0157cdc-8a73-4a9c-bd8c-a1483271f63b
decision_slug: 2026-12-28-a-change-shows-the-sections-it-altered-and-a-new-decision-names-them
title: "A Change shows the sections it altered, and a Decision a pull request adds names each part it changes"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: d71a421a-2164-481c-a0cf-3ff965078097, document_title: "A living standard takes its standing from the Decisions that back it"}
---

# A Change shows the sections it altered, and a Decision a pull request adds names each part it changes

## Challenge Statement

A standard may name, in `backs_section`, the heading of each part a Decision backs, and a part named so takes its standing from its own Decisions (`decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it`). Nothing asked for it: a pull request could add a Decision and change parts of a standard without the standard saying which parts the new Decision governs, and those parts kept the standing of the whole. In this repository's open pull request, five standards whose headers name a Decision it adds have seventeen changed parts that no new Decision names.

A reader of a Change could not tell which sections of a standard it altered either. The context tool listed a Change's commits and the paths each changed, so a reader opened every patch to find the sections.

## Decision

1. **A part a pull request adds or changes is named by a Decision it adds.** Where a standard's header names a Decision the range adds, every part of that standard the range adds, changes, moves or retitles is named in `backs_section` on such a Decision's entry, by its own heading or a heading above it. A part removed is answered for by the part above it, and a top-level part removed, or the opening under the title changed, by a new Decision backing the standard whole. A standard the range adds is backed whole by a new Decision, or every top-level part is named. The header is no part. A correction alters no meaning, the distinction `guideline:versioning` draws between altering and correcting, so a top-level part that every commit of the range changed under Changes recording the standard as `corrected` needs no Decision; a commit naming no Change, or any Change that alters the standard, leaves the part to be backed. A standard and its parts are what `STANDARD_BACKED` reads. The check is `CHANGED_PART_BACKED`, run by `engine-lint commits` over the pull request's range, from where the base meets the head to the head (`guideline:changes-and-commits` § The Checks).
2. **A standard changed with no new Decision behind it is outside the check**: its header names no Decision the range adds, so nothing says which Decision a part would be named by.
3. **The context tool derives which sections each commit altered** from git: each commit's zero-context patch to a Markdown file is mapped to the headings of the file on each side. A changed line belongs to the innermost heading above it outside code fences; blank lines are left out; a heading line replaced in the same hunk at the same level is a retitling, one that leaves and arrives under the same headings a move; a file added or removed is one row for the whole file; a merge gives only the lines it resolved. The index holds the rows beside each commit's paths, and `show` and `gather` give them where a Change is shown, and, for a living document, each of its sections with the Changes that altered it (`guideline:finding-context` § What the Tool Reads). Nothing is written into a Change.

## Rationale

A standard that says which Decision governs each part lets a reader, and the standing computation, tell what an unratified revision changes; asking for it where the revision is made, in the range that adds the Decision, catches it while the author still knows. Reading the range rather than the working tree judges what the pull request did, whatever was there before. Limiting the check to standards whose header names a new Decision keeps it to the case where the answer is known: an editorial change under existing Decisions names no new one to point at.

The sections a Change altered are already in git: its commits name it by trailer, and their patches say which lines changed. Deriving them keeps one home for the fact, as a Change's paths already are where squash merging is off, and needs no field kept in step by hand. The derivation was tested against every commit of this pull request that changed a standard, for hunks spanning headings, retitled and moved sections, header-only edits, files added whole, and merges, and named the sections the patches changed.

**When to revisit:** when a standard changed with no new Decision behind it should name an existing Decision for the parts it changes; when a derived section proves wrong in a case the tests do not cover, which would argue for a field the Change stores; or when the index's first build over a long history proves too slow.

## Options Considered

### Check the range for parts a new Decision names, and derive a Change's sections from git (chosen)

**Advantages**

- A standard says which Decision governs each part it changes, checked where the Decision is added, before it merges.
- A Change's sections come from its commits with nothing stored, so they cannot drift from what the commits did.
- The index computes them once per commit, beside the paths it already holds, and reads them for many Changes in one query.

**Disadvantages**

- A heading's text is the part's name, so a retitled part is named by its new title, and two parts with the same heading under different parents are told apart only by the trail above them.
- A pull request that changes a standard's parts under existing Decisions is not asked to name any.

### Store the sections a Change altered in a field of the Change

**Advantages**

- A reader with only the Change record sees its sections without the index.

**Disadvantages**

- A second home for a fact the commits hold, written and kept in step by hand or by a tool at every commit, and wrong once a commit is amended or rebased.

### Leave naming the parts to review

**Advantages**

- No check, and no finding on a pull request that changes many parts.

**Disadvantages**

- A part changed by an unratified Decision keeps the standing of the whole, and nothing tells a reviewer which parts to look for.

## Consequences

`engine-lint commits` reports `CHANGED_PART_BACKED`, blocking unless a repository's lint configuration lowers it. The context index adds a table of commit sections, built on the next refresh, and its format number rises so an existing index is rebuilt. The check found seventeen parts in this repository's open pull request, all in standards that existed before it; this Decision is named for one of them (`guideline:finding-context` § What the Tool Reads), and the rest are resolved before it merges.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
