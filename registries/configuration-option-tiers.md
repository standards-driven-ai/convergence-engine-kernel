---
registry_uuid: 9cac8875-5d5c-49d0-8409-70b5b5c51379
registry_slug: configuration-option-tiers
title: "Configuration Option Tiers"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: c0c5bbfc-f2ed-46b0-9733-90c7ba97c59c, record_title: "Most configuration options are advanced: findable, not presented"}
---

# Configuration Option Tiers

The tier of every setting, which decides how setup presents it: a setting's tier is its `tier` among its facts in `registry:configuration-keys`, with the value a key that gives none takes in `pattern:configuration-directory` § A key's facts (`guideline:configuration` § Presented or Advanced; `decision:2026-11-24-most-configuration-options-are-advanced`).

| Value | Meaning |
| --- | --- |
| `set-at-initialization` | Setup asks the member to choose it when the group workspace is set up |
| `other` | A default applies; setup points to where it can be reviewed and changed, and may walk the member through it on request |
| `advanced` | Listed as available, for the few who need it; setup never presents it |
