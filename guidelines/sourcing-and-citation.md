---
guideline_uuid: c9794125-122c-41fc-9a2f-32635155bcc2
guideline_slug: sourcing-and-citation
title: "Sourcing and Citation"
record_schema_version: 1
standing: draft
related_records:
  - {record_kind: decision, record_uuid: 10937579-5e30-42bf-afdb-15a37b226512, record_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
  - {record_kind: decision, record_uuid: e7416f22-a65e-4bb7-a5ae-59fb06aaf800, record_title: "A citation carries a date only when its source is outside the repository and may change"}
  - {record_kind: decision, record_uuid: 3bc03dca-5a54-426f-ac12-1745e4bc9712, record_title: "Agents verify every claim before stating it, in everything they say, and mark what they cannot verify"}
---

# Sourcing and Citation

Which statements need a citation, whose source counts, and what a statement says when its source is missing. Read it before writing anything that states a fact about the world outside the repository: a record, a guideline, a README, a configuration comment, or anything else an agent states (§ Verify Before Stating, which also covers claims about the repository). How a citation is dated: `artifact-types/registry.md` § Citing Sources. `guardrail:external-claims` checks this guideline on every change.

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
- Verify at the surface actually in use. General documentation may describe a capability a particular interface lacks; the surface a member would act on is the one that counts.

## Citation Form

- **A web source:** its title, the organization that owns it, the URL, and the date read where the source may change (`artifact-types/registry.md` § Citing Sources).
- **A surface no link reaches** (a setting, an account screen): the surface, the element and the date read, attested by whoever read it.
- **A record:** its reference alone.
- **A member's statement:** the record that holds it; a statement held only in a conversation is recorded before it is cited.

A date alone ("the Tuesday conversation") is never a citation.

## Unknowns Are Marked, Never Filled

Never supply a plausible value where the real one is unknown: a date, a number, a title, a price, a policy. Mark it instead.

- `TODO(verify)`: a value is written down but has not been confirmed at its owning source.
- `TODO(owner: {role})`: only someone else holds it (a member, a vendor's support).

A marker is an open item; an unmarked guess is invented data. When a source, the standards or the records do not say something, the answer is unknown: get it from its owner, never default or assume it.

## Absence Claims Need a Cited Search

A claim that something does not exist, is not published or is not supported rests on a search, not a single page. State what was searched, where and when, and state the claim at that strength: "the models page states no rate limit (read 2026-12-08)", never "no rate limit exists".

## Verify Before Stating

These rules cover everything an agent states, not only what it commits: a report, a hand-back to the agent or session that called it, a pull request description, a merge summary, and an answer or a question to a member. `guardrail:external-claims` checks the pull request description; a report, a hand-back or an answer has no check and rests on these rules alone.

1. **Verify, then state.** Before stating a claim about the outside world, a vendor's claim included, check it against its owning source (§ The Owning Source) and cite that source in the form § Citation Form gives. Memory, another session's notes and a secondhand page find a claim; they never verify one.
2. **Verify first; mark only what cannot be verified.** A claim that cannot be verified is never stated as fact: say that it is unverified, what would verify it (the source to read, the test to run, the owner to ask), and that nothing may rest on it until then. In a committed text the marker is `TODO(verify)` (§ Unknowns Are Marked, Never Filled).
3. **A question carries no unverified premise.** A question put to a member states as fact only what has been verified; any premise that has not been is marked as in item 2, so the answer does not inherit it.
4. **Claims about the repository are verified too.** That a check passed, a file says something, or a tool behaves a certain way is stated only after running the check, reading the file or running the tool in this session, and the report names what was run or read.
