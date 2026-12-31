---
guideline_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5
guideline_slug: writing-documents
title: "Writing Documents"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 20de4edd-61ce-4074-9da9-8eb5cbad93ac, document_title: "A Decision carries its reasons in its options and Rationale, and documents hold only what serves them"}
  - {document_kind: decision, document_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, document_title: "Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two"}
  - {document_kind: decision, document_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, document_title: "A pattern states a shape to apply, and a guideline guides how to choose"}
  - {document_kind: decision, document_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, document_title: "A document's kind is chosen by a stated test, and a checklist is a kind of its own"}
  - {document_kind: decision, document_uuid: d71a421a-2164-481c-a0cf-3ff965078097, document_title: "A living standard takes its standing from the Decisions that back it", backs_section: "What Gets Recorded"}
  - {document_kind: decision, document_uuid: 06f5f420-868a-41df-bb34-18fc19554550, document_title: "A passage a Decision loses nothing without is cut, and token-efficiency checks every changed Decision for one", backs_section: "Decisions"}
  - {document_kind: decision, document_uuid: 1567792d-cacb-4dab-b59a-e5c5217393f0, document_title: "A reason no reader can check is cited or tested, or labelled as the claim of the member who holds it", backs_section: "Decisions"}
---

# Writing Documents

How the content of a document is written: what a Decision holds and how a member's reasoning reaches it, which kind a piece of content is (a guideline, a pattern, a checklist, a registry or another), what backs a standard, and what every document leaves out. Read it before writing or editing a Decision, a guideline, a pattern, a checklist, a principle, a registry or a backlog item. Each kind's fields and sections: `artifact-types/registry.md`. Why documents are written this way: `decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave` and `decision:2026-12-06-standards-live-in-guidelines-and-decisions-explain-them`.

## Decisions

1. **A Decision stands on its own.** A reader understands the challenge, the ruling, the options and the reasons from the record alone. It cites documents and repository paths its repository can resolve, and never a path in a workspace or a working paper.
2. **Every option carries its full advantages and disadvantages.** Each reason a member gave for or against an option is written under that option, stated fully enough to be weighed later without the conversation it came from: what it gains or costs, for whom, and when it would matter. A line or two per side is a sign that reasons are missing.
3. **The Rationale bridges the options.** It states the overall perspective that decided the ruling, then connects, compares and contrasts the reasons listed under the options, so the detail reads as one argument. It ends with `**When to revisit:**`.
4. **The reasoning is the record's own prose.** A member's reasons are rewritten in plain sentences, correcting what a transcription got wrong. A Decision never quotes a member as a reason, never attributes a reason inline ("the maintainer said"), save the label on a reason no reader can check (`guideline:sourcing-and-citation` § A Reason No Reader Can Check), and never narrates who asked what on which date; the ratification mark is the one place a statement is cited.
5. **Authors and Contributors names the members**, each by `member_uuid` in backticks: the authors who made the ruling, and the contributors whose options or reasons were weighed. Agents are not members and are not listed. Where the member's `other.decision_citation` is `name-and-member-uuid` (`task config -- get other.decision_citation --member-uuid …`, which applies the repository's limit) and the repository may hold personal data (`personal_data_permitted`), the name appears beside the UUID; the kernel, an engine and the standards repository hold no personal data, so there it is the UUID alone (`guideline:configuration` § Group Configuration). Lint checks the section is present (`SECTIONS`).
6. **A rule a session needs for usual work lives in the guideline or registry it governs.** The Decision summarizes it and cites that home; following the standard never requires opening the Decision.
7. **A Decision holds only what its point needs.** A passage is judged by what it does, never by the section it sits in. Test each passage by taking it out: if the Decision loses nothing of its purpose, its clarity, its ruling, any reason for or against an option, or the weighing between them, the passage is noise and is cut, however true. `guardrail:token-efficiency` asks the test of every changed Decision.
   - **History is noise.** A passage that records how a view was formed or an act already done, and bears on nothing in the ruling, is noise wherever it sits: under an option, in the Rationale or in the Decision section. An instruction for a one-time act that is already done is history too, even in the Decision section: a point that rules a name be changed once, before release, is spent once the rename is made, and what stays is any standing rule the act left behind, such as how such names are formed. Names never released are never cited ("renamed from …").
   - **Evidence stays.** Evidence a reason rests on, such as a trial result or a measurement, bears on the decision.
   - **An unsupported reason stays only where it carried weight.** A reason no reader can check that the Rationale sets aside or gives no weight is noise and is cut; one that carried weight is cited, tested, or labelled and attributed (`guideline:sourcing-and-citation` § A Reason No Reader Can Check).
   - **Restatement is noise.** Restatement is the same detail or explanation given again. A Decision is one document, read in full. Each section says what it needs to and builds on the sections before it, never repeating their full content. Detail lives in the section its type belongs to, and a copy is cut from every section but the one that owns it: an option's reasons belong under that option, the weighing of options to the Rationale, what changes as a result to the Consequences. A Rationale clause that repeats the Challenge Statement's context or the ruling without weighing options is restatement where it repeats their detail, and a permitted mention where it only names the point to anchor the reasons that follow. Restatement is never a brief mention that a later section expands, a comparison or weighing of options in the Rationale (rule 3), an option's own description, or a Consequences bullet saying what changes as a result, even where it names what the Decision chose. An option's advantages and disadvantages are never cut as restatement, nor is any clause inside one, whatever another section says (rule 2). A Consequences bullet that states a fact does not own the reason that fact supplies to an option: where a Rationale or option clause gives that reason, the clause is the reason's only copy, and it stays, or moves under the option's advantages, never cut as restatement of the bullet. An earlier section, such as the Challenge Statement, may name a point without spelling it out while making its own point, and spells out detail only where that is its role. Context a reader needs to understand a passage comes before it, even where a later section would otherwise be its home, so the Decision is never read twice.
   - **A sentence referred back to is kept or rewritten.** Before cutting a sentence, look for a later name or heading that refers back to it; keep it, or rewrite it so the reference still finds what it names.
