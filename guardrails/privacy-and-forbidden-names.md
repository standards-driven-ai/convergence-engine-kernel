---
guardrail_uuid: 3fae9897-5ac4-409c-a1c1-710365cf7e24
guardrail_slug: privacy-and-forbidden-names
title: "Privacy and Forbidden Names"
document_schema_version: 3
standing: active
review_pass: checklist
enforces:
  - {document_kind: registry, document_uuid: 423a5a7a-9e59-4f69-81bb-058f8205ff48, document_title: "Kernel Terms"}
---

# Privacy and Forbidden Names

Does the change carry personal data, a secret, or a string the repository keeps out?

## Checklist

- No personal data in the changed content, its file names or the pull request description: no name, email address, telephone number, postal address, account handle or other detail of a private person. A person is referred to by a term `registry:terms` defines for one (such as `the-individual` or `member`), and a ratification names the member by `member_uuid` (`artifact-types/registry.md` § Decision).
- No secret: no credential, token, key, account number or environment-file value.
- Every forbidden-string match the review context lists (§ Forbidden Strings) is judged against the use the list rules out. Matches are numbered; a finding cites the number and location and never repeats the string.
- A repository of shared definitions (the kernel, a standards repository) refers to an engine generically ("an engine", "the first engine built") wherever a generic reference carries the meaning, in its Decisions above all; it names a specific engine only where the sentence is about that engine.

## Findings

Per `pattern:review-findings`. Personal data, a secret or a ruled-out use of a forbidden string is `violation`. A detail that may be someone else's to keep private, where no standard settles it, is `escalation` to the ratifier.
