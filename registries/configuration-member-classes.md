---
registry_uuid: 775e18cc-245a-45bc-9560-2cd1f18c891d
registry_slug: configuration-member-classes
title: "Configuration Member Classes"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
  - {record_kind: decision, record_uuid: 8a5608f6-980c-4278-941b-43c0af264442, record_title: "A member's own value counts by the key's class: never, always, when the group allows, or only to turn it on"}
---

# Configuration Member Classes

Whether a member's own value for a setting counts: a key's `member_values` among its facts in `registry:configuration-keys`, with the value a key that gives none takes in `pattern:configuration-directory` § A key's facts (`guideline:configuration` § A Member's Own Value; why: `decision:2026-12-19-a-members-own-value-counts-by-the-keys-class`).

| Value | Meaning |
| --- | --- |
| `never` | A member's own value is refused; the group's value, or a repository's, applies |
| `always` | A personal setting: the group's value is the member's default, and the member's own wins |
| `when-group-allows` | The member's own value wins only when the group's value carries `member_settings_take_precedence: true` |
| `turn-on-only` | A switch a member turns on for themselves; their `false` never turns off a `true` set beneath it |
