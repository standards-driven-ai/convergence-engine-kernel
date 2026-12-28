---
decision_uuid: 9ebdf23f-a631-44a4-bcfc-675d342788bf
decision_slug: 2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement
title: "A member named as the one who acted counts only under that member's signed statement"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [change-control, decision-records]
extends:
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
cites_decisions:
  - {record_kind: decision, record_uuid: 761cbdd8-aad2-412d-8ef5-abecec1c423a, record_title: "A record names what made it: an agent definition at a version and the model, or a member"}
---

# A member named as the one who acted counts only under that member's signed statement

## Challenge Statement

`decision:2026-12-22-a-record-names-what-made-it` lets a record name the member who made it, `recorded_by: {engine_uuid, member_uuid}`, from `--member-uuid`. Anyone who can write the file can write any member's UUID there, so the field alone proves nothing: a record could be passed off as a member's own. A `ratified` mark has the same weakness and is guarded by the member's signed statement (`guideline:members-and-grants` § Signed Statements); a field that names a member as the one who did or supplied something had no such guard. The standards repository's use case is adopting the same kind of field, `supplied_by_member_uuid`, at its next pin move, and other repositories' kinds will declare more. The rulings for this were given as points in the maintainer's request (MEM-1).

## Decision

1. **A field naming a member as the one who did or supplied something counts only when that member's signed statement covers the record.** Where members and grants govern, `engine-review gate` refuses a request in which such a field is new, changed or removed unless a statement signed by the member it names now covers the record, and, when it named another member before or the field is removed, a statement of the member it named before as well. A record edited while the field names the same member needs no statement for it. `engine-record sign-statement` covers these records with the marks; the statement itself, its signature and its checks are those a mark already has.
2. **A kind declares such a field** with `attested_by_named_member: true` on the field in its `record-kinds.yaml`: a uuid field ending `_by_member_uuid` (`artifact-types/registry.md` § The Record Header, rule 10), or a structure field naming the member under `member_uuid`. Any other field, or any other value, is refused (`EXTENSION_DECLARATION`). A standard module or an engine declares it the same way, so the standards repository's `supplied_by_member_uuid` adopts it by adding the key.
3. **The kernel declares it on `recorded_by`** of the Assumption, the Change, the objection and the backlog item; its member form names the member who made the record, and its agent form names no member, so it needs no statement. The sweep found no other kernel field of this sort: a `ratified` mark already counts only under its member's statement; `answer_owned_by_member_uuid` names whom an Assumption's answer belongs to, not who acted, and an Assumption is made because that member was not asked; a member's and a grant's `member_uuid` say whom the record is about; and the members a Decision's Authors and Contributors name are in its text, which its mark's statement covers.
4. **In an official repository the gate does not apply**, as for marks (`guideline:members-and-grants` § Where Members and Grants Are Read, 1): GitHub permissions and signed commits govern there for now.

The rules a session follows are in `guideline:members-and-grants` § Signed Statements and `artifact-types/registry.md` § What Made a Record.

## Rationale

The question a reader asks of a member's name in a record is whether that member stands behind it, and the kernel already has one answer to that question: a statement the member signed over the record's exact bytes, checked before the merge. Reusing it keeps one mechanism, one set of keys and one gate for every claim a record makes about a member, so a forged authorship fails where a forged signature fails. Declaring the field in the kind, rather than reading every field ending `_by_member_uuid`, lets a kind say which of its member fields name an actor, since a name such as `answer_owned_by_member_uuid` follows the rule for actor fields yet names someone who did not act. Asking only when the field changes matches what the member attests: that they did or supplied the thing named, not every later edit to a living record, which its own Changes account for.

**When to revisit:** if a kind needs a member field nested deeper than a structure's `member_uuid`; if official repositories come under members and grants; or if a member field needs the member's statement on every edit, not only when it changes.

## Options Considered

### A declaration key, checked by the existing statement gate (chosen)

`attested_by_named_member: true` on the field; the statement coverage that marks use adds a requirement when the field changes.

**Advantages**

- One signing mechanism and one gate for marks and member fields; nothing new for a member to learn or a key to hold.
- Any repository's kind adopts it by declaration, with no kernel change.
- A field that names a member who did not act stays outside it.

**Disadvantages**

- Guards only where members and grants govern; in an official repository a member field is trusted as GitHub's permissions allow.
- A kind that forgets the key leaves its field unguarded; lint cannot tell an actor field from any other.

### Treat every field ending `_by_member_uuid` as attested

**Advantages**

- No declaration to forget.

**Disadvantages**

- Catches `answer_owned_by_member_uuid`, which would make every Assumption need the signature of the member who was not asked, the opposite of what an Assumption is.
- Leaves structure fields such as `recorded_by` out, or needs a second rule for them.

### A signature in the field itself

The field carries its own signature over the record.

**Advantages**

- Checkable without the statements directory.

**Disadvantages**

- A second signing mechanism beside statements, with its own keys, namespace and replay rules.
- A signature inside the bytes it signs cannot cover them.

## Consequences

- `record-kinds.yaml` declares `attested_by_named_member` on the four `recorded_by` fields; no record changes shape, so no migration step is needed.
- In a workspace, a member who makes a record with `--member-uuid` signs a statement for it in the same request, as for a mark; a request that names a member without one is refused at the merge.
- The standards repository's use case declares the key on `supplied_by_member_uuid` at its pin move.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
