---
guardrail_uuid: 308708dc-a816-4efe-95c2-7a16070cb644
guardrail_slug: token-efficiency
title: "Token Efficiency"
document_schema_version: 3
standing: active
review_pass: checklist
---

# Token Efficiency

Is the content at the right altitude, in the right file, without bloat?

## Checklist

- No preamble, recap or padding.
- Content an agent rarely needs is not placed in files every session loads (the root `CLAUDE.md`, index registries).
- Indexes stay thin: one line per entry.
- **A changed Decision holds no passage it loses nothing without** (`guideline:writing-documents` § Decisions, 7). Judge each passage by what it does, wherever it sits, under an option, in the Rationale or in the Decision section alike. Remove each passage in thought: if the Decision keeps its purpose, its clarity, its ruling, every reason for or against an option and the weighing between them, the passage is noise. Evidence a reason rests on, such as a trial result or a measurement, is never noise.
  - **History is cut**: history, a narrative of how the Decision came to be (how a view was formed, what was tried), that bears on nothing in the ruling, and an instruction for a one-time act already done, even in the Decision section (a point ruling a name be changed once, before release, is spent once the rename is made); any standing rule the act left behind stays, and where one sentence holds both, only the spent part is cut. A Consequences bullet stating what the Decision brings about is never history, whether the change carrying it out lands with the Decision or later.
  - **Nothing is restated**: the same detail or explanation is not given again. Name the copy to cut by the section that owns the detail (an option's reasons under the option, the weighing in the Rationale, what changes in the Consequences), and keep the owner's. Context a reader needs first may come early; an earlier section, such as the Challenge Statement, may name a point it does not spell out, and spells out detail only where that is its role. A Rationale clause that repeats the Challenge Statement's context or the ruling without weighing options is restatement where it repeats their detail, and a permitted mention where it only names the point to anchor the reasons that follow; a Rationale copy of a ruling is flagged only where the Decision section states that ruling. A Rationale clause that repeats an option's own reason follows the same rule: where it names the reason only as the premise of a weighing that compares the options, it is a permitted anchor; where it repeats the reason's detail, or restates it without weighing, it is restatement. Never restatement: a brief mention a later section expands; a comparison or weighing of options in the Rationale, a cost weighed against a benefit of the chosen course included even where no competing option is listed; an option's description; a Consequences bullet saying what changes as a result, even where it names what was chosen. An option's advantages and disadvantages are never flagged as restatement, nor any clause inside one, whatever another section says. A Consequences bullet stating a fact does not own the reason that fact gives an option: a Rationale or option clause giving that reason is its only copy, and stays or moves under the option's advantages, never flagged as restating the bullet. A comparison given a second time within the Rationale is restatement.
  - **A reason is not left in the ruling**: a sentence in the Decision section that explains why, rather than stating what must happen, is a reason, and is flagged to move to the Rationale.
  - **An unsupported reason that carried no weight is cut**: a reason no reader can check that the Rationale sets aside or gives no weight. One that carried weight is cited, tested, or labelled and attributed (`guideline:sourcing-and-citation` § A Reason No Reader Can Check).
  - **A cut leaves no dangling reference**: a sentence a later name or heading refers back to is kept, or rewritten so the reference still finds what it names.

## Findings

Per `pattern:review-findings`. Findings are `advisory`, except two that are `violation`: the root `CLAUDE.md` growing with content that belongs elsewhere, and a passage in a changed Decision that the removal test finds to be noise, history and restatement included, named with the passage.
