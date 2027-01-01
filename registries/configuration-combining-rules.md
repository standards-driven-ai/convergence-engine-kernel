---
registry_uuid: 6f54a599-8ce2-4ec9-a17a-f7ea04436c30
registry_slug: configuration-combining-rules
title: "Configuration Combining Rules"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
---

# Configuration Combining Rules

How a layer's value for a setting combines with the value beneath it: a key's `combines` among its facts in `registry:configuration-keys`, with the value a key that gives none takes in `pattern:configuration-directory` § A key's facts (why: `decision:2026-12-19-every-configuration-key-is-read-through-one-layered-resolver-from-one-configuration-directory`).

| Value | Meaning |
| --- | --- |
| `replaces` | A higher layer's value replaces a lower one's; a mapping is merged child by child, and a child set to null is removed |
| `adds` | A list: each layer adds its entries to those beneath, and only the group takes one out, with `removes`, for its own workspaces |
