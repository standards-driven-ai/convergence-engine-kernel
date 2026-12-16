---
pattern_uuid: 31b1eafb-17a1-4f48-9445-67ebcfcb7ab0
pattern_slug: relationship-field-names
title: "A Relationship Field's Name"
record_schema_version: 3
scope: repository
standing: draft
pattern_type: data-shape
governed_by:
  - {record_kind: decision, record_uuid: b650260b-f840-42f7-b564-26a30f73d99c, record_title: "A record cites another in a field named for the cited kind, and no field holds a relationship generically"}
related_paths: [src/convergence_engine_kernel/relationship_fields.py]
---

# A Relationship Field's Name

## Applies To

The name of a `reference` or `references` field a record kind declares, in the kernel's `record-kinds.yaml`, an engine's or a workspace's own, or a standard module's: the field through which a record states one relationship with other records (`artifact-types/registry.md` § The Record Header, rule 11). The kind's declarer writes it; lint reads it (`RELATIONSHIP_FIELD_NAME`), and so does every writer of the kind's records, who meets it in the kind's template. How to choose which relationships a kind declares: `guideline:record-kind-standard` § What Every Kind Meets, 7.

## Shape

A relationship field's name has two parts, joined by `_`, in lowercase words joined by underscores:

| Part | Holds | Always present |
| --- | --- | --- |
| Verb phrase | What the holding record does to the records it names, read from the holding record: `cites`, `serves`, `realizes`, `reads`, `writes`, `relies_on` | Yes, one word or more |
| Kind | The one kind the field points to, the kind's own name: in the plural for a `references` field, as it is for a `reference` field | Yes |

- **The field names that one kind in `reference_kinds`.** A field that may hold several kinds, or any kind, has no kind to be named for, so it takes no new name.
- **The plural is the regular English plural of the kind name's last word**: `-y` after a consonant becomes `-ies` (`cites_registries`), a word ending `s`, `x`, `z`, `ch` or `sh` takes `-es`, and every other takes `-s` (`cites_decisions`, `cites_backlog_items`).
- **A record cites another without changing it in `cites_{plural of the cited kind}`.** That is the one field for a plain citation; a relationship with a meaning of its own takes a verb that says it.
- **Names kept from before the form**, on any kind, never renamed: `carries_forward`, `cited_sources`, `discovered_by_record`, `earlier_pass`, `enforces`, `extends`, `governed_by`, `objects_to`, `permitted_by`, `principles`, `principles_set_aside`, `prior_work`, `retires`, `revises`, `supersedes`.
- **Never a generic name**: `related_records`, `references`, `links`, or any name that does not say what the relationship is.

## Example

```yaml
fields:
  cites_decisions: {type: references, reference_kinds: [decision]}
  serves_screens: {type: references, reference_kinds: [screen]}
  realized_use_cases: {type: references, reference_kinds: [use_case]}
  answers_question: {type: reference, reference_kinds: [question]}
```

## Conformance Question

> Does the field name the one kind it points to in `reference_kinds`, and is its name a verb phrase followed by that kind's name (plural for `references`), or one of the names kept from before the form?
