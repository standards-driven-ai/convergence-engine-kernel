---
registry_uuid: 724d21f5-d09e-4033-a985-b8a2205b1e4e
registry_slug: pattern-types
title: "Pattern Types"
record_schema_version: 1
standing: draft
---

# Pattern Types

The kinds of shape a pattern states: a pattern's `pattern_type`, which also names the directory it sits in (`patterns/{pattern_type}/`). These are the types that hold in every discipline, including three every engine needs whatever its discipline: questions put to a person, a way of carrying out work that is applied as needed, and the layout of the files a project holds; where two types could both seem to fit, each row's membership test decides (`guideline:writing-records` § Choosing a Record's Kind); a standard module or an engine adds its own in its own `registries/pattern-types.md`, and a type is declared in one place only (`VOCABULARY_EXTENSION`; `guideline:record-kind-standard` § Pattern Types). Why: `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`; the boundaries between the types: `decision:2026-12-09-record-kinds-are-chosen-by-a-stated-test`.

| Value | Meaning |
| --- | --- |
| `data-shape` | The internal content of one file, record, message, payload, event or report that one party writes and another reads: its fields and structure, its format, its schema. Membership test: is the shape what one file or message holds, read on its own? Where several files sit and how they connect is a `project-layout`, which cites this type for any one file's content |
| `interface` | The signature and contract of something one party implements and another calls: a function, a hook, a command |
| `naming-format` | How the names of one kind of thing are formed: the parts of a name, their order and separators |
| `project-layout` | Which files and directories a project holds for one concern, what each holds, and how they connect: each part's path or name, the configuration, environment variables and named tasks that join them, and which parts are optional. Membership test: does the shape say where things sit in a project and what each holds, independent of any one piece of work in it? The content of any one file is a `data-shape`, cited from the layout, never restated in it |
| `question-set` | An interview: the questions put to a person to draw out information, who is asked and about what, the questions with their follow-ups, and when the asking is done. Membership test: is the shape a series of questions asked, whose answers feed records? The rules for choosing and ordering the questions are guidance, in the guideline for the asking, which cites the pattern. A procedure that asks at one of its steps cites the question set there; the two are one record only when the same change would always drive both |
| `repeatable-procedure` | The procedure to apply: the actions that carry out a piece of work, in order, applied as needed. Membership test: is the shape an ordered list of actions a reader carries out without weighing options, even where a step says to stop and raise something? Its runs are not tracked; where they must be, a `procedure` record applies it, naming it in `governed_by` |
