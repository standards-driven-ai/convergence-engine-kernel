---
decision_uuid: df0731d6-9815-4fff-81a7-3670e888ae7b
decision_slug: 2026-12-28-only-an-omitted-narrowing-key-holds-everywhere
title: "Only a narrowing key left out holds everywhere; an empty one is refused"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [change-control, vocabulary]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability", part: "an omitted or empty narrowing key means everywhere"}
cites_decisions:
  - {document_kind: decision, document_uuid: 21ae2058-2913-4cf6-af43-bb775503f00b, document_title: "A document leaves out fields that hold nothing"}
---

# Only a narrowing key left out holds everywhere; an empty one is refused

## Challenge Statement

`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` § Decision, Narrowing a grant, let a key that narrows where a grant holds be omitted or empty, either form meaning everywhere in the grant's domain. The keys now sit under each statement's `within` (`guideline:members-and-grants` § Grants, 2), and the reading was carried there: `within: {concerns: []}` held everywhere, as `within` without `concerns` did. So two texts said one thing, and the empty one read as its opposite: a list naming no concern reads as covering none, yet it covered every concern. A grant is the proof of who may sign what, so a misread one widens authority silently.

`decision:2026-12-19-a-document-leaves-out-fields-that-hold-nothing` made a document leave out a header field that holds nothing, and said that the keys inside a grant's `within` were outside its reach, leaving whether only the omitted form should remain there as a separate question. This Decision answers it.

## Decision

1. **Only a narrowing key left out holds everywhere** in the grant's domain. A key present lists at least one value and narrows.
2. **An empty key, and an empty `within`, are refused** where the grant is written (`GRANT_STATEMENTS`), naming the form to write instead: leave the key, or `within`, out. If an empty key is ever read past that check, it covers nothing, so the check fails closed.
3. **The step `grants-leave-out-empty-narrowing` removes empty keys,** and a `within` left empty, from each grant's statements when a repository moves its kernel pin. It changes no meaning under the rule it replaces, so a grant keeps its schema version (`guideline:shapes-and-migrations` § Changing a Shape, 5). An empty key written as a block mapping is corrected by hand, where `GRANT_STATEMENTS` names it.
4. **This revises** the part of `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` § Decision that let an empty key mean everywhere; the rest of that ruling stands.

The rule a session follows is `guideline:members-and-grants` § Grants, 2.

## Rationale

One meaning, one form: a grant states its narrowing only by naming values, and states "everywhere" only by saying nothing. That matches the rule for every document header, where a field that holds nothing is left out, and it removes the one text that read as the opposite of what it did. Refusing the empty form, rather than reading it as "nowhere", keeps the grant author's intent visible: an empty list is a mistake to correct, not a narrowing to obey. The migration needs no judgement, since under the old rule the empty key and the omitted key meant the same, so removing it changes no grant's reach.

**When to revisit:** a narrowing that genuinely needs to say "none of these", which would be a deny statement or a key of its own, never an empty list.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `GRANT_STATEMENTS` refuses `within: {}` and any empty `within` key; the grant chain treats an empty key, if read, as covering nothing.
- `engine-migrate` gains `grants-leave-out-empty-narrowing`; the members-and-grants workspace and every workspace holding grants run it at their next pin move.
- `guideline:members-and-grants` § Grants, 2, states the rule.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
