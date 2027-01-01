---
decision_uuid: 679562a6-da2e-41b7-b586-0180ac9bdd22
decision_slug: 2026-12-07-an-engines-own-guardrails-live-in-its-guardrails-package
title: "An engine's own guardrails live in its guardrails package, imported from its files and run beside the kernel's"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-07
concerns: [guardrails, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
  - {document_kind: decision, document_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, document_title: "Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks"}
---

# An engine's own guardrails live in its guardrails package, imported from its files and run beside the kernel's

## Challenge Statement

Every engine runs the kernel's guardrails through its kernel pin, but an engine had no standard place for guardrails of its own. The kernel's `run_hybrid` takes an engine's guardrails beside its own only when called from Python, and an engine the scaffold creates is not a Python package, so its guardrail code had nowhere to live and no way to be picked up. An engine whose guardrails read an index only it has keeps them in its own tooling, and each engine with guardrails of its own would invent its own place. Rule-based lint checks of an engine's own documents face the same gap in `engine-lint`. The folder's name matters too: a review unit is a guardrail everywhere (`decision:2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance`), so a folder named `checks/` would give the same unit a second name.

## Decision

1. **One home, named for what it holds.** The scaffold gives every engine `guardrails/{engine package}/`, a package named for the engine (`{engine}_guardrails`), beside the engine's guardrail documents in `guardrails/`, holding `hybrid.py` with `hybrid_guardrails()`, empty at first.
2. **Declared, then imported from the repository.** `engine_guardrails` in `.engine-review.yaml` names the directory and the function (`package.module:function`). `engine-review` imports it from the files being reviewed, in the kernel's environment, never from an installed distribution, and forgets the Python modules after loading.
3. **Beside the kernel's, never over them.** Every hybrid command (`run-hybrid`, `evaluate`, `run-fixtures --mode hybrid`) runs the kernel's guardrails and the engine's together. A slug both claim, a package that fails, or a return outside the contract stops the run with a message naming the engine's guardrails.
4. **Rule-based lint checks share the home.** An engine's own rule-based lint checks go in the same package once `engine-lint` runs check providers from a standard module an engine holds; the scaffold then declares them there.

How an engine writes one: `guideline:engine-guardrails`.

## Rationale

The principle is the one the document-kinds Decision set for check providers: an engine's own review code is a folder in its repository, pinned by its commit, never an installed distribution. Importing from the files under review means the guardrails that judge a change are the guardrails the change carries, with nothing to install or keep in step. A package named for the engine keeps two engines' guardrails from colliding when one machine reviews both. Refusing a clash with a kernel slug keeps a kernel guardrail meaning the same in every engine, and stopping on any breach of the contract keeps a broken engine guardrail from passing a change by reporting nothing. Naming the folder `guardrails/` puts the code beside the documents that say what each guardrail enforces, under the one name the framework uses for a review unit, so an engine looks in one place for everything it reviews itself.

**When to revisit:** when an engine's guardrails need more context than the change and the description, such as the repository's own index (the guardrail context then carries it); when the kernel runs check providers from an engine-held standard module, which brings the rule-based half.

## Options Considered

### A package in the engine's repository, imported from its files (chosen)

**Advantages**

- Nothing to install; the guardrails are versioned with the documents they judge.
- One place for all of an engine's own guardrails, created for every engine, under the same name as its guardrail documents.

**Disadvantages**

- The guardrails import only what the kernel's environment provides.
- Code and documents share `guardrails/`, so a review surface names the documents (`guardrails/*.md`) and the code (`guardrails/*/**`) apart.
- Until rule-based providers load from an engine-held standard module, the home holds hybrid guardrails only.

### A `checks/` folder beside `guardrails/`

**Advantages**

- Keeps code apart from the guardrail documents by folder alone.

**Disadvantages**

- Gives the review unit a second name, so a reader must learn that an engine's checks are its guardrails.

### Make each engine a Python package with an entry point

**Advantages**

- The standard Python way to register a plugin.

**Disadvantages**

- Installed code can differ from the commit under review, and every engine must become a package and reinstall after each change to its guardrails.

### A thin command per engine that calls `run_hybrid` itself

**Advantages**

- No loading in the kernel at all.

**Disadvantages**

- Every engine writes and maintains its own copy of the battery's entry point, which drifts from the kernel's.

## Consequences

- New engines carry `guardrails/{engine package}/` and `engine_guardrails`; an existing engine adds them when it moves its pin.
- `engine_guardrails` and its two keys are described in `registry:configuration-keys`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
