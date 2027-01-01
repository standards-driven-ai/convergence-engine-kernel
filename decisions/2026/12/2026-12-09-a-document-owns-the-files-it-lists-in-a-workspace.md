---
decision_uuid: f08a4df2-06e9-4fff-9bba-d1827c8c71eb
decision_slug: 2026-12-09-a-document-owns-the-files-it-lists-in-a-workspace
title: "In a workspace, a document owns the files it lists in owned_files"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-09
concerns: [repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T15:48:27Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b, 70cdb5930908dc18830be8b18d5939f516351ac1]}
revises: [{document_kind: decision, document_uuid: b57eace6-1658-4e20-b0eb-e26d6fd141ac, document_title: "Content uses the registered document kinds and their templates", section: Decision}]
---

# In a workspace, a document owns the files it lists in owned_files

## Challenge Statement

The standards repository's `technical-design` result kind (the standards repository's `standard-modules/result-kind/technical-design/definition.md` § Home and Owned Files, read at commit f9b84581a1d10cdfd03509b469dfe49deede48eb) gives each design a folder and companion files that are not governed documents: contracts in OpenAPI (event contracts among them), item schemas and test specifications. The design lists them in its header field `owned_files`. The kernel rules that every piece of content is a document of a registered kind (`decision:2026-12-06-content-uses-the-registered-document-kinds`), and its lint checks Markdown: a companion Markdown file is `UNRECOGNIZED_DOCUMENT` inside a governed directory, where no exemption reaches it, and `CONTENT_OUTSIDE_KINDS` outside one. A workspace that holds a design with Markdown companions, such as test specifications or an event catalogue, cannot pass lint. Building the result kind found 26 such findings on one full design in a scratch workspace (the standards repository's `backlog/kernel-lint-treats-a-records-folder-as-the-records.md` § Context to Resume, at the same commit).

## Decision

- **In a workspace, a file a document lists in `owned_files` is part of that document**, not content outside the kinds: lint reports neither `UNRECOGNIZED_DOCUMENT` nor `CONTENT_OUTSIDE_KINDS` for it.
- **Only the listed files.** A file in the document's folder that the document does not list is reported as before.
- **Inside the document's folder.** In a workspace, a listed file outside the folder that holds the document is `OWNED_FILE_IN_FOLDER` and grants nothing.
- **A listed file that does not exist** is `REF_RESOLVES` in every repository, as for every `paths` field.
- **Workspaces only**, as `artifact-types/registry.md` § Content Uses the Document Kinds defines a workspace (where a kind's documents may sit). In the kernel, the standards repository, an engine or the steward, `owned_files` grants nothing and is not checked further, so the change cannot loosen or add to their checks.

This revises `decision:2026-12-06-content-uses-the-registered-document-kinds` § Decision, whose list of what is not content gains, in workspaces, the files a document owns.

The rule and its check: `artifact-types/registry.md` § Content Uses the Document Kinds.

## Rationale

A companion file is the one home of what it holds, in the form its own standard gives it (an OpenAPI document, a datastore's item schema), and is changed with the governed document that names it. Making each companion type a document kind would force a header onto formats that have their own, and declare a kind for content whose shape and reader belong to the result kind that owns it. The document already says which files it owns; reading that list keeps the rule that every piece of content belongs to a document, since each owned file belongs to the document that lists it and is confirmed by that document's mark.

Only the listed files count, so a stray page dropped into a design's folder is still caught, which is the mistake the content rule exists to stop. The folder bound keeps a document from claiming files elsewhere in the repository and so emptying the content rule by listing them. The grant is limited to workspaces because the documents that own companion files are results held in workspaces; in an official repository content stays documents of registered kinds, as before, and the change cannot loosen it there.

**When to revisit:** when an official repository needs a document that owns companion files; when a second kind owns files, under another field name or with a rule the list cannot express, such as files shared between documents, or with a home that puts several documents in one folder.

## Options Considered

### The files a document lists in owned_files, in workspaces only (chosen)

Lint reads the document's own list, bounded by its folder, and grants it only in a workspace.

**Advantages**

- Each companion file keeps its native format and has one owner, named in the document that is confirmed with it.
- A stray file in the folder is still reported, so the content rule loses nothing.
- Official repositories are unchanged, so the rule that their content is documents of registered kinds still holds there.
- Uses the field the result kind already defines and the workspace test lint already applies; no new configuration.

**Disadvantages**

- The kernel reads a field by its name, `owned_files`, that the kernel itself declares for no kind.
- A document outside the governed directories is not read, so its list grants nothing until its home is governed.

### A document kind per companion type

Declare kinds for contracts, semantics, events, item schemas and test specifications, each with a header.

**Advantages**

- No exception to the content rule: every file is a document.

**Disadvantages**

- A header does not fit an OpenAPI document or an item schema, whose own standards give their form.
- Five or more kinds, each with a Decision, template and home, for content whose shape the result kind owns; `guideline:document-kind-standard` § When a New Kind Is Warranted admits a kind only where no existing one fits, and the existing `technical-design` kind already holds them in its documents' folders.
- Every companion would need its own identity and links back to its design, duplicating what the design's list says.

### A declared ownership property on a field

Mark a `paths` field in a kind's declaration as owning its files, so the kernel reads a declared role rather than a field name.

**Advantages**

- The kernel reads only what a declaration states, as it does for `folder_document`.

**Disadvantages**

- It changes the declaration format and every loader of it for one field of one kind; with one user, the field's name is the only declaration needed. It becomes the better shape when a second kind owns files under another name.

### Every file in the document's folder

The earlier prototype, recorded in that backlog item: a document at a folder home owns every file in its folder.

**Advantages**

- Nothing to list.

**Disadvantages**

- Any file dropped into the folder passes unchecked, so a free-form page escapes the content rule by where it is saved.
- The document no longer says which files its mark confirms.

## Consequences

- A workspace that holds a technical design with Markdown companions lints clean once each is listed in `owned_files`.
- In a workspace, a document that lists a file outside its folder gets `OWNED_FILE_IN_FOLDER`.
- The standards repository's backlog item above can close once its kernel pin moves to the merged change.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
