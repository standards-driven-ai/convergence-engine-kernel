---
decision_uuid: 7ffa248f-b360-42c7-b71d-75a6f492ef03
decision_slug: 2027-01-02-each-of-the-document-tools-flags-is-named-for-the-field-it-fills
title: "Each of the document tool's flags is named for the field it fills"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [vocabulary, decision-records, sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
revises: [{document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability", section: Decision}, {document_kind: decision, document_uuid: 0bfa7e9a-f571-4c60-8047-3cd5032f21c6, document_title: "A source records its form, where its information came from, and a standing that lets it fade", section: Decision}]
---

# Each of the document tool's flags is named for the field it fills

## Challenge Statement

`engine-document` gives `--source` three meanings. `new source --source` holds where a source's information came from and fills the source's `source` field, a name that repeats its kind's. `new fact --source` holds the UUID of a source the fact was concluded from, repeated, and fills `cited_sources`. `ratify --source` holds where the member signed and fills the mark's `source`. A value right for one command is refused by another, or, for `ratify`, accepted with another meaning; `backlog:one-name-per-meaning-for-the-document-tools-source-flag` recorded it, to be settled before the kernel's first release tag, after which renaming a flag breaks every caller.

A mark records when the member gave the approval (`stated_at`), and no longer names a pull request. On 2027-01-02, no mark on the default branch of any engine repository in the organization, the kernel's and the standards repository's included, carries `source`, and 207 carry `stated_at` (`git grep` over each repository's default branch); the one `source:` the kernel holds in a `ratified:` line is an example in the text of `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`, not a mark. A member who signs apart from a session signs with `sign-statement`, whose signed statement covers the request's marks (`guideline:members-and-grants`).

## Decision

1. **Each flag of `engine-document` is named for the field it fills**, so a flag and its field have one name. A source's `source` field is named `obtained_from`, and `new source --source` becomes `--obtained-from`; each source rises to version 4 by migration. This revises § Decision of `decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing`, where the field was `source`. `new fact --source` becomes `--cites-source`, repeated, one source's UUID each.
2. **`ratify` takes no `--source`, and a mark records no `source`.** A mark is `{member_uuid, capability, ratified_on, stated_at}`, with `grant` and `covered_as` where the member signs under a grant in a workspace, and `corrected_in` after a correction; `stated_at` is when the member gave the approval, whether stated to an agent or given by running the tool, and `ratify` requires `--stated-at`. A mark that carries `source` is refused by lint (`RATIFICATION_MARK`). No record carries one, so no record is migrated. This revises § Decision of `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`, where a mark held `source` unless the approval was stated.
3. **An old flag is refused with exit 2, naming what replaced it**: `new source --source` names `--obtained-from`; `new fact --source` names `--cites-source`; `ratify --source` names `--stated-at`. The help text, the guidelines and templates that quote the commands, and the tests move in the same change.

The commands: `artifact-types/registry.md` § Source and § Fact; `guideline:members-and-grants` § Ratifying a Record.

## Rationale

The field names are settled, one excepted, so the flags follow them. This is the one-name rule a file key already follows (`guideline:shapes-and-migrations` § Changing a Shape, 1), applied to a command's flags: a reader who knows the field knows the flag, and a value meant for one command can no longer be taken by another under the same name.

The one is a source's `source`, whose name repeats its kind's and says nothing a reader of a source does not already know. `obtained_from` says what the field holds and is true of every form: a page read, a statement heard, a report received, a text the engine sent, a test it ran. `provenance` is taken (`registry:terms`, a result's history); `origin` is read as the git remote; `received_from` is untrue of a text sent, a working document or a test run.

Removal beats a rename for `ratify`. Once a mark never names a pull request, nothing the flag could hold is written anywhere: every mark in every repository records `stated_at`. A signed approval already has its record, the signed statement, and a mark pointing at it would repeat it. Keeping the field would need a shape and a lint check for a value no one writes.

**When to revisit:** when an approval must be recorded that is neither stated to an agent nor given by running the tool, and no signed statement covers it.

## Options Considered

### Each flag named for its field; `ratify --source` and the mark's `source` removed (chosen)

Rename a source's `source` field `obtained_from` and `new source --source` `--obtained-from`; rename `new fact --source` to `--cites-source`, after `cited_sources`; remove `ratify --source` and the mark's `source`.

**Advantages**

- One name per meaning, matching the field each flag fills.
- The mark loses a field no record holds, and its shape has one form rather than two.
- An old flag fails loudly, naming what replaced it, so no caller is silently misread.

**Disadvantages**

- A caller using `new source --source` or `new fact --source` must change, before the first release tag while that is cheap.
- The standards repository's use-case check reads a stored capture's `source`, and moves to `obtained_from` when it takes this kernel.
- An approval given outside a session and not as a signed statement has no place in the mark; none is recorded today.

### Each flag named for its field; `ratify --source` renamed `--signed-in`, the mark's field renamed `signed_in`

**Advantages**

- Keeps a place for an approval given outside a session and not as a signed statement.

**Disadvantages**

- No record holds such an approval, and the field would need a shape step and a lint check for a value no one writes.

### The three `--source` flags kept, each with help text saying what it holds

**Advantages**

- No caller changes.

**Disadvantages**

- One name carries a text, a UUID and a reference, which is the misreading the backlog item records.

## Consequences

`new source` takes `--obtained-from` and a source holds `obtained_from`; `new fact` takes `--cites-source`; `ratify` requires `--stated-at` and takes no `--source`; a mark with `source` fails lint. The backlog item is closed. Rule 2 and its removal are built in a commit and Change of their own, so the rename can stand alone if the mark's field is kept under another name instead.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
