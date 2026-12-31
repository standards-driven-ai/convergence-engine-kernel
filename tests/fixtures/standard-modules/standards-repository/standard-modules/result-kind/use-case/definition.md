# The `use-case` Result Kind

Version 0.1.0 (`module.yaml`, `module_version`).

> **Draft.** It starts from the use-case format proven on the group's website and adds two approved improvements (§ Where This Format Came From). The rulings it rests on are Decisions in this repository's `decisions/` (§ Decisions Behind This Definition); those approved carry the mark, and none is in force until it reaches the default branch.

## Summary

A use case states what one actor needs to achieve with a product, how the product behaves on the way, including every way it branches or fails, and how anyone can tell that behaviour is there. Every statement in it traces to where it came from. It is the basis for building new behaviour: anything that changes what users can do.

## What It Is Not

- **Not a user story.** A use case has flows, every branch and failure, and checkable criteria; a one-line wish has none of them.
- **Not a technical design.** It says what the actor and outside systems can observe, never how it is built, except where a member constrains how it is built: such a constraint is recorded with its reason in Constraints (§ Constraints), never as a flow step or criterion. How a use case maps to code is the design's to say, through the responsibilities the design defines. No acceptance criterion maps one-to-one to a function or a feature element: one criterion may bear on several functions, and one function on several criteria.
- **Not a test plan.** Tests are derived from it: each acceptance criterion implies at least one positive and one negative test, written by whoever builds.
- **Not an admission or a priority.** Whether the feature belongs in the product, and how it ranks, are recorded where the product's scope is decided; a use case records neither.
- **Not the request.** The request stays where it was received; the use case cites it as a source.
- **Not a method for writing one.** How an engine elicits, writes and judges a use case (for example, whether independent readers derive the same behaviour from it) is that engine's own standard. This definition says what a use case is and what any holder can check on the file.

## Who Makes and Uses It

- **Producers.** An engine that lists `use-case` in its `produced_result_kinds`, or a person: supply by a person is allowed (`module.yaml`, `supply_by_person_allowed`). A use case a person supplies records which member supplied it, by member UUID, never by name or contact detail (`supplied_by_member_uuid`).
- **Consumers.** Work that builds new behaviour, starting with a technical design.
- **Checkers.** Anyone holding the file. Every check in § Checks runs on the file alone, except `USE_CASE_SOURCE_SUPPORTS`, which also reads the sources the file cites.

## The Record

A use case is a Markdown record of the kind declared in `document-kinds.yaml`: sealed once confirmed, identified by a standing UUID, held in a workspace. The kernel's document header rules apply to it unchanged (the kernel's `artifact-types/registry.md` § The Document Header).

### Header

| Field | Holds |
| --- | --- |
| `use_case_uuid` | A version-4 UUID minted by the kernel's tool (`engine-document mint-uuid standing`); never typed or invented |
| `use_case_slug` | Words joined by hyphens, equal to the file's name (§ Versions of a Use Case for later versions) |
| `title` | The actor's goal in the actor's own words ("Renew a Library Loan", not "Loan renewal endpoint"); equal to the single H1 |
| `written_on` | The date this version was written |
| `supplied_by_member_uuid` | Present only when a person supplied the use case: the UUID of the member who supplied it |
| `ratified` | The confirmation mark, made under the capability `confirm-use-case`; absent while the use case is a draft |
| `supersedes` | The earlier version this one replaces, as a reference object |
| `related_records` | Other documents it relates to, as reference objects |

A use case stores no status. Its standing is computed as for any sealed record: a draft until it carries the confirmation mark and is on the default branch; then in force until a later version supersedes it.

### Home

`use-cases/{use_case_slug}.md` in the workspace. A workspace with several products keeps each product's use cases under that product's own directory.

### Parts

Each part is a `##` section, in this order, and no other `##` sections appear. A part with nothing to say holds exactly `None.`, so a reader can tell "considered and empty" from "forgotten". Six parts may never be `None.`: Goal, Actor, Triggers, Main Flow, Acceptance Criteria and Sources.

