---
waiver_uuid: $waiver_uuid
waiver_slug: $waiver_slug
title: $title_yaml
record_schema_version: 3
scope: repository
waived_on: $waived_on
$waives_line
applies_to_path: $applies_to_path_yaml
content_sha256: $content_sha256
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# waives_guardrail: {record_kind: guardrail, record_uuid: <…>, record_title: "<…>"}   or waives_lint_check: <CHECK_ID>; exactly one, written by `task record -- new waiver --check guardrail:{slug}|CHECK_ID`
# finding_fingerprint: <12 lowercase hex digits>   one finding only, computed by `task record -- new waiver --finding "<the message lint printed>"`; left out, every finding of the check at the path
# expires_on: YYYY-MM-DD   the last day it holds, in UTC; reported once passed, never read by lint
# ratified: {member_uuid: <the member's member_uuid>, capability: waive-check, ratified_on: YYYY-MM-DD, stated_at: YYYY-MM-DDTHH:MM:SSZ}   the member's mark, written by `task record -- ratify`; a waiver applies only once marked
# cites_changes: [{record_kind: change, record_uuid: <…>, record_title: "<…>"}]   Changes cited without changing them
---

# $title

## Finding

{The finding waived, as lint or the guardrail reported it.}

## Reason

{Why it is right to let this finding pass, and what would make the waiver wrong.}
