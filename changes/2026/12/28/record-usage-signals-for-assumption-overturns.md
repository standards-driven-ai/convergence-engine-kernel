---
change_uuid: 01a2bdd8-acbf-7692-9697-b8f6ea3184a2
change_slug: record-usage-signals-for-assumption-overturns
title: "A backlog item records usage signals for overturning Assumptions, and automatic experiments"
record_schema_version: 1
scope: repository
concerns: [decision-records]
changed_paths: [backlog/usage-signals-inform-assumption-overturns.md]
---

# A backlog item records usage signals for overturning Assumptions, and automatic experiments

## Change

`backlog:usage-signals-inform-assumption-overturns` records two steps: agents weigh metrics, customer feedback and usage when deciding whether to ask before overturning an Assumption, especially about user experience; later, agents run A/B tests and similar experiments without a person, under standards built from what they learn.

## Rationale

The maintainer asked for the idea to be recorded (request 01a27cc1-6a21-72aa-b14b-cdf3a0253245). It waits until Assumptions and the asks before overturning one are built and in use, and a repository has a source of such signals.

## Governing Standards

`guideline:assumptions-objections-and-waivers` § Assumptions and `guideline:versioning` § Variants: the backlog item builds on how an Assumption is overruled and on the settled form of a variant, rather than defining either again.

## Consequences

Nothing is built now. A session that builds the asks before overturning an Assumption finds this backlog item and the open questions it lists: where signals come from, how they are cited, and how personal data in feedback is kept out of records.
