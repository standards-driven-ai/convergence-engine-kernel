---
decision_uuid: $decision_uuid
decision_slug: $decision_slug
title: $title_yaml
document_schema_version: 4
scope: $scope
decided_on: $decided_on
concerns: $concerns_yaml
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# decision_form: directive   only when no alternative was weighed: Options Considered then holds just the line `No alternative was weighed: this Decision records a directive.` Left out, the Decision is weighed and names at least two options (registry:decision-forms)
# ratified: {member_uuid: <the member's member_uuid>, capability: ratify-decision, ratified_on: YYYY-MM-DD, source: "<the host review's address>"}   when a member signs, with the capability document-kinds.yaml names (signed_by); without it, a draft
# ratified: {…, ratified_on: YYYY-MM-DD, stated_at: YYYY-MM-DDTHH:MM:SSZ}   when the member approved by stating it to an agent: no source, no words of the approval, and never a session
# Each relationship is written on a later Decision only, as reference objects copied from the earlier record (decided no later than this one):
# supersedes: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   replaces it entirely
# revises: [{document_kind: decision, document_uuid: <…>, document_title: "<…>", section: Decision}]   changes one part (section or part)
# extends: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   adds to it without changing it
# retires: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   ends it with nothing in its place
# carries_forward: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   keeps a reviser or extender of a superseded record in force
# resolves_objections: [{document_kind: objection, document_uuid: <…>, document_title: "<…>"}]   each objection this Decision resolves, upheld or dismissed, with why in its Rationale
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   Decisions cited without changing them
# cites_backlog_items: [{document_kind: backlog_item, document_uuid: <…>, document_title: "<…>"}]   backlog items cited, such as the gap it leaves open
# cites_guidelines: [{document_kind: guideline, document_uuid: <…>, document_title: "<…>"}]   guidelines cited without changing them
# cites_patterns: [{document_kind: pattern, document_uuid: <…>, document_title: "<…>"}]   patterns cited without changing them
# cites_guardrails: [{document_kind: guardrail, document_uuid: <…>, document_title: "<…>"}]   guardrails cited without changing them
# principles: [{document_kind: principle, document_uuid: <…>, document_title: "<…>"}]   the principles that ground it (artifact-types/registry.md § Decision)
# principles_set_aside: [{document_kind: principle, document_uuid: <…>, document_title: "<…>"}]   the principles it sets aside (artifact-types/registry.md § Principle and Tension; TENSION_UNDECLARED)
---

# $title

## Challenge Statement

{Why a decision is needed: who or what is affected, what the problem is, how often it arises, and what it costs to leave unresolved. Facts with citations; unknowns marked.}

## Decision

{The ruling, stated declaratively. A rule a session needs for usual work is stated in full in the guideline or registry it governs, and summarized here with a citation of it; this record keeps why.}

## Rationale

{The overall perspective that decided the ruling, then what connects, compares and contrasts the reasons listed under each option, so the detail below reads as one argument: why the chosen option wins against the challenge and against each alternative, and what it assumes. The reasoning of the members who made the ruling is written here and in the options as clear prose of the record's own, corrected where a statement was transcribed in error; never quoted, attributed or credited inline (Authors and Contributors names them), save the label on a reason no reader can check (`guideline:sourcing-and-citation` § A Reason No Reader Can Check).}

**When to revisit:** {The evidence or conditions that would justify reopening it.}

## Options Considered

### {Option name} (chosen)

{What the option is.}

**Advantages**

- {Every reason that favours this option, one per line, each stated fully enough to be weighed later without the conversation it came from: what it gains, for whom, and at what scale.}

**Disadvantages**

- {Every reason against it, stated as fully: what it costs or risks, and when that would matter.}

### {Another option}

{What the option is.}

**Advantages**

- {advantage}

**Disadvantages**

- {disadvantage}

## Consequences

{What changes, what it costs, what it makes possible or harder later.}

## Authors and Contributors

- **Authors:** {each member who made the ruling, by `member_uuid` in backticks}
- **Contributors:** {each member who supplied options or reasons weighed in it, by `member_uuid`; leave the line out when there are none}
