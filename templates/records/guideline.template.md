---
guideline_uuid: $guideline_uuid
guideline_slug: $guideline_slug
title: $title_yaml
record_schema_version: 2
standing: draft
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# governed_by: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   only Decisions (STANDARD_GOVERNED_BY_KIND): those that govern it alone and explain why, none its kind already names (guideline:finding-context § Rules, 5); at least one here or in the text (STANDARD_BACKED)
# related_records: [{record_kind: <kind>, record_uuid: <…>, record_title: "<…>"}]   records cited without changing them, never a Decision: governed_by holds those (STANDARD_DECISION_FIELD)
# principles: [{record_kind: principle, record_uuid: <…>, record_title: "<…>"}]   the principles the guideline realizes
---

# $title

{One paragraph: what work this guideline governs, and when a session reads it.}

## {A Descriptive Section}

{The standard itself, complete: what to do and how to decide. A binding statement is written as one, and names the check that enforces it (a lint check ID or a guardrail) when one does. Why a statement holds belongs in a Decision, cited at most once; nobody needs to open the Decision to do the work.}

## {A Choice, as a Decision Table}

{Optional section form, for a choice the conditions settle without weighing (`guideline:writing-records` § Decision Tables). One sentence: the choice this table settles and when it is consulted. Then the table: the condition columns first, then the choice, then why or the standard that rules. Rows do not overlap; the last row's conditions are `Any other case`, giving the default or naming the section where the remaining cases are weighed. A table whose first column is a vocabulary other records cite, each value with its own data, is a registry, not a decision table. Leave this section out when the guideline states no such choice.}

| When {condition} | And {condition} | Choose | Why |
| --- | --- | --- | --- |
| {case} | {case} | {choice} | {reason, or the standard that rules} |
| Any other case | | {default, or "weighed in § …"} | {reason} |
