---
backlog_item_uuid: 0a207797-e0de-44de-ba90-e305450e94a0
backlog_item_slug: a-standard-modules-template-parts-are-checked
title: "A standard module's template parts are checked as the kernel's are"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
trigger: "a standard module first declares template_parts for one of its kinds"
concerns: [standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: 13a29067-1474-44ac-aeda-b8055fd9ea65, document_title: "Each source form has a template over a common base, and a test result is a form"}
---

# A standard module's template parts are checked as the kernel's are

## What

A kind the kernel declares with `template_parts` has each part checked: `KIND_TEMPLATE` reads the part for every value of the vocabulary the parts are keyed by, and each value an `applies_when` names (`declared_template_problems` in `declarations.py`, given the vocabulary's values by `lint/runner.py`). A standard module's kinds are checked by the same function from `lint/module_checks.py` and `modules/loading.py`, but neither passes the vocabulary's values, so a module kind's parts are never read: a missing part, or one for a value the vocabulary lacks, passes until `engine-document` fails to find it.

## Why It Matters

A template part is how a kind's documents get the fields and guidance their form needs (`decision:2027-01-02-each-source-form-has-a-template-over-a-common-base-and-a-test-result-is-a-form`). A module that declares parts and ships one short would let its users write documents the tool cannot create, found only when someone tries.

## Context to Resume

Recorded on 2027-01-02 with the source kind's template parts, the first kind to declare them; no standard module declares parts yet.

**Known gap meanwhile:** a standard module's `template_parts` are checked for shape by `check_declaration` but not for the files they name.

## Intended Shape

`lint/module_checks.py` and `modules/loading.py` pass the module's vocabulary values (the module's own registries, then the kernel's) to `declared_template_problems`, so a module kind's parts are checked as the kernel's are, with positive and negative tests.
