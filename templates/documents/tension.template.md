---
tension_uuid: $tension_uuid
tension_slug: $tension_slug
title: $title_yaml
document_schema_version: 4
scope: $scope
standing: active
principles:
$principle_lines
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# posture_slug: <the posture whose state decides which principle leads; a value of the postures registry that a product's posture document names; leave it out when no posture decides it>
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   the exceptions or Decisions that settled it
---

# $title

## Tension

{How following one principle can require breaking the other, with the case that showed it.}

## Which Leads

{Which principle leads under each state of the posture it turns on; or, with no posture yet, that it is unsettled until a Decision in the selecting repository settles it.}
