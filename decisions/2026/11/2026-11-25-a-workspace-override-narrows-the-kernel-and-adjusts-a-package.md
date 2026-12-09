---
decision_uuid: fe7ab568-c5de-48b0-8388-75f00818b7bb
decision_slug: 2026-11-25-a-workspace-override-narrows-the-kernel-and-adjusts-a-package
title: "A workspace override may only narrow the kernel and a safeguard, and may adjust a package either way"
record_schema_version: 1
scope: repository
decided_on: 2026-11-25
concerns: [standards-packages, privacy]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, record_title: "Standards packages are selected and composed by each group"}
related_paths: [guidelines/repository-routing.md]
---

# A workspace override may only narrow the kernel and a safeguard, and may adjust a package either way

## Challenge Statement

A group selects and combines standards packages (`decision:2026-11-25-standards-packages-are-selected-and-composed`), and someone who likes a package but wants a few changes, such as a writing package adjusted for their own voice, makes them as an override in their own workspace. If a workspace ruling could only narrow a rule, never loosen it, a voice adjustment that loosens a package standard would have no lawful form; yet loosening a kernel standard or a safeguard such as privacy must stay impossible.

## Decision

- **Kernel standards** may only be narrowed by a package or a workspace, never loosened.
- **A package's standards** may be adjusted in either direction by workspace overrides. Each override is logged and survives the package's updates.
- **A package standard marked as a safeguard** may only be narrowed.
- **Privacy:** an individual may turn privacy protections off for themselves alone. Nobody may release another person's private or proprietary information without that person's documented permission.

The routing guidance applies it: `guideline:repository-routing` § Selecting, Combining and Overriding Standards.

## Rationale

An override exists so that a member can keep a package they like while making it theirs, and the limits on it follow from who else an override could affect. Not everyone will change a base package or publish a new one, and contributing is a choice, though anyone may raise an issue; so a minor adjustment, such as a voice tweak to a writing package, has to be possible in the member's own workspace, in either direction, and has to survive the package's updates without upkeep. Logging each override keeps the departure visible to anyone reading the workspace. The kernel's standards and a package's marked safeguards are different: every engine relies on them, so an override may tighten them but never switch them off. Privacy follows the same line drawn around the person: protections over a member's own information are theirs to waive for themselves alone, while another person's private or proprietary information is never theirs to release without that person's documented permission. Narrow-only for everything would leave the voice adjustment with no lawful form and push members to fork, and freedom to loosen anything would let one workspace switch off what every engine and every other person relies on.

**When to revisit:** when an override needs to loosen a kernel standard or a safeguard for a case nobody foresaw, or when overrides pile up enough that a package should absorb them.

## Options Considered

### Narrow-only for the kernel and safeguards, either way for package standards (chosen)

**Advantages**

- A member adjusts a package to their own needs, such as their own voice in a writing package, without forking it.
- Overrides survive the package's updates, so the member keeps them with no upkeep when the base changes.
- Nobody has to change the base package or publish a new one to get a small change; contributing stays a choice, and anyone may still raise an issue.
- Each override is logged, so a reader sees where a workspace departs from its package.
- What every engine relies on, the kernel's standards and any marked safeguard, cannot be switched off.
- A person may waive privacy protections for themselves, where loosening harms nobody else, while another person's private or proprietary information stays protected until that person gives documented permission.

**Disadvantages**

- A package author must mark safeguards for them to be protected; an unmarked safeguard can be loosened.

### Narrow-only for everything

**Advantages**

- One rule; nothing can be loosened.

**Disadvantages**

- A voice adjustment that relaxes a package standard has no lawful form, so members fork packages instead and take on the upkeep that overrides exist to avoid.
- A member who wants no privacy protection for their own information cannot waive it.

### Overrides may loosen anything

**Advantages**

- Full freedom for each workspace.

**Disadvantages**

- A workspace could switch off the kernel's guarantees that every engine relies on.
- A workspace could release another person's private or proprietary information without that person's permission.

## Consequences

- Each override is logged in the workspace and kept across package updates.
- Packages mark the standards that are safeguards.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