8. **Give the context a future reader needs; leave out historical trivia.** State what made the ruling necessary in terms that still make sense after everything around it has changed: "the rules were spread across places that are about to disappear or were never meant to last" helps a reader judge whether the ruling still holds. Leave out where things came from, which engine something was first built in or named after, the migration that moved it, and who did what first; git holds that history. Name a specific engine only when the ruling depends on it.
9. **The title names the ruling concisely**: a short statement of what was decided, never a list of every part of it.
10. **A ruling becomes a Decision in the repository that owns its subject, and merges with the change it rules**, never as a follow-up; no ledger of rulings is kept outside the records. The options and arguments a consideration weighed become its Options Considered, and anything withheld from a record states why. A Decision declares its form: a choice among courses is `weighed` (the default) and names at least two options; an instruction given with no alternative weighed declares `decision_form: directive`, its Options Considered holds only `No alternative was weighed: this Decision records a directive.`, and no option is invented to fill it. The standing rule an instruction sets is a line in the guideline for its subject, backed by that Decision, and forbidden wording goes to `forbidden_terms` in `.engine-lint.yaml` with what to say instead (`DECISION_FORM`; `decision:2026-11-25-a-ruling-becomes-a-decision-in-its-owning-repository-and-merges-with-its-change`).
11. **A Decision is filed by scope, then year and month**: `decisions/{YYYY}/{MM}/{slug}.md` in its scope's `decisions/` folder, the year and month of `decided_on`. The scope is the repository for the kernel and each engine; in the standards repository, Decisions about the standards overall sit in `decisions/` and a standard module's own in that standard module's `decisions/`; in a workspace, workspace-wide Decisions sit in `decisions/` and a project's in `projects/{project}/decisions/`. `task document -- new decision` places it; lint flags one anywhere else (`MONTH_FOLDER`); `engine-migrate` moves an existing repository's Decisions into their folders and rewrites every path reference (`decision:2026-11-26-decision-slugs-are-a-date-and-words`).

## Guidelines and Patterns

Both are standards, each backed by a Decision; they are used differently, so each is its own kind (why: `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`).

