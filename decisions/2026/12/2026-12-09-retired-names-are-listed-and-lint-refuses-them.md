---
decision_uuid: d968e273-7645-411c-a1e4-86c8c37a5cf3
decision_slug: 2026-12-09-retired-names-are-listed-and-lint-refuses-them
title: "Retired names are listed beside the record kinds, and lint refuses them in any record for 30 days"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [vocabulary, guardrails]
extends:
  - {record_kind: decision, record_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, record_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
related_records:
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations"}
related_paths: [record-kinds.yaml]
---

# Retired names are listed beside the record kinds, and lint refuses them in any record for 30 days

## Challenge Statement

When the kernel renames a field, it renames it in its own records and adds a migration step for files in the old shape (`guideline:shapes-and-migrations`). Nothing stops the old name from coming back afterwards. A record written in another repository, or drafted from an older text, can name the old field in prose, where no reader refuses it and no migration step looks. That happened: after the kernel named the field for the principles a Decision sets aside `principles_set_aside`, the standards repository's guideline on principles still named the field by its former name, and only a reviewer noticed. Every rename the kernel makes carries the same risk in every repository that runs `engine-lint`, and so does every rename an engine or a standard module makes to its own kinds' fields and terms; an old name that returns sends a reader to a field that no longer exists.

## Decision

1. **Retired names are listed where kinds are declared**, under `retired_names`: each old name, its replacement, `retired_on`, and optionally `prose: true` (item 2). The kernel lists its own in its declaration; an engine or a standard module may list its own in its declaration too. Lint reads the kernel's list and the list of every declaration in force in the repository it checks: each selected standard module's, each standard module the repository holds, and the repository's own, so an extension's entry applies within the repositories that use it. The kernel's list starts with the four renames it has made: the set-aside principles field, the field a standard names its governing Decisions in (now `governed_by`), stance (now `posture`), and a manifest's classification by stack (now `ecosystem`).
2. **Lint refuses a retired name in any record** (`RETIRED_NAME`, blocking), as a header key at any depth or as a code span in the body, naming the replacement. A compound name, one holding `_` or `-`, cannot be an ordinary word, so it is refused in the body's plain prose too. A single word is refused in prose only when its entry says `prose: true`, which an entry states when its word is unambiguous; otherwise it is checked in header keys and code spans only. It runs in every repository that runs `engine-lint`. A ratified sealed record is not checked: it is history, frozen by its mark.
3. **A retired name is checked for 30 days from its `retired_on`, and not after**, so names that have been rooted out are not linted forever. The rules are in full in `guideline:shapes-and-migrations` § Retired Names.

## Rationale

The ruling asks for prevention, not an explanation: an old name should be caught by a program before a reviewer has to notice it. A list beside the record kinds is the one place every repository already reads from its kernel pin, so a rename recorded there reaches every engine and the standards repository with no selection and no copy. The maintainer ruled that engines and standard modules may extend the list, since nothing warrants barring them from it: each extension's kinds are declared beside the kernel's, so its renames are listed in the same place and reach exactly the repositories where its kinds are in force. Code spans and header keys are where a field name is used as a name. The maintainer ruled that prose is checked too wherever that cannot catch an ordinary word: a name joined by `_` or `-` is never one, and an entry whose single word is unambiguous opts in; any other plain word in prose is left alone, so an ordinary English word that happens to be a retired name does not fail. A ratified sealed record cannot be edited and is allowed to name what it retired, which is often the point of the record; a draft is still checked, so a new Decision cannot reintroduce an old name.

The 30-day lifetime is the maintainer's ruling: a rename is rooted out at each repository's next pin move, after which checking the name only costs time and risks flagging a later, unrelated use of the word. The kernel's lint otherwise never reads the date, so its result does not change with the clock; this check departs from that because expiry can only remove a finding, so a change that passed never starts failing.

**When to revisit:** when an old name is found returning after its 30 days (the lifetime is too short), or when a single-word retired name without `prose: true` is found returning in prose (the opt-in is too narrow).

## Options Considered

### Lists beside the record kinds, a lint check over every record, and a 30-day lifetime (chosen)

**Advantages**

- A retired name is caught by a program, in every repository that runs `engine-lint`, at the change that brings it back.
- The finding names the replacement, so fixing it needs no search.
- Each list sits with the kinds it renames, read where those kinds are: the kernel's at the kernel pin, an extension's wherever it is in force.
- Names stop being checked once they are rooted out, so the list does not grow into a permanent cost or a source of false findings.

**Disadvantages**

- A single-word retired name used in plain prose without a code span is not caught unless its entry opts in.
- A repository that moves its kernel pin more than 30 days after a rename is not checked for that name.
- One lint check reads the date, unlike the rest of lint.

### A reviewer's checklist item instead of a lint check

A guardrail asks its reviewer to look for renamed fields.

**Advantages**

- Nothing to build; a reviewer can judge prose a program cannot.

**Disadvantages**

- It depends on the reviewer knowing every rename; the incident above shows how that fails.
- It costs a model's reading on every change, where a regular expression is free.

### Keep every retired name checked forever

The same list and check, with no lifetime.

**Advantages**

- An old name is caught however late a repository moves its pin.

**Disadvantages**

- Lint checks names nobody uses any more, forever, and a later, unrelated use of the word fails.
- The maintainer ruled against it.

## Consequences

- `record-kinds.yaml` gains `retired_names`; the declaration check accepts it in any declaration, the kernel's, an engine's or a standard module's, and refuses a malformed entry, a repeated name, a name still declared as a field in the kinds in force, or `prose` on a compound name, which is always checked in prose.
- `engine-lint` gains `RETIRED_NAME`, blocking, with its tests; `lint_repository` takes the date it checks against, today's UTC date by default.
- The standards repository's records that still use a retired name are flagged when it moves its kernel pin within the name's 30 days (its classification registry and guideline still say stack).
- A future rename adds its entry in the same change (`guideline:shapes-and-migrations` § Retired Names).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
