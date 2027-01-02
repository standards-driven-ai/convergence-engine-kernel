---
decision_uuid: 4efde055-a859-4d71-87ca-e6e45f574393
decision_slug: 2026-11-26-document-kinds-are-extended-by-declaration
title: "Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [decision-records, guardrails, standard-modules]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
  - {document_kind: decision, document_uuid: 07fe331f-ee4b-4675-9537-a35bb80221bc, document_title: "A procedure declares its steps, and a run records each one"}
---

# Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks

## Challenge Statement

Every engine adds kinds of its own, dozens in a mature one, and some kinds are needed by two engines that do not cite each other. Engines, alone or in groups, need a way to extend the kernel's kinds, and the first merge must account for every known case. Linting had the same split: an engine could install a linter of its own under the kernel's program name, `engine-lint`, with nothing to say which runs when both are installed. Such linters overlap the kernel's heavily, so the question was whether they do different things, whether one should be a superset of the other, and whether `engine-lint` must be extensible per engine.

This Decision rules that an engine declares its own kinds in `document-kinds.yaml` and that `TERM_OVERRIDE` warns where an overridden term's phrase appears; `decision:2026-12-02-a-procedure-declares-steps-and-a-run-records-them` lets a procedure extend a shared one. Building them raised choices those rulings left open. The selected standard modules' kinds were already loaded, but an engine's own declaration was only checked against the header rules, never read, so its documents went unchecked by every tool, and the review battery ran lint with the kernel's kinds alone, so its findings differed from `engine-lint`'s. Nothing said in what order an engine's kinds and the standard modules' kinds are read, what happens to a declaration that breaks a rule, how a kernel term is marked overridable or how an override names its replacement, how strongly an override that is not allowed is refused, how a standard module ships procedures, or what a `structure` field must say about its own shape. Every engine with a kind of its own, an override or a shared procedure meets these choices on its first lint. Nor did anything stop a kind from being added on a whim: a declaration needed only to pass the header rules, so a kind could arrive with no template, no fixed sections, all its content in free text, and no record of why it exists, and the kernel's tools would read it without the context a reader needs to write one.

## Decision

**Declarations.** An engine or shared standard module declares what it adds in `document-kinds.yaml`, which is data only. It lives at the engine's root, or in a standard module, at the path its manifest names. For each kind it states:

- its identity class (`standing`, `time-ordered`, `slug-only` or `singleton`), its shape (`sealed`, `living` or `event`), its storage (`markdown` or `yaml`) and its repository (`engine`, `workspace` or `group`);
- a glob home; its fields, typed and with their vocabularies; any extra keys on its reference objects; its sections;
- the one capability that signs it.