1. **A guideline guides how work is done and how to choose.** It walks the reader through the work: the criteria that matter and how they rank, the trade-offs, the forms the result can take and how to select among them, and what to do when they conflict (how to organize a store's item schemas, say). A choice the conditions settle without weighing is stated in it as a decision table (§ Decision Tables).
2. **A pattern states one shape to apply.** The fields of a message or an event and what each holds, a file's format, a response's structure, how the names of one kind of thing are formed, a function's signature. It is applied as stated, so it holds the complete shape, one example, and, where a check can ask it, a closed conformance question. Create one with `engine-document new pattern`, under its type (`registry:pattern-types`).
3. **Split a standard that holds both.** A guideline section that is a shape (a table of fields with what each holds, a format, a schema) moves to a pattern, and the guideline cites it where the shape is needed; a pattern section that weighs options or sets criteria moves to a guideline. Naming a shape in passing, or a short example of the work, stays in the guideline. `guardrail:standard-form` checks each changed guideline and pattern against this test.
4. **A shape that varies by discipline is typed by that discipline**, with a pattern type declared in its standard module or engine (`guideline:document-kind-standard` § Pattern Types); the kernel lists only types every discipline shares.
5. **A standard module's core assumes no facet instance.** A guideline or pattern in a standard module states only what holds whatever the work is built on; what holds only for one facet instance (one payload format, datastore or host) goes in a conditional part for that facet instance (`guideline:standard-modules` § Facets). `guardrail:standard-form` asks it of each changed document in a standard module.

## Principles

1. **A principle is a standard**, defined as and with the standards: the kernel defines the kind and holds no principles; each lives in a standard module, or in an engine whose conduct alone rests on it (`guideline:standard-modules` § Principles).
2. **A principle says what is valued, in one sentence, and holds no procedure.** Its Reason says what goes wrong without it. The standards that realize it say how. Create one with `engine-document new principle`.
3. **A Decision names the principles that ground it** under `principles`, and a guideline or another part of a standard names those it realizes; where `decisions_require_principles` is set, a Decision without them fails (`DECISION_PRINCIPLES`). A sentence that restates a principle is replaced by the reference.
4. **A document that sets a principle aside names it under `principles_set_aside`**, beside the principles that lead under `principles`. Each such pair wants a tension document naming the two (`TENSION_UNDECLARED`, a notice).
5. **Before adding a principle, ask of each existing one:** is this the same value in other words? If so, reference that one. Can following this ever require breaking that? If so, write a tension (`engine-document new tension`), naming exactly the two (`TENSION_PAIR`), in the narrowest principles standard module that holds or requires both, saying which leads under each state of the posture it turns on, or that it is unsettled.
6. **A document resting on a principle that has ended is re-checked** (`PRINCIPLE_ENDED`, a notice).

## Choosing a Document's Kind

Prefer what is applied to what is weighed: content a reader applies as stated is a pattern, a checklist or a registry, and a guideline keeps only what needs judgement, citing them (why: `decision:2026-12-09-document-kinds-are-chosen-by-a-stated-test`).

Which kind a piece of content is written as; consult it before creating a document, and before keeping or splitting a section of a guideline.

| When the content is | Write it as | Why |
| --- | --- | --- |
| A ruling among courses, with its reasons | a `decision` | § Decisions |
| How a kind of work is done where options are weighed: the criteria, their rank, the trade-offs | a `guideline` | § Guidelines and Patterns |
| A choice the conditions settle without weighing | a decision table, a section of the guideline for that work | § Decision Tables |
| The internal content of one file or message: its fields, format, schema | a `pattern` of type `data-shape` | `registry:pattern-types` |
| Which files and directories a project holds, what each holds and how they connect | a `pattern` of type `project-layout` | `registry:pattern-types`; rule 4 |
| A signature and contract one party implements and another calls | a `pattern` of type `interface` | `registry:pattern-types` |
| How the names of one kind of thing are formed | a `pattern` of type `naming-format` | `registry:pattern-types` |
| Actions carried out in order without weighing options, whose runs are not tracked | a `pattern` of type `repeatable-procedure` | `registry:pattern-types`; rule 3 |
| An interview: questions put to a person to draw out information | a `pattern` of type `question-set` | `registry:pattern-types`; rule 2 |
| Steps whose runs a program tracks | a `procedure`, applying its `repeatable-procedure` pattern where one exists | rule 3 |
| Closed questions asked together of one subject other than a change in review, at one named point, with the fixed outcome when one is answered no | a `checklist` | rule 5 |
| One narrow question the review battery asks of a change | a `guardrail` | `guideline:review-battery` § What Qualifies as a Guardrail |
| A table of values, each with its own data, that other documents or fields cite | a `registry` | rule 6 |
| What is valued, or two principles in tension | a `principle`, or a `tension` | § Principles |
| A conclusion drawn from sources, to be used without opening them | a `fact` | `artifact-types/registry.md` § Fact |
| An idea, gap or debt to resume later | a `backlog_item` | § What Gets Recorded |
| A change made, a gap filled without its owner, an objection to a change or Decision, an exception to settled work, a member, a grant, a pass of research or a run, which a tool creates | the kind `artifact-types/registry.md` names for it, created with `engine-document new` or the tool that records it | `artifact-types/registry.md` § Kinds |
| Any other case | a backlog item until such content recurs; then a kind is declared for it | `guideline:document-kind-standard` § When a New Kind Is Warranted |

1. **Split by kind.** A guideline section that meets another row moves to a document of that kind, and the guideline cites it where the reader needs it; what is left in the guideline is the judgement. A guideline left with no judgement is superseded by the documents it split into (`registry:standings`), and what cited it cites them.
2. **A procedure and a question set are distinct by intent.** A procedure is actions carried out; a question set is an interview, questions asked of a person. A procedure that asks at one of its steps cites the question set there. Two documents are combined only when the same change would always drive both (one intent that changes together); otherwise each stays its own document, however close they sit in the work.
3. **A procedure document applies a `repeatable-procedure` pattern, or is ad hoc.** Write the steps as a pattern (its test: `registry:pattern-types`); add a `procedure` document only where a program must track its runs. How the document relates to the pattern: `artifact-types/registry.md` § Procedure and Procedure Run. A step that weighs options is guidance, in a guideline the pattern cites.
4. **A `project-layout` cites the `data-shape` of each file whose content needs stating**, and never restates it (the two types' tests: `registry:pattern-types`).
5. **Write a checklist for a subject, a guardrail for a change.** Several closed questions asked together of one subject (an input received, a piece of work before it is handed on, a release) at one named point are a checklist; checks the review battery runs over a change are guardrails, one narrow question each. An item a tool can decide alone is that tool's check, which the checklist names rather than asks; an item asking whether the subject holds its required content cites that content's `data-shape` rather than restating its fields. A checklist holds no actions (a `repeatable-procedure`, which may ask the checklist at a step), no questions to a person (a `question-set`) and no weighing (a guideline). Its form: `artifact-types/registry.md` § Checklist; create one with `engine-document new checklist`.
6. **A table of values with per-value data is a registry.** A table whose first column is a closed set of values that other documents, fields or citations use, each row holding that value's own data (a meaning, what it may and never does), is a `registry`, not a section of a guideline or a pattern. Before adding one, look for a registry that already holds those values: search with `task context -- topic …` (what it reads: `guideline:finding-context` § What the Tool Reads), and read the `registries/` of any selected standard module the tool does not index: a second table of the same values is a duplicate; add rows or per-value columns to the existing registry, or cite it. A decision table (conditions to a choice) and an index of documents are not per-value tables.

## Decision Tables

A decision table states a choice the conditions settle: given these conditions, choose this. It is a section form of a guideline, never a pattern or a registry, because it states a choice; its template is the guideline template's § {A Choice, as a Decision Table}. (It is unrelated to a Decision record.)

1. **Use one where a choice needs no weighing.** When each case is settled by conditions a reader can observe, state the choice as a table rather than prose. Where some cases need weighing, the table settles the others and its last row names the section where the rest are weighed.
2. **The columns:** the conditions first, then the choice, then why or the standard that rules it. One sentence before the table names the choice it settles and when it is consulted.
3. **Rows do not overlap, and the table is complete.** A case matches one row; the last row is `Any other case`, giving the default or naming where the case is weighed.
4. **A choice is decided in one table.** Another guideline that needs the same choice cites that table's section rather than restating it in prose or in a second table.

## What Gets Recorded

- **What should be recorded is recorded, in the kind it belongs to:** a ruling as a Decision, a standard in a guideline, a pattern, a checklist or a registry (§ Choosing a Document's Kind), an idea or gap as a backlog item. Nothing from a session is stored as a document because it might prove useful later; a session's transcript is read directly if a past statement is ever needed.
- **Every standard names the Decision that backs it.** A guideline, a pattern, a checklist or a registry that is not an index does so as its kind's section says (`artifact-types/registry.md` § Guideline, § Pattern, § Checklist, § Registry). Lint flags a standard that names none (`STANDARD_BACKED`).
- **Decisions are ratified; standards are not.** A standard is governed by the Decisions that back it, and comes into force with them: it stores `active`, and reads as draft while none of them is ratified. A standard never merges without one (`STANDARD_BACKED`, which no configuration lowers).

## Addressing the Reader

- A README speaks to a general reader impersonally.
- Guidance, how-to and explanatory documents address the reader as "you", in its generic sense, never as "the individual". (A document that refers to a person it serves, rather than addressing its reader, still says "the individual": `registry:terms`.)
- A document names a specific engine only when the point needs it; otherwise it uses a generic reference (`guardrail:privacy-and-forbidden-names`). Why: `decision:2026-11-27-a-document-addresses-its-reader-by-what-it-is-for`.

## Every Document

- **Every date and time is in UTC**, wherever a member or a session happens to be. A time is ISO 8601 ending `Z` (`2026-12-04T11:36:00Z`), a date (`…_on`, a slug's date, a file name's date) is the UTC date, and a time stated elsewhere is converted before it is written, a ratification mark's `stated_at` included. Lint flags a time in a document's front matter, a ratification mark, a run log or a procedure run that carries any other offset (`TIME_IN_UTC`). Why: `decision:2026-11-25-document-header-and-identity-fields`.
- **No template comment lines** (`artifact-types/registry.md` § The Document Header, rule 9).
- **A backlog item that depends on another repository points to it in a line**, without restating it.
- **A lint check is added only when the same mistake recurs**, never against a course of action an agent was redirected from once.
