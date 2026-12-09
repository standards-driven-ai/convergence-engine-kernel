---
registry_uuid: 724d21f5-d09e-4033-a985-b8a2205b1e4e
registry_slug: pattern-types
title: "Pattern Types"
record_schema_version: 1
standing: active
---

# Pattern Types

The kinds of shape a pattern states: a pattern's `pattern_type`, which also names the directory it sits in (`patterns/{pattern_type}/`). These are the types that hold in every discipline, including the two every engine needs whatever its discipline: questions put to a person, and a way of carrying out work that is applied as needed; a standard module or an engine adds its own in its own `registries/pattern-types.md`, and a type is declared in one place only (`VOCABULARY_EXTENSION`; `guideline:record-kind-standard` § Pattern Types). Why: `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`.

| Value | Meaning |
| --- | --- |
| `data-shape` | The fields and structure of data one party writes and another reads: a file, a message, a payload, an event, a report |
| `interface` | The signature and contract of something one party implements and another calls: a function, a hook, a command |
| `naming-format` | How the names of one kind of thing are formed: the parts of a name, their order and separators |
| `question-set` | Questions put to a person to draw out information: who is asked and about what, the questions with their follow-ups, and when the asking is done. The rules for choosing and ordering the questions are guidance, in the guideline for the asking, which cites the pattern |
| `repeatable-procedure` | A repeatable way of carrying out a piece of work, applied as needed, whose runs are not tracked. Steps a program tracks, with a record of each run, are a `procedure` instead |
