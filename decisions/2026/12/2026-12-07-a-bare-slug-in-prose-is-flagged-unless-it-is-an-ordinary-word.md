---
decision_uuid: eb9454a3-4aac-403e-9f74-8fdf109cc837
decision_slug: 2026-12-07-a-bare-slug-in-prose-is-flagged-unless-it-is-an-ordinary-word
title: "A bare slug in prose is flagged, unless the word is also a value, a key or a tool"
record_schema_version: 1
scope: repository
decided_on: 2026-12-07
concerns: [sourcing, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: 4d7229b9-2472-443f-993e-95e54033cedc, record_title: "Every record carries its own kind's identity fields"}
---

# A bare slug in prose is flagged, unless the word is also a value, a key or a tool

## Challenge Statement

A record's identity field holds its bare slug (`decision_slug: 2026-11-25-…`), while prose cites it as `kind:slug`. An agent that copies the slug from the front matter into prose writes a citation `REF_RESOLVES` cannot see: it names no kind, so nothing checks that it resolves, and the context tool's cited-by answer misses it. The bare slug in the identity field was kept on the condition that a lint check would catch this, after a small trial of the check on real repositories. Many slugs are also ordinary words written in backticks (a vocabulary value such as `draft`, a configuration key, a tool's name), so a check that flags every backticked slug would flag those too.

## Decision

1. **`BARE_SLUG`.** In Markdown outside `prose_citation_exempt_dirs` and outside code fences, a backticked word that equals the slug of a record in the repository or the pinned kernel is flagged, naming the `kind:slug` form to write (both forms when two kinds share the slug).
2. **Ordinary words are skipped.** A backticked word is not flagged when it is also a value of a vocabulary the kernel reads, a field name of a record kind, a key anywhere in the `lint` or `review` settings (a repository's `.engine-configuration/`, over the kernel's `configuration-defaults/`) or `context-recipes.yaml`, or the name of a command the kernel or the repository installs (`[project.scripts]` in a `pyproject.toml` at the root or one level down).
3. **Severity.** Blocking in the kernel. The engine scaffold sets it to `warning` until `engine-lint` reads an engine's own vocabularies; an engine makes it blocking once it reports nothing it should not.

The rule is stated in `artifact-types/registry.md` § Text in Any File.

## Rationale

The check closes the one gap the bare slug opened, at the cost of a skip list built from what the repository already declares, so nothing is maintained by hand. The trial settled the severity. On the kernel the check flagged nothing and skipped 18 ordinary words, all correctly. On a copy of an engine with record kinds of its own, read from front matter, it flagged 14 words: 4 were bare citations (three postures and a knowledge entry), 3 were an old recipe name that equals a process slug, and 7 were values of the engine's own vocabularies that the kernel does not read (`workspace`, `drift`, `contract`). Those 7 go once an engine's own vocabularies are read, which is why engines start at `warning` while the kernel, whose vocabularies are all read, starts at blocking. Before tool names joined the skip list, the engine copy had 9 more false flags, all the tool name `engine-lint`, which is also a guardrail's slug there.

**When to revisit:** when `engine-lint` reads an engine's own vocabularies (the scaffold's default can then become blocking); if a repository's warnings stay mostly false after that; if bare slugs keep reaching merged prose despite the check, which is the condition for storing the cited form in the identity field instead.

## Options Considered

### Flag a backticked slug, skipping declared ordinary words (chosen)

**Advantages**

- Catches the copy-and-paste case in every Markdown file lint already scans, with no new configuration.
- The skip list comes from the repository's own declarations, so it grows as vocabularies and configuration grow.

**Disadvantages**

- A slug that is also an ordinary word nobody declared (a recipe's old name, an engine's own vocabulary value before it is read) is still flagged.
- A bare guardrail slug is never flagged in a repository whose `review.guardrails` selects that guardrail, since the slug is a key there.

### Flag every backticked slug

**Advantages**

- No misses among backticked words.

**Disadvantages**

- On the engine copy it flagged 30 words, of which 4 were bare citations; a check that wrong gets turned off.

### Flag unquoted slugs as well

**Advantages**

- Would catch a slug pasted without backticks.

**Disadvantages**

- Most slugs are ordinary phrases joined by hyphens; unquoted, they cannot be told apart from prose.

### Store the cited form in the identity field instead

**Advantages**

- A pasted value is already a valid citation.

**Disadvantages**

- Changes every record's header and every tool that reads it, for a risk the trial found small.

## Consequences

- `engine-lint` gains `BARE_SLUG`; the kernel's prose has none.
- New engines carry `BARE_SLUG: warning` under `lint.checks` in `.engine-configuration/engine-managed/lint.yaml`.
- Reading an engine's own vocabularies (`guideline:engine-extensions`) removes most of the remaining false flags.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
