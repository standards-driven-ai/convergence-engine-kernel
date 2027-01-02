---
decision_uuid: 301a64f0-f823-4690-96f6-4280acdf8772
decision_slug: 2027-01-02-a-record-cites-the-facts-it-draws-on-and-a-source-only-where-no-fact-would-serve
title: "A record cites the facts it draws on, and a source only where no fact would serve"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:37:25.787000Z"}
extends:
  - {document_kind: decision, document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, document_title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources"}
  - {document_kind: decision, document_uuid: e2edbef0-5fb1-4f46-9aa9-91857558d348, document_title: "A source names no document it bears on, since links point one way"}
---

# A record cites the facts it draws on, and a source only where no fact would serve

## Challenge Statement

A source keeps what was read, as it was read, and a fact states one thing concluded from sources and cites them in `cited_sources` (`decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources`). A source names no document it bears on (`decision:2027-01-02-a-source-names-no-document-it-bears-on`), so the link runs from whatever draws on it. Whether a Decision, a Change or a backlog item that relies on what a source says cites the source or a fact drawn from it is not ruled (`backlog:source-documents`). No field of those kinds is declared to cite a source, and `engine-document` refuses one (`--cites` names no kind without a `cites_` field for it), but the open reference fields, which name any kind, take a source as readily as a Decision: a Decision's `revises`, `extends`, `carries_forward` and `retires`, a Change's `conforms_to` and a backlog item's `discovered_by_document`. A record citing a source directly leaves each reader to work out, again, which part of the received text it rests on and what it concludes, and two records drawing on the same source can conclude differently with nothing to show it.

## Decision

**A record cites the facts it draws on, and a source only where no fact would serve.** A Decision, Change or backlog item that relies on what a source says cites a fact drawn from that source; the fact cites the source. A missing fact is extracted first. A record cites a source directly only when the record is about the source itself, such as a backlog item to replace it.

How a session applies it: `guideline:sourcing-and-citation` § A Record Cites Facts, and a Fact Cites Sources.

## Rationale

A fact is the one place a conclusion from a source is stated, dated and given a recheck; a record that cites it inherits all three, and a record that cites the source repeats the work of concluding and can conclude differently. Going through the fact also keeps a source's standing where it is read: when a later source supersedes one, the facts citing it are what must be rechecked, and a record citing facts is found through them.

The kernel can tell a field that cites from one that acts on what it names. A field declared to name sources, a fact's `cited_sources` and a source's `supersedes`, is about sources by declaration. `retires` ends what it names, so a record that retires a source is about that source. Every other open reference field says the record builds on, revises, conforms to or was found through what it names, which for a source is relying on what it says: a fact serves there, so lint refuses a source in it. A citation in a record's text is read by no field and stays the writer's to keep to the rule, checked by review.

**When to revisit:** when a record must rely on a source no fact can be drawn from, such as a binary item whose content cannot be stated; or when a kind gains a field that acts on a source other than by ending it.

## Options Considered

### A record cites facts; a source only where the record is about it (chosen)

**Advantages**

- One conclusion per fact, shared by every record that relies on it, so records cannot silently disagree on what a source says.
- A superseded source leads to the facts to recheck, and through them to every record resting on it.
- Lint enforces the fields, with no field added.

**Disadvantages**

- A record that relies on a source waits for a fact to be extracted first.
- A citation in a record's text is not checked by a program.

### A record cites a source directly, or a fact, as the writer chooses

**Advantages**

- No fact to extract before a record can rely on a source.

**Disadvantages**

- The conclusion a record draws is stated only in that record, and two records can draw different ones from the same text.
- A superseded source shows no record to recheck, since records citing it directly are found only by searching their text.

### A `cites_sources` field on Decisions, Changes and backlog items

**Advantages**

- A direct citation is typed and found by the context tool.

**Disadvantages**

- It makes citing a source the easy path, which the ruling means to be the exception, and it would need a way to tell a record about the source from one relying on it that a field cannot give.

## Consequences

A new record's vendor claim cites a fact drawn from a saved source, and the fact is backed by the source's URL (the source's where-it-came-from field, with when it was read). Existing sealed records stay as they are.

That field is `obtained_from` (`decision:2027-01-02-each-of-the-document-tools-flags-is-named-for-the-field-it-fills`). Lint refuses a source named in an open reference field other than `retires` (`REFERENCE_OBJECT`): a Decision's `revises`, `extends` or `carries_forward`, a Change's `conforms_to`, a backlog item's `discovered_by_document`, and the like in any kind. The question `backlog:source-documents` left open is closed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