| Part | Holds | Form |
| --- | --- | --- |
| Goal | What the actor wants to achieve, and why, in one or two sentences in the actor's terms | One paragraph, then its source tags |
| Actor | The one role pursuing the goal, then what about them bears on the use case: context, device, prior knowledge, constraints | One paragraph starting with the role in bold, then its source tags |
| Assumptions | What is taken as true without being checked here | One bullet each, ending with its source tags |
| Preconditions | What is true before the use case starts | One bullet each, ending with its source tags |
| Triggers | The events that start it | One bullet each: `- **T{n}** {event} [S…]` |
| Main Flow | The steps by which the goal is met when nothing varies | A numbered list, `1.` to `n.`, each step ending with its source tags |
| Alternative Flows | Each variation that still serves the actor | One `### A{n}. {name}` per flow (§ Flows) |
| Error Flows | Each way the goal can fail | One `### E{n}. {name}` per flow (§ Flows) |
| Acceptance Criteria | The observable behaviour that shows the use case works, what must not happen included | One `### AC-{n}: {short name}` per criterion (§ Criteria) |
| Quality Criteria | Measurable qualities: performance, accessibility, reliability and the like | One `### QC-{n}: {short name}` per criterion (§ Criteria) |
| Constraints | What a member requires of how something is built, each with its reason | One `### C-{n}: {short name}` per constraint (§ Constraints) |
| Out of Scope | What the use case deliberately leaves out, and what would bring it back | One `### OS-{n}: {name}` per item (§ Deferrals) |
| Open Questions | What is not yet settled, and what each would change | One `### Q-{n}: {question}` per question (§ Open Questions) |
| Sources | Where the statements came from | One bullet per source (§ Sources) |

### Flows

Each alternative and error flow states where it branches and where it goes back, then its steps:

```markdown
### A1. Renew every loan at once

- **Branches from:** step 1
- **Rejoins at:** step 4

1. The borrower chooses Renew all. [S1]
```

- **Branches from** names one existing point: `trigger T{n}`, `step {n}` (a main-flow step), or `{flow} step {n}` (a step of another flow, such as `A1 step 2`).
- Then exactly one of:
  - **Rejoins at:** an existing step, written as above;
  - **Ends:** `goal met` or `goal not met`.
- A flow has at least one numbered step, and each step ends with its source tags.
- Error flows cover every way the goal can fail that the sources or the product's standards make relevant: missing or invalid input, an outside system unavailable, a rule that refuses the action, assistive technology, and so on.

### Criteria

An acceptance criterion states one observable behaviour:

```markdown
### AC-2: Renewing extends the loan by 21 days

- **Given** a loan that can be renewed
- **When** the borrower renews it
- **Then** its due date becomes 21 days after today
- **Not** the due date of any other loan changes
- **Covers:** Main
- **Sources:** S2
```

- **Given**, **When** and **Then**, once each and in that order. The Then states exactly one outcome that the actor, or an outside system the product serves, can observe.
- **Not** (optional): what must not happen. Every criterion has both a positive and a negative test; the Not line states the negative where the Given, When and Then alone do not determine it.
- **Covers:** the flows it bears on: `Main`, `A{n}` or `E{n}`. Every flow is covered by at least one criterion.
- **Sources:** its source tags.

A quality criterion takes the same Given, When and Then, whose Then states a measure, a threshold or a check (a number, a standard's level, a tool's verdict), never an adjective alone; then its Sources. Covers is optional, and Not does not apply.

Criteria are numbered `AC-1`, `AC-2`, … and `QC-1`, `QC-2`, … in the order written, and are never renumbered (§ Versions of a Use Case).

### Deferrals

Each Out of Scope item records what was left out precisely enough that nobody has to work it out again:

```markdown
### OS-1: Paying fines online

- **Target:** The borrower pays outstanding fines from the loans page, so a block on renewing can be lifted without visiting a desk.
- **Reopens when:** The library adopts a payment provider.
- **Gap meanwhile:** A borrower blocked by fines pays at a desk, then renews (E3).
- **Sources:** S1
```

**Covered by:** (optional) names where the work went instead, when it went somewhere: another use case or a backlog item.

### Constraints

A constraint is what a member requires of how something is built, as distinct from what the actor or an outside system can observe. Each states its reason, so whoever builds can tell what it protects and when it would no longer apply:

