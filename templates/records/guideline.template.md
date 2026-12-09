---
guideline_uuid: $guideline_uuid
guideline_slug: $guideline_slug
title: $title_yaml
record_schema_version: 2
standing: draft
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# governed_by: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   the Decisions that govern it alone and explain why, only Decisions (STANDARD_GOVERNED_BY_KIND), never its kind's governed_by (guideline:finding-context § Rules, 5) (at least one, here or cited in the text: STANDARD_BACKED); the guideline never needs them to be followed
# related_records: [{record_kind: <kind>, record_uuid: <…>, record_title: "<…>"}]   records cited without changing them, never a Decision: governed_by holds those (STANDARD_DECISION_FIELD)
# principles: [{record_kind: principle, record_uuid: <…>, record_title: "<…>"}]   the principles the guideline realizes
---

# $title

{One paragraph: what work this guideline governs, and when a session reads it.}

## {A Descriptive Section}

{The standard itself, complete: what to do and how to decide. A binding statement is written as one, and names the check that enforces it (a lint check ID or a guardrail) when one does. Why a statement holds belongs in a Decision, cited at most once; nobody needs to open the Decision to do the work.}
