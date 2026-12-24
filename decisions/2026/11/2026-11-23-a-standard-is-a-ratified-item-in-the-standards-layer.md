---
decision_uuid: 0acacf96-bf71-426a-ad1c-008902dc3601
decision_slug: 2026-11-23-a-standard-is-a-ratified-item-in-the-standards-layer
title: "A standard is an item of the standards layer, governed by ratified Decisions"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-11-23
concerns: [vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# A standard is an item of the standards layer, governed by ratified Decisions

## Challenge Statement

The word "standard" was used for any ratified item. Each of the three layers (kernel, standards, workspace) holds Decisions, so calling every ratified item a standard blurs a workspace or kernel Decision with the standards that govern an engine's work. The same loose use suggested that each standards file is itself ratified, which would put a second sign-off beside the Decisions that already rule what the file says. The interchangeable unit of the standards layer, and the name of its manifest, also needed settling.

## Decision

- **A standard** is an item of the standards layer: a guideline, procedure, template, registry or other file an engine selects, between the kernel and a workspace. **The standards** means the layer itself. Principles belong to the standards layer, not to the kernel or an engine. The term is `standard` in `registry:terms`.
- **Standards are governed by Decisions; Decisions are ratified, standards are not.** A standards file is not ratified on its own: the Decisions behind it are, and no standard is written without a Decision behind it (`decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave`).
- **A standards package** is the interchangeable unit: a modular, composable, reusable, extensible bundle, an instantiation of the standards layer for an engine at a point in time, which may hold standard modules and standalone standards. Its manifest is `standards-package.yaml`.
- Precise names (a kernel Decision, a workspace Decision) are used wherever a specific kind is meant.

## Rationale

The word "standard" should point at what governs the work, and only the standards layer does that for an engine; the kernel defines the mechanism and a workspace holds one group's own rulings and results. Keeping the term to that layer gives it one meaning, and the costs of the narrower word are small because most statements name a specific kind precisely anyway.

What makes a standard binding is the Decision behind it, not a mark on the file. A Decision states the ruling and the reasons, which is what a member weighs when ratifying; the standards file states the rule in the form a session uses. Ratifying the file as well would ask a member to sign the same ruling twice, and the two marks could disagree when the file is edited to follow a later Decision. Tying binding force to Decisions alone keeps one place where authority is recorded, and lint checks that every standard names the Decision behind it.

The manifest name follows the same aim of one clear meaning: `standards-package.yaml` says what the file describes, where a bare `package.yaml` would be ambiguous and would sit uneasily beside `engine.yaml`.

**When to revisit:** if a ruling in the kernel or a workspace is found that no precise name fits, or if a group needs a standards file to bind before any Decision covers it.

## Options Considered

### A standard is an item of the standards layer, governed by ratified Decisions (chosen)

The term covers the standards layer only; the Decisions behind each standard are ratified, and the standards files are not.

**Advantages**

- The word keeps one meaning, and that meaning is the governing standards an engine works under, which keeps attention on them.
- Authority is recorded once, on the Decision a member actually weighed, so no file can carry a sign-off that disagrees with its Decision.
- A standards file can be edited to follow a newer Decision without a fresh sign-off on the file.
- The check that every standard names a Decision behind it replaces any need to track ratification per file.

**Disadvantages**

- Rulings in the kernel and in a workspace need their own precise names, and writers must use them.
- A reader who wants to know whether a standard binds must follow it to its Decision.

### A standard is any ratified item, in any layer

**Advantages**

- Short and general: one word for everything a member has ratified.

**Disadvantages**

- Confuses Decisions in all three layers with the standards that govern an engine, so a workspace ruling could be mistaken for one every group must follow.
- Suggests standards files are themselves ratified, inviting a second sign-off that duplicates the Decision.

### Ratify each standards file as well as its Decision

**Advantages**

- A file's binding status could be read from the file alone.

**Disadvantages**

- A member signs the same ruling twice, and the file's mark goes stale whenever the file is edited to follow a later Decision.
- Two places record authority, and they can disagree.

## Consequences

- `registry:terms` defines `standard` as an item of the standards layer governed by Decisions.
- Standards files carry no ratification mark; each names its backing Decision, which lint enforces (`STANDARD_BACKED`).
- Principles are placed in the standards layer when they are written.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
