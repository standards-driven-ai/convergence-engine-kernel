---
guardrail_uuid: 0189afda-56fe-4d34-86bd-2bd880878ca9
guardrail_slug: external-claims
title: "External Claims"
record_schema_version: 1
standing: active
review_pass: checklist
related_records:
  - {record_kind: decision, record_uuid: 10937579-5e30-42bf-afdb-15a37b226512, record_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
  - {record_kind: decision, record_uuid: 3bc03dca-5a54-426f-ac12-1745e4bc9712, record_title: "Agents verify every claim before stating it, in everything they say, and mark what they cannot verify"}
---

# External Claims

Is every new statement about the world outside the repository, in the change or in its pull request description, cited to the party that owns it, or marked as unverified?

## Checklist

- **What is reviewed.** Every added sentence of prose, every added comment line of a YAML or TOML file, and every sentence of the pull request description (`guideline:sourcing-and-citation` § Verify Before Stating). Programming-language files are exempt (`guideline:sourcing-and-citation` § What Needs a Citation).
- **Each external fact is cited or marked.** A sentence stating another party's claim, or a fact about the outside world that is not general knowledge, carries a citation in the form `guideline:sourcing-and-citation` § Citation Form gives, or `TODO(verify)`; in the pull request description, the plain statement that the claim is unverified and what would verify it (`guideline:sourcing-and-citation` § Verify Before Stating, item 2) is a mark too. The writer's own assessments and statements about the repository itself need none.
- **The cited source is the owning source**, or the sentence says it is secondhand and carries `TODO(verify)` (§ The Owning Source).
- **An absence claim carries a cited search** and is stated no more widely than the search reached (§ Absence Claims Need a Cited Search).
- **A date is read where the source may change** (`artifact-types/registry.md` § Citing Sources); whether the cited source says what the sentence claims is `guardrail:reference-semantics`'s question.

## Findings

Per `guideline:review-battery` § Findings. An uncited or unmarked external fact, a source that is not the owner and is not marked secondhand, and an absence claim with no cited search or stated beyond it are each `violation`. A statement whose kind the guideline does not settle (general knowledge or not) is `escalation`.
