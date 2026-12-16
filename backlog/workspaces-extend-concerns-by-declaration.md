---
backlog_item_uuid: d12dce46-f590-48f6-8fd1-5228ad6b4b05
backlog_item_slug: workspaces-extend-concerns-by-declaration
title: "A workspace or project extends the concerns by declaration"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "Workspace items found carrying concern values no registry lists, reported through the steward"
trigger: "A workspace or project item needs a concern the kernel does not list, or workspace items are linted against their concerns"
concerns: [vocabulary, guardrails]
related_records:
  - {record_kind: registry, record_uuid: c9f0b19c-0748-4ba5-a8d2-5876e015040f, record_title: "Concerns"}
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
---

# A workspace or project extends the concerns by declaration

## What

Today only an engine or a shared standard module extends the kernel's registries (`decision:2026-11-26-record-kinds-are-extended-by-declaration`). `registry:concerns` is not extensible at all: `engine-lint` adds a repository's own `registries/{slug}.md` values only for the vocabularies in `EXTENSIBLE_VOCABULARIES` (`vocabulary_extensions.py`), which holds `registry:pattern-types` alone. A workspace or project cannot declare concerns of its own, such as `product` or `design`.

## Why It Matters

The known gap meanwhile: as relayed by the steward on request 01a27cc1-6a21-72aa-b14b-cdf3a0253245 (secondhand; TODO(verify) against a workspace), workspace items' concerns go unchecked, because an engine's own concerns check covers only that engine's records, and workspace items already carry values no registry lists. An unchecked closed vocabulary drifts: the same concern is spelled two ways, and a search by concern misses items.

## Context to Resume

- The mechanism to reuse is the one `registry:pattern-types` uses: values declared in the repository's `registries/{slug}.md` and in its standard modules' registries, merged with the kernel's, a repeated value reported as `VOCABULARY_EXTENSION` (`lint/runner.py` `_extend_vocabularies`).
- Some workspaces are not on the kernel directly and lint through an engine's tooling, so a kernel change alone does not reach them. That engine's tooling would read the same declaration, or move to the kernel's lint.
- Open: whether a project inside a workspace may add concerns beyond the workspace's, and whether added concerns may later be promoted to the kernel's registry.

## Intended Shape

**Defined target:** `concerns` joins `EXTENSIBLE_VOCABULARIES`. A workspace, or a project in it, declares its own values in its `registries/concerns.md`, `product` and `design` among them, and `engine-lint` checks every workspace item's `concerns` against the kernel's values plus those declared. Tests cover a declared value (clean), an undeclared one (a finding) and a value declared twice (`VOCABULARY_EXTENSION`). Workspaces that lint through an engine's tooling get the same check through it, tracked in that engine's backlog.
