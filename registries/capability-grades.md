---
registry_uuid: 1e1c52c9-6549-42d2-95b9-14ab0dfd3396
registry_slug: capability-grades
title: "Capability Grades"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: d517ab6a-f9d0-4432-97b9-66f1ae3e966a, document_title: "The consideration process is a kernel procedure, and models are pinned by discipline and capability grade"}
  - {document_kind: guideline, document_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9, document_title: "Model Pinning"}
---

# Capability Grades

How capable a model a piece of work needs, named apart from any model, most capable first. A role names a grade, or `standard` for whichever grade is standard for the discipline; configuration says which models hold each grade in each harness (`guideline:model-pinning`; why: `decision:2026-12-06-the-consideration-process-is-a-kernel-procedure-and-models-are-pinned-by-discipline-and-grade`).

| Value | Meaning |
| --- | --- |
| `frontier` | The most capable models offered, for work where they are expected to do clearly better; the critic's grade. Claude Fable's level |
| `advanced` | Models for demanding work in depth. Claude Opus's level |
| `proficient` | Models for well-framed work done reliably. Claude Sonnet's level |
| `light` | The fastest and least costly models, for work they can clearly do. Claude Haiku's level |
