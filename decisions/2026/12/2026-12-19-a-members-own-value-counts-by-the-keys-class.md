---
decision_uuid: 8a5608f6-980c-4278-941b-43c0af264442
decision_slug: 2026-12-19-a-members-own-value-counts-by-the-keys-class
title: "A member's own value counts by the key's class: never, always, when the group allows, or only to turn it on"
record_schema_version: 1
scope: repository
decided_on: 2026-12-19
concerns: [repository-structure, session-conduct]
decision_form: weighed
revises:
  - {record_kind: decision, record_uuid: 962d60ad-9d81-4cfe-91df-5509a8f56a91, record_title: "The group's configuration is one file in its workspace, read by one reader in a fixed order", section: Decision}
  - {record_kind: decision, record_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, record_title: "Measurement that costs tokens or time is an advanced opt-in", section: Decision}
related_records:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
  - {record_kind: guideline, record_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, record_title: "Configuration"}
---

# A member's own value counts by the key's class: never, always, when the group allows, or only to turn it on

## Challenge Statement

The group's configuration let a member's own value replace the group's for every option. So one member could change for everyone how records are written (how members are cited in a Decision), turn off a measurement the group relies on, and nothing told a member which settings were theirs to choose. The rulings recorded in the backlog item that asked for this, which this change retires (`backlog/group-and-personal-settings.md` at commit `184ad710877b5c56922c647a2f73ecdc5559a019`), settled the personal, group and delegable classes, and made every measurement switch the group's alone. `turn-on-only` for the measurement switches departs from that and is ruled here; this record brings the classes into force with the configuration directory.

## Decision

1. **Each setting has one of four member classes** (`registry:configuration-member-classes`), among its facts in `registry:configuration-keys` (`member_values`), shown by `engine-config describe`:
   - `never`: the group's value, or a repository's, applies; a member's own value is refused, not ignored. Every setting is `never` unless its facts say otherwise.
   - `always`: a personal setting, about how agents engage with one member; the group's value is that member's default and the member's own wins. Today: `initialization.ratification`.
   - `when-group-allows`: the group's value applies unless the group's own setting carries `member_settings_take_precedence: true` (default `false`); then a member's own value wins. Today: `records.decision_citation`.
   - `turn-on-only`: a switch a member may turn on for themselves; their `true` counts for them, and their `false` never turns off a `true` set beneath it, by the group or the repository. Today: every `measurement.*` switch, so a member measures their own work though the group has not chosen, and never stops a measure the group relies on.
2. **`member_settings_take_precedence` is the one sub-property for this**, written beside the value (`{value, member_settings_take_precedence}`) at the group's layer only, and only on a `when-group-allows` key.
3. **Group settings today:** `initialization.posture` and `harness.grade_fallback_order`, set by the group, its presets and the standard modules it selects, never by a member.
4. **Whose value applies to a governing key is decided by the grants**, not by a rule of its own: a member's own value for a governing key counts only for a member whose grant holds the key's capability, and the value that applies to a change is that of the member who signs it. No governing key takes a member's value today, and the facts refuse one until this is built.
5. **A layer above the member still binds it**: a repository's or a folder's value for a key that cascades applies over a member's own, and a repository that holds no personal data cites every member by `member_uuid` alone.

## Rationale

A setting that changes what others read, or what the group measures, belongs to the group; a setting about how one member is served belongs to that member. Delegation covers the case between: the group decides whether citation is a personal choice, and says so once. Refusing a member's value for a `never` key, rather than ignoring it, tells the member at once that the setting is not theirs. Reading the class from the resolver's facts keeps it in one home beside where each key may be set.

**When to revisit:** when a setting needs a member's value to count only in some repositories, or when an engine's own settings need classes the kernel checks.

## Options Considered

### Four classes in the resolver's facts (chosen)

**Advantages**

- One member cannot change for everyone how records are written or what is measured.
- A member sees which settings are theirs from `describe`.
- Delegation is one switch the group sets.

**Disadvantages**

- A member's value that counted before, for a key now `never` or not delegated, no longer counts; `engine-config get --explain` names each value passed over.

### A member's value always wins (as before)

**Advantages**

- Nothing changes for a member.

**Disadvantages**

- The problems above remain.

## Consequences

- The backlog item for group and personal settings is done, and is retired with this change.
- A member's measurement switch moves from their section of the old `group-configuration.yaml` to their own `members/{member_uuid}/measurement.yaml`, where it still turns the measure on for them alone and never off for the group.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
