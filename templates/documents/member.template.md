---
member_uuid: $member_uuid
member_slug: $member_slug
title: $title_yaml
document_schema_version: 3
member_status: active
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# left_on: YYYY-MM-DD   with member_status: left, the day the member left; every grant they hold, and every grant beneath one of theirs, holds for no mark from that day
# signing_keys: ["ssh-ed25519 AAAA…", "ssh-ed25519 AAAA…"]   the member's public SSH keys, a backup among them, made for signing statements alone and registered on no host account; a key added counts from the next request
# cites_grants: [{document_kind: grant, document_uuid: <…>, document_title: "<…>"}]   grants cited without changing them
---

# $title

## Member

{One paragraph: who this member is to the group, by role and responsibility. A handle and a role only: never a name, an account or an address. The member's grants are the grant records naming this `member_uuid`.}
