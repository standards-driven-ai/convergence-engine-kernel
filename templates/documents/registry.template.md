---
registry_uuid: $registry_uuid
registry_slug: $registry_slug
title: $title_yaml
document_schema_version: 2
standing: active
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# governed_by: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   what governs this registry alone, never its kind's governed_by
---

# $title

{One sentence: what this vocabulary or index holds, and who uses it. A vocabulary is a standard, so the sentence cites the Decision that backs it as `decision:{slug}` (STANDARD_BACKED); an index needs none.}

| Value | Meaning |
| --- | --- |
| `{value}` | {meaning} |
