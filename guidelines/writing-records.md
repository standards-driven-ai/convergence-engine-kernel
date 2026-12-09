---
guideline_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5
guideline_slug: writing-records
title: "Writing Records"
record_schema_version: 1
standing: active
related_records:
  - {record_kind: decision, record_uuid: 20de4edd-61ce-4074-9da9-8eb5cbad93ac, record_title: "A Decision carries its reasons in its options and Rationale, and records hold only what serves them"}
  - {record_kind: decision, record_uuid: c20daaaf-f59e-4e03-af0f-afad49ad8acf, record_title: "Standards live in guidelines, and Decisions explain them"}
  - {record_kind: decision, record_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, record_title: "Principles are records defined once, Decisions name the principles that ground them, and tensions are declared between two"}
  - {record_kind: decision, record_uuid: 4d7229b9-2472-443f-993e-95e54033cedc, record_title: "Every record carries its own kind's identity fields"}
  - {record_kind: decision, record_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, record_title: "A pattern states a shape to apply, and a guideline guides how to choose"}
---

# Writing Records

How the content of a record is written: what a Decision holds and how a member's reasoning reaches it, whether a standard is a guideline or a pattern, what backs a standard, and what every record leaves out. Read it before writing or editing a Decision, a guideline, a pattern, a principle, a registry or a backlog item. Each kind's fields and sections: `artifact-types/registry.md`. Why records are written this way: `decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave` and `decision:2026-12-06-standards-live-in-guidelines-and-decisions-explain-them`.

## Decisions

1. **A Decision stands on its own.** A reader understands the challenge, the ruling, the options and the reasons from the record alone. It cites records and repository paths its repository can resolve, and never a path in a workspace or a working paper.
2. **Every option carries its full advantages and disadvantages.** Each reason a member gave for or against an option is written under that option, stated fully enough to be weighed later without the conversation it came from: what it gains or costs, for whom, and when it would matter. A line or two per side is a sign that reasons are missing.
3. **The Rationale bridges the options.** It states the overall perspective that decided the ruling, then connects, compares and contrasts the reasons listed under the options, so the detail reads as one argument. It ends with `**When to revisit:**`.
4. **The reasoning is the record's own prose.** A member's reasons are rewritten in plain sentences, correcting what a transcription got wrong. A Decision never quotes a member as a reason, never attributes a reason inline ("the maintainer said"), and never narrates who asked what on which date; the ratification mark is the one place a statement is cited.
5. **Authors and Contributors names the members**, each by `member_uuid` in backticks: the authors who made the ruling, and the contributors whose options or reasons were weighed. Agents are not members and are not listed. Where the member's `other.decision_citation` is `name-and-member-uuid` (`task config -- get other.decision_citation --member-uuid …`, which applies the repository's limit) and the repository may hold personal data (`personal_data_permitted`), the name appears beside the UUID; the kernel, an engine and the standards repository hold no personal data, so there it is the UUID alone (`guideline:configuration` § Group Configuration). Lint checks the section is present (`SECTIONS`).
6. **A rule a session needs for usual work lives in the guideline or registry it governs.** The Decision summarizes it and cites that home; following the standard never requires opening the Decision.
7. **A Decision holds only what its point needs.** A sentence that bears on neither the challenge, the ruling, the options nor the consequences is left out, however true. Names never released are never cited ("renamed from …").
8. **Give the context a future reader needs; leave out historical trivia.** State what made the ruling necessary in terms that still make sense after everything around it has changed: "the rules were spread across places that are about to disappear or were never meant to last" helps a reader judge whether the ruling still holds. Leave out where things came from, which engine something was first built in or named after, the migration that moved it, and who did what first; git holds that history. Name a specific engine only when the ruling depends on it.
9. **The title names the ruling concisely**: a short statement of what was decided, never a list of every part of it.
10. **A ruling becomes a Decision in the repository that owns its subject, and merges with the change it rules**, never as a follow-up; no ledger of rulings is kept outside the records. The options and arguments a consideration weighed become its Options Considered, and anything withheld from a record states why. A Decision declares its form: a choice among courses is `weighed` (the default) and names at least two options; an instruction given with no alternative weighed declares `decision_form: directive`, its Options Considered holds only `No alternative was weighed: this Decision records a directive.`, and no option is invented to fill it. The standing rule an instruction sets is a line in the guideline for its subject, backed by that Decision, and forbidden wording goes to `forbidden_terms` in `.engine-lint.yaml` with what to say instead (`DECISION_FORM`; `decision:2026-11-25-a-ruling-becomes-a-decision-in-its-owning-repository-and-merges-with-its-change`).
11. **A Decision is filed by scope, then year and month**: `decisions/{YYYY}/{MM}/{slug}.md` in its scope's `decisions/` folder, the year and month of `decided_on`. The scope is the repository for the kernel and each engine; in the standards repository, Decisions about the standards overall sit in `decisions/` and a standard module's own in that standard module's `decisions/`; in a workspace, workspace-wide Decisions sit in `decisions/` and a project's in `projects/{project}/decisions/`. `task record -- new decision` places it; lint flags one anywhere else (`MONTH_FOLDER`); `engine-migrate` moves an existing repository's Decisions into their folders and rewrites every path reference (`decision:2026-11-26-decision-slugs-are-a-date-and-words`).

