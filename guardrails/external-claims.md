---
guardrail_uuid: 0189afda-56fe-4d34-86bd-2bd880878ca9
guardrail_slug: external-claims
title: "External Claims"
document_schema_version: 3
standing: active
review_pass: checklist
cites_decisions:
  - {document_kind: decision, document_uuid: 10937579-5e30-42bf-afdb-15a37b226512, document_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
---

# External Claims

Is every new statement about the world outside the repository cited to the party that owns it, or marked as unverified?

## Checklist

- **What is reviewed.** Every added sentence of prose, and every added comment line of a YAML or TOML file. Programming-language files are exempt (`guideline:sourcing-and-citation` § What Needs a Citation).
- **Each external fact is cited or marked.** A sentence stating another party's claim, or a fact about the outside world that is not general knowledge, carries a citation in the form `guideline:sourcing-and-citation` § Citation Form gives, or `TODO(verify)`. The writer's own assessments and statements about the repository itself need none.
- **A claim about how another of the kernel, an engine or the standards repository behaves is cited** by repository, commit, and file or function (`guideline:sourcing-and-citation` § Citation Form); it is not an external fact, so the owning-source item does not apply to it.
- **A reason no reader can check is labelled and comes from a member** (`guideline:sourcing-and-citation` § A Reason No Reader Can Check). An added reason with no source, test, document or reasoning a reader can check, which carried weight, opens with **Claim held by** or **Supposition held by** and names the member who holds it, as `guideline:writing-documents` § Decisions, 5, names an author; a member's claim is never written as plain fact, and an agent writes none.
- **The cited source is the owning source**, or the sentence says it is secondhand and carries `TODO(verify)` (§ The Owning Source).
- **An absence claim carries a cited search** and is stated no more widely than the search reached (§ Absence Claims Need a Cited Search).
- **A date is read where the source may change** (`artifact-types/registry.md` § Citing Sources); whether the cited source says what the sentence claims is `guardrail:reference-semantics`'s question.

## Findings

Per `guideline:review-battery` § Findings. An uncited or unmarked external fact, an uncited claim about how another of these repositories behaves, an unsupported reason that carried weight but is unlabelled or names no member, a source that is not the owner and is not marked secondhand, and an absence claim with no cited search or stated beyond it are each `violation`. A statement whose kind the guideline does not settle (general knowledge or not) is `escalation`.
