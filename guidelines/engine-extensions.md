---
guideline_uuid: 101a0023-d761-4a6a-bc77-5e2b10cb1c9d
guideline_slug: engine-extensions
title: "Extending the Kernel in an Engine"
record_schema_version: 2
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
  - {record_kind: decision, record_uuid: 8d75e3b4-9921-42a1-8d5c-b081fba6f804, record_title: "A kind held in workspaces comes from what the workspace selects, and a declaration that cannot be read stops engine-record"}
---

# Extending the Kernel in an Engine

How an engine, or a repository that selects standard modules, adds record kinds of its own (by `guideline:record-kind-standard`), overrides a kernel term, and uses the procedures a selected standard module ships. Read it before adding a row to an engine's `registries/terms.md`, or writing a procedure that extends another. The shape of a declaration and of a standard module's manifest: `artifact-types/registry.md`. Why it works this way: `decision:2026-11-26-record-kinds-are-extended-by-declaration` and `decision:2026-11-26-record-kinds-are-extended-by-declaration`.

## Declaring the Engine's Own Kinds

An engine declares its kinds in `record-kinds.yaml` at its root, and a standard module in the file its manifest names. A kind held in workspaces (`repository: workspace` or `group`) is the exception: the engine declares it in a standard module it holds, for workspaces to select, since a workspace never reads an engine's root declaration (`artifact-types/registry.md` § Content Uses the Record Kinds). Every such kind meets `guideline:record-kind-standard`, which says how a kind is declared, read and admitted.

## Overriding a Term

1. **Only a kernel term marked overridable** in `registry:terms` may be overridden (`TERM_OVERRIDABLE`, blocking).
2. **The override is one row of the engine's own `registries/terms.md`**: the engine's term in the Term column, its meaning, and the kernel term it replaces in the Overrides column, in backticks. That row is the override's only home; a kernel term is overridden by at most one row.
3. **A term's phrase is its slug read as words** (`the-individual` is "the individual"). Wherever the overridden phrase appears in a scanned file of the engine, outside its terms registry and its lint configuration, lint warns and names the replacement (`TERM_OVERRIDE`, a warning unless `.engine-lint.yaml` sets it otherwise). Replace the phrase; the term's ID in backticks is not the phrase and is never reported.

## Procedures From a Package

1. **A standard module ships procedures by listing them** under `provides.procedures` in its `module.yaml`, each the module-relative path of one `{procedure_slug}.yaml`.
2. **Procedures resolve in one order:** the kernel's, then each selected standard module's, then those of the standard modules the repository holds in its own tree, then the repository's own `procedures/`. `extends_procedure_slug` may name any procedure earlier in that order, and `engine-procedure` starts and records runs of any of them.
3. **A procedure slug is declared once.** A later declaration of a slug already declared is refused, naming who declared it first (`PROCEDURE`); extend the procedure instead of redeclaring it.
4. **A selected standard module's procedure that does not hold is reported** in the selecting repository, under `module {slug}:{path}` (`PROCEDURE`); the kernel's own are checked in the kernel.
5. **A standard module's own repository checks the procedures the standard module ships**, alone and resolved together, under each file's path in that repository (`PROCEDURE`), so a broken procedure is caught where it is written, before any repository selects it.
