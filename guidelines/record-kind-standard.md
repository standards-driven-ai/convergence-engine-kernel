---
guideline_uuid: 3e81f040-7705-4ef7-bfac-20cf26673242
guideline_slug: record-kind-standard
title: "The Standard for a Record Kind"
record_schema_version: 3
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
  - {record_kind: decision, record_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, record_title: "A pattern states a shape to apply, and a guideline guides how to choose"}
  - {record_kind: decision, record_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052, record_title: "A grant names a standard module's capability qualified by its slug"}
  - {record_kind: decision, record_uuid: 21ae2058-2913-4cf6-af43-bb775503f00b, record_title: "A record leaves out fields that hold nothing", backs_section: "What Every Kind Meets"}
  - {record_kind: decision, record_uuid: 3e878ef1-712c-4782-b683-981eaaf6279c, record_title: "Every record of an indexed kind is listed: its index is created where missing, and a standard module's records sit in a section of their own", backs_section: "What Every Kind Meets"}
  - {record_kind: decision, record_uuid: 3e878ef1-712c-4782-b683-981eaaf6279c, record_title: "Every record of an indexed kind is listed: its index is created where missing, and a standard module's records sit in a section of their own", backs_section: "Reading Declarations"}
  - {record_kind: decision, record_uuid: 3e878ef1-712c-4782-b683-981eaaf6279c, record_title: "Every record of an indexed kind is listed: its index is created where missing, and a standard module's records sit in a section of their own", backs_section: "Adding a Kind"}
---

# The Standard for a Record Kind

What every record kind meets, the kernel's own and every kind a standard module or an engine declares for itself (a specialized kind), so that every kernel tool works with it unchanged: lint, the review battery, the context tool and the version index. Read it before proposing, declaring or changing a kind. The declaration format and the header rules: `artifact-types/registry.md` § The Record Header; as data, `record-kinds.yaml`. Why kinds are extended by declaration, and why each meets this standard: `decision:2026-11-26-record-kinds-are-extended-by-declaration`.

## When a New Kind Is Warranted

1. **Use a kind that exists first.** A ruling is a Decision, a standard a guideline, a pattern or a checklist (which of them: `guideline:writing-records` § Choosing a Record's Kind; `decision:2026-12-09-record-kinds-are-chosen-by-a-stated-test`), a vocabulary or an index a registry, an open item a backlog item, a repeatable tracked sequence a procedure. A new kind is warranted only for content that recurs, has fields of its own that a tool or a reader needs, and fits none of these.
2. **A kind is never added on a whim, or for one record.** One record that fits no kind waits as a backlog item until the content recurs.
3. **Look in the catalog of kinds first.** The standards repository keeps a catalog of every kind declared anywhere: the kernel's, each standard module's and each engine's, with its purpose sentence and its declarer. A proposed kind is checked against it for overlap before it is admitted; a kind that overlaps one already declared uses that kind, or moves it up to a shared home (§ Where a Kind Lives), rather than declaring a second.

## Where a Kind Lives

The home test, applied when a kind is admitted and again when a second user arrives:

1. **The kernel**, only when a kernel tool reads the kind's own fields, or every repository holds records of it, or independent standard modules must each hold records of it (a kind name has one declarer in a lock, so such a kind cannot be one standard module's).
2. **A shared standard module**, when two or more named engines need the kind.
3. **Otherwise the one engine** that needs it.

A kind moves up by a Decision when its second user arrives, and its records keep their UUIDs.

## Adding a Kind

A kind is adopted by review, in one pull request that holds all of these:

