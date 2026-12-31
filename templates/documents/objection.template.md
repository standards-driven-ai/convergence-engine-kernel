---
objection_uuid: $objection_uuid
objection_slug: $objection_slug
title: $title_yaml
document_schema_version: 6
scope: $scope
raised_on: $raised_on
objects_to: $objects_to
written_by: $written_by
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# raised: {member_uuid: <the raiser's member_uuid>, stated_at: YYYY-MM-DDTHH:MM:SSZ}   where an agent records it for a member: who raised it and when they stated it; written by `task document -- new objection --raised-by … --stated-at …`
# urgent: true   it reaches whoever may resolve it now; left out, it waits in the queue those members read
# ratified: {member_uuid: <the raiser's member_uuid>, capability: raise-objection, ratified_on: YYYY-MM-DD, stated_at: YYYY-MM-DDTHH:MM:SSZ}   the raiser's mark, written by `task document -- ratify`; without it, a draft
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   Decisions cited without changing them
---

# $title

## Objection

{What in the document objected to should be looked at again, and why.}

## Requested Outcome

{What the raiser asks for: a change, a reversal, a new Decision.}
