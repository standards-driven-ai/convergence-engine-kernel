---
guideline_uuid: c9794125-122c-41fc-9a2f-32635155bcc2
guideline_slug: sourcing-and-citation
title: "Sourcing and Citation"
record_schema_version: 2
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 10937579-5e30-42bf-afdb-15a37b226512, record_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
  - {record_kind: decision, record_uuid: e7416f22-a65e-4bb7-a5ae-59fb06aaf800, record_title: "A citation carries a date only when its source is outside the repository and may change"}
  - {record_kind: decision, record_uuid: 4ac6888f-d731-4a04-8257-bd4b02e59fcd, record_title: "The citation forms are a data-shape pattern, which the sourcing guideline cites"}
  - {record_kind: decision, record_uuid: bda7b6b3-0567-4c60-8e59-ea4f3543d601, record_title: "A member's observations are sources in a workspace, and are restated in general terms elsewhere"}
  - {record_kind: decision, record_uuid: c64fdee2-7737-43f4-bb13-b883bc24dc4d, record_title: "A vendor fact is cited to the vendor wherever it is used"}
---

# Sourcing and Citation

Which statements need a citation, whose source counts, and what a statement says when its source is missing. Read it before writing anything that states a fact about the world outside the repository: a record, a guideline, a README, a configuration comment, or an answer to a member. How a citation is dated: `artifact-types/registry.md` § Citing Sources. `guardrail:external-claims` checks this guideline on every change.

## What Needs a Citation

Every statement is one of three kinds. Decide which, in this order:

1. **Another party's claim**, quoted or reported ("the service's documentation says images are not production-ready"): cited to the party that made it, as an external fact.
2. **The writer's own claim**: an assessment, comparison, judgment or recommendation the text makes itself (an option's advantage, "the stronger reviewer"). It is not cited; it is supported. Its support is visible in the text or in the work it summarizes: the facts it rests on, the reasoning, or a member's stated experience. Every supporting fact that needs a citation under item 3 carries one. A claim with no visible support is an inference and is marked as one (§ Unknowns Are Marked, Never Filled).
3. **A fact about the outside world**: cited, unless it is general knowledge:
   - **Universal:** the meaning or origin of a word, a mathematical or logical fact, or a term's definition as any standard reference of its field gives it.
   - **General in the field the work belongs to:** it depends on no version, date, number, price, limit or current offering, and the field's standard references state it the same way ("Postgres supports recursive queries").

   What a specific product includes, ships with or does by default, and what a named party currently does, offers, allows or charges, is never general knowledge. When a test cannot be answered with certainty, the fact is cited.

Anything a member will act on is cited regardless. **Source code is exempt:** statements in programming-language files (`.py` and the like), their comments and docstrings included, need no citation. Configuration files (YAML, TOML) and prose stay covered, since facts about dependencies, harnesses and prices are recorded there.

## The Owning Source

The owning source is the party that controls the fact: a vendor's own documentation for its own product, a platform's own terms for what it allows, a study's publisher for its findings, the issuing agency for an official figure.

- Aggregators, mirrors, search snippets, secondhand articles, other sessions' notes and model memory are **discovery** channels: used to find a fact, never to confirm one.
- When a secondhand source reports a primary one, trace it to the primary before citing. If the primary cannot be reached, cite the secondhand source, say that it is secondhand, and mark the statement `TODO(verify)`.
- **A vendor fact is cited to the vendor wherever it is used,** without exception. A record carries the vendor's citation as the fact's home only where it is the fact's natural home. Elsewhere, citing a record that carries the vendor citation does not stand in for citing the vendor: the record using the fact cites the vendor itself, and may cite the home record too. Why: `decision:2026-12-15-a-vendor-fact-is-cited-to-the-vendor-wherever-it-is-used`.
- Verify at the surface actually in use. General documentation may describe a capability a particular interface lacks; the surface a member would act on is the one that counts.

## Observations

- **An observation a member provides may become a source in a workspace**, kept and cited there like any other source.
- **It is citable only within adjoined workspaces:** the workspace that holds it, and those allowed to reference it, whose every reader can also read it (`decision:2026-11-26-a-record-may-reference-another-workspace`).
- **An official repository (the kernel, an engine, the standards) never cites a session observation.** It restates the point in general terms that stand without it.

Why: `decision:2026-12-15-a-members-observations-are-sources-in-a-workspace-and-restated-in-general-terms-elsewhere`.

## Citation Form

A citation takes the form `pattern:citation-form` gives for its source: a web source, a surface no link reaches, a record, or a member's statement.

## Unknowns Are Marked, Never Filled

Never supply a plausible value where the real one is unknown: a date, a number, a title, a price, a policy. Mark it instead.

- `TODO(verify)`: a value is written down but has not been confirmed at its owning source.
- `TODO(owner: {role})`: only someone else holds it (a member, a vendor's support).

A marker is an open item; an unmarked guess is invented data. When a source, the standards or the records do not say something, the answer is unknown: get it from its owner, never default or assume it.

## Absence Claims Need a Cited Search

A claim that something does not exist, is not published or is not supported rests on a search, not a single page. State what was searched, where and when, and state the claim at that strength: "the models page states no rate limit (read 2026-12-08)", never "no rate limit exists".
