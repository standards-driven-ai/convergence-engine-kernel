---
decision_uuid: 13a29067-1474-44ac-aeda-b8055fd9ea65
decision_slug: 2027-01-02-each-source-form-has-a-template-over-a-common-base-and-a-test-result-is-a-form
title: "Each source form has a template over a common base, and a test result is a form"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [sourcing, documentation]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
extends:
  - {document_kind: decision, document_uuid: 0bfa7e9a-f571-4c60-8047-3cd5032f21c6, document_title: "A source records its form, where its information came from, and a standing that lets it fade"}
  - {document_kind: decision, document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, document_title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources"}
  - {document_kind: decision, document_uuid: 119298f0-1c2f-410b-be9b-b4549e2a3f3c, document_title: "Where no documentation says how a tool behaves, it is tested and the test is cited"}
---

# Each source form has a template over a common base, and a test result is a form

## Challenge Statement

`decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing` rules a template for each source form, with the variation each form allows, and the maintainer added that all of them share one common base defined once. The kernel kind built under `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources` has one template for every form, so nothing tells a writer what `source` should hold for a statement rather than a captured page, and no form can carry fields of its own. Nor has a test result a home: `decision:2026-12-28-where-no-documentation-says-a-test-is-cited` records a test in the document whose statement rests on it until a source kind exists, and names what such a citation carries (the date, the tool and its version, the steps and the outcome), which a source of no particular form has no place for.

## Decision

1. **The source kind's template is the common base, and each form has a template part that extends it.** The kind declares `template_parts: "templates/documents/source-forms/{source_form}.template.md"`: one part for each value of `registry:source-forms`. A part holds only front-matter lines, the guidance its form needs and the fields only its form takes, and `engine-document new source --form X` appends the part for X to the base's front matter before it fills the placeholders. Nothing the base holds is written in a part.
2. **A field one form takes is declared once and bound to that form.** A field declares `applies_when: {source_form: [values]}`; `required: true` then makes it required on a source of those forms and refused on every other (`FIELDS_ALLOWED`). `KIND_TEMPLATE` checks that every form has a part, that each part keys the required fields its form takes and names no field that is not bound to its form, that the base names none of them, and that each value an `applies_when` names is in the vocabulary. The mechanism is the kernel's, so any kind whose documents vary by one required vocabulary field may use it.
3. **`test-result` is the ninth form**: the result of a test run where no documentation says how a tool behaves (`guideline:sourcing-and-citation` § Where No Documentation Says, Test). It takes four required fields: `tested_on`, the day it ran, no later than the day the source is saved; `system_under_test` and `system_under_test_version`, the tool or system tested and its version as it reports it; `test_steps`, the steps on one line, enough to repeat them. Its text after the title is the outcome observed. `engine-document new source` takes them as `--field name=value`. What it is and is not: `registry:source-forms`.

The rules a writer follows: `artifact-types/registry.md` § Source; the mechanism: `guideline:document-kind-standard` § What Every Kind Meets, 3.

## Rationale

A template part per form keeps each form's guidance next to the form and the rest in one place, so a change to what every source holds is made once and a form's guidance cannot drift from the base it extends. The kernel already composes text this way: a standard module's conditional part is appended to the core it extends, adds and replaces nothing, and its tree and manifest are checked to agree both ways (`artifact-types/registry.md` § Facets and Conditional Parts); and a home names a directory after a required vocabulary field, `{field_name}`, which is how `template_parts` names a part after the form. The parts follow that precedent with two deviations, each forced by the source kind: a part is appended to the front matter rather than after the body, since a source's body is what was received and nothing may be added to it; and it is chosen by a field the document holds rather than by a facet in force, since a form belongs to one document, not to the repository. Binding a form's fields in the declaration, and checking the parts against it, keeps the declaration the one home of what a document holds: the template shows the writer, and lint enforces the same rule.

A test result's date, tool, version and steps are fields because each is read on its own: the citation form for a test (`pattern:citation-form` § A test of the tool) gives all four beside the outcome; the tool and version say which statements a test speaks for, since a test speaks only for the version it ran (`guideline:sourcing-and-citation` § Where No Documentation Says, Test, 4); and the date places it among later tests of the same tool. The outcome is what was observed, which is what a source holds after its title. One line of steps is enough for the tests the kernel cites today, each a few commands.

**When to revisit:** when a form needs a section of its own rather than fields; when a test's steps no longer fit one line; or when another kind needs parts keyed by more than one field.

## Options Considered

### A common base with a template part per form, bound in the declaration (chosen)

**Advantages**

- What every source holds is written once; a form adds only its own guidance and fields.
- The declaration stays the one home of the fields; lint checks each part against it, both ways, as it checks a template.
- It reuses the kernel's precedents, appended parts that add and replace nothing and a path keyed by a vocabulary field, so no template language is introduced.
- A form added to the vocabulary without a part is reported at once.

**Disadvantages**

- A new declaration key and a new field key, which the kernel's readers and `KIND_TEMPLATE` must learn.
- A writer reads two files to see one form's whole template.

### A whole template per form

**Advantages**

- Each form's template reads whole in one file.

**Disadvantages**

- Every line the forms share is copied nine times and drifts when one copy is changed; the maintainer ruled a common base defined once.

### One template with a part per form inside it

**Advantages**

- One file for the kind, with no new declaration key.

**Disadvantages**

- The tool must cut the template's other forms out of every new source, a conditional block syntax the kernel does not have.
- Lint cannot tell which fields belong to which form without reading that syntax.

### A template language with includes

**Advantages**

- General: any template could extend any other.

**Disadvantages**

- Invents a mechanism the kernel does not need elsewhere, and a dependency or a parser of its own to carry it.

## Consequences

- `templates/documents/source.template.md` is the base; `templates/documents/source-forms/` holds nine parts.
- `registry:source-forms` gains `test-result`; `guideline:sourcing-and-citation` saves a test result as a source of that form.
- `document-kinds.yaml` may declare `template_parts` and `applies_when`; `KIND_TEMPLATE` checks the parts of the kernel's and the repository's own kinds where it reads their vocabularies, and a standard module's parts are not checked yet.
- `backlog:source-documents` closes its items on templates per form and the ninth form.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
