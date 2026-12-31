---
registry_uuid: 06dcfea7-20e0-40d3-854f-83bf358389a2
registry_slug: change-effects
title: "Change Effects"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, document_title: "A Change names the documents it covers, what asked for it and the engine that wrote it, and its sign-off is read from the tree that merged it"}
  - {document_kind: decision, document_uuid: 875fee2e-6f2e-4302-8d8d-edeb83fe8f24, document_title: "A migration that changes a document makes a version of it, and the tools show what a Change did to a document and a part's last ratified text"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint"}
---

# Change Effects

What a Change did to each document it covers, the `effect` of each `covers_documents` entry (`artifact-types/registry.md` § Change). Every state of a document that reaches the default branch is a version, whatever the effect, and lists its Changes with these effects; only `altered` makes a citation of it out of date (`guideline:versioning` § A Document's Number); why: `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-wrote-it`, `decision:2026-12-31-a-documents-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land`.

| Value | Meaning |
| --- | --- |
| `added` | The Change's commits add the document |
| `altered` | Its intent changed: an implementing agent would build something different |
| `corrected` | It changed, and an implementing agent would build nothing different |
| `superseded` | Another document takes its place, and it stays for its history |
| `retired` | The Change's commits remove it from use |
| `migrated` | A kernel migration (`engine-migrate`) moved it to a new shape mechanically: a new version, but no citation out of date |
