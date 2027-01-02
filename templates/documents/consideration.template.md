---
$uuid_field: $document_uuid
$slug_field: $document_slug
title: $title_yaml
document_schema_version: 3
standing: active
concerns: $concerns
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# earlier_pass: {document_kind: <this kind>, document_uuid: <…>, document_title: "<…>"}   the pass this one follows; the pass number is counted from it
# prior_work: [{document_kind: <…>, document_uuid: <…>, document_title: "<…>"}]   earlier work, in another consideration or a document, this pass starts from
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   Decisions it informs, such as the Decision it led to
$relations---

# $title

## Question

{The question this pass answers, in one or two sentences. Every file in this folder belongs to it; the findings live in those files, not here.}
