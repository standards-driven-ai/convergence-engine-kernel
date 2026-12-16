---
registry_uuid: $registry_uuid
registry_slug: $registry_slug
title: $title_yaml
record_schema_version: 1
standing: active
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# governed_by: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   what governs this registry alone, never its kind's governed_by
---

# $title

{One sentence: what this vocabulary or index holds, and who uses it. A vocabulary is a standard, so the sentence cites the Decision that backs it as `decision:{slug}` (STANDARD_BACKED); an index needs none.}

| Value | Meaning |
| --- | --- |
| `{value}` | {meaning} |
