---
registry_uuid: 538f5f2e-7703-4402-b56c-6b54c567fbf6
registry_slug: loss-kinds
title: "Loss Kinds"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: d32bf388-83f1-419a-b777-612071c43cf5, document_title: "A live Assumption is locked, and overturning it is asked"}
---

# Loss Kinds

The losses an agent judges a wrong fill could expose someone to, written on every Assumption and every ask in `losses_if_wrong`, both ways: the losses it found, or `none` alone when it considered all six and found none (`artifact-types/registry.md` § Assumption, Objection and Waiver; `guideline:assumptions-objections-and-waivers` § Assumptions). A fill that names any loss is never recorded and passed; it is asked (`decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`).

| Value | Meaning |
| --- | --- |
| `security` | While wrong, the fill weakens what keeps people or systems safe from attack or misuse, such as how long a sign-in code lasts |
| `privacy` | While wrong, the fill exposes something about a person that they did not choose to share |
| `money` | While wrong, the fill costs someone money, or changes what they pay or are paid |
| `data` | While wrong, the fill can lose, corrupt or wrongly keep data |
| `legal-duty` | While wrong, the fill can break a legal duty someone has to keep |
| `safety` | While wrong, the fill can put someone's health or physical safety at risk |
| `none` | The agent considered all six and found none; written alone |
