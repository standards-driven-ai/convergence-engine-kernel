---
pattern_uuid: 31b1eafb-17a1-4f48-9445-67ebcfcb7ab0
pattern_slug: relationship-field-names
title: "A Relationship Field's Name"
document_schema_version: 5
scope: {scope_kind: repository-wide}
standing: active
pattern_type: data-shape
governed_by:
  - {document_kind: decision, document_uuid: b650260b-f840-42f7-b564-26a30f73d99c, document_title: "A document cites another in a field named for the cited kind, and no field holds a relationship generically"}
---

# A Relationship Field's Name

## Applies To

The name of a `reference` or `references` field a document kind declares, in the kernel's `document-kinds.yaml`, an engine's or a workspace's own, or a standard module's: the field through which a document states one relationship with other documents (`artifact-types/registry.md` § The Document Header, rule 11). The kind's declarer writes it; lint reads it (`RELATIONSHIP_FIELD_NAME`), and so does every writer of the kind's documents, who meets it in the kind's template. How to choose which relationships a kind declares: `guideline:document-kind-standard` § What Every Kind Meets, 7.

## Shape

A relationship field's name has two parts, joined by `_`, in lowercase words joined by underscores:

| Part | Holds | Always present |
| --- | --- | --- |
| Verb phrase | What the holding document does to the documents it names, read from the holding document: `cites`, `serves`, `realizes`, `reads`, `writes`, `relies_on` | Yes, one word or more |
| Kind | The one kind the field points to, the kind's own name: in the plural for a `references` field, as it is for a `reference` field | Yes |

- **The field names that one kind in `reference_kinds`.** A field that may hold several kinds, or any kind, has no kind to be named for, so it takes no new name.
- **The plural is the English plural of the kind name's last word**: an irregular form where English has one (`acceptance_criterion` → `cites_acceptance_criteria`, `analysis` → `analyses`), else `-y` after a consonant becomes `-ies` (`cites_registries`), a word ending `s`, `x`, `z`, `ch` or `sh` takes `-es`, and every other takes `-s` (`cites_decisions`, `cites_backlog_items`). A kind whose plural English gives otherwise states it in its declaration's `plural` key, which wins.
- **`cites` is the verb of a plain citation**: `cites_{plural of the cited kind}`. When a kind takes it rather than a verb of its own: `guideline:document-kind-standard` § What Every Kind Meets, 7.
- **Names kept from before the form**, on any kind, never renamed: `registry:kept-relationship-field-names`.
- **Never a generic name**: `related_records`, `references`, `links`, or any name that does not say what the relationship is.

## Example

```yaml
fields:
  cites_decisions: {type: references, reference_kinds: [decision]}
  serves_screens: {type: references, reference_kinds: [screen]}
  realizes_use_cases: {type: references, reference_kinds: [use_case]}
  answers_question: {type: reference, reference_kinds: [question]}
```

## Conformance Question

> Does the field name the one kind it points to in `reference_kinds`, and is its name a verb phrase followed by that kind's name (plural for `references`), or one of the names kept from before the form?
