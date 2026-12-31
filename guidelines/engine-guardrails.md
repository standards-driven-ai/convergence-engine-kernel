---
guideline_uuid: 28f60420-5250-4e55-bf34-c28d56f9f2d2
guideline_slug: engine-guardrails
title: "An Engine's Own Guardrails"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 679562a6-da2e-41b7-b586-0180ac9bdd22, document_title: "An engine's own guardrails live in its guardrails package, imported from its files and run beside the kernel's"}
---

# An Engine's Own Guardrails

Where an engine keeps guardrails of its own, beside those the kernel provides through its pin, and how the review battery runs them. Read it before writing a guardrail that only one engine needs. Why it is shaped this way: `decision:2026-12-07-an-engines-own-guardrails-live-in-its-guardrails-package`.

## The Home

Every engine the scaffold creates has `guardrails/{engine package}/`, a Python package named for the engine (`software-design` gives `software_design_guardrails`), so no two engines' packages share a name. It sits beside the engine's guardrail documents (`guardrails/{slug}.md`), which say what each guardrail enforces; the package holds the code that carries them out:

- **`hybrid.py`**, whose `hybrid_guardrails()` returns the engine's hybrid guardrails, keyed by slug. `engine_guardrails` in `.engine-review.yaml` names it (`python_path: guardrails`, `entry_point: {engine package}.hybrid:hybrid_guardrails`).
- **Rule-based lint checks over the engine's documents**, once `engine-lint` loads check providers from a standard module an engine holds (`backlog:review-battery-remaining-tools`). Until then, a rule an engine needs enforced is written as a hybrid guardrail whose plan settles every item in code and asks no question.

A guardrail every engine needs belongs in the kernel, not here; move one up as soon as it needs nothing engine-specific.

## Writing a Hybrid Guardrail

1. Implement the kernel's `HybridGuardrail` (`convergence_engine_kernel.review.hybrid.guardrails`): a `slug`, the guardrail it carries out; `plan(change_set, context)`, which finds every item in the change on the guardrail's surfaces, settles what code can as findings, and asks one narrow closed question per remaining item; and `conclude(answered, threshold, change_set)`, which turns the answers into findings, items for the guardrail's agent, or unsettled advisories (`conclude_each` does this for most guardrails). The kernel's `hidden_choice.py` is a worked example.
2. Add it to the mapping `hybrid_guardrails()` returns. The guardrail must be selected in `.engine-review.yaml`.
3. A guardrail that reads files beyond the change reads them relative to the working directory, which is the repository root whenever the battery runs.
4. Test it with fixtures (`pattern:guardrail-fixture`; `guideline:review-battery` § Testing a Guardrail): `task review -- run-fixtures --guardrail {slug} --fixtures {directory} --mode hybrid`.

## Rules

1. **The code is read from the repository, never installed.** `engine-review` imports the package from the files being reviewed, in the kernel's environment, so it imports only the standard library, the kernel and what is under `guardrails/`.
2. **A slug the kernel's own guardrails hold is never claimed.** An engine's guardrail with a kernel guardrail's slug would override the kernel's; the run stops instead, naming the clash.
3. **A guardrail set outside the contract stops the run**: a package that fails to load or raises, a function that returns anything but guardrails keyed by their own slugs, or a package name already imported from elsewhere. Nothing is skipped silently.
