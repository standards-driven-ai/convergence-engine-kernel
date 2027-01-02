---
guideline_uuid: c9794125-122c-41fc-9a2f-32635155bcc2
guideline_slug: sourcing-and-citation
title: "Sourcing and Citation"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 10937579-5e30-42bf-afdb-15a37b226512, document_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
  - {document_kind: decision, document_uuid: e7416f22-a65e-4bb7-a5ae-59fb06aaf800, document_title: "A citation carries a date only when its source is outside the repository and may change"}
  - {document_kind: decision, document_uuid: 4ac6888f-d731-4a04-8257-bd4b02e59fcd, document_title: "The citation forms are a data-shape pattern, which the sourcing guideline cites"}
  - {document_kind: decision, document_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b, document_title: "A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL", backs_section: "Citation Form"}
  - {document_kind: decision, document_uuid: 119298f0-1c2f-410b-be9b-b4549e2a3f3c, document_title: "Where no documentation says how a tool behaves, it is tested and the test is cited", backs_section: "Where No Documentation Says, Test"}
  - {document_kind: decision, document_uuid: 13a29067-1474-44ac-aeda-b8055fd9ea65, document_title: "Each source form has a template over a common base, and a test result is a form", backs_section: "Where No Documentation Says, Test"}
  - {document_kind: decision, document_uuid: 1567792d-cacb-4dab-b59a-e5c5217393f0, document_title: "A reason no reader can check is cited or tested, or labelled as the claim of the member who holds it", backs_section: "A Reason No Reader Can Check"}
  - {document_kind: decision, document_uuid: 1567792d-cacb-4dab-b59a-e5c5217393f0, document_title: "A reason no reader can check is cited or tested, or labelled as the claim of the member who holds it", backs_section: "What Needs a Citation"}
  - {document_kind: decision, document_uuid: 301a64f0-f823-4690-96f6-4280acdf8772, document_title: "A record cites the facts it draws on, and a source only where no fact would serve", backs_section: "A Record Cites Facts, and a Fact Cites Sources"}
---

# Sourcing and Citation

Which statements need a citation, whose source counts, and what a statement says when its source is missing. Read it before writing anything that states a fact about the world outside the repository: a document such as a guideline, a README, a configuration comment, or an answer to a member. How a citation is dated: `artifact-types/registry.md` § Citing Sources. `guardrail:external-claims` checks this guideline on every change.

## What Needs a Citation

Every statement is one of three kinds. Decide which, in this order:

1. **Another party's claim**, quoted or reported ("the service's documentation says images are not production-ready"): cited to the party that made it, as an external fact.
2. **The writer's own claim**: an assessment, comparison, judgment or recommendation the text makes itself (an option's advantage, "the stronger reviewer"). It is not cited; it is supported. Its support is visible in the text or in the work it summarizes: the facts it rests on, the reasoning, or a member's stated experience, labelled where no reader can check it (§ A Reason No Reader Can Check). Every supporting fact that needs a citation under item 3 carries one. A claim with no visible support is an inference and is marked as one (§ Unknowns Are Marked, Never Filled).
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

## Where No Documentation Says, Test

Where no documentation of a tool or vendor says how it behaves at the surface in use, test the behaviour and cite the test (why: `decision:2026-12-28-where-no-documentation-says-a-test-is-cited`).

1. **Note the gap.** The statement still says what documentation was searched, where and when, and that it says nothing on the point (§ Absence Claims Need a Cited Search). A test never stands in for documentation that exists.
2. **The citation carries** the date the test ran, the tool and its version, the steps, enough to repeat them, and the outcome observed, in the form `pattern:citation-form` § A test of the tool gives.
3. **Save the test as a source** of the form `test-result` (`artifact-types/registry.md` § Source): the day it ran, the tool and its version and the steps in its header, the outcome observed as its text (`decision:2027-01-02-each-source-form-has-a-template-over-a-common-base-and-a-test-result-is-a-form`). A fact concluded from the result cites the source (`artifact-types/registry.md` § Fact). A test recorded beside its statement before the form existed, as `guideline:harness-support` § Notes records what was verified live, stays where it is.
4. **A test speaks for the version it ran.** State the behaviour of that version, not a promise of the tool's, and test again before relying on it at another version.

## A Record Cites Facts, and a Fact Cites Sources

A Decision, Change or backlog item that relies on what a source says cites a fact drawn from that source, and the fact cites the source (why: `decision:2027-01-02-a-record-cites-the-facts-it-draws-on-and-a-source-only-where-no-fact-would-serve`).

1. **Extract a missing fact first**, with `engine-document new fact --cites-source UUID` (`artifact-types/registry.md` § Fact), then cite the fact.
2. **A vendor's claim in a new record** cites a fact drawn from a saved source of the vendor's page; the source's `obtained_from` holds the page's URL and when it was read. Existing sealed records stay as they are.
3. **Cite a source directly only when the record is about the source itself**, such as a backlog item to replace it, or a Decision that ends it in `retires`. Lint refuses a source in any other field that names any kind (`revises`, `extends`, `carries_forward`, `conforms_to`, `discovered_by_document`); a citation in a record's text is kept to the rule by review.

## A Reason No Reader Can Check

A reason that rests on nothing a reader can check (no source, test, record or reasoning in the text) is one of two things (why: `decision:2026-12-31-a-reason-no-reader-can-check-is-cited-tested-or-labelled-as-a-claim`). The common case is recalled testing that no record holds: a member remembers trying something and how it turned out. Which of the two applies turns on whether the reason carried weight in the decision. One the decision set aside or gave no weight is neither: it is noise and is cut (`guideline:writing-documents` § Decisions, 7).

1. **Cited or tested.** Its owning source is found and cited, or the behaviour is tested and the test cited (§ Where No Documentation Says, Test).
2. **A claim or a supposition, labelled and attributed**, where it carried weight and is not cited or tested. A claim states something as fact, such as a trial recalled; a supposition states a belief about what is or will be. The reason opens with its label, **Claim held by** or **Supposition held by**, and the member who holds it, named as `guideline:writing-documents` § Decisions, 5, names an author.

Such reasons come from members. An agent never writes an unsupported reason: it cites, tests or leaves the reason out.

## Citation Form

A citation takes the form `pattern:citation-form` gives for its source: a web source, a surface no link reaches, a document, a file of the kernel, an engine or the standards repository, a member's statement, or a test of the tool. A file of these repositories is cited by the repository's name and the file's path, never by its web URL, consistently everywhere (`decision:2026-12-28-our-own-files-are-cited-by-repository-and-path`). A claim about how another of these repositories behaves, such as the kernel described from a workspace, is not a fact about the outside world under § What Needs a Citation and is not held to § The Owning Source, but it is cited all the same: by the repository, the commit read, and the file or function. The rule covers the kernel, the engines and the standards repository. Official repositories never cite or point to a workspace. A workspace citing another workspace, or one of these repositories, uses the same form: the repository, the commit read, and the file or function.

## Unknowns Are Marked, Never Filled

Never supply a plausible value where the real one is unknown: a date, a number, a title, a price, a policy. Mark it instead.

- `TODO(verify)`: a value is written down but has not been confirmed at its owning source.
- `TODO(owner: {role})`: only someone else holds it (a member, a vendor's support).

A marker is an open item; an unmarked guess is invented data. When a source, the standards or the documents do not say something, the answer is unknown: get it from its owner, never default or assume it.

## Absence Claims Need a Cited Search

A claim that something does not exist, is not published or is not supported rests on a search, not a single page. State what was searched, where and when, and state the claim at that strength: "the models page states no rate limit (read 2026-12-08)", never "no rate limit exists".
