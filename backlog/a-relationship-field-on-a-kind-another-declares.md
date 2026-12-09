---
backlog_item_uuid: 88e60240-7a68-4bb8-8af7-f8f0abb6b22a
backlog_item_slug: a-relationship-field-on-a-kind-another-declares
title: "An engine or standard module gives a kind it does not declare a relationship field of its own"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
discovered_by: "the typed-relationships change to the kernel"
trigger: "an engine or standard module needs a relationship its own records do not state, on records of a kind another declares"
concerns: [vocabulary, repository-structure]
related_records:
  - {record_kind: decision, record_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de, record_title: "Each relationship a record states is a typed header field of its own, never a References section"}
---

# An engine or standard module gives a kind it does not declare a relationship field of its own

## What

A way for an engine or a standard module to add a relationship field to a kind another declares, most often a kernel kind: a software-design engine's guideline that `realizes_use_cases`, say, where the kernel's `guideline` kind has no such field. Today a declaration adds kinds and never fields to another declarer's kind (`artifact-types/registry.md` § The Record Header, rule 11; `guideline:record-kind-standard` § Reading Declarations), so such a field must be declared in the kernel, where every engine sees it.

## Why It Matters

`decision:2026-12-09-each-relationship-is-a-typed-header-field` puts every relationship in a typed field of its own. A relationship only one engine states on a kernel kind must meanwhile either go into the kernel's declaration, which every engine then carries, or stay in `related_records`, where its meaning is lost and the context tool cannot follow it alone.

## Context to Resume

- The sweep that came with the Decision found no record in the kernel, the standards repository or the four engines that needed one, so nothing waits on it.
- Options seen so far: an `extends_kind` entry in a declaration that adds reference fields only (never identity, status or required fields) to a kind declared earlier in the reading order; or a field declared on a standard module's kind once that kind moves to a shared home.
- Constraints: a field keeps one type and one set of `reference_kinds` everywhere (`FIELD_COLLISION`); the kind's template and lint's allow-list (`FIELDS_ALLOWED`) must both learn the field; a record of the kind read where the extending declaration is not in force must still lint.

## Intended Shape

A declaration may name a kind it does not declare and add `reference` or `references` fields to it, each with `reference_kinds`; lint allows those fields on that kind's records only where the extending declaration is in force; the context tool indexes them as it does the kind's own; and `EXTENSION_DECLARATION` refuses any other change to the kind.