1. **A Decision that admits it**, in the repository that will hold the kind's records (an engine's own repository, or the standard module's), ratified before the kind is in force. It states what content the kind holds, why no existing kind fits, where it lives by the home test, and the options weighed. It names, for each field and each section, the check, tool or reader that uses it; a field with no reader is left out.
2. **The standard that says how its records are written**: a guideline, or the standard module's own definition of the kind, naming what each field and section holds.
3. **A template**, at the path the declaration names (§ What Every Kind Meets, 3).
4. **The declaration**, in the repository's `record-kinds.yaml` or the standard module's, with its `purpose` (one sentence saying what the kind's records hold, which the context tool shows and the sort test uses) and with the kind's home directory listed under `governed_dirs` in `.engine-lint.yaml` so its records are checked.
5. **A sort test, where the kind has near neighbours**: two blind sessions sort a set of items among the neighbouring kinds by their purpose sentences, and the result goes in the admitting Decision. Whoever proposes the kind does not write both the purpose sentences and the items.
6. **A catalog entry**, added in the standards repository's catalog of kinds in the same round.

## Retiring a Kind

A kind with no record and no reader a stated time after admission (the admitting Decision states the time) is retired by review: a Decision in the declaring repository retires it, and its declaration, template and catalog entry are removed.

## What Every Kind Meets

Each rule names the check that refuses a kind that breaks it. A standard module's or an engine's declaration that breaks one is reported where it is written; a selected standard module's stops every tool that loads it, since the selecting repository cannot fix it.

1. **Identity and header.** The header starts `{kind}_uuid`, `{kind}_slug`, `title`, each required, in that order (an event: its `{kind}_uuid` alone); the slug equals the file's name (`EXTENSION_DECLARATION`, and on every record `IDENTITY_FIRST`, `UUID_FORM`, `SLUG_MATCHES_FILE`).
2. **Typed fields, little free text.** Every field has a declared type. A value that is one of a closed set is a `vocabulary` field naming its registry, a link to another record a `reference` or `references` field (limited by `reference_kinds` where it may name only some kinds), one repository path a `path` field and several a `paths` field, a commit, a SHA-256 digest, a finding's fingerprint or a lint check ID a `commit`, `sha256`, `fingerprint` or `lint_check` field, a date `…_on`, a time `…_at`, and a nested value a `structure` naming where its shape is defined and the check that enforces it (`EXTENSION_DECLARATION`, `DATE_FIELD_SUFFIX`, `FIELD_COLLISION`). A `text` field holds only what no type fits. Prose goes in sections, never in a field. A field declared `required: true` must hold a value; a field that may hold nothing is optional, and a record leaves it out rather than writing it empty. A kind whose records must say "considered, none" makes the field required and gives its vocabulary an explicit value for it (`artifact-types/registry.md` § The Record Header, rule 9; `decision:2026-12-19-a-record-leaves-out-fields-that-hold-nothing`).
3. **A template with named sections.** A Markdown kind names its template in `template`, a path relative to the declaring repository or standard module (`EXTENSION_DECLARATION`). The template's front matter keys every required field, states every `reference` and `references` field the kind declares, so a writer sees each relationship its records can state (`governed_by`, `supersedes`, `revises`, `extends` where declared), and names only declared fields, an optional one as a `# field:` guidance line; its `##` headings are the kind's sections in order, with only its optional sections besides (`KIND_TEMPLATE`). A specialized Markdown kind declares at least one section, so its prose has fixed places (`EXTENSION_DECLARATION`). A YAML kind is all fields, so its declaration is its template.
4. **Governance.** `governed_by` names the Decision that admitted the kind and the standard that says how its records are written (`EXTENSION_DECLARATION`, for every specialized kind). The context tool reads it as what governs every record of the kind. A kind with a status names its field for its vocabulary (`standing`, or `{kind}_status`); a sealed kind stores none, and names the capability that signs it into force in `signed_by`, registered in `registry:capabilities` or by its engine's declaration, or, for a standard module's kind, by that `signed_by` itself (`guideline:standard-modules` § Signing a Standard Module's Kinds; why: `decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug`).
5. **Where its records sit.** Each home holds `{slug}`, unless the kind is an event; a home may name a directory after a required slug or vocabulary field, `{field_name}`, and each record sits where that field says (`EXTENSION_DECLARATION`, `HOME_FIELD`). A kind name and a citation prefix are declared once across the kernel and everything in force (`EXTENSION_DECLARATION`).
6. **Indexed.** A kind whose records a reader browses is declared `indexed: true`, and every record of it is listed in its index registry, `registry.md` in the first directory of its home, a standard module's in its section of the repository's index (`artifact-types/registry.md` § Registry); `engine-record new` creates the index where it is missing, and lint reports a record no index lists (`RECORD_INDEXED`) and keeps an index held at the root in step (`REGISTRY_SYNC`); the indexes come from the declarations alone, never from the lint configuration. The context tool indexes every record of every kind from its declared link fields, status and `governed_by`, and the version index counts the Changes that cover it by UUID.
7. **One field per relationship.** A kind declares a `reference` or `references` field for each relationship its records state (`artifact-types/registry.md` § The Record Header, rule 11), named for the relationship and never generically (`references`, `links`, `related_records`): a new one names the one kind it points to in `reference_kinds` and is named as a verb phrase and that kind, plural for `references` (`serves_screens`), and an existing one such as `governed_by` is kept (`pattern:relationship-field-names`; `RELATIONSHIP_FIELD_NAME`); `supersedes`, where a kind declares it, names only that kind, `reference_kinds: [{kind}]` (`EXTENSION_DECLARATION`); a record cites another without changing it in `cites_{plural of the cited kind}`, declared for each kind its records cite; and each is stated in the kind's template (rule 3, `KIND_TEMPLATE`). A kind whose records must state at least one of several relationships lists them as a group under `required_any_of` (exactly one: `required_one_of`; `FIELDS_ALLOWED`). The kind's declarer declares it, or, once a declaration's `field_extensions` is read, the repository or standard module that needs it (`backlog:field-extensions-and-declared-ancestors`).

## Reading Declarations

1. **Kinds are read in one order, through one loader:** the kernel's, then each selected standard module's, then the repository's own, then a project's own (a directory with its own `selected-modules.yaml`); lint and the context tool read the same kinds. A kind name, a citation prefix, or a field with another type or vocabulary than an earlier declaration gives it is refused (`EXTENSION_DECLARATION`, `FIELD_COLLISION`, `DATE_FIELD_SUFFIX`).
2. **A declaration lint refuses is left out until it is fixed.** `engine-lint` reports it as a blocking finding, and every tool reads the records of the kinds that remain, so a file of a refused kind is reported as `UNRECOGNIZED_RECORD` meanwhile. A selected standard module's declaration that fails stops the tool instead.
3. **The kinds' Markdown records are read wherever the kernel's are**: lint checks their headers, fields, sections, references and citations; the review battery's lint is `engine-lint`'s; `engine-context-retrieval` indexes their link fields, status and `governed_by`, and indexes each selected standard module that declares kinds from the standard module cache, beside the repository's own files, so `governs` names the declaration that declares a standard module's kind, its template, and the paths its `governed_by` names inside that standard module. Records outside `governed_dirs` are not checked.
4. **A `structure` field's `defined_in` and `checked_by` must resolve**: a repository path (optionally followed by ` § ` and a heading in that file), and a check ID that runs in that repository, a kernel check or a listed provider's (`EXTENSION_DECLARATION`). Any meaning beyond shape is the engine's own check, run as a provider of a standard module it holds or selects.
5. **A field's vocabulary is read from its one declarer**: the kernel's `registries/{slug}.md`, else a selected standard module's, else the repository's own (a project's, then the root's), so a kind can use a vocabulary its own repository holds. A repository that redeclares a vocabulary the kernel or a standard module declares stops lint, and a vocabulary nobody holds stops it too. The extensible vocabularies (§ Pattern Types) are the exception: every source adds to them.
6. **`engine-record new {cited-as}` creates a record of any declared kind** that has a template and no subcommand of its own: it mints the UUID, fills `$`-placeholders from the kind's identity, `title`, `scope`, the date of a dated slug and each `--field name=value` (a declared field; a vocabulary or date value checked), and, for an indexed kind, lists the record in its index registry, creating it where missing (§ What Every Kind Meets, rule 6). A template must take its UUID and slug as `${kind}_uuid` and `${kind}_slug`, and a placeholder left with no value is refused, never written blank.

## Pattern Types

A pattern's `pattern_type` is a value of `registry:pattern-types`, which standard modules and engines extend. The kernel lists the types that hold in every discipline. A discipline's types are declared in the `registries/pattern-types.md` of the standard module that holds that discipline's shared standards, or of the engine that alone uses them. Every source in force is read as one vocabulary: the kernel's, each selected standard module's, each standard module the repository holds, and the repository's own. A type is declared once; a second declaration is reported (`VOCABULARY_EXTENSION`, and a selected standard module's stops the tools). A type is added the way a kind is: by a Decision in the declaring repository, with a row saying what shapes it holds.