## Guidelines and Patterns

Both are standards, each backed by a Decision; they are used differently, so each is its own kind (why: `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`).

1. **A guideline guides how work is done and how to choose.** It walks the reader through the work: the criteria that matter and how they rank, the trade-offs, the forms the result can take and how to select among them, and what to do when they conflict (how to organize a store's item schemas, say).
2. **A pattern states one shape to apply.** The fields of a message or an event and what each holds, a file's format, a response's structure, how the names of one kind of thing are formed, a function's signature. It is applied as stated, so it holds the complete shape, one example, and, where a check can ask it, a closed conformance question. Create one with `engine-record new pattern`, under its type (`registry:pattern-types`).
3. **Split a standard that holds both.** A guideline section that is a shape (a table of fields with what each holds, a format, a schema) moves to a pattern, and the guideline cites it where the shape is needed; a pattern section that weighs options or sets criteria moves to a guideline. Naming a shape in passing, or a short example of the work, stays in the guideline. `guardrail:standard-form` checks each changed guideline and pattern against this test.
4. **A shape that varies by discipline is typed by that discipline**, with a pattern type declared in its standard module or engine (`guideline:record-kind-standard` § Pattern Types); the kernel lists only types every discipline shares.
5. **A standard module's core assumes no facet instance.** A guideline or pattern in a standard module states only what holds whatever the work is built on; what holds only for one facet instance (one payload format, datastore or host) goes in a conditional part for that facet instance (`guideline:standard-modules` § Facets). `guardrail:standard-form` asks it of each changed record in a standard module.

## Principles

1. **A principle is a standard**, defined as and with the standards: the kernel defines the kind and holds no principles; each lives in a standard module, or in an engine whose conduct alone rests on it (`guideline:standard-modules` § Principles).
2. **A principle says what is valued, in one sentence, and holds no procedure.** Its Reason says what goes wrong without it. The standards that realize it say how. Create one with `engine-record new principle`.
3. **A Decision names the principles that ground it** under `principles`, and a guideline or another part of a standard names those it realizes; where `decisions_require_principles` is set, a Decision without them fails (`DECISION_PRINCIPLES`). A sentence that restates a principle is replaced by the reference.
4. **A record that sets a principle aside names it under `principles_set_aside`**, beside the principles that lead under `principles`. Each such pair wants a tension record naming the two (`TENSION_UNDECLARED`, a notice).
5. **Before adding a principle, ask of each existing one:** is this the same value in other words? If so, reference that one. Can following this ever require breaking that? If so, write a tension (`engine-record new tension`), naming exactly the two (`TENSION_PAIR`), in the narrowest principles standard module that holds or requires both, saying which leads under each state of the posture it turns on, or that it is unsettled.
6. **A record resting on a principle that has ended is re-checked** (`PRINCIPLE_ENDED`, a notice).

## What Gets Recorded

- **What should be recorded is recorded, in the kind it belongs to:** a ruling as a Decision, a standard in a guideline, a pattern or a registry, an idea or gap as a backlog item. Nothing from a session is stored as a record because it might prove useful later; a session's transcript is read directly if a past statement is ever needed.
- **Every standard names the Decision that backs it.** A guideline or a pattern does so in `related_records` or by citing it; a registry that is not an index cites it in its opening sentence. Lint flags a standard that names none (`STANDARD_BACKED`).
- **Decisions are ratified; standards are not.** A standard is governed by the Decisions that back it, and comes into force with them.

## Addressing the Reader

- A README speaks to a general reader impersonally.
- Guidance, how-to and explanatory documents address the reader as "you", in its generic sense, never as "the individual". (A record that refers to a person it serves, rather than addressing its reader, still says "the individual": `registry:terms`.)
- A document names a specific engine only when the point needs it; otherwise it uses a generic reference (`guardrail:privacy-and-forbidden-names`). Why: `decision:2026-11-27-a-document-addresses-its-reader-by-what-it-is-for`.

## Every Record

- **Every date and time is in UTC**, wherever a member or a session happens to be. A time is ISO 8601 ending `Z` (`2026-12-04T11:36:00Z`), a date (`…_on`, a slug's date, a file name's date) is the UTC date, and a time stated elsewhere is converted before it is written, a ratification mark's `stated_at` included. Lint flags a time in a record's front matter, a ratification mark, a run log or a procedure run that carries any other offset (`TIME_IN_UTC`). Why: `decision:2026-11-25-record-header-and-identity-fields`.
- **No template comment lines** (`artifact-types/registry.md` § The Record Header, rule 9).
- **A backlog item that depends on another repository points to it in a line**, without restating it.
- **A lint check is added only when the same mistake recurs**, never against a course of action an agent was redirected from once.
