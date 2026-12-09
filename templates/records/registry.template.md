---
registry_uuid: $registry_uuid
registry_slug: $registry_slug
title: $title_yaml
record_schema_version: 2
standing: draft
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# backed_by_decisions: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   a vocabulary's backing Decisions (STANDARD_BACKED, here or cited in its sentence); an index needs none
# governed_by: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   what governs this registry alone, never its kind's governed_by
---

# $title

{One sentence: what this vocabulary or index holds, and who uses it. A vocabulary is a standard, so it names the Decision that backs it in `backed_by_decisions` or cites it in the sentence as `decision:{slug}` (STANDARD_BACKED); an index needs none.}

| Value | Meaning |
| --- | --- |
| `{value}` | {meaning} |
