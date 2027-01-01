---
source_uuid: $source_uuid
source_slug: $source_slug
title: $title_yaml
document_schema_version: 1
scope: $scope
source_form: $source_form
source: $source_yaml
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# source_form: a value of registry:source-forms: what was saved, never what it is about
# source: "<where the information came from: a URL or a section of a page with the time it was read, a physical item, a member's statement with its time>"
# bears_on_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   the Decisions the source is about
# bears_on_changes: [{document_kind: change, document_uuid: <…>, document_title: "<…>"}]   the Changes the source is about
# bears_on_backlog_items: [{document_kind: backlog_item, document_uuid: <…>, document_title: "<…>"}]   the backlog items the source is about
---

# $title

$received
