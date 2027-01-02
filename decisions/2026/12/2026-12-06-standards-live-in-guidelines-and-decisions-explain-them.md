---
decision_uuid: c20daaaf-f59e-4e03-af0f-afad49ad8acf
decision_slug: 2026-12-06-standards-live-in-guidelines-and-decisions-explain-them
title: "Standards live in guidelines, and Decisions explain them"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-06
concerns: [documentation, repository-structure, decision-records]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [da5c65098fce506c99e46bda0730e2cad24755c8, 5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# Standards live in guidelines, and Decisions explain them

## Challenge Statement

The kernel's standards had no document kind of their own. How the review battery runs and where a change belongs were explanatory documents under `docs/`, exempt from the document header and the index checks, and several Decisions held the rules a session follows in their Decision sections. A session doing ordinary work had to open Decisions to find what to do, nothing told it where a standard would be found, and nothing checked that a standard had a Decision behind it.

## Decision

1. **The kernel declares a `guideline` kind**: a standing, living Markdown document at `guidelines/{slug}.md`, listed in `guidelines/registry.md`, with `guideline_uuid`, `guideline_slug`, `title`, `standing` and, optionally, `related_records`. `engine-document new guideline` creates one from `templates/documents/guideline.template.md`; lint checks its header and its index like every other kind. The engine scaffold gives each engine an empty `guidelines/registry.md`.
2. **A guideline holds a standard complete.** Everything a session needs to do the work it governs is in the guideline, or in the registry or pattern it names. A binding statement is written there as one and names the lint check or guardrail that enforces it, when one does.
3. **A Decision explains; it is not a standard.** It records why a standard is shaped as it is, at the time it was decided. A guideline may cite a Decision for why, but following the guideline never requires opening one.
4. **Every standard is backed by a Decision.** A guideline, and every registry that is not an index, names at least one Decision behind it; lint flags one that names none (`STANDARD_BACKED`). Decisions are ratified; standards are not: a standard is governed by the Decisions that back it.
5. **No separate rule kind.** Binding statements live in guidelines (§ Rationale).

How a standard and its Decisions are written: `guideline:writing-documents`.

## Rationale

Decisions and standards answer different questions. A Decision says why something was done a particular way at a particular time; a standard says what to do now. Rules belong to the standards, and the standards need a standardized home that is easy to find, where a session can expect the relevant information to be. Explaining a choice in a Decision is right, but usual work should never require reading one, so the rules move to guidelines and registries, and each Decision keeps the why.

The relationship also runs the other way: no standard is written without a Decision behind it. That is what makes a standard trustworthy and reconsiderable. A member ratifies the Decision, with its options and reasons in view, and the standard follows from it; ratifying each standard file separately would duplicate the approval and detach it from the reasoning. Requiring every standard to name its Decision lets lint catch a standard that was written without one, which is cheaper and more reliable than a reviewer noticing.

A separate rule kind was weighed against this. A rule kind would separate rules from guidelines: a rule as a binding, checkable statement with a severity, a configuration key that may narrow it, the guardrails that enforce it and the principles it rests on, and a guideline as a way of deciding or writing. In the kernel every binding statement is already enforced by a lint check or a guardrail, whose own document or code holds how it is decided; severities are set per repository in `.engine-lint.yaml`, not per statement; principles belong to the standards layer, not to the kernel; and a workspace narrows a standard by an override of the standard module it selects, not by a per-rule key. A rule kind here would be a second home for statements a guideline already holds and a check already enforces.

**When to revisit:** when a kernel binding statement needs its own severity, its own narrowing key, or several enforcing checks, which is when a rule kind would carry something a guideline cannot.

## Options Considered

### A guideline kind holding binding statements, each backed by a Decision (chosen)

**Advantages**

- One kind and one index for every kernel standard, so a session looks in one place and knows what it will find there.
- Usual work reads only guidelines and registries; Decisions are opened only to understand or change a standard.
- Engines get the same kind and place for their own standards from the scaffold.
- Every standard traces to a ratified Decision, and lint catches one that does not.

**Disadvantages**

- A binding statement is told from guidance by its wording, not by a field.
- Moving the rules out of Decisions and `docs/` is a one-time cost across every open branch.

### A guideline kind and a rule kind

**Advantages**

- Binding statements are listed apart, each with its own fields.

**Disadvantages**

- Each rule repeats what its lint check or guardrail already decides, a second home for the same statement.
- It carries fields the kernel has no use for: severities live per repository, narrowing happens by an override of a standard module, and principles belong to the standards layer.

### Keep standards in `docs/` and in Decisions

**Advantages**

- Nothing moves.

**Disadvantages**

- Standards stay unchecked and scattered, with no expected home.
- Usual work keeps needing Decisions, which hold reasoning a session doing the work does not need.
- Nothing shows which standards have a Decision behind them.

## Consequences

- The kernel's explanatory documents move into guidelines, and rules held in Decisions move to the guidelines and registries they govern, each Decision keeping only why.
- Every vocabulary registry and guideline names its Decision; `STANDARD_BACKED` keeps it so.
- Engines created from the scaffold carry `guidelines/` from the start.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
