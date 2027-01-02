---
registry_uuid: f7723539-8f23-4af6-bb83-c591abc54a7a
registry_slug: discipline-test-outcomes
title: "Discipline Test Outcomes"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 063c559d-026d-4e13-9cac-4caaadcb911a, document_title: "Discipline, standard module and engine"}
---

# Discipline Test Outcomes

The six outcomes of the discipline test, each stored as its value (why: `decision:2026-11-25-discipline-module-and-engine`). Agents use the short label, in documents and in conversation. The family may be explained to a person as "a job for …" (a job for a program, for a guardrail, and so on), but that phrase is never part of a label.

## The Questions

One use of a skill is classified by these questions, in order; the first that decides, decides:

| # | Question | If yes |
| --- | --- | --- |
| 1 | Can a program produce the whole output from fixed inputs, with no judgment? A check a program can make counts | **Program** |
| 2 | Does it make nothing new and only return pass, fail or findings on someone else's result? If the role that ratifies the reviewed result accepts the verdict: **guardrail**; if a different named role must sign: **separate signer** | **Guardrail** or **separate signer** |
| 3 | Does it change something outside the group's repositories, or hold the access to? | Go to 5 |
| 4 | Does it end in a thing with its own identifier and version, made binding in its own right by a role, required by other work, and neither a working paper nor a record of an act? | Go to 5; if not, **result's maker** (done in place, under a standard module once a second engine needs it) |
| 5 | Is it the same as an existing discipline: same ratifying role, within what its agents may do? | **Existing engine**; otherwise **new engine** (until one exists, a person supplies the result) |

## The Outcomes

| Value | Label | Meaning |
| --- | --- | --- |
| `program` | program | A program produces the whole output from fixed inputs, with no judgment (question 1) |
| `guardrail` | guardrail | Makes nothing new; returns pass, fail or findings on someone else's result, and the role that ratifies that result accepts the verdict (question 2) |
| `separate-signer` | separate signer | Makes nothing new; returns a verdict on someone else's result that a different named role must sign (question 2) |
| `results-maker` | result's maker | Done in place by whoever makes the result it serves; under a standard module once a second engine needs it (question 4) |
| `existing-engine` | existing engine | A result in its own right, in a discipline an engine already covers (question 5) |
| `new-engine` | new engine | A result in its own right in a discipline no engine covers; until one exists, a person supplies the result (question 5) |
