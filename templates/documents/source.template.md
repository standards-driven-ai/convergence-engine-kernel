---
source_uuid: $source_uuid
source_slug: $source_slug
title: $title_yaml
document_schema_version: 2
scope: $scope
repository: $repository
source_form: $source_form
source: $source_yaml
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# bears_on_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   the Decisions the source is about
# bears_on_changes: [{document_kind: change, document_uuid: <…>, document_title: "<…>"}]   the Changes the source is about
# bears_on_backlog_items: [{document_kind: backlog_item, document_uuid: <…>, document_title: "<…>"}]   the backlog items the source is about
# supersedes: [{document_kind: source, document_uuid: <…>, document_title: "<…>"}]   the earlier source this later reading of the same thing replaces; it is then superseded (registry:source-standings)
---

# $title

$received
