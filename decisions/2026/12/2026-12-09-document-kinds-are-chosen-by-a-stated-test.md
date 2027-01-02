---
decision_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97
decision_slug: 2026-12-09-document-kinds-are-chosen-by-a-stated-test
title: "A document's kind is chosen by a stated test, and a checklist is a kind of its own"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-09
concerns: [documentation, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T15:48:27Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
revises:
  - {document_kind: decision, document_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, document_title: "A pattern states a shape to apply, and a guideline guides how to choose", section: Decision}
cites_decisions:
  - {document_kind: decision, document_uuid: 07fe331f-ee4b-4675-9537-a35bb80221bc, document_title: "A procedure declares its steps, and a run records each one"}
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# A document's kind is chosen by a stated test, and a checklist is a kind of its own

## Challenge Statement

The kernel's standards say that what a reader applies is stated as a pattern and only what needs judgement stays a guideline, and guidelines are converted to match. The kernel's own definitions leave the line between kinds blurred in six places, each of which decides where large amounts of content go:

1. A `repeatable-procedure` and a `question-set` are both defined as patterns without a test separating them from each other or from a guideline, which is also "how a kind of work is done"; the same step list could be filed as either.
2. A choice settled by conditions alone (if this cause, then that home; if this case, then that status) has no form: it reads like a shape but states a choice, and would be misfiled as a `data-shape`.
3. Checklists, such as the checks a received input must pass before it is accepted, sit between three kinds: a guardrail judges a change in review, a pattern carries at most one conformance question, and a guideline weighs. Nothing sends an author to any of them.
4. A `repeatable-procedure` pattern and a `procedure` document differ only in whether runs are tracked, and a procedure's YAML holds step slugs with no prose, so where a tracked procedure's step meanings live is unstated.
5. A `project-layout` pattern type, which the kernel does not declare and an engine may, overlaps `data-shape`: a configuration file is data one party writes and another reads, yet also part of a layout.
6. Tables of values with per-value data (a layers table, a table of numbered rules) read like shapes but are vocabularies, and the same values can be tabled twice; the kernel's own `guideline:model-pinning` tables the capability grades that `registry:capability-grades` holds.

Left open, every conversion re-argues these cases, and two authors converting the same guideline produce different documents.

## Decision

This Decision settles six boundaries: a procedure and a question set are distinct by intent and combined only when DRY of intent says so; a decision table is a section form of a guideline, with a template; a checklist is its own kind unless an existing kind fits, with a rule for when to use and create one; a repeatable-procedure pattern is the procedure to apply and a procedure document an applied instance or ad hoc, in the standard form; the project-layout and data-shape boundary is settled, with the type in the kernel if needed; and per-value tables belong in registries.

1. **A document's kind is chosen by a decision table**, `guideline:writing-documents` § Choosing a Document's Kind: what the content is, the kind it is written as, and why. Applied content is preferred over weighed content: what a reader applies as stated is a pattern, a checklist or a registry, a guideline keeps only what needs judgement and cites them, and a guideline section that meets another row's test is split out. This replaces the two-way rule that a guideline section is either guidance or a shape for a pattern. Content that fits no row is a backlog item until it recurs and a kind is declared for it.
2. **A procedure and a question set are distinct by intent.** A `repeatable-procedure` is actions carried out; a `question-set` is an interview, questions asked of a person. A procedure that asks at a step cites the question set there. Two documents are combined only when the same change would always drive both. An ordered list of actions carried out without weighing is a `repeatable-procedure` pattern even where a step says to stop and raise something (`registry:pattern-types`).
3. **A decision table is a section form of a guideline**, not a pattern type or a registry: conditions, then the choice, then why; rows that do not overlap; a last row for any other case; one table per choice, cited elsewhere. The guideline template carries the form (`guideline:writing-documents` § Decision Tables; `templates/documents/guideline.template.md`).
4. **The kernel declares a `checklist` kind**: closed questions asked together of one subject (an input received, work before it is handed on, a release) at one named point, with a fixed outcome when one is answered no. A change in review is never its subject: checks of a change are guardrails. The kind, home and template: `artifact-types/registry.md` § Checklist; `templates/documents/checklist.template.md`; `engine-document new checklist`.
   - **Home**, by `guideline:document-kind-standard` § Where a Kind Lives: the kernel, because kernel tools read its own fields (lint's `STANDARD_BACKED` reads `related_records`; the context tool reads `enforces`) and any repository may hold checklists, the kernel's included.
   - **Readers of each field:** `checklist_uuid`, `checklist_slug`, `title`: lint's identity checks and the context tool's index; `scope`: lint and the loader; `standing`: lint against `registry:standings`, and the context tool, which shows it in every answer; `enforces`: the context tool, which lists a checklist as governing the standards it checks; `related_records`: `STANDARD_BACKED`, which needs the backing Decision; `principles`: the principle notices and the context tool.
   - **Readers of each section:** Applies To, Items and When an Item Fails: the session applying the checklist at its point, which reads the subject, asks the items and acts on a no; lint's section check holds the three in order.
   - **Retirement:** if no repository holds a checklist document on 2027-06-09, six months after admission, review removes the kind by the steps of `guideline:document-kind-standard` § Retiring a Kind.
   - **Sort test** (`guideline:document-kind-standard` § Adding a Kind, 5): twenty-four items, extracted by a session that wrote no purpose sentence from guidelines, guardrails, registries and patterns across the kernel, the standards repository and four engines, were sorted by two blind sessions on two models among ten neighbours by purpose sentence alone: guideline, decision-table section, the pattern types `data-shape`, `project-layout`, `repeatable-procedure` and `question-set`, procedure, checklist, guardrail and registry. The sessions agreed on 20 of 24. Both put both `project-layout` items there, and both put both intake and pre-ratification check lists among checklists. The four disagreements lay at a checklist's edges: one conformance question with a revise-and-ask-again loop (checklist or `repeatable-procedure`), a use case's acceptance requirements (checklist or `data-shape`), the questions a namer answers before proposing a name (checklist or `question-set`), and a table of repositories with what each owns (registry or `project-layout`). The kind table, applied afterwards by the proposing session, gives one session's answers on all four; the first two are settled in `guideline:writing-documents` § Choosing a Document's Kind, rule 5: a checklist holds no actions, so the loop is a `repeatable-procedure` that asks the question, and an item asking whether a subject holds its required content cites that content's `data-shape`.
5. **A `repeatable-procedure` pattern is the procedure to apply; a `procedure` document is a run-tracked use of one**: an applied instance whose steps are the pattern's and whose `governed_by` names it, or an ad hoc procedure with no pattern, still written to the procedure kind's form, its `governed_by` naming the document that states its steps' meanings (`artifact-types/registry.md` § Procedure and Procedure Run).
6. **`project-layout` is a kernel pattern type**, beside `data-shape`, and the boundary is written into both rows of `registry:pattern-types`: a `data-shape` is the internal content of one file, record or message (its fields, format, schema); a `project-layout` is which files and directories a project holds, what each holds and how they connect, citing a `data-shape` for any one file's content and never restating it. An engine that declares `project-layout` itself removes its row when it moves its kernel pin past this Decision, since a type is declared once (`VOCABULARY_EXTENSION`).
7. **A table of values with per-value data is a registry**, and is checked for an existing registry of the same values before it is added: a second table of the same values is a duplicate, and rows or columns are added to the existing registry, or it is cited (`guideline:writing-documents` § Choosing a Document's Kind, rule 6).

This revises § Decision, items 2, 3 and 4, of `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`: the kernel's pattern types now include `project-layout`; a guideline section is sorted among every kind by the decision table, not only between guidance and a shape; what separates a `repeatable-procedure` from a `procedure` is now stated as an applied instance and its pattern; and a checklist is a kind although a question set and a playbook are not.

## Rationale

The aim is that two authors handed the same content file it the same way, and that what an agent applies is stated where it can be applied. Each of the six rulings draws its line on how the content is used, not on how it looks, because that is what decides where a reader looks for it and what a check can ask of it.

A procedure and a question set look alike (both are ordered lists) but are used for different ends: one is carried out, the other is asked of a person and its answers feed documents. Their intent differs, so a change to one does not necessarily drive the other, and keeping them apart follows the same test of shared intent the standards use everywhere else; joining them is allowed exactly when that test says they change together.

A decision table states a choice, so it stays in the guideline for the choice; making it a pattern would put guidance in a kind meant for shapes and send a reader to two places for one decision. Giving it a recognized form and a template makes the choice checkable (rows do not overlap, every case is covered) without inventing a kind.

A checklist differs from every existing kind in a way a reader can see. A guardrail is run by the review battery over a change; an intake checklist is asked by the session that receives something, before any change exists. A pattern carries one conformance question about its own shape; a checklist gathers several, from several standards, at one point, and says what happens when one fails. A guideline weighs; a checklist only asks. `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice` declined kinds for question sets and playbooks because no program reads their fields and the pattern kind holds them well; a checklist is different because kernel tools read its fields (its backing Decision, the standards it enforces), and neither the pattern nor the guideline shape holds its subject, its point or its outcome on failure. Filing it in either would put applied checks inside guidance, the very mix the conversion removes.

Tying a procedure document to the pattern it applies gives a tracked procedure's steps one home for their meanings, and keeps the pattern the single statement of how the work is done whether or not its runs are tracked.

The layout boundary is drawn at one file because a file's content is read on its own and can be checked against a schema, while a layout is about where files sit and how they join. The type belongs in the kernel because every discipline's projects have layouts, the kernel's own engine repositories and standard modules included, and the boundary has to be stated beside `data-shape` to be stated at all.

Per-value tables are vocabularies: other documents cite their values, and a vocabulary has one home so it cannot drift. Checking for an existing registry before adding one is what keeps the conversion from multiplying the copies it is meant to remove.

**When to revisit:** when a body of content meets two rows of the decision table and cannot be split without losing its sense; when a program needs to read a checklist's items as fields; when a checklist and a guardrail prove to be the same check asked at two points and want one document; when a project layout cannot be stated without restating a file's content; or on 2027-06-09, if no checklist document exists.

## Options Considered

### Settle each boundary in the kernel's standards, with a `checklist` kind and a decision-table section form (chosen)

**Advantages**

- One table tells an author which kind any content is, so conversions across engines file the same content the same way.
- Applied content leaves the guidelines, which become shorter and keep only judgement.
- A checklist has sections for its subject, its point and its outcome on failure, which no other kind holds, and names the standards it checks, so the context tool lists it beside them.
- A decision table keeps a choice in one guideline, checkable for overlap and completeness, without a new kind.
- The layout boundary sits beside the data-shape definition, where both readers and the standard-form review find it.

**Disadvantages**

- One more kind, home and template in every repository, and code that lists the standard kinds must include it.
- Authors must tell a checklist from a guardrail; checks asked both at intake and in review may be written twice until a case shows they want one document.
- The sort test showed the checklist's edges with `repeatable-procedure`, `data-shape` and `question-set` need the guideline's rule, not the purpose sentence alone.
- An engine that declared `project-layout` must remove its row when it moves its kernel pin.

### Write checklists as guardrails

**Advantages**

- No new kind; the review battery already runs guardrails, renders their reviewers and keeps run logs, so a checklist would gain reviewer agents, findings and catch counts for free.
- One place to look for every closed check.

**Disadvantages**

- A guardrail is asked of a change by the battery before a pull request; an intake checklist is asked of something received, before any change exists, by the session receiving it.
- Selection by changed surfaces, reviewer agents and run logs do not apply to an intake, so each such guardrail would be one the battery never runs, and its run log would count nothing.

### Write checklists as patterns, with several conformance questions

**Advantages**

- No new kind; the pattern kind already carries a closed question, and its catalog, template and lint already exist.

**Disadvantages**

- A pattern states one shape; a checklist checks one subject against several standards and has no shape of its own.
- A pattern has no place for the point at which the questions are asked or the outcome when one fails.

### Write checklists as sections of the guideline for the work

**Advantages**

- No new document; the checks sit beside the guidance a reader is already reading.

**Disadvantages**

- A guideline weighs; closed checks inside it are applied content in a judgement document, which § Choosing a Document's Kind moves out.
- No tool can read which standards the checks enforce, so the context tool cannot list them as governing.

### Declare a `decision-table` pattern type

**Advantages**

- A choice settled by conditions would be applied like a shape and could carry a conformance question.

**Disadvantages**

- A decision table states a choice, which is guideline content; as a pattern it would split one decision between a guideline and a pattern.
- It would blur the line the pattern kind exists to draw.

### Leave `project-layout` to an engine that declares it, and state the boundary there

**Advantages**

- No kernel change; the type changes on that engine's cycle.

**Disadvantages**

- The boundary with `data-shape` would be stated away from the type it bounds, where other engines never read it.
- Every other discipline that states a project's layout would have to select that engine's standards to use the type, since a type has one declarer.

### Leave the boundaries to judgement, case by case

**Advantages**

- Nothing to write or maintain now, and authors keep room for content at the margin that no rule foresaw.

**Disadvantages**

- Each conversion re-argues the same six cases, and two authors file the same content differently, which is the divergence the conversion is meant to end.

## Consequences

- `guideline:writing-documents` gains § Choosing a Document's Kind and § Decision Tables; `registry:pattern-types` gains `project-layout` and a membership test in each of the rows the boundaries touch; `artifact-types/registry.md` gains § Checklist and the procedure's relation to its pattern; the guideline template gains the decision-table form; `templates/documents/checklist.template.md` is new.
- Lint treats a checklist as a standard (`STANDARD_BACKED`); the catalog lists checklists among a standard module's standards; the context tool reads a checklist as a governing document; the measures count checklists among the standards.
- An engine that declares `project-layout` in its own `registries/pattern-types.md` removes that row in the change that moves its kernel pin past this Decision; its patterns stay where they are.
- Engines converting their guidelines file checks of a received input as checklists, checks of a change in review as guardrails, numbered rule and layer tables as registries (after looking for an existing one), and step lists as `repeatable-procedure` patterns.
- The standards repository's catalog of kinds gains `checklist`, with its purpose sentence and the kernel as declarer, when the catalog is written; on 2026-12-09 its `registries/` held only `domains.md`, `stacks.md` and the index, and no catalog of kinds.
- Open work: `guardrail:standard-form` does not yet ask whether a changed guideline holds a checklist, a decision table out of form or a per-value table (`backlog:standard-form-asks-the-kind-boundaries`); the kernel's own per-value tables move to registries (`backlog:kernel-per-value-tables-to-registries`); the kernel's guidelines are sorted by every row of the kind table (`backlog:sort-the-kernels-guidelines-by-kind`); the code's lists of standard kinds are read from the declarations (`backlog:standard-kinds-are-declared-once`); and the catalog of kinds lists `checklist` (`backlog:the-catalog-of-kinds-lists-checklist`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