```markdown
### C-1: Renewals change the library's own loan records

- **Constraint:** A renewal changes the due date in the library's existing loan records, never in a copy kept by the catalogue.
- **Reason:** The desks and the self-service machines read the loan records, so a copy could show them a different due date.
- **Sources:** S1
```

- **Constraint**, **Reason** and **Sources**, once each and in that order.
- A constraint is the only place a use case says how something is built. One written into a flow step or a criterion fails `USE_CASE_OBSERVABLE`; it belongs here, with its reason.
- Constraints is optional in the same way as Assumptions or Out of Scope: a use case with none holds `None.` there.

### Open Questions

Each open question says what it would change and who or what settles it:

```markdown
### Q-1: Is renewing by telephone wanted, as a use case of its own?

- **Affects:** None
- **Settles it:** The member who requested this use case.
```

**Affects** lists every part or identifier the answer could change (`Goal`, `Actor`, `Assumptions`, `Preconditions`, `T{n}`, `step {n}`, `{flow}`, `{flow} step {n}`, `AC-{n}`, `QC-{n}`, `C-{n}`, `OS-{n}`), or holds `None`. A question that affects anything blocks confirmation: a use case carrying the confirmation mark has no open question whose Affects is not `None`.

### Sources

Every statement ends with tags naming its sources, `[S1]` or `[S1, S3]`; a criterion, a constraint or a deferral names them on its **Sources:** line instead. A statement is the Goal, the Actor, each assumption, precondition, trigger and flow step, each criterion, each constraint and each deferral. Each source is one bullet in the Sources part:

```markdown
- **S1** request: request record `5037b601-7862-466e-ae99-4fa4a6cd6d0d`
- **S2** ruling: {document_kind: decision, document_uuid: 3c6a3a26-0f31-4e0d-bd61-3bcfdcee5ff4, document_title: "Loans renew for 21 days, at most twice, unless reserved or blocked by fines"}
```

- **The type** is one of three:
  - `request`: the member's request;
  - `supplied-result`: a result someone supplied, cited by its result kind and UUID;
  - `ruling`: a ruling in force, such as a Decision.
