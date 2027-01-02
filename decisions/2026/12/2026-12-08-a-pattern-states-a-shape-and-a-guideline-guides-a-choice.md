---
decision_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f
decision_slug: 2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice
title: "A pattern states a shape to apply, and a guideline guides how to choose"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [documentation, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: c20daaaf-f59e-4e03-af0f-afad49ad8acf, document_title: "Standards live in guidelines, and Decisions explain them"}
  - {document_kind: decision, document_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, document_title: "Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks"}
---

# A pattern states a shape to apply, and a guideline guides how to choose

## Challenge Statement

Every standard had one kind, the guideline, and two different things were being written into it. Some sections walk an agent through a piece of work: the criteria that matter, how they rank, the trade-offs, and how to pick among the ways the work could go (how to organize a store's item schemas, say). Others state a shape to use and nothing to decide: the fields of a message and what each holds, the format of a file, the schema of an event, how a name is formed. The two are used differently. A shape is applied as stated, copied into the thing being built, and can be checked against an instance; guidance is followed by judgement. Mixed in one document, an agent looking for the shape of a message had to find it inside a guideline about sending messages, a tool reading a shape had to parse a guideline, and nothing told an author which of the two they were writing. The shapes also vary by discipline: what an HTTP response, an event's name or a database item looks like belongs to the disciplines that use them, not to every engine.

## Decision

1. **The kernel declares a `pattern` kind beside `guideline`.** Both are standards, each backed by a Decision (`STANDARD_BACKED`). A guideline guides how work is done and how to choose; a pattern states one shape to apply, with sections Applies To, Shape, Example and, optionally, a Conformance Question: one closed question a check asks of an instance. The fields, home and template: `artifact-types/registry.md` § Pattern; `templates/documents/pattern.template.md`; `engine-document new pattern`.
2. **Patterns sit under their type**, at `patterns/{pattern_type}/{slug}.md`, `pattern_type` naming a value of `registry:pattern-types` (`HOME_FIELD`). The kernel lists only types that hold in every discipline: `data-shape`, `interface`, `naming-format`, `question-set` and `repeatable-procedure`. A discipline's types are declared outside the kernel: by the standard module that holds the discipline's shared standards, or by the engine that alone uses them, each in its own `registries/pattern-types.md`. Every declaring source is read as one vocabulary, and a type is declared once (`VOCABULARY_EXTENSION`). Most patterns live in standard modules, which hold them at `patterns/{pattern_type}/{slug}.md` inside the standard module, of the kernel's types or their own.
3. **A guideline that states a shape moves it to a pattern** and cites it; a pattern that weighs options moves that to a guideline. The test is stated in `guideline:writing-documents` § Guidelines and Patterns, and checked by `guardrail:standard-form`, whose hybrid form asks each changed guideline and pattern one closed question.
4. **Neither a question set nor a playbook is a kind of its own.** Questions put to a person to draw out information are a pattern of type `question-set`: Applies To says who is asked, about what, and what the answers feed; Shape holds the questions with their follow-ups and when the asking is done. The rules for choosing and ordering the questions are guidance, so they sit in a section of the guideline for the asking, which cites the pattern. The answers are not a kind either: they land in the documents they feed. A repeatable way of carrying out a piece of work, applied as needed and with no record of its runs, is a pattern of type `repeatable-procedure`; steps a program tracks, with a run record, stay a `procedure`.
5. **The kernel's own guidelines were sorted by that test**: the shapes of an engine's message, of review findings, of a guardrail fixture, of an agent or skill definition source, of a list of engines, and of a stop-guard condition became patterns, and the tools that read them read the patterns.

## Rationale

A standard is easiest to use when its form says how to use it. Something to apply is looked up, copied and checked; something to follow is read through and weighed. Giving each its own kind lets an agent go straight to the shape it needs, lets a tool read a shape from a document whose whole purpose is that shape, and lets a check ask of an instance whether it follows the shape, which only makes sense where the standard is a shape. Guidelines get shorter and stay about judgement, which is what an agent needs from them.

The types stay out of the kernel because they belong to disciplines. Fixing a list of types in the kernel would freeze one discipline's view into every engine's release cycle, or grow without bound; letting each standard module add its own, with one home per type, keeps the kernel's list to the few types every discipline shares and lets a discipline's types change on its own cycle. Reading every source as one vocabulary, rather than a namespace per standard module, keeps a type's name the same wherever it is used, at the cost that two standard modules cannot both define one name, which the one-home rule wants anyway.

Two types belong in the kernel's list although they name no discipline, because every engine meets them whatever its discipline, and a type has one declarer: if a standard module declared them, every other engine that asks a person questions, or writes down a way of working, would have to select that standard module to use the type. Questions put to a person are a shape (who is asked, the questions, when the asking is done) with guidance beside it (which question to ask next), so they split along the line this Decision draws: the shape is a pattern and the guidance a guideline section. A way of carrying out work that is applied as needed and whose runs nobody tracks is a shape to apply too; what separates it from the `procedure` kind is the run record, which a reader can see, because a procedure is a YAML file of step slugs with runs recorded against it. Neither needs a kind of its own: no program reads a question's fields or a way of working's steps, and a kind whose fields nothing reads costs every writer and protects nothing.

**When to revisit:** when a standard proves to be both a shape and guidance that cannot be split without losing its sense; when two standard modules need one pattern-type name with different meanings; or when a program needs to read a question's or a step's fields, which would need fields a type cannot add today.

## Options Considered

### A `pattern` kind beside `guideline`, typed by a vocabulary that standard modules extend (chosen)

**Advantages**

- An agent finds a shape by kind and type without reading guidance around it, and a tool reads a shape from a document that holds nothing else.
- A pattern can carry a conformance question, so instances are checked against it by the same closed-question mechanism every other check uses.
- Guidelines keep only the guidance, so they are shorter and their purpose is plain.
- A discipline adds its own pattern types without a kernel change, and the kernel's list stays small.

**Disadvantages**

- Authors must tell the two apart; a section that is half shape and half guidance must be split, and the test can be argued at the margin (the guardrail escalates those).
- One more kind, home and index in every repository.
- A type name is global across the standard modules in force, so two disciplines cannot reuse one name.

### `question-set` declared by the standard module that holds the questions, not by the kernel

**Advantages**

- No kernel change; the type changes on that standard module's cycle.

**Disadvantages**

- Every other engine that asks a person questions must select that standard module to use the type, since a type has one declarer.

### A `question_set` kind and a `playbook` kind

**Advantages**

- Typed fields for each question and each step; a plain name for each.

**Disadvantages**

- No program reads a question's or a step's fields, so the typing costs every writer and protects nothing.
- A `playbook` kind beside `procedure` and `pattern` is the boundary that sorters, asked to place items among them, found hardest to see.
- No playbook document exists to need it.

### Keep one guideline kind, with a field or heading marking shape sections

**Advantages**

- No new kind; existing documents stay where they are.

**Disadvantages**

- A shape stays inside guidance, so an agent and a tool still search a guideline for it.
- A marker inside a document is easy to forget and hard to check, and gives a shape no type, home or conformance question of its own.

### A `pattern` kind with a fixed list of types in the kernel

**Advantages**

- One list to read; no merging of vocabularies.

**Disadvantages**

- Every discipline's types would wait on a kernel release, and the kernel would hold knowledge that belongs to disciplines.
- The list would grow with every discipline, most of it irrelevant to any one engine.

### Pattern types as each standard module's own namespace

**Advantages**

- Two standard modules may use one type name without conflict.

**Disadvantages**

- The same kind of shape would carry different names in different engines, and a type would be cited with its standard module, breaking the one name per thing the documents rely on.

## Consequences

- `engine-signal` reads each kind's fixed fields and the framing question from `pattern:engine-message`; `engine-review write-reviewers` copies `pattern:review-findings` § Shape into every reviewer.
- Every repository may hold `patterns/`, listed in `patterns/registry.md`; lint governs it where `.engine-lint.yaml` lists it.
- `guardrail:standard-form` runs over changed guidelines and patterns.
- `pattern` is a kernel kind, and its types, not the kind, are what standard modules declare.
- The engine catalog still lists only guidelines as an engine's standards (`backlog:catalog-lists-patterns`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
