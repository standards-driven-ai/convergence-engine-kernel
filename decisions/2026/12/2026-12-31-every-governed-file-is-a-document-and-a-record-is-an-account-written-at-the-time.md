---
decision_uuid: 89e87d36-d5e1-4329-bd53-6c181a8708fb
decision_slug: 2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time
title: "Every governed file is a document, and a record is an account written at the time"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: 88294f26-be96-4ec4-a03b-4eff6c48851d, document_title: "One term, standard module: the standards package is retired"}
  - {document_kind: decision, document_uuid: b11ead33-0643-4957-91a0-a56eea34905f, document_title: "Until a repository's first release tag, the document tools carry out the foundation-work allowance"}
---

# Every governed file is a document, and a record is an account written at the time

## Challenge Statement

The kernel used "record" for every governed file: `registry:terms` defined it as "any governed file of a kind the kernel or an engine defines", and the word ran through every field (`record_kind`, `record_uuid`, `record_title`, `record_schema_version`, `covers_records`), the kinds file (`record-kinds.yaml`), the tool that creates governed files (`engine-record`), the template folder, the lint checks and the kernel's prose. In everyday English a record is an account of something done or decided, written at the time: a Change, a Decision, a run log, a commit. A guideline, a registry or a backlog item is not that; it is a living text that is edited as the work it governs changes. Using one word for both meant a reader could not tell whether a sentence about records meant every governed file or only the accounts, and the kernel claimed the everyday word for its own use, so commits, merged pull requests and signed statements, which are records in the everyday sense, read as something else. The field that names what made a governed file, `recorded_by`, carried the same mix: it sits on a backlog item as well as on a Change.

## Decision

1. **"Record" means an account of one thing done or decided, written at the time.** It is defined on its own in `registry:terms`. Commits, merged pull requests and signed statements are records as much as any governed file is; the kernel's record kinds do not own the word.
2. **Every governed file is a governed document**, "document" for short: a file of a kind the kernel, an engine or a standard module declares. A record kind's files are governed documents too. `registry:terms` defines `governed-document` and `document-kind`, and drops `record-kind`.
3. **The names follow.** Fields, files, tools, checks and headings say "document" where they meant any governed file: `document_kind`, `document_uuid` and `document_title` in a reference object, `document_schema_version` in every header and kind, `covers_documents` on a Change, `folder_document` and `document-kinds.yaml` for the kinds, `discovered_by_document`, `engine-document` (`task document --`), `templates/documents/`, `DOCUMENT_SCHEMA_VERSION`, `DOCUMENT_SCHEMA_BEHIND`, `DOCUMENT_INDEXED`, `UNRECOGNIZED_DOCUMENT` and `CHANGE_DOCUMENTS_IN_COMMITS`, and the context tool's `edit-document` recipe and `documents` subject form. Where "record" means the narrow sense (a Change record, an Assumption record, a run's step records, the concern `decision-records`), it stays.
4. **`recorded_by` becomes `written_by`**, on all five kinds that carry it (change, assumption, objection, ask, backlog item), with the attestation's `states_written_by` and the grant narrowing `written_by_engine_uuids`; the check is `WRITTEN_BY`.
5. **Each kind declares its side.** Every kind's declaration, the kernel's and any a standard module or an engine declares, states `is_record`, `true` for the kernel's ten record kinds (change, decision, assumption, objection, waiver, ask, attestation, grant, procedure_run, run_log) and `false` for every other, with `record_reason`, one sentence saying why (`artifact-types/registry.md` § Kinds). The side is a choice the declaration makes; the one rule lint holds it to is that a sealed or event kind is a record.
6. **"Provenance" is the word for a result's history**: where it came from, what it was made from and what was done to it. `registry:terms` defines it.
7. **Renamed in place, and migrated.** Nothing is released, so the kernel renames in place, sealed Decisions included, under the foundation-work allowance (`decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance`), as `decision:2026-12-28-one-term-standard-module-and-the-standards-package-is-retired` did: their titles and slugs move with `engine-document retitle --foundation-work`, and their meaning does not change. Records written at the time keep their wording: a Change's text, a run log, the attestation. Another repository moves at its kernel pin move by `engine-migrate`: the move `kind-declarations-named-document-kinds` renames each `record-kinds.yaml`, and the steps `kind-declarations-name-documents`, `keys-name-documents-and-written-by`, `templates-name-documents-and-written-by`, `procedures-name-documents`, `lint-configuration-names-document-checks` and `recipes-name-documents` rename the keys, checks and recipe form. Each kernel kind rises one schema version for the renamed keys, except the Change and the Assumption, which this unreleased kernel raises to 2 already.