- **The locator** holds a document UUID in backticks (after words naming the document, if wanted), a reference object, a URL, or a repository path in backticks. Until the kernel's request record exists, a request may instead be cited as `the member's statement of {YYYY-MM-DD}` with where it was made.
- Every tag names a listed source, and every listed source is cited at least once.
- A statement with no source in a request, a supplied result or a ruling does not belong in the use case: it becomes an open question.

### Identifiers and Citing a Part

| Part | Identifier | Cited from elsewhere as |
| --- | --- | --- |
| Trigger | `T{n}` | `{use_case_slug} T{n}` |
| Main-flow step | `step {n}` | `{use_case_slug} step {n}` |
| Alternative or error flow | `A{n}`, `E{n}` | `{use_case_slug} A{n}` |
| Step of a flow | `A{n} step {m}` | `{use_case_slug} A{n} step {m}` |
| Criterion | `AC-{n}`, `QC-{n}` | `{use_case_slug} AC-{n}` |
| Constraint | `C-{n}` | `{use_case_slug} C-{n}` |
| Deferral | `OS-{n}` | `{use_case_slug} OS-{n}` |
| Open question | `Q-{n}` | `{use_case_slug} Q-{n}` |
| Source | `S{n}` | Not cited from elsewhere |

Each identifier is unique within the use case. A reference object citing a part uses `part` (`{document_kind: use_case, document_uuid: …, document_title: …, part: "AC-3"}`). A test cites the criterion it proves as `{use_case_slug} AC-{n}`.

### Versions of a Use Case

- While a use case is a draft it is edited in place, however many times.
- Once confirmed it is sealed. A change of mind is a new use case that names the earlier one in `supersedes`, starts as a draft, and is in force once confirmed. Its slug is the first version's slug with `-v{n}` added (`renew-a-library-loan-v2`).
- A criterion number is never reused for a different criterion. A criterion that carries over unchanged keeps its number and short name; a dropped one leaves a gap; a new or changed one takes the next number never used in any earlier version.
- A reference to a use case may cite any version's UUID; the version in force is the head of its supersession chain.

### Confirmation

A use case comes into force when a member holding the capability `confirm-use-case` marks it (`ratified`). It is put forward for confirmation only when every check in § Checks passes and no open question blocks it. Who holds the capability is the group's to grant.

## Checks

Two families, both runnable by any holder of the file.

- **Rule-based checks** are stated so a program can implement them exactly, and are built as a tool: `use-case-check` (`checks/`, § Running the Rule-Based Checks). Agents do not run them by hand.
- **Closed-question guardrails** are each one narrow question, asked per item, with a yes-or-no answer and the passage that decided it.

The header itself is checked by the kernel's baseline lint against `document-kinds.yaml` (identity, fields and their types, references, the confirmation mark); this definition adds nothing to it.

### Rule-based

| Check | Fails when |
| --- | --- |
| `USE_CASE_PARTS` | A part is missing, out of order, repeated or empty; a `##` section is not a part; Goal, Actor, Triggers, Main Flow, Acceptance Criteria or Sources holds `None.` |
| `USE_CASE_IDENTIFIERS` | A trigger, flow, criterion, constraint, deferral, question or source heading or bullet does not have its form (§ Parts, § Identifiers and Citing a Part); an identifier repeats; main-flow steps are not numbered 1 to n without gaps; a flow's steps are not numbered 1 to n |
| `USE_CASE_FLOW_LINKS` | An alternative or error flow lacks Branches from, or has neither or both of Rejoins at and Ends; a branch or rejoin point names a trigger or step that does not exist; Ends holds anything but `goal met` or `goal not met`; a flow branches from one of its own steps; a flow has no steps |
| `USE_CASE_CRITERION_FORM` | An acceptance criterion lacks Given, When, Then, Covers or Sources, has one twice, or has them out of order, or has more than one Not; a quality criterion lacks Given, When, Then or Sources |
| `USE_CASE_FLOW_COVERAGE` | A flow (`Main`, an `A{n}` or an `E{n}`) is named in no acceptance criterion's Covers; a Covers entry names no flow |
| `USE_CASE_SOURCES` | A statement has no source tag; a tag names no listed source; a source's type is not `request`, `supplied-result` or `ruling`; a source has no locator of a permitted form; a listed source is never cited |
| `USE_CASE_CONSTRAINTS` | A constraint lacks Constraint, Reason or Sources, has one twice, or has them out of order |
| `USE_CASE_DEFERRALS` | An Out of Scope item lacks Target, Reopens when, Gap meanwhile or Sources |
| `USE_CASE_OPEN_QUESTIONS` | A question lacks Affects or Settles it; an Affects entry names no part or identifier of this use case; the use case carries the confirmation mark while a question's Affects is not `None` |
| `USE_CASE_VERSIONS` | A use case that supersedes another: its slug is not the first version's slug with `-v{n}`, where `n` is one more than its predecessor's (the first version counting as 1); a criterion number it shares with an earlier version carries a different short name; a new criterion's number was already used in an earlier version |

### Closed-question

| Check | The question | Asked of |
| --- | --- | --- |
| `USE_CASE_ONE_GOAL` | Does this use case describe one actor pursuing one goal, named in the actor's own terms? | The use case |
| `USE_CASE_OBSERVABLE` | Does this statement say only what the actor or an outside system can observe, naming no component, library, route, data structure, function or store? | Each flow step and criterion |
| `USE_CASE_ONE_BEHAVIOUR` | Does this criterion's Then state exactly one outcome? | Each acceptance criterion |
| `USE_CASE_NEGATIVE_TEST` | Does this criterion determine what must not happen precisely enough that a negative test can be written from it alone? | Each acceptance criterion without a Not line |
| `USE_CASE_MEASURABLE_QUALITY` | Does this quality criterion's Then state a measure, a threshold or a check, rather than an adjective alone? | Each quality criterion |
| `USE_CASE_SOURCE_SUPPORTS` | Does the cited source say what this statement says? | Each statement, with its cited sources |

### Running the Rule-Based Checks

`checks/` holds the tool, with its own tests. From `modules/use-case/checks/`:

```sh
uv run --frozen use-case-check path/to/use-case.md
```

