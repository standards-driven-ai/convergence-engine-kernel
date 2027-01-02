---
decision_uuid: 77a2601c-b9aa-4e91-8c14-16fa0038c538
decision_slug: 2026-11-25-a-change-goes-to-the-repository-that-owns-it
title: "A change goes to the repository that owns it, pushed to that repository, and a repository not held locally is pulled to draft it"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [repository-structure, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# A change goes to the repository that owns it, pushed to that repository, and a repository not held locally is pulled to draft it

## Challenge Statement

Agents working in one repository often find a change that belongs in another: the kernel, the standards repository, another engine or a workspace. When agents work across several repositories, each needs to know when and where to push changes to the standards and the kernel. Without guidance on which repository owns which change, a change lands in the wrong place, is copied into a dependent repository, or waits for someone to carry it by hand. Someone who wants to change a repository they do not hold locally also needs a way to do it. And a repository created empty has no base, so its first push fails.

## Decision

- Each kind of change belongs to the repository that owns it; `guideline:repository-routing` holds the table of owners and the push rules.
- A change another repository owns is made there, on its own branch with its own pull request, and never copied into the dependent repository.
- Someone who wants to change a repository that is not held locally may pull it and draft the change there for review. Contributing is a choice; anyone may raise an issue without pushing a change through.
- New repositories are created with a README, so the first push has a base.

How each rule is applied: `guideline:repository-routing`.

## Rationale

One owner per change keeps every change in the territory of the party whose work drives it, and one routing document gives every agent, in any repository, the same place to look. A copy made in a dependent repository is faster in the moment but drifts from its owner, and the owner never learns of the fix; making the change where it belongs, with linked pull requests where it spans repositories, keeps one home for each fact at the price of a little coordination.

Contribution is kept open and light. Pulling a repository that is not local and drafting the change for review lets anyone propose a change through the usual review, while raising an issue lets anyone report a need without the work of pushing a change through. Review of outside contributions should be automated as far as possible, so the maintainers are not drawn into reviewing every request; some changes may always need a maintainer's review. Those expectations belong in contribution guidelines, still to be written.

Creating each repository with a README removes a failure that otherwise recurs with every new repository: an empty repository has no branch to push against.

**When to revisit:** when contribution guidelines exist (`backlog:contribution-guidelines`); when a kind of change has no owner in the table.

## Options Considered

### Route to the owner by a routing document (chosen)

A table of which repository owns which change, with rules for when and where to push, and a way to draft changes to repositories not held locally.

**Advantages**

- Every change has one home, and no copy drifts from its owner.
- Agents in any repository know when and where to push changes to the standards and the kernel, from one document.
- Anyone can contribute without local access: pull, draft, and submit for review; or raise an issue without contributing a change at all.
- The owning repository's own review gate applies to every change made to it.

**Disadvantages**

- A change spanning repositories needs linked pull requests, which take more coordination than one.
- Until contribution guidelines automate review, outside changes may draw the maintainers into review.

### Patch the dependent repository locally

Fix the problem where it was found, and leave the owner unchanged.

**Advantages**

- Faster in the moment: no second repository, branch or pull request.

**Disadvantages**

- Copies drift from their owner, and the owner and every other dependent miss the fix.
- Hides from the owner that its content needed a change.

## Consequences

- `guideline:repository-routing` cites this Decision.
- New repositories are created with a README.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
