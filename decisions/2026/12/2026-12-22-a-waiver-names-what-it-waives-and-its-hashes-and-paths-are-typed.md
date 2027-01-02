---
decision_uuid: 2150fe1d-6081-4c1d-82fd-62468b0fc999
decision_slug: 2026-12-22-a-waiver-names-what-it-waives-and-its-hashes-and-paths-are-typed
title: "A waiver names what it waives by reference or check ID, and its hashes, commits and paths are typed"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-22
concerns: [vocabulary, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 1a37cb35-0951-4b92-ad35-0e31bcabe26e, document_title: "A waiver lets one lint or guardrail finding pass, signed, with an optional expiry", section: Decision}
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# A waiver names what it waives by reference or check ID, and its hashes, commits and paths are typed

## Challenge Statement

A waiver named what it waives in `waives_check`, a `text` field holding either a lint check ID (such as `FIELDS_ALLOWED`) or `guardrail:{slug}`. Its `applies_to_path`, `content_sha256` and `finding_fingerprint` were `text` too, as were a run log's `reviewed_head` and `reviewed_since`. The declared types said nothing about the values, so their form was enforced only by checks written for each kind: `WAIVER_TARGET` for the waiver's fields (a fingerprint's length but not its digits), `RUN_LOG` for the run log's commits. A guardrail named by slug was the only link from a waiver to a document that the context tool and the reference checks could not follow, and a renamed guardrail would leave the waiver naming nothing. The kernel already declares a `commit` type (a full, lowercase hash) that no kernel kind used. No waiver exists on any repository's default branch, and every run log on every default branch already holds full 40-digit hashes in both fields (checked 2026-12-22), so the change can be made before any document depends on the old shape.

## Decision

1. **A waiver names what it waives in one of two fields, exactly one of them** (`required_one_of`): `waives_guardrail`, a reference object to the guardrail document (`reference_kinds: [guardrail]`, named by `pattern:relationship-field-names`), or `waives_lint_check`, of the new type `lint_check`: a check ID lint registers (`lint/findings.py`). `waives_check` is retired. The checks that keep waivers honest and those that fail closed still cannot be waived (`WAIVER_TARGET`).
2. **A guardrail waiver covers the findings reported under `guardrail:{slug}`**, the slug read from the guardrail document its reference names, so a waiver keeps working however the guardrail's findings are labelled by slug.
3. **A waiver may name any guardrail in force where it is written**: the pinned kernel's, a selected standard module's, or the repository's own, the sources the review battery selects its guardrails from (`available_guardrails`). Lint, `engine-document new waiver` and the migration step all read the guardrails in force from one place (`records/guardrails_in_force.py`). A slug that two sources in force both hold names neither: a waiver naming it is refused as ambiguous, as the battery already refuses two guardrails under one slug (`merge_guardrails`).
4. **`applies_to_path` is of the new type `path`**: one repository path, checked as each entry of a `paths` field is. It is one path, not a list, because a waiver binds the content of one file by one digest.
5. **`content_sha256` is of the new type `sha256`** (64 lowercase hex digits) and **`finding_fingerprint` of the new type `fingerprint`** (12 lowercase hex digits, the length `finding_fingerprint()` produces). **A run log's `reviewed_head` and `reviewed_since` are of the type `commit`.**
6. **A field's form is reported once, by its type** (`FIELD_VALUE`, `REFERENCE_OBJECT`, `REFERENCE_RESOLVES`, `FIELDS_ALLOWED`). `WAIVER_TARGET` keeps only what no type says: a check no waiver may cover, a guardrail not in force here, a guardrail whose slug another guardrail in force also holds, a file that is not here. A waiver whose fields fail their types covers nothing.
7. **The waiver's schema rises from 2 to 3**, with the migration step `waivers-name-what-they-waive`: a lint check moves to `waives_lint_check`; `guardrail:{slug}` becomes `waives_guardrail`, resolved among the guardrails in force (point 3). `engine-migrate` refuses a waiver whose guardrail it cannot resolve, or whose slug is ambiguous, naming the waiver, and migrates the rest.
8. **The run log's schema does not rise.** `RUN_LOG` already refused anything but a full, lowercase commit hash in both fields, so no run log that was valid becomes invalid and no file is in an old shape for a step to recognise.
9. **`engine-document new waiver` keeps `--check`** (a lint check ID, or `guardrail:{slug}`) and writes the field it resolves to; it refuses a check no waiver may cover, a guardrail not in force here and an ambiguous slug before writing anything.
10. `trigger`, `recheck_when` and `started_in_session_id` stay `text`.

The rules a session follows are in `guideline:assumptions-objections-and-waivers` § Waivers, `artifact-types/registry.md` § The Document Header and § Assumption, Objection and Waiver, and `guideline:review-battery` § Run Log. This revises the field list in `decision:2026-12-08-a-waiver-lets-one-finding-pass` § Decision, and applies the typed fields of `decision:2026-11-26-the-kernel-document-kinds-and-their-fields` to the values it left as text.

## Rationale

A declared type that says what a value is lets one check, written once, enforce it for every kind and every engine that declares the field, and lets the tools that read declarations treat the value for what it is. Leaving the form to a check written for one kind repeats the work and lets the declaration drift from what is enforced, as `finding_fingerprint`'s missing hex check showed. Naming a guardrail by a reference to its document, rather than by a slug in text, makes the link one the reference checks resolve and the context tool can follow, and gives the guardrail one identity, its UUID, that survives a rename.

A guardrail the kernel or a standard module provides reviews the repository's work as much as one it holds itself, so a finding under it needs the same way to pass; limiting waivers to the repository's own guardrails would leave the guardrails most repositories run, the kernel's, with none. The guardrails in force are read from the sources the battery selects from, so a waiver can name exactly the guardrails whose findings it might meet. A slug two sources hold is refused rather than resolved by an order of precedence, because the waiver covers findings by slug: picking one source would let a signature meant for one guardrail also pass the other's findings.

The applies-to path is one path because a waiver hashes one file: a list would need a digest per file and would let one signature cover several files' faults. The run log's tightening raises no schema version because `guideline:shapes-and-migrations` § Changing a Shape ties a rise to a change of the kind's schema and § Migrating requires a step that recognises an old shape; the set of valid run logs is the same before and after, so there is neither. The waiver's change does rename a field, so it rises and migrates under the same guideline.

**When to revisit:** if a waiver must cover a check that a standard module registers outside `lint/findings.py`; if two sources must be allowed to hold one guardrail slug; or if a waiver must cover several files under one signature.

## Options Considered

### Typed fields, a reference to the guardrail, and one path (chosen)

Two fields name what is waived, each of its own type; the path, digest and fingerprint get types of their own; the run log's commits use `commit`.

**Advantages**

- Each value's form is checked once by its type, wherever the field is declared, and reported once.
- A guardrail waiver resolves to a document by UUID, which lint and the context tool follow, and survives the guardrail's slug changing.
- Any guardrail in force may be waived, the kernel's and the standard modules' included.
- The migration is mechanical for a lint check and fails loudly, naming the waiver, for a guardrail it cannot resolve.
- No document on any default branch needs migrating today.

**Disadvantages**

- Five more field types to know (`path`, `sha256`, `fingerprint`, `lint_check`, and `commit` now in use).
- Resolving a guardrail waiver reads the selected standard modules, so it needs them synced.

### Keep `waives_check` as text, and tighten only the hashes and paths

Keep one text field holding a check ID or `guardrail:{slug}`, and type the other fields.

**Advantages**

- No field renamed and no waiver migration.

**Disadvantages**

- The guardrail link stays a string no reference check resolves and the context tool cannot follow.
- One field holds two kinds of value, so its type cannot state either.

### `applies_to_path` as `paths`, a list

Use the existing `paths` type for the applies-to path, as the ruling's wording read literally.

**Advantages**

- No new single-path type.

**Disadvantages**

- A waiver binds one file's content by one `content_sha256`; a list would need a digest per entry or let one digest stand for several files.

## Consequences

- `declarations.py` `FIELD_TYPES`, the field-types comment in `document-kinds.yaml`, `artifact-types/registry.md` § The Document Header and `guideline:document-kind-standard` § What Every Kind Meets list `path`, `sha256`, `fingerprint` and `lint_check`, and now `commit`.
- `WAIVER_TARGET` no longer reports a malformed digest, fingerprint, path or check ID; `FIELD_VALUE` does.
- `engine-migrate` gains `waivers-name-what-they-waive`, raising each waiver from schema 2 to 3, and exits 2 naming any waiver whose guardrail it cannot resolve or whose slug is ambiguous. It reads the guardrails in force only when a waiver names a guardrail. The kernel holds no waiver, so it changed nothing here.
- `records/held_guardrails.py` becomes `records/guardrails_in_force.py`, read by lint (`WAIVER_TARGET`), `engine-document new waiver` and `engine-migrate`.
- The context tool reads links by declared type (`guideline:finding-context`), and reads a single `path` field as a link, as it reads `paths`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