A declaration may also add fields to kernel kinds (`field_extensions`, for example a Decision's `principles`), extend vocabularies, register capabilities, and name the roots under which package-scoped documents live. Kernel lint checks every declaration against the header rules and `FIELD_COLLISION` (`EXTENSION_DECLARATION`); any meaning beyond shape stays in the engine's own checks.

**One `engine-lint`, and one rule for every check provider.** A check provider is code in a standard module, a folder pinned to a commit, named by the standard module's manifest. It is never an installed distribution or an entry point, whoever writes it: a standard module's provider and an engine's own checks follow the same rule, and an engine holds its own checks as a standard module in its own repository.

- Only providers listed under `extensions:` in `.engine-lint.yaml` run. A selected standard module's provider runs from the standard module cache, bound to the commit and digest its lock records; a standard module the repository holds runs from the commit being linted. A listed provider that no selected or held standard module offers, or a provider slug or check ID claimed twice, is an error.
- The provider API is versioned. Findings are sorted, and no lint result depends on today's date.
- A provider may add command-line options, hooks that run after a check, and its own section of the configuration.
- The baseline covers identity, fields, references, links, sections, registry sync, concerns, ratification, secrets and forbidden terms.

**Terms.** An engine overrides an overridable kernel term with one row in its own `registries/terms.md` (for example, an engine's own phrase for the person it serves overriding `the-individual`). That row is the override's only home. `TERM_OVERRIDE` checks that the term is overridable, then warns wherever the overridden phrase appears in that engine, naming the replacement.

**The program clash.** An engine never provides a program the kernel provides: its own tools are named for the engine, and it uses the kernel's `engine-lint`, `engine-context-retrieval` and `engine-document` instead of its own.

**An engine's own kinds and a package's procedures load after the kernel's, and an overridden term warns where it appears.**

- **One order for kinds:** the kernel's, then each selected standard module's, then the repository's own `document-kinds.yaml` (then a project's own). Every tool that reads documents (`engine-lint`, the review battery's lint, `engine-context-retrieval`) reads them in that order through one loader, so a declaration lint refuses is left out of every tool alike, and the battery's lint is `engine-lint`'s, scope by scope.
- **A repository's own declaration that breaks a rule is left out and reported**, not fatal: lint reports it as a blocking finding and every tool reads the kinds that remain. A selected standard module's declaration that breaks a rule still stops the tool.
- **A structure field names `defined_in` and `checked_by`**, and lint resolves both, in the kernel's declaration as in any other.
- **Overridable terms are marked in `registry:terms`** by an Overridable column. An engine's override is a row of its own terms registry naming the kernel term under Overrides; a term's phrase is its slug read as words. An override of a term that is not overridable, or of no kernel term, or a second override of one term, is `TERM_OVERRIDABLE`, blocking; the phrase where it appears is `TERM_OVERRIDE`, a warning by default.
- **A standard module ships procedures under `provides.procedures`.** Procedures resolve kernel, then selected standard modules, then the standard modules the repository holds, then the repository; a slug is declared once in that order. A standard module's procedures are checked in the repository that holds the standard module, where they are written, and a selected standard module's procedure that does not hold is also reported in the selecting repository.

**The standard every kind meets, and how a kind is admitted.** Every kind, the kernel's and every kind a standard module or an engine declares for itself, meets one standard so that every kernel tool works with it: the header starts with its identity fields; every field is typed, links are reference fields and free text is kept to what no type fits; a Markdown kind names its template, whose front matter keys every required field and whose headings are the kind's sections (`KIND_TEMPLATE`); a specialized Markdown kind declares its sections; a specialized kind's `governed_by` names the Decision that admitted it and the standard that says how its documents are written; and a kind a reader browses is indexed. A kind is admitted by review: a Decision in the repository that holds it, ratified, with the standard and the template, in the pull request that declares it. Loading refuses a declaration that breaks a rule it can check: a selected standard module's stops every tool, a repository's own is left out and reported.

**The gate for adding a kind, and the guard against duplicate kinds.** Beyond meeting the standard, a kind is admitted only through these, each set out in `guideline:document-kind-standard`:

1. **A purpose sentence**, the declared key `purpose`: one sentence saying what the kind's documents hold, which the context tool shows and the sort test uses.
2. **A reader for every field.** The admitting Decision names, for each field and section, the check, tool or reader that uses it. A field with no reader is left out.
3. **The home test.** The kernel only when a kernel tool reads the kind's own fields, every repository holds it, or independent standard modules must each hold documents of it; a shared standard module when two or more named engines need it; otherwise the one engine. A kind moves up by a Decision when its second user arrives, and keeps its UUIDs.
4. **A catalog of every kind declared anywhere**, kept in the standards repository, with an overlap check against it when a kind is proposed, so that many engines do not each declare their own version of one kind.
5. **A sort test at admission where the kind has near neighbours**: two blind sessions sort a set of items by the purpose sentences, and whoever proposes the kind does not write both the definitions and the items.
6. **Retirement by review**: a kind with no document and no reader a stated time after admission is retired.

The rules a session follows: `guideline:document-kind-standard` and `guideline:engine-extensions`; the fields: `artifact-types/registry.md`.

## Rationale

The perspective that decided this is one baseline, extended where an engine or a group of engines needs more. The kernel's linter and an engine's own linter would do largely the same work, so keeping both would copy the baseline into every engine and let the copies drift; making one a superset of the other would still leave every engine carrying checks for kinds it does not have. A baseline shipped with the kernel, with configurable additions per engine or per shared standard module, gives every engine the same checks for what all engines share, and only the additions that are its own. Every engine then has the kernel's rule-based checks available without writing them.

Declaring kinds as data, rather than in code, is what lets the baseline check an extension at all. The kernel reads a declaration and checks every engine's kinds against the header rules and for field collisions without running engine code, before any engine check runs. A shared standard module can carry a kind two engines need, such as publication plans, without either engine citing the other: engines do not cite each other, nobody should have to pull an engine because it holds something relevant, and a need two engines share belongs in a shared home rather than in the kernel, so that a common case does not force a kernel update, its testing and a new release.

The loading rules keep lint predictable. Running only listed providers, each bound to a commit, keeps lint from running whatever happens to be installed, and one rule for every provider, the kernel's standard modules and an engine's own alike, avoids a second loading path that would behave differently and break: standard modules are folders pinned to commits, never Python packages; sorting findings and keeping today's date out of lint makes two runs on one tree agree. A term override lives in one row of the engine's own terms registry, so an engine can keep its own word for the person it serves without the kernel knowing that engine exists. The fix for the program clash does not depend on which program would win: once only the kernel installs `engine-lint`, there is nothing to win.

The declaration was tested against the kinds engines already hold (facts, claims, materials, postures, rulings, clearances, YAML manifests, a configuration singleton, package-nested homes, publication plans, use cases, a steward's requests and asks) and package-scoped documents in the standards repository; all fit.

The perspective that decided these choices is that an extension must be checked exactly as the kernel's own documents are, by every tool, and must fail where its owner can fix it. Reading the kernel first, then what a repository selects, then what it declares itself puts each layer after what it builds on, so a collision is always reported against the later, more local declaration, the one its author controls. The same reason decides what happens to a bad declaration: a repository can fix its own file, so lint reports it and the other tools keep working on everything else, while a selected standard module's file cannot be fixed by the repository that selected it, so it stops the tool just as an unsynced standard module does. Making the battery's lint the same call as `engine-lint` removes a second, weaker lint that the reviewers were reading.

For terms, the choice was between one check ID and two. An override the kernel does not allow is a structural error that should block, while the overridden phrase appearing in prose is a matter of wording that should be fixed but should not stop a commit; one check ID cannot carry both severities, so the warning keeps the name the extension Decision gave it and the refusal takes its own. Reading a phrase from the term's slug keeps the override's only home a single registry row, with no second field to drift from it.

For procedures, listing them in the manifest follows how a standard module already names its templates and guardrails, so a selecting repository loads exactly what was published at the locked commit. Refusing a slug declared twice, at any level, keeps the extension rule that an inherited name is never redeclared: a repository extends a standard module's procedure rather than shadowing it.

A kind is a commitment every tool and every later document carries, so the standard for one is set where the tools can enforce it. A template with named sections and typed fields is what lets two agents write the same document the same way: a template states the shape, and prose left free drifts with each writer. Checking the template against the declaration at loading, rather than leaving it to review, catches the commonest gap, a kind declared with no template or a template that has fallen behind its fields, before any document is written. Requiring the admitting Decision and the standard in `governed_by` makes the review that admitted the kind visible to the context tool, which hands both to whoever edits a document of it. The kernel's own kinds are not held to the sections and governance rules mechanically, since their Decisions and definitions sit in the kernel beside them and two of them, the guideline and the registry, are free prose by nature; they carry templates like every other kind.

The gate goes further than the template because the failure it must prevent is not a missing template but a field nothing reads and a kind nobody needed. A typed field that no check, tool or reader uses costs every writer of every document and protects nothing, and a kind declared in one engine without looking elsewhere is how many engines end up with many versions of one kind. Naming a reader for each field in the admitting Decision is cheap at admission and leaves the field out when no reader can be named. A catalog with an overlap check is the only place that looks across engines, and a written home test turns "kernel, standard module or engine" from an argument into a check. The sort test costs minutes of sorter time and is required only where a kind has near neighbours, since that is where blind sorting showed the boundaries are hard. Retirement closes the loop for a kind that was admitted and never used. The stricter form, a `read_by` key on every field resolved by lint, was set aside because a field read only by people has no notation, and a key that must be filled invites a token value written to satisfy it; the Decision that names the readers is reviewed by a person who can tell.

Requiring `defined_in` and `checked_by` on every structure field, the kernel's included, turns the comment that used to explain structure fields into data lint can confirm, so a reader of any declaration can find the shape and its enforcing check.

**When to revisit:** when a check needs behaviour the provider API cannot express; when a kind's meaning cannot be checked from its declared shape plus an engine check; when a repository needs to replace a standard module's kind or procedure rather than extend it; when an override needs a phrase that is not its slug read as words; when a check needs different severities for parts of one finding; when the catalog shows kinds still being declared twice, or the sort test stops separating kinds that review admitted.

## Options Considered

### Data declarations, and one `engine-lint` loading listed providers (chosen)

**Advantages**

- One program and one baseline; engines and shared standard modules add only what is theirs, and every engine gets the kernel's checks without writing them.
- Kinds are checked for header conformance and collisions before any engine check runs, without running engine code.
- A kind two engines need lives in a shared standard module, so neither engine cites the other and the kernel needs no release for it.
- Only listed, pinned providers run, so the result does not depend on what else is installed.

**Disadvantages**

- A provider API to version and keep stable.
- An engine's meaning beyond shape still needs its own checks.

### Each engine keeps its own linter

**Advantages**

- No shared API to keep stable.

**Disadvantages**

- The baseline is copied into every engine and drifts between the copies.
- Two programs of one name on one machine, with no settled answer to which runs.

### One linter that is a superset of every engine's checks

**Advantages**

- One program with no extension mechanism.

**Disadvantages**

- Every engine carries checks for kinds it does not have, and every engine's new check needs a kernel update and release.

### Extensions declared in Python

**Advantages**

- Any rule can be expressed.

**Disadvantages**

- Lint would run engine code to learn the shape of a kind, and declarations could not be checked as data.

### Kernel, standard modules, then the repository; a bad own declaration left out and reported (chosen)

**Advantages**

- A collision is reported against the declaration its author controls.
- Every tool keeps working while a repository fixes its own declaration, and lint still blocks the commit.
- The battery's lint and `engine-lint` cannot disagree.

**Disadvantages**

- While a declaration is refused, its documents are reported as unrecognized rather than checked as their kind.

### Any declaration that breaks a rule stops every tool

**Advantages**

- One behaviour for every declaration, and no document is ever read under a partial set of kinds.

**Disadvantages**

- One mistake in an engine's own file stops lint from reporting anything else, the context tool from answering, and the battery from running.

### `TERM_OVERRIDABLE`, blocking, and `TERM_OVERRIDE`, a warning (chosen)

**Advantages**

- An override that is not allowed fails closed, and a leftover phrase is reported without blocking.
- A repository can still raise or lower either severity in `.engine-lint.yaml`.

**Disadvantages**

- One more check ID.

### One `TERM_OVERRIDE` check for both the refusal and the phrase

**Advantages**

- One check ID, as the extension Decision named.

**Disadvantages**

- Either an override that is not allowed only warns, or every leftover phrase blocks a commit.

### One standard for every kind, enforced where the declaration is loaded (chosen)

**Advantages**

- Every kind arrives with a template, fixed sections and typed fields, so documents of it are written alike and every kernel tool reads them.
- A missing or stale template is refused before any document is written, by the same check in every repository.
- The admitting Decision and the standard travel with the kind, so whoever edits a document is handed both.

**Disadvantages**

- Declaring a kind takes a Decision, a standard and a template, not one file; a quick experiment with a kind must still go through them.
- A template's prose cannot be checked by loading, only its keys and headings.

### Declarations checked only against the header rules, with the rest left to review

**Advantages**

- Nothing more to write or check; a kind is declared in one file.

**Disadvantages**

- A kind can arrive with no template and its content in free text, and reviewers catch that late or not at all.
- Nothing records why a kind exists, so kinds accumulate.

### The standard with a purpose sentence, a reader per field, the home test, a catalog, a sort test and retirement (chosen)

**Advantages**

- Closes the defects seen in kinds built without it: typed fields nothing reads, and kinds with no document.
- Gives the question of whether a kind belongs in the kernel, a shared standard module or one engine one written test.
- The catalog with its overlap check is the one guard that looks across engines, so one kind is not declared many times under different names.
- The purpose sentence gives the context tool and the sort test the same short statement of what a kind holds.

**Disadvantages**

- More to write at admission.
- The sort test costs some sorter time for each kind with near neighbours.
- The catalog needs an owner and must be kept in step with every declarer.

### The standard as first written, without these additions

**Advantages**

- Already built; lighter at admission.

**Disadvantages**

- Nothing stops a typed field that nothing reads, which is the main defect such kinds show.
- Nothing looks across engines, so the same kind can be declared in many of them.

### A `read_by` key on every field, resolved by lint

**Advantages**

- Mechanical: a field cannot be declared without naming its check, and a guardrail or closed-question check has an ID a field could name.

**Disadvantages**

- A field read only by people has no notation, though such content belongs in a section rather than a field.
- A required key invites a token value written only to satisfy it.

### Procedures listed under `provides.procedures` (chosen)

**Advantages**

- Every provided file is named in the manifest and checked to exist, as templates and guardrails are.
- The repository that holds the standard module reads the same list, so it checks each procedure where it is written, before any repository selects it.

**Disadvantages**

- A standard module author lists each procedure.

### Procedures found by convention in a standard module's `procedures/` directory

**Advantages**

- Nothing to list in the manifest.

**Disadvantages**

- A standard module's manifest would no longer name every file it provides, so `MODULE_MANIFEST` could not confirm they exist.

## Consequences

- New baseline checks come with the rulings: `DATE_FIELD_SUFFIX`, `FIELD_COLLISION`, `RELATION_TARGET`, `RELATION_ACYCLIC`, `ONE_SUCCESSOR`, `GRANT_CHAIN`, `EXTENSION_DECLARATION`, `TERM_OVERRIDE`.
- An engine's documents of its own kinds are checked from its first lint, and engines may now declare kinds without waiting for a standard module.
- `registry:terms` gains its Overridable column; an engine overriding `the-individual` sees a warning at each leftover phrase.
- A standard module may ship procedures that engines extend; a repository that redeclares one is refused.
- The kernel's `document-kinds.yaml` names `defined_in` and `checked_by` on every structure field.
- Every Markdown kind names its template; a specialized kind carries named sections and its admitting Decision and standard, and a selected standard module whose kind lacks them, or whose template does not match, stops the tools that load it (`EXTENSION_DECLARATION`, `KIND_TEMPLATE`).
- A declaration may state `purpose`; a purpose that is not one sentence is refused (`EXTENSION_DECLARATION`). The standards repository holds the catalog of kinds.
- The kernel's own gaps in enforcing kinds come before any standard module's kind with a typed list and before any document of personal data, fail-closed ones first: a kind's `repository` value enforced, a typed list in a standard module's kind checked, two standard modules declaring one kind refused when the lock is written, and a YAML kind either read as a document or refused. Shipping such kinds first would give them fields that look structured and that nothing checks.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
