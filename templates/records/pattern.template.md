---
pattern_uuid: $pattern_uuid
pattern_slug: $pattern_slug
title: $title_yaml
record_schema_version: 3
scope: $scope
standing: draft
pattern_type: $pattern_type
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# governed_by: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   only Decisions (STANDARD_GOVERNED_BY_KIND): those that govern it alone and explain why this shape, none its kind already names (guideline:finding-context § Rules, 5); at least one here or in the text (STANDARD_BACKED)
# cites_guidelines: [{record_kind: guideline, record_uuid: <…>, record_title: "<…>"}]   guidelines cited without changing them; a Decision goes in governed_by
# related_paths: [<path>]   the code that reads or writes the shape, when a tool does
# principles: [{record_kind: principle, record_uuid: <…>, record_title: "<…>"}]   the principles the shape realizes
---

# $title

## Applies To

{One paragraph: what this shape is the shape of (a message, a file, a payload, a name), who writes it and who reads it, and when it is used. A pattern states a shape to apply; if the text starts weighing criteria or choosing between options, that part is a guideline, which may then cite this pattern.}

## Shape

{The shape itself, complete: each part, field or segment, in order, with what it holds, whether it is always present, and the values it takes. Prefer a table or a schema to prose. Say what never belongs in it. A shape with several forms gives each form here, each under its own `###` heading.}

## Example

{One complete instance that follows the shape exactly, in a fenced block where it is a file or a message.}

## Conformance Question

{Optional. One closed question, quoted as a `>` block, that asks whether an instance follows this shape: answerable yes or no from the instance and this record alone. A check asks it of each instance.}
