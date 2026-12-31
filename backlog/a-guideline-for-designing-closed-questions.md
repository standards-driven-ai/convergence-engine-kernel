---
backlog_item_uuid: 5c2ed98c-ad14-4c2f-8efa-2d556840b642
backlog_item_slug: a-guideline-for-designing-closed-questions
title: "A kernel guideline for designing closed questions"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-29
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A standard module or engine writes a closed-question check, or two checks phrase the same kind of question differently"
concerns: [guardrails]
cites_guidelines:
  - {document_kind: guideline, document_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, document_title: "Review Battery"}
---

# A kernel guideline for designing closed questions

## What

A kernel guideline on how to design a closed question: one that a model, or a person, can answer from a fixed set of answers (yes or no, or a short closed list), as the hybrid guardrails and standard modules' closed-question checks ask (`guideline:review-battery` § Battery Modes and § Standard Module Closed-Question Guardrails). The guideline would say how to phrase the question, what context to send with it, what the fixed outcome of each answer is, and how to test that a question is answered consistently.

## Why It Matters

Closed questions carry checks that code alone cannot settle, and their answers decide outcomes. A question phrased loosely, or one that hides two questions, gets inconsistent answers, so the check is noisy and its result depends on who or what answered. Today each check's author designs questions without shared rules, so two checks can phrase the same kind of question differently.

## Context to Resume

Found during: the request for full Change support (request 01a27cc1), when the maintainer's rulings asked for this as a backlog item.

- Closed questions today: hybrid guardrails (`guideline:engine-guardrails`, `guideline:review-battery` § Battery Modes); standard module closed-question providers (`artifact-types/registry.md` § Standard Module Manifest); the engine messages' fastest closed-question model (`guideline:engine-messages`); a checklist of closed questions asked together (`guideline:writing-documents`); the experiment with a local closed-question model (`backlog:local-closed-question-model`).
- Open: whether the guideline is a kernel guideline or a standard module, and how a question's consistency is measured (repeat runs, two models, a person).

## Intended Shape

1. A kernel guideline states the rules for a closed question: one question, one subject, its answers closed and named, the outcome of each answer fixed, and the context it needs sent with it.
2. Each existing closed-question check is brought into line with it, or the guideline records why it differs.
3. A check's questions can be tested for consistent answers before the check is relied on.
