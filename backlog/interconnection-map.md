---
backlog_item_uuid: 136333e2-d2aa-4aa8-ae83-4e62a6098f55
backlog_item_slug: interconnection-map
title: "A map of how public material, repositories, experiments and measurements connect, so a change names what else must change"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-31
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "a change to one part leaves another out of date that nothing flagged; or on request"
concerns: [repository-structure, documentation]
cites_guidelines:
  - {document_kind: guideline, document_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, document_title: "Finding Context"}
---

# A map of how public material, repositories, experiments and measurements connect, so a change names what else must change

## What

Something at the centre that knows how everything connects: the public material (the site, the open-source repositories, social posts) and the repositories, experiments and measurements it relates to, over time. When one part changes, it names the others that must change too. It is solved generally, with engines, so any group can use it for its own material.

## Why It Matters

Public material states what the repositories do and what the measurements showed. When a repository changes or a measurement is rerun, the material citing it goes out of date silently, and finding what to update relies on someone remembering every place a fact was used. The cost grows with every article, post and experiment.

## Context to Resume

- `guideline:finding-context` covers this within one repository: `task context -- reach` and `cited-by` name what a change to a document reaches, from typed relationships. Nothing spans repositories, or material outside them, such as a site or a post.
- A Change records what changed in a document; versions say which text a citation names (`guideline:versioning`). A map would need the same for material outside the documents: what each part cites, and at which version.
- Open questions: whether the map is a document kind of its own, a registry, or an index the context tool builds; whether material outside the repositories is described by documents in a repository that owns it; and how a measurement is tied to the claims it supports.

## Intended Shape

Each piece of material names what it relates to, by typed relationship and version, in a form any engine can read; a tool, likely the context tool, answers "what must change if this changes" across the connected repositories and material, and a check flags material citing a version a later altering Change has passed.
