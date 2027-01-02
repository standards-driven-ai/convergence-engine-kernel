---
decision_uuid: 0004e051-3819-42af-af44-addaeb45ddcc
decision_slug: 2026-11-25-kernel-tooling-is-os-agnostic-where-easy-and-keeps-no-unused-command
title: "Kernel tooling stays OS-agnostic where easy, Mac first, and keeps no command without a use"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
---

# Kernel tooling stays OS-agnostic where easy, Mac first, and keeps no command without a use

## Challenge Statement

The kernel's tools are Python scripts written and tested on a Mac. Nobody had checked whether they work with Linux and Windows file systems, or which commands are Mac- or Unix-specific. Writing and testing for every operating system could slow a launch whose aim is to put the engines in front of people as quickly as possible; ignoring portability could break the tools elsewhere where keeping them portable cost nothing. Separately, commands written for a one-time need, such as `engine-document remint-uuid`, linger after the need has passed.

## Decision

- Kernel tooling is written OS-agnostic where that is easy and already the case. Where a choice is forced, Mac comes first; other platforms are added when there is demand. Where a command is Mac- or Unix-specific, that is known and noted.
- A command is kept only while it has a use. `engine-document remint-uuid` is removed.

How each rule is applied: `guideline:session-conduct` § Kernel Tooling.

## Rationale

Both parts weigh what a piece of tooling costs against what it serves now. Portability is preferred, but not at the price of launch speed: adding other platforms later is not expected to change the architecture, so deferring them costs little, while slowing the launch costs the thing that matters most at this stage. Where the code is already portable and keeping it so is easy, breaking that would throw away usability on more machines earlier for no gain. Knowing which commands are platform-specific keeps the later work visible without doing it now.

A command with no foreseeable use is the same calculation from the other side: it serves nobody, yet it is code to maintain, and an agent might run it by mistake, such as re-minting UUIDs that documents already cite. If its need recurs it can be written again.

**When to revisit:** when a user on Linux or Windows reports a break or asks for support; when a removed command's need recurs.

## Options Considered

### Portable where easy, Mac first, unused commands removed (chosen)

Keep code portable where it already is and it is easy; choose Mac when forced; note platform-specific commands; drop commands without a use.

**Advantages**

- No launch delay, which serves the aim of putting the engines in front of people quickly.
- Portability is kept wherever it is free, so the tools are usable on more machines earlier.
- Adding platforms later is not expected to change the architecture, so the deferral is cheap.
- Platform-specific commands are known, so later support work is visible.
- No unused command to maintain or to run by mistake.

**Disadvantages**

- Some commands may need work before they run on other platforms.
- A removed command must be rewritten if its need recurs.

### Full cross-platform support now

Write and test every tool for Mac, Linux and Windows before launch.

**Advantages**

- Works everywhere at launch.

**Disadvantages**

- Slows the launch for users not yet asking for it.
- Spends effort on platforms before there is demand, with no architectural benefit expected.

### Keep commands written for a one-time need

Leave commands such as `engine-document remint-uuid` in place in case they are useful again.

**Advantages**

- Available without rewriting if the need recurs.

**Disadvantages**

- Code to maintain with no foreseeable use.
- Invites misuse, such as re-minting identifiers that documents already cite.

## Consequences

- Shell-specific or Mac-only commands in kernel tooling are noted where they are used.
- `engine-document remint-uuid` no longer exists.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
