---
decision_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97
decision_slug: 2026-12-09-record-kinds-are-chosen-by-a-stated-test
title: "A record's kind is chosen by a stated test, and a checklist is a kind of its own"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [documentation, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T11:05:00Z"}
revises:
  - {record_kind: decision, record_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, record_title: "A pattern states a shape to apply, and a guideline guides how to choose", section: Decision}
related_records:
  - {record_kind: decision, record_uuid: 07fe331f-ee4b-4675-9537-a35bb80221bc, record_title: "A procedure declares its steps, and a run records each one"}
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# A record's kind is chosen by a stated test, and a checklist is a kind of its own

## Challenge Statement

Engines are converting their guidelines into patterns, so that what a reader applies is stated as a shape and only what needs judgement stays a guideline. A review of three engines' guidelines found the line between the kinds blurred in six places, each of which decides where large amounts of content go:

1. A `repeatable-procedure` and a `question-set` were both defined as patterns without a test separating them from each other or from a guideline, which is also "how a kind of work is done"; the same step list could be filed as either.
2. A choice settled by conditions alone (if this cause, then that home; if this case, then that status) had no form: it reads like a shape but states a choice, and would have been misfiled as a `data-shape`.
3. Checklists, such as the checks a received input must pass before it is accepted, sat between three kinds: a guardrail judges a change in review, a pattern carries at most one conformance question, and a guideline weighs. Nothing sent an author to any of them.
4. A `repeatable-procedure` pattern and a `procedure` record differed only in whether runs are tracked, and a procedure's YAML holds step slugs with no prose, so where a tracked procedure's step meanings live was unstated.
5. A `project-layout` type declared by one engine overlapped `data-shape`: a configuration file is data one party writes and another reads, yet also part of a layout.
6. Tables of values with per-value data (a layers table, a table of numbered rules) read like shapes, but are vocabularies; the same values were also tabled in more than one guideline.

Left open, every conversion would re-argue these cases, and two authors converting the same guideline would produce different records.

## Decision

1. **A record's kind is chosen by a decision table**, `guideline:writing-records` § Choosing a Record's Kind: what the content is, the kind it is written as, and why. Applied content is preferred over weighed content: what a reader applies as stated is a pattern, a checklist or a registry, a guideline keeps only what needs judgement and cites them, and a guideline section that meets another row's test is split out. Content that fits no row waits for a kind to be declared.
2. **A procedure and a question set are distinct by intent.** A `repeatable-procedure` is actions carried out; a `question-set` is an interview, questions asked of a person. A procedure that asks at a step cites the question set there. Two records are combined only when the same change would always drive both. An ordered list of actions carried out without weighing is a `repeatable-procedure` pattern even where a step says to stop and raise something (`registry:pattern-types`).
3. **A decision table is a section form of a guideline**, not a pattern type or a registry: conditions, then the choice, then why; rows that do not overlap; a last row for any other case; one table per choice, cited elsewhere. The guideline template carries the form (`guideline:writing-records` § Decision Tables; `templates/records/guideline.template.md`).
4. **The kernel declares a `checklist` kind**: closed questions asked together of one subject (an input received, work before it is handed on, a release) at one named point, with a fixed outcome when one is answered no. Its sections are Applies To, Items and When an Item Fails; `enforces` names the standards its items check; it is a standard, so it names the Decision that backs it (`STANDARD_BACKED`). A change in review is never its subject: those checks are guardrails, narrow or general. The kind, home and template: `artifact-types/registry.md` § Checklist; `templates/records/checklist.template.md`; `engine-record new checklist`.
5. **A `repeatable-procedure` pattern is the procedure to apply; a `procedure` record is a run-tracked use of one**: an applied instance whose steps are the pattern's and whose `governed_by` names it, or an ad hoc procedure with no pattern, still written to the procedure kind's form, its `governed_by` naming where its steps' meanings are stated (`artifact-types/registry.md` § Procedure and Procedure Run).
6. **`project-layout` is a kernel pattern type**, beside `data-shape`, and the boundary is written into both rows of `registry:pattern-types`: a `data-shape` is the internal content of one file, record or message (its fields, format, schema); a `project-layout` is which files and directories a project holds, what each holds and how they connect, citing a `data-shape` for any one file's content and never restating it. An engine that declares `project-layout` itself removes its row when it moves its kernel pin past this Decision, since a type is declared once (`VOCABULARY_EXTENSION`).
7. **A table of values with per-value data is a registry**, and is checked for an existing registry of the same values before it is added: a second table of the same values is a duplicate, and rows or columns are added to the existing registry, or it is cited (`guideline:writing-records` § Choosing a Record's Kind, rule 6).

This revises § Decision, item 4, of `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`: what separates a `repeatable-procedure` from a `procedure` is now stated as an applied instance and its pattern, and a checklist is a kind although a question set and a playbook are not.

## Rationale

The aim is that two authors handed the same content file it the same way, and that what an agent applies is stated where it can be applied. Each of the six rulings draws its line on how the content is used, not on how it looks, because that is what decides where a reader looks for it and what a check can ask of it.

A procedure and a question set look alike (both are ordered lists) but are used for different ends: one is carried out, the other is asked of a person and its answers feed records. Their intent differs, so a change to one does not necessarily drive the other, and keeping them apart follows the same test of shared intent the standards use everywhere else; joining them is allowed exactly when that test says they change together.

A decision table states a choice, so it stays in the guideline for the choice; making it a pattern would put guidance in a kind meant for shapes and send a reader to two places for one decision. Giving it a recognized form and a template makes the choice checkable (rows do not overlap, every case is covered) without inventing a kind.

A checklist differs from every existing kind in a way a reader can see. A guardrail is run by the review battery over a change; an intake checklist is asked by the session that receives something, before any change exists. A pattern carries one conformance question about its own shape; a checklist gathers several, from several standards, at one point, and says what happens when one fails. A guideline weighs; a checklist only asks. The earlier ruling declined kinds for question sets and playbooks because no program reads their fields and the pattern kind holds them well; a checklist is different because neither the pattern nor the guideline shape holds its subject, its point or its outcome on failure, and filing it in either would put applied checks inside guidance, the very mix the conversion removes.

Tying a procedure record to the pattern it applies gives a tracked procedure's steps one home for their meanings, and keeps the pattern the single statement of how the work is done whether or not its runs are tracked.

The layout boundary is drawn at one file because a file's content is read on its own and can be checked against a schema, while a layout is about where files sit and how they join. The type belongs in the kernel because every discipline's projects have layouts, the kernel's own engine repositories and standard modules included, and the boundary has to be stated beside `data-shape` to be stated at all.

Per-value tables are vocabularies: other records cite their values, and a vocabulary has one home so it cannot drift. Checking for an existing registry before adding one is what keeps the conversion from multiplying the copies it is meant to remove.

**When to revisit:** when a body of content meets two rows of the decision table and cannot be split without losing its sense; when a program needs to read a checklist's items as fields; when a checklist and a guardrail prove to be the same check asked at two points and want one record; or when a project layout cannot be stated without restating a file's content.

## Options Considered

### Settle each boundary in the kernel's standards, with a `checklist` kind and a decision-table section form (chosen)

**Advantages**

- One table tells an author which kind any content is, so conversions across engines file the same content the same way.
- Applied content leaves the guidelines, which become shorter and keep only judgement.
- A checklist has sections for its subject, its point and its outcome on failure, which no other kind holds, and can name the standards it checks.
- A decision table keeps a choice in one guideline, checkable for overlap and completeness, without a new kind.
- The layout boundary sits beside the data-shape definition, where both readers and the standard-form review find it.

**Disadvantages**

- One more kind, home and template in every repository, and code that lists the standard kinds must include it.
- Authors must tell a checklist from a guardrail; checks asked both at intake and in review may be written twice until a case shows they want one record.
- An engine that declared `project-layout` must remove its row when it moves its kernel pin.

### Write checklists as guardrails

**Advantages**

- No new kind; the review battery already runs guardrails and renders their reviewers.

**Disadvantages**

- A guardrail is asked of a change by the battery before a pull request; an intake checklist is asked of something received, before any change exists, by the session receiving it.
- Selection by changed surfaces, reviewer agents and run logs do not apply to an intake, so each such guardrail would be one the battery never runs.

### Write checklists as patterns, with several conformance questions

**Advantages**

- No new kind; the pattern kind already carries a closed question.

**Disadvantages**

- A pattern states one shape; a checklist checks one subject against several standards and has no shape of its own.
- A pattern has no place for the point at which the questions are asked or the outcome when one fails.

### Declare a `decision-table` pattern type

**Advantages**

- A choice settled by conditions would be applied like a shape and could carry a conformance question.

**Disadvantages**

- A decision table states a choice, which is guideline content; as a pattern it would split one decision between a guideline and a pattern.
- It would blur the line the pattern kind exists to draw.

### Leave `project-layout` to the engine that declared it, and state the boundary there

**Advantages**

- No kernel change; the type changes on that engine's cycle.

**Disadvantages**

- The boundary with `data-shape` would be stated away from the type it bounds, where other engines never read it.
- Every other discipline that states a project's layout would have to select that engine's standards to use the type, since a type has one declarer.

### Leave the boundaries to judgement, case by case

**Advantages**

- Nothing to write or maintain now.

**Disadvantages**

- Each conversion re-argues the same six cases, and two authors file the same content differently, which is the divergence the conversion is meant to end.

## Consequences

- `guideline:writing-records` gains § Choosing a Record's Kind and § Decision Tables; `registry:pattern-types` gains `project-layout` and a membership test in each of the rows the boundaries touch; `artifact-types/registry.md` gains § Checklist and the procedure's relation to its pattern; the guideline template gains the decision-table form; `templates/records/checklist.template.md` is new.
- Lint treats a checklist as a standard (`STANDARD_BACKED`); the catalog lists checklists among a standard module's standards; the context tool reads a checklist as a governing record; the measures count checklists among the standards.
- The software implementation engine removes its own `project-layout` row from its `registries/pattern-types.md` in the change that moves its kernel pin past this Decision; its `project-layout` patterns stay where they are.
- Engines converting their guidelines file checks of a received input as checklists, checks of a change in review as guardrails, numbered rule and layer tables as registries (after looking for an existing one), and step lists as `repeatable-procedure` patterns.
- `guardrail:standard-form` does not yet ask whether a changed guideline holds a checklist, a decision table out of form or a per-value table (`backlog:standard-form-asks-the-kind-boundaries`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