It takes one or more files, prints one finding per line, `{file}: {check} {identifier}: {reason}` (the identifier of the part that fails, or the part's name where it has none), and exits 0 when there is no finding, 1 when there are findings, and 2 when a file cannot be read as a use case. `USE_CASE_VERSIONS` finds the earlier versions among the use cases beside the file checked, by their `use_case_uuid`, and reports one it cannot find. How an engine's lint loads these checks waits on the kernel (`backlog:load-use-case-checks-in-engine-lint`).

### What These Checks Leave to the Producer

Whether the use case says what the member meant; whether independent readers derive the same flows, criteria and order from it; whether order that changes the outcome is stated; and how questions are put to the member. These belong to the standards of whoever produces the use case, and a supplier is held to the same checks as an engine.

## Versioning This Definition

The version is `module_version` in `module.yaml`, in `MAJOR.MINOR.PATCH`.

| Change | Before 1.0.0 | From 1.0.0 |
| --- | --- | --- |
| One a conforming use case could fail: a required part, field or check added; a part or field renamed or removed; a check tightened; an identifier's form changed | Minor | Major |
| One no conforming use case could fail: an optional part or field added; a check loosened | Minor | Minor |
| Wording, examples or template guidance, with no part, field or check changed | Patch | Patch |

- Each release lists its changes and names every one a conforming use case could fail.
- A use case does not yet record the version it conforms to. Until results pin their kind's version, every use case conforms to 0.1.0, and a second version of this definition is not released until that pin exists (the launch plan, approved 2026-11-27).

## Examples

- **Conforming:** `examples/conforming/renew-a-library-loan.md`. It passes every check.
- **Near miss:** `examples/near-miss/renew-a-library-loan.md`, the same use case with five defects of the kinds the website's format allowed. `examples/near-miss/expected-findings.yaml` lists the findings it must produce, and no others.

Both are about a fictional library catalogue. The UUIDs in them name no real documents.

## Decisions Behind This Definition

Each ruling-sized choice is a Decision in this repository's `decisions/` (`decisions/registry.md`): the parts and the two improvements, the forms that make flows and coverage checkable, the split of checks between this definition and a producer, confirmation, versioning, the Constraints part, and open questions at confirmation.

## Template

`templates/use-case.template.md`, for a person to fill in. Delete each `{…}` guidance line once its part is written, and the template's `#` lines in the header.

## Where This Format Came From

The starting point is the use-case format proven on the group's website (`docs/use-cases/` and `docs/guides/use-cases.md` there). Its parts, their order, `None.` for an empty part, Given/When/Then with one behaviour per criterion, criteria never renumbered, and versions cut once a use case is in force are kept. What changed, and why:

| On the website | Here | Why |
| --- | --- | --- |
| Out of Scope points to where the work went | Target, Reopens when and Gap meanwhile, with Covered by optional | Approved improvement: a deferral is never lost, and what reopens it travels with it |
| One `source` for the whole use case | A source on every statement, listed under Sources | Approved improvement: each statement traces to the member's request, a supplied result or a ruling |
| Alternative flows state branch and rejoin in prose; some error flows state no exit | Branches from, and Rejoins at or Ends, on their own lines, with goal met or not met | The brief asks that branch and rejoin points resolve; a program can check only a fixed form |
| Coverage of every flow by criteria is a rule | Each criterion names the flows it Covers | Makes the coverage rule checkable |
| Negative cases implied | An optional Not line, and a closed-question guardrail where it is absent | Every criterion has positive and negative tests (a ruling) |
| Open Questions must be `None.` before approval | Each question names what it Affects; only one that affects nothing may stay open at confirmation | Lets a use case be confirmed with a question that changes no behaviour, as an engine's standards may allow |
| `id`, `file_version` and `status` | `use_case_uuid`, `use_case_slug`, `supersedes` and a computed standing | The kernel's document header and its sealed records |
| `status: implemented` | Not stored | Whether behaviour is built and tested is the builder's to report, through tests that cite each criterion |
| `domain` | Not a field; directories group use cases | The kernel's term `domain` means a division of a discipline's work |
| `actor.role`, `actor.relationship` | The Actor part, starting with the role | The kernel's header holds no nested fields |
| `priority` | Not a field | Rank belongs where the product's scope is decided, not in the use case |
| `created_at` | `written_on` | The kernel's date fields end in `_on` |
| No place for how something must be built | Constraints, each with its reason | Approved: a member's constraint has a home that keeps it out of flows and criteria |
