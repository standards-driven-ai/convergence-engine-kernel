---
guardrail_uuid: 01500aeb-5573-4196-a7eb-d35ddec1289a
guardrail_slug: standard-form
title: "Standard Form"
document_schema_version: 3
standing: active
review_pass: checklist
---

# Standard Form

Is each new or changed guideline a guideline and each pattern a pattern: does a guideline guide how work is done and how to choose, does a pattern state one shape to apply, and does a standard module's core assume no facet instance?

## Checklist

- **The test** (`guideline:writing-documents` § Guidelines and Patterns). A guideline walks the reader through the work: criteria, tiers, trade-offs, when to do what, and how to choose between ways. A pattern states one shape to use: the fields of a message, a file's format, a payload's schema, how a name is formed, a function's signature.
- **A guideline that states a shape.** A section of a changed guideline whose content is the shape itself (a table or list of fields with what each holds, a format, a schema, a fixed layout) belongs in a pattern; the guideline keeps how to choose and do, and cites the pattern. A guideline may name a shape in passing or give a short example of the work; that is not a finding.
- **A pattern that guides a choice.** A changed pattern that weighs options, sets criteria or says when to use one shape over another holds guideline content; that part moves to a guideline, which cites the pattern.
- **A core that assumes a facet instance** (`guideline:standard-modules` § Facets). In a changed guideline or pattern inside a standard module, outside `conditional-parts/`: a statement or example that holds only for one facet instance of the work (one payload format, datastore, host or front door) and does not say so belongs in a conditional part for that facet instance. An example labelled with its format ("In JSON:") is not a finding. Changed files under `conditional-parts/` are read with the document they extend.
- **What is reviewed.** Every changed document of the `guideline` and `pattern` kinds (`guidelines/`, `patterns/`, and those homes inside a standard module).

## Findings

Per `pattern:review-findings`. A section in the wrong kind is `violation`, naming the section and the kind it belongs in; a section whose kind the test does not settle is `escalation`.
