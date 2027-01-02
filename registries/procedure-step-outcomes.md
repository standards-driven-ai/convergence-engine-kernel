---
registry_uuid: b102df7a-97e0-4394-89be-f449f9c0061e
registry_slug: procedure-step-outcomes
title: "Procedure Step Outcomes"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 07fe331f-ee4b-4675-9537-a35bb80221bc, document_title: "A procedure declares its steps, and a run records each one"}
---

# Procedure Step Outcomes

Where a step of a procedure run stands, whatever the procedure calls its states (`decision:2026-12-02-a-procedure-declares-steps-and-a-run-records-them`). A procedure maps each state it declares to `done` or `skipped`; `pending` is every procedure's own.

| Value | Meaning |
| --- | --- |
| `pending` | Not yet carried out; a step the run has not recorded is pending. The stop guard blocks on it |
| `done` | Carried out, whether it took effect or failed; the procedure's state says which |
| `skipped` | Not carried out, for one of the procedure's skip reasons, which the run records |
