---
decision_uuid: 4ef64203-d499-4ed8-acea-50ea3419de70
decision_slug: 2026-11-29-every-repository-is-licensed-apache-2-0-declared-once-in-reuse-toml
title: "Every repository is licensed Apache-2.0, declared once in REUSE.toml"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-29
concerns: [repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# Every repository is licensed Apache-2.0, declared once in REUSE.toml

## Challenge Statement

Engines inherit the kernel's licence, and the work is meant to be freely available. No kernel Decision had chosen one. A licence consideration compared MIT, Apache-2.0, MIT-0 for templates and examples, and CC BY 4.0 for prose, and proposed an SPDX identifier line in each code file, a `NOTICE` file and a non-binding `INTENT.md`. The choice must be settled before the first release, and every option has costs: a licence that does not protect contributors and users, a second licence to keep apart from the first, or lines added to every file an agent reads.

## Decision

- Apache-2.0 for everything: code, standards, templates and examples. No CC BY 4.0 for prose, and no separate licence for templates.
- The licence is declared once per repository in `REUSE.toml`, not by an identifier line in each file.
- No `INTENT.md`.
- If Apache-2.0's notice or change-marking rules prove a burden, a kernel tool generates what is needed, so no one is burdened.

## Rationale

The aim is one licence that keeps everyone safe and burdens no one. Apache-2.0 gives contributors and users an explicit patent grant (§ 3), which MIT does not, and in the writer's assessment it is a licence enterprises commonly adopt. Its own terms state that a contribution submitted to a project is made under the same licence (§ 5) (Apache Software Foundation, "Apache License, Version 2.0", https://www.apache.org/licenses/LICENSE-2.0, read 2026-12-08), so a project needs no separate contributor agreement to say so. Everything in these repositories is code or adjacent to code: standards, templates and examples are read and applied by agents building software. So one licence fits all of it, and pulling in CC BY 4.0 for prose would add a second licence without a material that needs it.

MIT-0 for templates and examples was weighed because what is built from a template would then owe nothing. Against that, two licences must be explained and kept apart, and a contributor touching one of those files would raise the question of whether a different agreement applies; the gain does not justify the extra caution. Apache-2.0 for templates is already permissive enough.

Declaring the licence once in `REUSE.toml` keeps it machine-readable for every file without adding a line to each one. A per-file identifier is a line in every file an agent reads, so it costs context on every read for information that one file already holds. `INTENT.md` was proposed to state the project's intent in plain words, but it is not binding and gives no legal protection, so it is skipped.

Apache-2.0 asks that notices be kept and changed files be marked (§ 4(b)-(d), the licence cited above). The system's own records already form an audit trail of what changed and why, and where something more is needed a kernel tool can generate it, so these rules fall on tooling, not on contributors.

**When to revisit:** if a contribution or a downstream user shows Apache-2.0 burdening someone it should not.

## Options Considered

### Apache-2.0 everywhere, declared once in REUSE.toml (chosen)

One licence for code, standards, templates and examples, declared per repository in `REUSE.toml`.

**Advantages**

- One licence to explain and apply across code and code-adjacent material.
- An explicit patent grant protects contributors and users.
- Easier for enterprises to adopt, which serves wide use.
- Its terms state that a contribution is made under the same licence, so no separate contributor agreement is needed to say so.
- No per-file lines, so no context spent on them when agents read files.
- Machine-readable licensing for every file through `REUSE.toml`.

**Disadvantages**

- Notices and change-marking must be kept, so the records or a kernel tool must produce what is needed.
- Longer and more detailed than MIT.

### MIT

The short permissive licence, for everything.

**Advantages**

- Shortest and widely known.

**Disadvantages**

- No explicit patent grant, so less protection for contributors and users.
- It states no terms for contributions, so a project relies on convention or a separate agreement to settle the licence of what contributors submit.

### MIT-0 for templates and examples

Apache-2.0 for code and standards, MIT-0 for templates and examples.

**Advantages**

- What is built from a template or example owes nothing, not even attribution.

**Disadvantages**

- Two licences to explain and keep apart.
- A contributor touching those files raises the question of whether a separate agreement applies, so more caution for little gain.

### CC BY 4.0 for prose

A Creative Commons licence for documentation and standards text.

**Advantages**

- Designed for prose rather than code.

**Disadvantages**

- A second licence for material that is code-adjacent and already covered by Apache-2.0.

### An identifier line in each file

An SPDX identifier at the top of every file instead of, or as well as, `REUSE.toml`.

**Advantages**

- Each file states its licence even when copied alone.

**Disadvantages**

- Adds a line to every file, costing context each time an agent reads one.
- Repeats in every file what one declaration holds.

## Consequences

- Every repository carries `LICENSE` and `REUSE.toml`; the kernel's README states the licence.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
