---
decision_uuid: 21ae2058-2913-4cf6-af43-bb775503f00b
decision_slug: 2026-12-19-a-document-leaves-out-fields-that-hold-nothing
title: "A document leaves out fields that hold nothing"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-19
concerns: [vocabulary, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
---

# A document leaves out fields that hold nothing

## Challenge Statement

A document's header could hold a field written empty (`[]`, `{}`, `""`, `null`, or a key with no value) or leave the field out, and the two forms meant the same thing to every kernel tool: no kernel check or tool reads an empty optional field, `engine-document new` already leaves unused optional fields out, and `artifact-types/registry.md` § The Document Header, rule 9, already said a document carries only the fields it uses. Nothing enforced it, so a writer that rendered an empty list, a hand edit or another engine's tooling could leave empty fields behind, and a reader could not tell whether an empty key meant "none" or "not yet considered". A required field had the same gap: `FIELDS_ALLOWED` counted a required `[]` as present.

One engine's own lint required some keys to be present even when empty, reading a missing key as different from an empty one. An investigation of that engine found no meaningful argument for keeping empty keys: every such key either meant "none" or needed an explicit vocabulary value. Kernel `origin/main` and the standards repository held no empty fields when this was ruled, so the rule adds enforcement and a migration, not a cleanup.

## Decision

1. **A document leaves out every top-level header field that holds nothing**, and leaving it out states "none". A field holds nothing when its value is `[]`, `{}`, a blank string, `null`, or no value; `false` and `0` are values. An entry of an open mapping is not a field.
2. **A required field always holds a value.** A field that may hold nothing is declared optional. `FIELDS_ALLOWED` treats a required field that holds nothing as missing.
3. **Where "none" must differ from "not yet considered"**, the field is required and its vocabulary holds an explicit value such as `none`.
4. **Templates keep their optional fields**, as guidance lines; configuration files are outside the rule.
5. **One function leaves them out**: `empty_fields.header_without_empty_fields`, which every `engine-document` writer, the Change writer included, applies before writing, and which refuses a required field that holds nothing.
6. **Lint refuses an empty optional field** (`EMPTY_OPTIONAL_FIELD`, blocking) in every document it checks; templates and configuration are not governed documents, so it never reads them.
7. **A migration step leaves them out** (`leave-out-empty-fields`), over document headers only, never templates. Leaving out a field that holds nothing changes no meaning, so it raises no `document_schema_version`.

The rules a session follows are in `artifact-types/registry.md` § The Document Header, rule 9, `guideline:document-kind-standard` § What Every Kind Meets, 2, and `guideline:shapes-and-migrations` § Changing a Shape, 5.

## Rationale

Two forms for one meaning cost every reader a question and every writer a choice, and they let "none" and "not yet considered" blur. Leaving the field out is the form the kernel already wrote and the shorter one, so it is kept and the other refused. Where the difference between "none" and "not yet considered" matters, an empty key never carried it reliably anyway; a required field with an explicit vocabulary value states it outright. Applying the rule in one function shared by every writer keeps the writers from drifting, and a blocking check with a migration lets every repository reach the shape on its next pin move without hand edits.

**When to revisit:** if a kind needs to tell "none" from "not yet considered" and an explicit vocabulary value cannot express it, or if a reader is found that depends on an empty key being present.

## Options Considered

### Leave out fields that hold nothing, enforced and migrated (chosen)

Writers leave empty fields out, lint refuses them, and a migration removes them; a required field must hold a value.

**Advantages**

- One form for "none" in every document, so readers and tools never branch on it.
- Shorter headers, fewer tokens for every session that reads a document.
- A required field can no longer pass empty, closing a gap in `FIELDS_ALLOWED`.
- The migration makes it a mechanical step on the next pin move.

**Disadvantages**

- An engine whose own lint requires empty keys must change that lint before it pins this kernel.
- A writer that wants to say "not yet considered" has to declare a required vocabulary field rather than write an empty one.

### Allow both forms

Leave the rule as written, with no check.

**Advantages**

- No change to any engine.

**Disadvantages**

- The two forms keep meaning the same thing while looking different, and nothing stops the empty form spreading.
- A required field can still pass empty.

### Require every declared field, empty when unused

Write every declared field in every document.

**Advantages**

- A reader sees every field a kind declares without opening its template.

**Disadvantages**

- Longer headers in every document, for no tool that reads them.
- An empty key still cannot say "not yet considered" apart from "none".
- Contradicts rule 9, which the kernel's writers already follow.

## Consequences

- `EMPTY_OPTIONAL_FIELD` blocks; `FIELDS_ALLOWED` reports a required field that holds nothing.
- Every `engine-document` writer and the Change writer route through `header_without_empty_fields`.
- `engine-migrate` gains `leave-out-empty-fields`, which reads document headers only and never a template.
- A grant's `applies_within` still allows an omitted or empty key to mean everywhere (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`). Its keys sit inside a mapping, so the rule does not reach them; whether only the omitted form should remain there is a separate question.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
