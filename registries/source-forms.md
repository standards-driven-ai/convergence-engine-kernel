---
registry_uuid: 4a6067ca-02e7-428e-b5c2-438429cfc8c2
registry_slug: source-forms
title: "Source Forms"
document_schema_version: 2
standing: active
---

# Source Forms

What a source is, as stored, held in its `source_form`: one value for every source (`decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources`, carrying out `decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing`; the ninth, `test-result`, and a template part for each form: `decision:2027-01-02-each-source-form-has-a-template-over-a-common-base-and-a-test-result-is-a-form`). The form names what was saved, never what it is about or how far it may be relied on. A source that fits no form is a form to consider adding, never a reason to force it into the nearest one.

| Value | Meaning |
| --- | --- |
| `conversation-record` | A conversation as it took place: a transcript, a chat's export, notes taken while it went on. A summary written afterwards is a `working-document` |
| `working-document` | A document as it stood while someone worked in it: a draft, notes, a plan. The finished text sent to its readers is `outbound-text` |
| `outbound-text` | A text as it was sent or published to its readers: a message, a letter, a post, a submitted form |
| `surface-capture` | What a surface showed at one moment, as shown: a web page, a screen, a listing, a dashboard. A file the surface offered for download is a `received-document` |
| `research-report` | An account of research done to answer a question: what was asked, how it was studied, what was found and concluded, such as a study, a measurement or a comparison of options |
| `statement` | What one party stated was so, at a time, as stated: a member's statement, a vendor's answer. An exchange between parties is a `conversation-record` |
| `compilation` | Items gathered from several sources into one: a list, a table, a dataset, a bibliography. One party's single account is not a compilation |
| `received-document` | A document received whole from another party, as received: a specification, a contract, a manual, a downloaded file |
| `test-result` | The result of a test run where no documentation says how a tool behaves (`guideline:sourcing-and-citation` § Where No Documentation Says, Test): the day it ran, the tool and its version and the steps in its header, the outcome observed as its text. A test our engines' agents or members ran is a `test-result`, a test of a vendor's behaviour included, whoever relays the result; a test a party outside our engines ran and reported is a `research-report` or a `statement`, and a vendor's documentation is cited as documentation; a measurement made to compare options is a `research-report` |
