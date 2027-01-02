---
backlog_item_uuid: 25593ae8-2bac-4562-bfa8-f4b8af8deb3f
backlog_item_slug: contribution-guidelines
title: "Contribution guidelines, and review automated so the maintainer is not needed on every request"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first contribution from someone other than the maintainer, or the first engine opened to outside contributions"
concerns: [change-control, documentation]
cites_decisions:
  - {document_kind: decision, document_uuid: 1edf21d6-2e14-48eb-804a-0cd3cc0d85e1, document_title: "A dependent pull request may pin an unmerged kernel commit"}
---

# Contribution guidelines, and review automated so the maintainer is not needed on every request

## What

Guidelines for contributing to the kernel, the standards repository and the engines: what a contribution must carry, how it is checked, and what a contributor can expect. As much of the review as possible is automated, so the maintainer is not pulled into every request.

## Why It Matters

Contributing is a choice some will make, and anyone may raise an issue without pushing a change through (`guideline:repository-routing` § Raising an Issue, Contributing a Change). Without stated expectations, every contribution needs the maintainer's judgment to accept or explain a refusal, and that does not scale past a few contributors.

## Context to Resume

Found during: The kernel's early planning.

- The path from manual review to automated review planned for naming, by counts of matching decisions per name type, is wanted for writing too; where that plan lives is not established here.
- Some changes may always need a maintainer's review: in the naming plan, R7, R9 and R14 always stay with a person (`t3-final.md` § 5, Each rule's end state).
- The checks that already run on every commit, and the review battery before every pull request: `CLAUDE.md`.

## Intended Shape

A contribution guide in each repository's own home for it, linked from its README: how to raise an issue, how to draft a change, which checks must pass, and which kinds of change always go to a maintainer. Review steps move from a person to automation by measured agreement, as in the naming plan, and the kinds that always need a person are listed.
