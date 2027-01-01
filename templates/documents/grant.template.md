---
grant_uuid: $grant_uuid
grant_slug: $grant_slug
title: $title_yaml
document_schema_version: 4
member_uuid: $member_uuid
${role_line}basis: $basis
starts_on: $starts_on
statements:
$statements_yaml
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# A statement narrows where it holds with `within` (engine_uuids, standard_module_uuids, scope_kinds, concerns, result_kinds, written_by_engine_uuids); where `["*"]` stands for any value: `guideline:members-and-grants` § Grants, rule 3:
#   - {effect: allow, capabilities: [ratify-decision], within: {scope_kinds: [repository-wide], concerns: [vocabulary]}}
#   - {effect: deny, capabilities: [ratify-decision], within: {concerns: [privacy]}}   checked before every allow statement
#   - {effect: allow, capabilities: [ratify-result], within: {result_kinds: ["*"]}, conditions: [{attribute: <…>, operator: <…>, values: [<…>]}]}   covers nothing until conditions are evaluated
# expires_on: YYYY-MM-DD   the last day it holds; optional unless the domain requires expiry
# supersedes: [{document_kind: grant, document_uuid: <…>, document_title: "<…>"}]   replaces an earlier grant from this one's start
# retires: [{document_kind: grant, document_uuid: <…>, document_title: "<…>"}]   ends an earlier grant with nothing in its place (statements: [])
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   Decisions cited without changing them
# Sign it with `task document -- ratify grants/$grant_slug.md …`: the tool checks the signer's own grant and writes the mark.
---

# $title

## Grant

{What this grant lets its holder do and where, in one or two sentences a member can check against the statements above.}

## Basis

{Why the holder has it: the root of the domain (basis bootstrap, grounded in control of this repository), or the grant it was given under and the reason it was given.}
