---
decision_uuid: 875fee2e-6f2e-4302-8d8d-edeb83fe8f24
decision_slug: 2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text
title: "A migration that changes a document makes a version of it, and the tools show what a Change did to a document and a part's last ratified text"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-29
concerns: [change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
---

# A migration that changes a document makes a version of it, and the tools show what a Change did to a document and a part's last ratified text

## Challenge Statement

A migration rewrites documents mechanically, and until now the version index ignored it: the document kept its number, no version was listed, and nothing showed what the migration had changed in it (`guideline:versioning` § A Document's Number, as it stood). A reader of a migrated document could see that its text differed from the version cited, but not which version it now is, nor what the migration did to it, without reading the commits by hand.

A standard comes into force part by part, once one of the Decisions backing a part is ratified (`artifact-types/registry.md` § Computed Standing). A part later changed under a Decision still draft is in force by its earlier Decision, but its new text is not ratified. Neither tool could show a part's text as last ratified beside its latest text, so a reader could not tell what of a part's current text still waits for a ratification.

## Decision

1. **A migration that changes a document makes a version of it.** A Change covering a document as `migrated` is listed among its versions, as an altering Change is, and the state it makes is a version (`guideline:versioning` § A Document's Number). A migration merged in the same state as an altering Change of the document makes no second version of that state: one state is one version (`decision:2026-12-31-a-documents-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land`).
2. **A migration never makes a citation out of date.** It changes no meaning, so a citation stays current across it, as across a correction; the since-cited view lists it among the Changes between, marked `migrated`.
3. **The version tool shows what a Change did to a document.** `engine-versions diff RECORD CHANGE` gives the diff each commit of the Change made to the document's file, a migration's included; `--base` reads a pull request not yet merged.
4. **The context tool shows a part's last ratified text beside its latest.** `engine-context-retrieval read --ratified` gives, for a section or the whole file, the text in the newest state of the default branch where every Decision backing that part was ratified, as a diff to the latest text (`guideline:finding-context` § Reading a Part as Last Ratified).

## Rationale

A version names a state of a document, and a migration makes a new state: counting it keeps "this version" and "this text" the same thing, so a migrated document's text is always the text of the version it reports. What a migration does not change is what the document means, which is what a citation relies on, so staleness stays tied to alteration alone. One state is one version, so a migration and an alteration merged together count once.

Showing a Change's effect on one document is a question about the document's versions, so it belongs to the version tool, which already holds which commits each Change made to each document. Reading a part's text, past or present, is reading, and the context tool already reads a document's sections and its texts at versions and computes each part's standing from the Decisions backing it; the last ratified text is that same standing read back through history, so it belongs there.

**When to revisit:** if migrations come so often that version numbers stop helping a reader tell meaningful states apart; or if a part's ratification comes to depend on more than the marks of the Decisions its header names.

## Options Considered

### Count a migration as a version, never stale (chosen)

**Advantages**

- A document's number and its text always agree: each state on the default branch has its own version.
- A citation is not reported out of date for a change of shape that changes nothing it relies on.

**Disadvantages**

- Numbers rise at every pin move that rewrites documents, so a number says less about how often a document's meaning changed.
- Citations written before this rule, in a repository whose history holds merged migrations, may read a later number as naming a different state; the kernel's own default branch holds none (searched `effect: migrated` in `changes/` on `origin/main`, 2026-12-29).

### Keep ignoring a migration, and only show its diff

**Advantages**

- Numbers count only changes of meaning.

**Disadvantages**

- A document's text at its reported version is not the text it holds after a migration, which is the confusion the maintainer's ruling resolves.

### Put the last ratified text in the version tool

**Advantages**

- One tool for every question about history.

**Disadvantages**

- The version tool reads no text and computes no standing; it would need both, which the context tool already has.

## Consequences

- `guideline:versioning`, `registry:change-effects` and `guideline:shapes-and-migrations` say a migration makes a version and never a stale citation; the draft Decisions of this request that said otherwise are revised in place.
- Rewriting pending citations as numbers, which is committed as `migrated`, makes a version of each citing document; no other citation goes out of date because of it.
- `engine-versions` gains `diff`; `engine-context-retrieval read` gains `--ratified`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
