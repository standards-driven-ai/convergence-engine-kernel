---
attestation_uuid: $attestation_uuid
attestation_slug: $attestation_slug
title: $title_yaml
record_schema_version: 1
scope: $scope
attested_on: $attested_on
attested_by_member_uuid: $attested_by_member_uuid
states_recorded_by: $states_recorded_by
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# states_recorded_by: a list of groups, each {applies_to: [<record UUIDs>] | remaining, recorded_by: {agent_definition: {record_kind: agent_definition, record_uuid: <…>, record_title: "<…>", version: v<n>}, model: <a known model>, harness: claude-code|opencode, effort: <a level>|not-known}}   the agent form the records each group applies to take; `remaining` (one group at most) is every record no other group lists
# ratified: {member_uuid: <the attesting member_uuid>, capability: attest-facts, ratified_on: YYYY-MM-DD, source: "<…>"}   the member's mark, written by `task record -- ratify`; without it, pending
---

# $title

## Statement

{What the member states, as plain facts: which records it covers and what made them. Records citing it in `recorded_by.attested_in` stand on it.}
