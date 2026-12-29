---
registry_uuid: 06dcfea7-20e0-40d3-854f-83bf358389a2
registry_slug: change-effects
title: "Change Effects"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, record_title: "A Change names the records it covers, what asked for it and the engine that recorded it, and its sign-off is read from the tree that merged it"}
  - {record_kind: decision, record_uuid: 875fee2e-6f2e-4302-8d8d-edeb83fe8f24, record_title: "A migration that changes a record makes a version of it, and the tools show what a Change did to a record and a part's last ratified text"}
---

# Change Effects

What a Change did to each record it covers, the `effect` of each `covers_records` entry (`artifact-types/registry.md` § Change). `altered` and `migrated` raise the record's number, and only `altered` makes a citation of it out of date (`guideline:versioning` § A Record's Number); why: `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it`, `decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text`.

| Value | Meaning |
| --- | --- |
| `added` | The Change's commits add the record |
| `altered` | Its intent changed: an implementing agent would build something different |
| `corrected` | It changed, and an implementing agent would build nothing different |
| `superseded` | Another record takes its place, and it stays for its history |
| `retired` | The Change's commits remove it from use |
| `migrated` | A kernel migration (`engine-migrate`) moved it to a new shape mechanically: a new version, but no citation out of date |
