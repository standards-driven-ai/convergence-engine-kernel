---
ask_uuid: $ask_uuid
ask_slug: $ask_slug
title: $title_yaml
document_schema_version: 2
scope: $scope
asked_at: $asked_at
written_by: $written_by
asked_member_uuid: $asked_member_uuid
gap_kind: $gap_kind
losses_if_wrong: $losses_if_wrong
agent_view: $agent_view
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# shown_commit: <full commit hash>   the commit the member is shown with the ask
# answered: {member_uuid: <the member's member_uuid>, answer: <a value of registry:ask-answers>, stated_at: YYYY-MM-DDTHH:MM:SSZ}   the member's answer, written by `task document -- answer-ask`; never the member's words
# cites_assumptions: [{document_kind: assumption, document_uuid: <…>, document_title: "<…>"}]   the Assumptions the ask is about
---

# $title

## Ask

{The ask as the agent put it, in its own words, in order: what would be different for people; who chose what is there now; why the change is proposed; what it risks in each loss found relevant; what the agent recommends and why; how it is undone; the choices; what waits. Never the member's words.}
