---
decision_uuid: e3bac729-a027-4235-88ed-33ad12ddb359
decision_slug: 2026-11-27-the-review-battery-is-a-kernel-tool
title: "The review battery is a kernel tool, and each repository selects its guardrails"
record_schema_version: 1
scope: repository
decided_on: 2026-11-27
concerns: [guardrails, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel", section: Rationale}
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
---

# The review battery is a kernel tool, and each repository selects its guardrails

## Challenge Statement

A review battery runs before every pull request: guardrails, each a narrow question with a checklist, answered by review agents that read one shared review context, under one contract for findings. If one engine holds the tool, contract, agent definitions and skill, written in its own terms, every other engine copies them, and the copies drift. The kernel itself has no battery, and nothing runs its checks on a pull request: the scaffold Decision left guardrails, a review battery and CI out of the day-one pieces until they were needed (`decision:2026-11-25-engines-are-generated-from-one-scaffold`, § Rationale). They are needed now. The kernel's own pull requests have merged on lint alone, the kernel's provider is to run the battery over every official engine before releasing a kernel update, and each repository runs only the guardrails that apply to it. Some checks also need names that must never appear, and some of those names are private: writing them into a committed file would itself disclose them.

## Decision

- **Guardrails are a kernel record kind**, `guardrail`, with a `review_pass` from `registry:review-passes`: `checklist` (one reviewer applies the checklist) or `blind-reading` (two readers on different models explain the diff without its intent). The kernel's guardrails are generic; an engine adds its own under slugs the kernel does not use, and a slug defined twice is refused. The kind's home and fields are in `artifact-types/registry.md` § Guardrail.
- **Each repository selects guardrails in `review.guardrails`**, in `.engine-configuration/engine-managed/review.yaml`, mapping each to surfaces, named groups of its own paths. The record says what a guardrail checks; the repository says where it applies.
- **`engine-review` is the kernel's battery tool.** It works out the selection and the shared review context once, writes the agent definitions and the `review-battery` skill from the guardrail records, and fails the pre-commit hook when those files drift.
- **Forbidden strings** are listed in `review.forbidden_strings`, in `.engine-configuration/engine-managed/review.yaml` when public and in the git-ignored `.engine-configuration/local/review.yaml` when private, and are reported by number and location, never by their text.
- **The contract** is `guideline:review-battery`: what qualifies as a guardrail, selection, when the battery runs, agent definitions, the run log, and findings. It states each of the rules above in full.
- **CI** runs `task pre-commit` on every pull request, installing frozen, with every action pinned to the full commit of a release at least 14 days old (`.github/workflows/pre-commit.yml`).

## Rationale

The battery is shared machinery, and shared machinery belongs where every engine reads it: the kernel. Each reason below follows from that. The kernel's provider is responsible for testing kernel updates by running the battery over every official engine before releasing one, which is only one job if every engine runs the same tool under the same contract; with a battery per engine, the provider would be testing as many tools as there are engines, and a fix to one would reach no other. One kernel tool also gives the kernel the checks it lacks, so its own pull requests stop merging on lint alone.

Sharing the tool must not mean running every guardrail everywhere. Each repository runs only the guardrails that apply to it, so selection belongs to the repository, and applicability is stated as surfaces in the repository's configuration because only the repository knows its own layout; a kernel guardrail can then serve layouts the kernel never sees. Making guardrails a record kind gives them the header, identity and lint checks every other record has, which plain documents would escape.

Where work is repeated and code can do it reliably, code does it. Selection, the review context and the agent definitions are worked out by the tool once, not re-derived by each reviewer, and the definitions are generated from the guardrail records, so the record stays their only owner and a hand edit or a forgotten rewrite fails the check. The reviewers themselves remain separate agents, because a check is only a check when something other than the session that drafted the change applies it.

Private forbidden strings stay out of every committed file, because committing them would disclose what they protect; reporting a match by number keeps the name out of a report that could be pasted into a pull request. CI runs the full pre-commit so a skipped or missing local hook cannot let a change through unchecked, and it holds its own actions to the same supply-chain rules as the kernel's dependencies.

**When to revisit:** when an engine needs a guardrail that neither a checklist nor blind reading can run; when a guardrail's applicability cannot be expressed as surfaces.

## Options Considered

### A kernel tool and record kind, with guardrails selected per repository (chosen)

The kernel holds the guardrail kind, the battery tool, its contract and the generic guardrails; each repository selects guardrails and maps them to its own surfaces in `.engine-configuration/engine-managed/review.yaml`.

**Advantages**

- Every engine runs one battery under one contract, so the kernel's provider can test a kernel update by running that one battery over every official engine before releasing it.
- A fix to the battery reaches every engine when it moves its kernel pin, instead of being copied engine by engine.
- The kernel gains a battery of its own, so its pull requests are reviewed by guardrails and not merged on lint alone.
- Each repository runs only the guardrails that apply to it, mapped to its own paths, so no repository pays for reviewers that cannot find anything in its changes.
- Guardrails get the header, identity and lint checks every record has.
- Agent definitions are generated from the guardrail records, so they cannot drift from the guardrails they restate, and the check catches a hand edit.
- The tool works out the selection and the review context once, in code, instead of every reviewer re-deriving them at the cost of its own tokens.
- Private forbidden strings are checked without ever being committed or written into a report.

**Disadvantages**

- A new record kind and a tool to maintain in the kernel.
- Engines must move their kernel pin to adopt a change to the battery, so a fix reaches an engine only when it updates.
- An engine that already runs a battery of its own has to move its guardrails to the kernel's kind and switch to the kernel's tool.

### Each engine keeps its own battery

Every engine keeps its own copy of the tool, contract, agent definitions and skill, and maintains it.

**Advantages**

- No shared contract to agree between engines.

**Disadvantages**

- The tool, contract and agents are copied into every engine and drift apart, so the provider would test as many batteries as there are engines before a kernel release.
- A fix made in one engine reaches no other.
- The kernel still has no battery, and its own pull requests stay unreviewed.

### Guardrails as plain documents, with hand-written agent definitions

The kernel shares the tool and contract, but guardrails stay ordinary documents and each agent definition is written by hand.

**Advantages**

- No new record kind.

**Disadvantages**

- Guardrails escape the header, identity and lint checks every record has.
- Every agent definition restates its guardrail by hand and can silently disagree with it, and nothing detects the disagreement.

## Consequences

- The kernel's own pull requests are reviewed by its battery, starting with the next one, and checked by CI.
- An engine adopts the battery by adding `.engine-configuration/engine-managed/review.yaml`, running `engine-review write-reviewers`, and moving its own guardrails to the kernel's kind. The scaffold does not yet write `.engine-review.yaml` (now `.engine-configuration/engine-managed/review.yaml`) or the workflow.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