## Rationale

A term earns its place by naming one thing a reader must tell apart from everything else. "Record" named two: every governed file, and the accounts among them. The second is the everyday meaning, and readers bring it with them, so a sentence that meant every governed file was read as meaning the accounts, and the reverse. Giving the umbrella its own word, governed document, and leaving "record" its everyday meaning lets each rule say which it means, and lets commits, merged pull requests and signed statements be called records without contradicting the kernel. "Document" is the plain word for a file written to be read; "governed" says what sets these apart, that a kind declares their shape and lint holds them to it.

Declaring the side in each kind, rather than in a list elsewhere, keeps the fact beside the kind's other facts, so a kind an engine declares states its side the same way, and the one sentence of why lets a reader check the choice against the definition. `written_by` replaces `recorded_by` because the field names who wrote the document, whatever its kind, and "recorded" read as the narrow sense on a backlog item.

The cost of renaming is no reason to keep a name: nothing is released, the rename is mechanical, and one migration moves every other repository at its pin move, as `guideline:shapes-and-migrations` asks. Sealed Decisions are renamed in place for the reason the one-term Decision gave: before the first release nobody outside the group relies on their exact words, and a reader meeting the old sense there would have to translate it. Records written at the time keep their words, since an account says what was done in the words of its day; their keys still move, since every reader is strict.

"Provenance" already had the meaning a result's history needs, and naming it lets the kernel say "a result's provenance" rather than overloading "record" for it.

**When to revisit:** when a kind is found that is neither clearly an account written at the time nor a living text.

## Options Considered

### Governed document as the umbrella, record narrowed (chosen)

**Advantages**

- One word for each meaning, and the narrow one is the everyday meaning, so readers bring the right sense with them.
- Commits, merged pull requests and signed statements are records without contradicting the kernel.
- Each kind's side is stated where its other facts are, with its reason.

**Disadvantages**

- Every field, tool, check and heading that said "record" for any governed file is renamed, and every other repository migrates at its pin move.
- The past migration steps keep their names (`records-state-structured-scopes`), which still say "record" in the old sense, since a step's slug names its fixtures and is never renamed.

### Keep "record" for every governed file

**Advantages**

- No rename, and no migration.

**Disadvantages**

- Two meanings for one word, the everyday one excluded from the kernel's own records, so readers and sessions guess differently.

### Use "artifact" for every governed file

**Advantages**

- Short, and already in the name of `artifact-types/registry.md`.

**Disadvantages**

- "Artifact" names any output of work, code and builds included, which are not governed files, so it would need its own narrowing.

## Consequences

- `registry:terms` defines `record`, `governed-document`, `document-kind` and `provenance`, and drops `record-kind`; `artifact-types/registry.md` becomes "Document Kinds and the Document Header", with § The Document Header, § What Made a Document and § Content Uses the Document Kinds, and states each kind's side.
- `guideline:writing-documents` and `guideline:document-kind-standard` take their new names; every guideline, registry, pattern, template, tool message and test says "document" where it meant any governed file.
- Every kernel kind but the Change, the Assumption, the procedure run and the run log rises one schema version (the first two rose already in the same unreleased kernel; the last two stay at version 1); `engine-migrate` renames the keys in every document, including sealed ones, and lists each as `migrated` in the Change that runs it.
- Another repository moving its kernel pin runs `engine-migrate`, which renames its kinds declaration, keys, checks and recipe form, and rewrites no text written at the time (`changes/`, `guard-log/`, `attestations/`). Every kind a repository declares states `is_record` and `record_reason`, as the kernel's do: the step refuses a declaration missing them, naming each kind the repository must answer for, and the repository answers at its pin move. It raises each kind it declares by hand, changes its own prose by hand, and changes a citation of an old slug there.
- A standard module's check provider and closed-question provider receive the documents to check as `document_paths`, no longer `record_paths`; a provider written to the old keyword is renamed at the pin move.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
