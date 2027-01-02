---
attestation_uuid: $attestation_uuid
attestation_slug: $attestation_slug
title: $title_yaml
document_schema_version: 2
scope: $scope
attested_on: $attested_on
attested_by_member_uuid: $attested_by_member_uuid
states_written_by: $states_written_by
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# states_written_by: a list of groups, each {applies_to: [<document UUIDs>] | remaining, written_by: {agent_definition: {document_kind: agent_definition, document_uuid: <…>, document_title: "<…>", version: v<n>}, model: <a known model>, harness: claude-code|opencode, effort: <a level>|not-known}}   the agent form the documents each group applies to take; `remaining` (one group at most) is every document no other group lists
# ratified: {member_uuid: <the attesting member_uuid>, capability: attest-facts, ratified_on: YYYY-MM-DD, stated_at: "YYYY-MM-DDTHH:MM:SSZ"}   the member's mark, written by `task document -- ratify`; without it, pending
---

# $title

## Statement

{What the member states, as plain facts: which documents it covers and what made them. Documents citing it in `written_by.attested_in` stand on it.}
