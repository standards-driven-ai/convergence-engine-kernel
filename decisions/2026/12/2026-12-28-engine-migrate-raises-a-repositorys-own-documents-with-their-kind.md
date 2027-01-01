---
decision_uuid: 78bdf12f-930e-4a9e-9b5d-bca2bf6ea734
decision_slug: 2026-12-28-engine-migrate-raises-a-repositorys-own-documents-with-their-kind
title: "engine-migrate raises the documents of a repository's own kinds to their kind's version"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [change-control, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, document_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates"}
---

# engine-migrate raises the documents of a repository's own kinds to their kind's version

## Challenge Statement

A repository that declares document kinds of its own (an engine, the standards repository, a workspace) raises each kind's `document_schema_version` in its declaration and its template when the kind's shape rises, for instance when a kernel shape change reaches it at a pin move. The kernel's migration steps raise only the kernel's kinds, since they cannot tell which documents of another repository's kind are in its new shape. So the documents of a repository's own kinds kept the version they were written to, lint warned that each was behind (`DOCUMENT_SCHEMA_BEHIND`) and named `engine-migrate`, and `engine-migrate` did nothing for them: the warning stayed until each document was raised by hand.

## Decision

1. **`engine-migrate` raises a repository's own documents when their kind's shape rises.** As the last step of its chain it raises each document of a kind the repository declares in its own `document-kinds.yaml` to the version that declaration states, once every kernel step has run.
2. **Only a document in the kind's shape rises.** A shape is told from its keys alone, so a document rises when its header holds every field the kind requires, none the kind does not declare, and one field of each group the kind requires one of. A document not in that shape is refused, naming what it lacks or holds beyond the shape; the repository brings it to the shape, then migrates again.
3. **`engine-migrate --check` lists each such document** as still to migrate.

The rule a session follows is `guideline:shapes-and-migrations` § Changing a Shape, rule 6, and § Migrating, rule 6.

## Rationale

The repository that raised its kind has already stated what the new version holds, in its declaration; what is left is to record, on each document, that it is written to that version. Since a key never changes type or meaning under its name once released, a document holding exactly the keys the new version allows is in that version's shape, and the step can say so without knowing why the kind rose. Checking the keys keeps the stated version honest: a document that does not fit is refused rather than given a version whose shape it lacks, the same way the scope step refuses a value it cannot resolve.

**When to revisit:** a repository's kind changing a key's type or meaning under its name before release, which keys alone would not show; or a repository needing to rewrite its own documents' content as its kind rises, which would call for steps it declares itself.

## Options Considered

### Raise a document that fits its kind's shape, and refuse one that does not (chosen)

`engine-migrate` reads the repository's own declaration, and raises each document behind its kind once its header's keys fit the kind's current version.

**Advantages**

- The warning `DOCUMENT_SCHEMA_BEHIND` names a command that clears it, for the repository's own kinds as for the kernel's.
- A document's stated version never claims a shape the document lacks: a misfit is named, not raised.
- No step format outside the kernel is needed: the declaration the repository already keeps is enough.

**Disadvantages**

- A change of a key's type under its name, allowed before release, is not seen by a check of keys alone; the repository must correct such documents before migrating.

### Raise every document behind its kind, whatever it holds

**Advantages**

- The simplest step: no reading of the document's fields.

**Disadvantages**

- A document not yet brought to the new shape would state a version it is not written to, and lint would judge it against the wrong shape.

### Let each repository declare migration steps for its own kinds

**Advantages**

- Could rewrite content as well as raise the version.

**Disadvantages**

- Needs a format for steps declared outside the kernel and a way to run them safely; nothing yet needs more than the version raised.

## Consequences

- A repository moving its kernel pin raises its own kinds in its declaration and templates, then runs `engine-migrate`, which raises their documents in the same pull request; the Change covers each as `migrated`.
- Only the repository's root declaration is read; a project's own declaration is not yet.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
