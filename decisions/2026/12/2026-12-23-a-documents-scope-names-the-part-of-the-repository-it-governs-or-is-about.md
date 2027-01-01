---
decision_uuid: cb8962c2-6175-4cd8-9f48-ca88abfb07db
decision_slug: 2026-12-23-a-documents-scope-names-the-part-of-the-repository-it-governs-or-is-about
title: "A document's scope names the part of the repository it governs or is about"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-23
concerns: [vocabulary, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields", part: "what `scope` holds"}
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability", part: "the `package_uuids` and `scopes` keys of a statement's `within`"}
---

# A document's scope names the part of the repository it governs or is about

## Challenge Statement

`decision:2026-11-26-the-kernel-document-kinds-and-their-fields` gave a Decision a `scope` that says whether it governs the repository or one package, and the other kinds took the field with it. What was built checked something narrower: `scope` was compared with where the document sits, `repository` at the repository's home and the standard module's slug inside one (`artifact-types/registry.md` § The Document Header, rule 8, before this ruling). Three gaps followed.

- **Every Change said `repository`.** A Change, an objection, a waiver, an Assumption or a backlog item lives at the repository's home, so none could say it is about one standard module, though many are. In the standards repository, where most work is about one module, the field carried no information on those kinds.
- **A grant narrowed to a standard module covered nothing it was meant to.** A grant's `within.package_uuids` matched a document's package UUID, but a scope held only a slug the kernel could not resolve, so signing a module-scoped document under a grant was refused, and no Change could ever be covered, since every Change said `repository`.
- **Two words for one thing.** The scope values and the grant keys said "package" where the kernel's terms say "standard module" (`registry:terms`), and the registry of scope kinds was named for grants, only one of its readers.

On 2026-12-23 the standards repository's default branch held 41 documents with a module slug as their scope, Decisions and principles inside their modules; the kernel held none.

## Decision

1. **`scope` has one meaning everywhere:** the part of the repository the document governs or is about, on every kind that declares it (Decision, Change, Assumption, objection, waiver, backlog item, pattern, checklist, principle, tension, fact). It is not only about governance.
2. **The value `repository` becomes `repository-wide`**, everywhere a scope or a grant names it.
3. **`scope` is a mapping:** `{scope_kind: repository-wide}`, or `{scope_kind: standard-module, standard_module_uuid, standard_module_slug}`. The UUID resolves the module and the slug is beside it for the reader. A scope never names the repository itself.
4. **The scope kinds are `registry:scope-kinds`**, renamed from Grant Scopes, since a document's `scope_kind` and a grant's `within.scope_kinds` both read it.
5. **Placement holds for governing kinds only.** A document inside a standard module has that module's scope. At the repository's home, a governing kind's document (a Decision, a pattern, a checklist, a principle) is repository-wide. Any other document (a Change, an Assumption, an objection, a waiver, a backlog item, a fact, a tension) may sit at the repository's home and name a standard module the repository holds or selects. The governing kinds are those the context tool already reads as governing (`context_retrieval`'s list, now `document_scopes.GOVERNING_KINDS`).
6. **A Change's scope comes from the documents it covers:** their one scope when they share it; where they span several, one of theirs or repository-wide, which the author chooses with `engine-document new change --scope`. Lint checks the agreement (`CHANGE_SCOPE`).
7. **"Package" becomes "standard module" wherever it means one.** A grant statement's `within.package_uuids` becomes `standard_module_uuids` and `within.scopes` becomes `scope_kinds`; a mark's `covered_as.package_uuid` becomes `standard_module_uuid`. A grant resolves a module by UUID, so a statement narrowed to a standard module covers a document, a Change included, whose scope names that module.
8. **The shapes move by migration:** `records-state-structured-scopes` rewrites each scope, given the repository's standard modules by slug by `engine-migrate`, and raises each kernel kind with `scope` one schema version (a Change and an Assumption stay at 2, raised in the same unreleased kernel); `grants-name-standard-modules` renames a grant's keys and raises the grant kind to 3.
9. **Each repository moves its own kinds at its pin move.** The kernel's steps raise only the kernel's kinds. A repository that declares kinds with `scope` (an engine, the standards repository for its standard modules, a workspace) raises each such kind's schema version, in its declaration and template, in the same pull request as the kernel pin move that brings the structured scope, and adopts the new shape there: `engine-migrate` rewrites its documents' scopes, and a document whose `scope` held another meaning is corrected first or that meaning moved to a field of its own (`guideline:shapes-and-migrations` § Migrating).
10. **`scope` keeps its name across the change of type.** The kernel is not released, and one kernel-wide migration moves every file to the mapping, so the key keeps its name under `guideline:shapes-and-migrations` § Changing a Shape, rule 1, which allows it before release (`decision:2026-12-28-a-key-may-change-type-under-its-name-before-release`).

The rules a session follows are in `artifact-types/registry.md` § The Document Header, rule 8, `registry:scope-kinds` and `guideline:members-and-grants` § Grants.

## Rationale

The ruling restores what the kinds-and-fields Decision meant `scope` to say, and widens it to every kind that carries it. A scope that can only echo where a document sits holds nothing a path does not already say; a scope that says what part of the repository a document is about lets a Change, a waiver or a backlog item in the standards repository say which module it touches, and lets a grant reach exactly that work. Placement stays a rule for the kinds that govern, because a governing document's reach is where it sits: a Decision that governs one module belongs inside it, and a Decision at the home that named a module would be a second, competing place for that module's rulings. A document that only reports or proposes work governs nothing, so it may live at the home and still say what it concerns.

Naming the module by UUID, with the slug beside it, follows the kernel's rule that a path or a slug is never an identifier across repositories: the UUID is what a grant compares, and the slug keeps the header readable. A mapping keyed by `scope_kind` reads the same in both cases, keeps the repository-wide case to one key, and never states the repository's own kind, which nothing reads. Deriving a Change's scope from its covered documents keeps the two from disagreeing, and leaving the choice to the author only where the documents span several scopes keeps the tool from guessing.

A scope the tools wrote correctly can still stop resolving, so lint checks that the module it names is one the repository holds or selects (`SCOPE_RESOLVES`). The tools cannot prevent a module being renamed or removed after the document named it, a merge that brings in a document from a branch where the module still existed, a document copied from another repository, a hand edit or a typo; only a check over what is written finds those. The saving in effort comes from the tools writing the field, so no session has to look up a module's UUID; the check is the backstop behind them, and as a lint rule it costs no model tokens and runs on every commit.

**When to revisit:** a document that is about a part of the repository smaller than a standard module, or about another repository; a scope kind beyond these two; a non-governing kind found to need placement after all.

## Options Considered

### A structured scope with one meaning, placement for governing kinds only (chosen)

`scope` says what part of the repository a document governs or is about, as `{scope_kind, …}`, resolved by UUID; governing kinds keep the placement rule.

**Advantages**

- Every kind that carries `scope` says something a path does not, so a Change or a backlog item in the standards repository can name the module it concerns.
- A grant narrowed to a standard module covers that module's documents and Changes, closing the gap that refused every module-scoped signature.
- One name for one thing: "standard module" throughout, and one registry both readers use.
- A module is resolved by its UUID, so renaming its slug or moving its directory never breaks a scope.

**Disadvantages**

- Nearly every document in every repository is rewritten on its next pin move, and every kind with `scope` rises one schema version.
- `scope` changes type, from a word to a mapping, under the same name, which `guideline:shapes-and-migrations` § Changing a Shape, rule 1, allows only before release and in one kernel-wide migration; the step tells the old shape by its value, and a reader of an older text must know which shape the key held.
- An engine that used `scope` for its own idea, such as whose data a rule governs, must move that meaning to a field of its own at its pin move.

### Keep `scope` as a location check and add a separate field for what a document is about

Leave `scope` as it was and add, for example, `about_standard_module`, to the non-governing kinds.

**Advantages**

- No document changes shape; the new field is optional.

**Disadvantages**

- Two fields saying nearly the same thing, one of them redundant with the path, against the one-home rule.
- Overturns the kinds-and-fields Decision's meaning of `scope` rather than restoring it.
- A grant still compares a slug it cannot resolve unless the new field carries a UUID, which leaves `scope` itself unresolvable.

### Keep `scope` a word: `repository-wide` or a module's slug

Rename the value and let a non-governing document name a module by slug.

**Advantages**

- A smaller migration: one word changes.

**Disadvantages**

- A slug is not an identifier across repositories; a grant would have to resolve it through whatever modules happen to be loaded, and a renamed module breaks every scope naming it.
- A slug could collide with a scope kind's own value.

## Consequences

- `scope` is checked for its shape and placement (`FIELD_VALUE`), for naming a standard module the repository holds or selects (`SCOPE_RESOLVES`) and, on a Change, against its covered documents (`CHANGE_SCOPE`).
- `engine-document new` writes the structured scope from where `--root` sits and `--scope`; for a Change, from `--covers-document`.
- `engine-migrate` resolves each module-scoped document by the module manifests the repository holds, and refuses, naming the document, a scope it cannot resolve; lint's chain leaves such documents pending (`SHAPE_CURRENT`).
- A grant's keys and a mark's `covered_as` key are renamed; a workspace's grants move on its next pin move.
- `guideline:engine-extensions` § Procedures From a Package is renamed § Procedures From a Standard Module, and every citation of it follows: the sealed `decision:2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel` is updated in place, since until the first release foundation work may bring a merged Decision's names up to date (`decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence`).
- No "standards package" remains: the term `standards-package` is retired, and the kernel says "standard module" throughout (`decision:2026-12-28-one-term-standard-module-and-the-standards-package-is-retired`).
- A repository that declares kinds with `scope` raises their schema versions at its pin move, and lint reports its documents behind their kind's version until they are migrated (`DOCUMENT_SCHEMA_BEHIND`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
