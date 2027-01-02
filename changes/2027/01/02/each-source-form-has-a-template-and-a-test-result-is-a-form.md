---
change_uuid: 01a2d46d-603f-76b7-b720-a4374ab4228a
change_slug: each-source-form-has-a-template-and-a-test-result-is-a-form
title: "Each source form has a template over a common base, and a test result is a form"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing, documentation]
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
covers_documents: [{document_uuid: 13a29067-1474-44ac-aeda-b8055fd9ea65, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: 4a6067ca-02e7-428e-b5c2-438429cfc8c2, effect: altered}, {document_uuid: 3e81f040-7705-4ef7-bfac-20cf26673242, effect: altered}, {document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, effect: altered}]
requested_in: member-request
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:37:25.787000Z"}
---

# Each source form has a template over a common base, and a test result is a form

## Change

Adds `decision:2027-01-02-each-source-form-has-a-template-over-a-common-base-and-a-test-result-is-a-form`, extending the two Decisions on sources and the Decision on citing a test. The source kind's template becomes the common base, and `templates/documents/source-forms/` holds a template part for each of the nine forms, which `engine-document new source` appends to the base's front matter. `document-kinds.yaml` gains `template_parts` on a kind and `applies_when` on a field (`declarations.py`, `document_kinds.py`); `KIND_TEMPLATE` checks each part against the declaration and `FIELDS_ALLOWED` a field bound to one form. `registry:source-forms` gains `test-result`, whose `tested_on`, `system_under_test`, `system_under_test_version` and `test_steps` are given by `new source --field`. `artifact-types/registry.md` § Source, `guideline:document-kind-standard` § What Every Kind Meets and `guideline:sourcing-and-citation` § Where No Documentation Says, Test say so. Tests: `tests/test_source_forms.py`, and the per-form test in `tests/test_sources.py`.

## Rationale

The maintainer approved a template per form over one common base defined once, and a ninth form for a test result, whose fields name the system under test, and ratified the Decision.

## Consequences

A writer sees what `source` and the text hold for the form chosen. A test result is kept as a source with its date, tool, version and steps, and a kind added later that varies by one vocabulary field can keep parts the same way.
