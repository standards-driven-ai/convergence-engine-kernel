---
decision_uuid: 8d5184cc-5833-47d8-9829-ca540035f1b4
decision_slug: 2027-01-02-a-sources-standing-is-computed-from-later-records-and-a-source-not-current-fades
title: "A source's standing is computed from later records, and a source that is not current fades from usual answers"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [sourcing, decision-records]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
extends:
  - {document_kind: decision, document_uuid: 0bfa7e9a-f571-4c60-8047-3cd5032f21c6, document_title: "A source records its form, where its information came from, and a standing that lets it fade"}
  - {document_kind: decision, document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, document_title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources"}
  - {document_kind: decision, document_uuid: 23e42655-b1ef-4393-b86f-00c5767d0016, document_title: "Living documents store a status named for its vocabulary; a sealed record's standing is computed"}
---

# A source's standing is computed from later records, and a source that is not current fades from usual answers

## Challenge Statement

`decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing` rules that each source carries a standing that says how far it may be relied on, and that sources fade from usual context requests unless relevant, so that a thought captured and later discarded does not come back as guidance. The source kind built under `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources` is sealed once it reaches the default branch (`decision:2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-in-full-before`), so it cannot store a standing that later changes; and it is signed by no capability, so the computed standing every other sealed record has shows it as draft for ever. Nothing yet says how a later document ends a source, and `engine-context-retrieval` returns every source as readily as a standard.

## Decision

1. **A source's standing is computed, never stored**, as a sealed record's is (`decision:2026-11-26-status-fields-are-named-per-vocabulary`), and named for what a source is: `current`, `superseded` or `discarded` (`registry:source-standings`).
2. **A later source supersedes an earlier one** by naming it in `supersedes`, which takes sources alone: the same thing read again, a newer version of a page, a later statement on the same question. The earlier one is then `superseded`. At most one source supersedes a given source (`ONE_SUCCESSOR`). `engine-document new source --supersedes <uuid>` writes it, and refuses a UUID that is not a source's.
3. **A record in force discards a source** by naming it in its existing `retires` field: a ratified Decision that rules the source is no longer to be relied on. It is then `discarded`. Nothing new is declared for it.
4. **A source is in force once it reaches the default branch, without a mark**, because no capability signs it; lint on a branch treats it as it will be once merged, as it does a mark. So a source that supersedes another ends it once merged, and a source not ended by anything in force is `current`.
5. **The context tool leaves a source that is not current out of its usual answers**: `governs`, `cited-by`, `reach`, `trace`, `gather`, `topic` and `find`. Each answer says how many it left out and that `--with-faded-sources` gives them. A source named as a subject is always answered, and `show` and `read` give any source with its standing (`superseded by source:…`, `discarded by decision:…`).

The rules a session follows: `artifact-types/registry.md` § Source and § Computed Standing.

## Rationale

A source holds what was read at one time, so what changes later is not the source but what is known beside it: a later reading, or a ruling that it should not be relied on. That is what the kernel's relationship fields already record for sealed records, and computing standing from them keeps the one home of each fact in the later document that states it, never a second copy in the source, which could not be edited anyway. So the design reuses the kernel's meanings where they match: `supersedes` means a later record of the same kind takes an earlier one's place, which is exactly a later reading of the same thing; `retires` means a record in force ends another with nothing in its place, which is exactly discarding a thought. The computed standings map onto the three a source needs (active to current, superseded to superseded, retired to discarded), and the source vocabulary gives them names a reader of sources expects, since a source is neither ratified nor retired in the sense a standard is.

A source names no document it bears on: the documents that rely on a source cite it. `supersedes` does not break that, since it names no document that relies on the source, only the earlier source the later one replaces; it is lineage between two readings, of the same kind, and states nothing about relevance. A discarding names the source from the record that rules on it, so the source still names nothing.

Treating a source as in force once merged follows from its being signed by no capability: the mark exists to show a member with the right grant put a record into force, and a source is put into force by nobody, only saved. Without it every source is draft and no supersession between sources ever counts.

Fading by default and giving the rest on request keeps old material available without letting it lead. Leaving a source out silently would hide that the answer is partial, so the answer counts what it left out; a subject asked about by name is answered in full, since the caller has said it is relevant.

**When to revisit:** when a source needs to be ended by something other than a later source or a record in force, such as an expiry date; when two sources in force are found to supersede one another in the wrong order, since their order is not yet checked (a source has no `decided_on`); or when a fading answer is found to hide a source a session needed.

## Options Considered

### Computed from `supersedes` between sources and `retires` in a record in force (chosen)

Standing computed as for any sealed record, with the two relationships the kernel already has.

**Advantages**

- Reuses the computed standing, its checks (`ONE_SUCCESSOR`, `RELATION_TARGET`, `RELATION_ENDED`, acyclic chains) and its code; nothing new to keep in step.
- The source stays sealed and names no document that relies on it.
- Discarding needs a record in force, so a thought is put aside by a ruling a member signs, not by anyone saving a file.

**Disadvantages**

- A source marked `supersedes` names another document, which readers may take for a citation; the field's meaning must be stated where the kind is.
- Two sources' order is not checked, since a source has no decided day.

### A stored `source_standing` field

**Advantages**

- The standing is read from the source itself.

**Disadvantages**

- A source is sealed once merged, so its standing could never change; and a second copy of what later documents state would drift.

### Discarding and superseding only by a Decision

**Advantages**

- One way to end a source, and every ending signed.

**Disadvantages**

- A routine re-read of a page would need a Decision, and the later reading would not say what it replaces.

## Consequences

Sources that are superseded or discarded stop appearing in usual context, and a count says they were left out. A source now shows as `current` rather than draft once merged. The context index is rebuilt once, since what it stores for a source changes. A later step could check the order of two sources from their time-ordered UUIDs.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
