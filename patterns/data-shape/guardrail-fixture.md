---
pattern_uuid: 501f467c-f041-4eaf-ab51-613eb7bf13c2
pattern_slug: guardrail-fixture
title: "A Guardrail Fixture"
document_schema_version: 5
scope: {scope_kind: repository-wide}
standing: active
pattern_type: data-shape
---

# A Guardrail Fixture

## Applies To

A change whose right answer is known, kept to test a guardrail: its reviewer, or its hybrid guardrail, is run on the change and scored against the answer. How fixtures are run and scored: `guideline:review-battery` § Testing a Guardrail. Why: `decision:2026-11-27-the-review-battery-is-a-kernel-tool`.

## Shape

One directory per fixture, at `tests/fixtures/guardrails/{guardrail-slug}/{fixture-slug}/`, holding exactly three files:

| File | Holds |
| --- | --- |
| `description.md` | What was asked: the description the change was made against, as a pull request would state it |
| `change.diff` | The change, as a unified diff |
| `expected.yaml` | `expects_finding: true` or `false`, and `note`: one line saying why |

A guardrail's fixture set holds cases on both sides, some expecting a finding and some not.

## Example

`tests/fixtures/guardrails/hidden-choice/fixes-typos/expected.yaml`:

```yaml
expects_finding: false
note: "fixing typos makes no choice that belongs to a person"
```

## Conformance Question

> Does this fixture directory hold exactly `description.md`, `change.diff` (a unified diff) and `expected.yaml` with `expects_finding` true or false and a one-line `note`? Answer yes or no.
