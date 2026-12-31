---
assumption_uuid: $assumption_uuid
assumption_slug: $assumption_slug
title: $title_yaml
document_schema_version: 2
scope: $scope
assumed_at: $assumed_at
written_by: $written_by
gap_kind: $gap_kind
losses_if_wrong: $losses_if_wrong
$gap_in# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# answer_owned_by_member_uuid: <member_uuid>   the member who owns the answer, when known
# permitted_by: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   what lets the gap be filled without asking its owner; needed until the owner accepts it (ASSUMPTION_GATE)
# ratified: {member_uuid: <the owner's member_uuid>, capability: accept-assumption, grant: {…}, ratified_on: YYYY-MM-DD, stated_at: YYYY-MM-DDTHH:MM:SSZ}   the owner's acceptance, written by `task document -- ratify`; without it, a draft
# overturned: {member_uuid: <the member's member_uuid>, agreed: true, stated_at: YYYY-MM-DDTHH:MM:SSZ, applies_to_change: {document_kind: change, document_uuid: <…>, document_title: "<…>"}}   the member's agreed overturn and the Change that applies it, written by `task document -- overturn-assumption`
# supersedes: [{document_kind: assumption, document_uuid: <…>, document_title: "<…>"}]   the live Assumption this one replaces, filling the same gap; it ends that one once this one is accepted
# gap_in: [{document_kind: <…>, document_uuid: <…>, document_title: "<…>", section: "<heading>", version: v<n>}]   where the gap is (section or part, where one applies), written by --gap-in; required unless the owner's advanced.assumptions.gap_in_optional is on (ASSUMPTION_GAP_IN)
# cites_changes: [{document_kind: change, document_uuid: <…>, document_title: "<…>"}]   Changes cited without changing them
---

# $title

## Gap

{What the standards and the request leave unsettled, where, and who owns the answer.}

## Assumption

{How the gap was filled, stated declaratively.}

## Alternatives

{The other ways two independent agents could reasonably have filled it.}

## Why Reversible and Contained

{What undoing it would take, and what it reaches beyond the change that relies on it.}
