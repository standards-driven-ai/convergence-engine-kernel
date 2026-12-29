---
decision_uuid: 78bdf12f-930e-4a9e-9b5d-bca2bf6ea734
decision_slug: 2026-12-28-engine-migrate-raises-a-repositorys-own-records-with-their-kind
title: "engine-migrate raises the records of a repository's own kinds to their kind's version"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [change-control, vocabulary]
cites_decisions:
  - {record_kind: decision, record_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, record_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
---

# engine-migrate raises the records of a repository's own kinds to their kind's version

## Challenge Statement

A repository that declares record kinds of its own (an engine, the standards repository, a workspace) raises each kind's `record_schema_version` in its declaration and its template when the kind's shape rises, for instance when a kernel shape change reaches it at a pin move. The kernel's migration steps raise only the kernel's kinds, since they cannot tell which records of another repository's kind are in its new shape. So the records of a repository's own kinds kept the version they were written to, lint warned that each was behind (`RECORD_SCHEMA_BEHIND`) and named `engine-migrate`, and `engine-migrate` did nothing for them: the warning stayed until each record was raised by hand.

## Decision

1. **`engine-migrate` raises a repository's own records when their kind's shape rises.** As the last step of its chain it raises each record of a kind the repository declares in its own `record-kinds.yaml` to the version that declaration states, once every kernel step has run.
2. **Only a record in the kind's shape rises.** A shape is told from its keys alone, so a record rises when its header holds every field the kind requires, none the kind does not declare, and one field of each group the kind requires one of. A record not in that shape is refused, naming what it lacks or holds beyond the shape; the repository brings it to the shape, then migrates again.
3. **`engine-migrate --check` lists each such record** as still to migrate.

The rule a session follows is `guideline:shapes-and-migrations` § Changing a Shape, rule 6, and § Migrating, rule 6.

## Rationale

The repository that raised its kind has already stated what the new version holds, in its declaration; what is left is to record, on each record, that it is written to that version. Since a key never changes type or meaning under its name once released, a record holding exactly the keys the new version allows is in that version's shape, and the step can say so without knowing why the kind rose. Checking the keys keeps the stated version honest: a record that does not fit is refused rather than given a version whose shape it lacks, the same way the scope step refuses a value it cannot resolve.

**When to revisit:** a repository's kind changing a key's type or meaning under its name before release, which keys alone would not show; or a repository needing to rewrite its own records' content as its kind rises, which would call for steps it declares itself.

## Options Considered

### Raise a record that fits its kind's shape, and refuse one that does not (chosen)

`engine-migrate` reads the repository's own declaration, and raises each record behind its kind once its header's keys fit the kind's current version.

**Advantages**

- The warning `RECORD_SCHEMA_BEHIND` names a command that clears it, for the repository's own kinds as for the kernel's.
- A record's stated version never claims a shape the record lacks: a misfit is named, not raised.
- No step format outside the kernel is needed: the declaration the repository already keeps is enough.

**Disadvantages**

- A change of a key's type under its name, allowed before release, is not seen by a check of keys alone; the repository must correct such records before migrating.

### Raise every record behind its kind, whatever it holds

**Advantages**

- The simplest step: no reading of the record's fields.

**Disadvantages**

- A record not yet brought to the new shape would state a version it is not written to, and lint would judge it against the wrong shape.

### Let each repository declare migration steps for its own kinds

**Advantages**

- Could rewrite content as well as raise the version.

**Disadvantages**

- Needs a format for steps declared outside the kernel and a way to run them safely; nothing yet needs more than the version raised.

## Consequences

- A repository moving its kernel pin raises its own kinds in its declaration and templates, then runs `engine-migrate`, which raises their records in the same pull request; the Change covers each as `migrated`.
- Only the repository's root declaration is read; a project's own declaration is not yet.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
