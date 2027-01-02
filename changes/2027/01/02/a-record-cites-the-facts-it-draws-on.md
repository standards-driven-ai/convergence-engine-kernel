---
change_uuid: 01a2d5d5-3cdc-716c-becd-897714887ab8
change_slug: a-record-cites-the-facts-it-draws-on
title: "A record cites the facts it draws on, and a source only where it is about it"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing]
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
covers_documents: [{document_uuid: 301a64f0-f823-4690-96f6-4280acdf8772, effect: added}, {document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, effect: altered}, {document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, effect: altered}]
requested_in: member-request
---

# A record cites the facts it draws on, and a source only where it is about it

## Change

Adds `decision:2027-01-02-a-record-cites-the-facts-it-draws-on-and-a-source-only-where-no-fact-would-serve`: a Decision, Change or backlog item relying on what a source says cites a fact drawn from it, and cites a source directly only when it is about the source. No field of those kinds is declared to cite a source, so none is added or removed. Lint refuses a source named in a field that names any kind, other than `retires`, which ends it (`REFERENCE_OBJECT`, `lint/checks.py`): a Decision's `revises`, `extends` or `carries_forward`, a Change's `conforms_to`, a backlog item's `discovered_by_document`. `guideline:sourcing-and-citation` § A Record Cites Facts, and a Fact Cites Sources states the rule for sessions, and `backlog:source-documents` closes the question it left open. Tests: `tests/test_records_cite_facts.py`, each field both ways, and a fact citing a saved vendor page reaching the page's URL and reading time through the source's `obtained_from`.

## Rationale

The maintainer approved the ruling and its consequence for vendor claims; a fact is the one place a conclusion from a source is stated and rechecked, so a record citing it cannot draw a different one.

## Consequences

A record that relies on a source waits for a fact to be drawn from it. A new record's vendor claim cites such a fact; existing sealed records stay as they are. A citation in a record's text is not checked by a program.
