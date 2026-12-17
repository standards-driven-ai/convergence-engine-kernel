---
$uuid_field: $record_uuid
$slug_field: $record_slug
title: $title_yaml
record_schema_version: 2
standing: active
concerns: $concerns
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# earlier_pass: {record_kind: <this kind>, record_uuid: <…>, record_title: "<…>"}   the pass this one follows; the pass number is counted from it
# prior_work: [{record_kind: <…>, record_uuid: <…>, record_title: "<…>"}]   earlier work, in another consideration or a record, this pass starts from
# cites_decisions: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   Decisions it informs, such as the Decision it led to
$relations---

# $title

## Question

{The question this pass answers, in one or two sentences. Every file in this folder belongs to it; the findings live in those files, not here.}
