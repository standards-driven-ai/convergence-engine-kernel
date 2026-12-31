---
change_uuid: 01a28108-3d74-71c3-8552-275a5f237837
change_slug: a-living-standard-takes-its-standing-from-its-decisions
title: "A living standard takes its standing from the Decisions that back it"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, change-control]
covers_documents: [{document_uuid: d71a421a-2164-481c-a0cf-3ff965078097, effect: added}, {document_uuid: 1ffb8b3b-ce20-415f-a8eb-3a0b0f2fcab1, effect: altered}, {document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
conforms_to:
  - {document_kind: guideline, document_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, document_title: "Shapes and Migrations", version: v2}
---

# A living standard takes its standing from the Decisions that back it

## Change

A living record and a standard module's manifest store no `draft` standing: whether an `active` standard is in force is computed from the marks of the Decisions it names. `DRAFT_AFTER_RATIFICATION` and the manual step at ratification are removed, `STORED_STANDING` refuses a stored draft, two `engine-migrate` steps turn stored drafts into `active`, templates start `active`, and `STANDARD_BACKED` fails closed.

A standard is also in force part by part. A Decision's entry in a standard's header may name in `backs_section` the heading of the part it backs. Such a part is in force once one of its own Decisions is ratified, whatever the rest of the standard stands at; every other part takes the standard's standing (`standings.part_standings`). `STANDARD_BACKED` checks each part: every `backs_section` names a heading, and where no Decision backs the whole standard, every top-level part is named by one. `engine-context-retrieval show` lists each named part with its standing. The code for parts was committed under `change:a-citation-names-its-version-by-number-or-pending-change`, since it shares files with that Change's retirement of `read_at_commit`. The Decision, `decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it`, is added here, and `guideline:writing-documents` and `registry:standings` state that a living standard stores `active` and reads as draft until a Decision backing it is ratified.

Carried here, since this Change alters `guideline:writing-documents` in this pull request: § Decisions, 7, gains a removal test for what a Decision holds, judges a passage by what it does rather than by the section it sits in, keeps evidence a reason rests on, and names `guardrail:token-efficiency` as the check that asks it. That part is backed by `decision:2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut`, named with `backs_section` in the guideline's header and added under `change:token-efficiency-checks-decisions-for-noise`; naming a Decision this pull request adds there also names this Change's Decision for § What Gets Recorded, the part this Change altered (`CHANGED_PART_BACKED`).

Later in the request, rule 7 is set out as a lead and four points: history is noise, now including an instruction for a one-time act already done, even in the Decision section; evidence stays; restatement is noise, with how a Decision's sections build on one another, where detail lives, and that context comes before what needs it; and a sentence a later name or heading refers back to is kept or rewritten. A later pass sharpens three points: the history point gains an example, a point ruling a name be changed once before release being spent once the rename is made, with any standing rule the act left behind kept; restatement is defined as the same detail or explanation given again, the copy cut being the one outside the section that owns it, with what it is not (a brief mention a later section expands, the Rationale's comparisons, an option's description and reasons, a Consequences bullet saying what changes); and a fifth point cuts an unsupported reason that carried no weight. A further pass says that a Rationale clause repeating the Challenge Statement's context or the ruling without weighing is restatement where it repeats their detail and a permitted mention where it only names the point, and that no clause inside an option's advantages or disadvantages is ever cut as restatement. Rule 4 gains one exception, the label on a reason no reader can check, and the Decision template's Rationale placeholder names it. Rule 7's points are backed by the same Decision, which grows to match under `change:token-efficiency-checks-decisions-for-noise`; rule 4's exception by `decision:2026-12-31-a-reason-no-reader-can-check-is-cited-tested-or-labelled-as-a-claim`, added under `change:our-own-files-are-cited-by-repository-and-path` and named with `backs_section` for § Decisions here. The restatement point also says that a Consequences bullet stating a fact does not own the reason that fact supplies to an option: a Rationale or option clause giving that reason is its only copy, and stays or moves under the option's advantages.

## Rationale

The request asked to retire the stored draft and compute a living standard's standing as a sealed record's already is, and to block any standard that would merge with no Decision behind it. The stored value copied what the marks hold, kept in step by hand, and had drifted in twenty-nine records across two repositories. The stored drafts change by kernel migration steps, never by hand. Later in the request, part-by-part standing was added to the same draft Decision, so a part backed by Decisions of its own takes its standing from them.

## Consequences

`guideline:members-and-grants` and `artifact-types/registry.md` are edited to match, under the Changes in this pull request that already alter them. A repository moving its kernel pin runs `engine-migrate` to store `active` where it stored draft; its standards backed by ratified Decisions read as active with no further edit. `STANDARD_BACKED` can no longer be lowered or waived.
