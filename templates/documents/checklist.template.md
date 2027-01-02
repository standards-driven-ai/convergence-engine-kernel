---
checklist_uuid: $checklist_uuid
checklist_slug: $checklist_slug
title: $title_yaml
document_schema_version: 4
scope: $scope
standing: active
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# enforces: [{document_kind: pattern, document_uuid: <…>, document_title: "<…>"}]   the standards (patterns, guidelines, registries) its items check the subject against
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   the Decisions that back it and explain why (at least one, here or cited in the text: STANDARD_BACKED)
# principles: [{document_kind: principle, document_uuid: <…>, document_title: "<…>"}]   the principles it realizes
---

# $title

## Applies To

{One paragraph: the subject the checklist is asked of (an input received, a piece of work before it is handed on, a release), the one point at which it is asked, and who asks it. A change in review is not a subject: its checks are guardrails. Questions put to a person are a `question-set` pattern; actions carried out are a `repeatable-procedure` pattern.}

## Items

{Numbered, one closed question per item, each answerable yes or no from the subject and the standard it names, in the order they are asked. Where an item checks a pattern's shape, it asks that pattern's Conformance Question rather than restating it. An item never weighs options; a choice is a guideline's.}

1. {Does the subject …? (the standard it is decided against)}

## When an Item Fails

{The fixed outcome when any answer is no: whether asking stops at the first failure or every item is asked, what is returned or recorded and to whom, naming each failed item, and what may proceed meanwhile.}
