---
change_uuid: 01a2d47c-375d-769c-8232-084ce5d76e83
change_slug: a-sources-standing-is-computed-and-a-source-not-current-fades
title: "A source's standing is computed from later records, and a source that is not current fades"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing, decision-records]
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
covers_documents: [{document_uuid: 8d5184cc-5833-47d8-9829-ca540035f1b4, effect: added}, {document_uuid: 602611bc-1d4d-4350-8c68-54c3dad18604, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}]
requested_in: member-request
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
---

# A source's standing is computed from later records, and a source that is not current fades

## Change

Adds `decision:2027-01-02-a-sources-standing-is-computed-from-later-records-and-a-source-not-current-fades` and `registry:source-standings` (`current`, `superseded`, `discarded`). The source kind gains `supersedes`, sources alone, written by `engine-document new source --supersedes <uuid>`, which refuses any other kind; a record in force discards a source through its existing `retires`. A sealed kind signed by no capability is in force once on the default branch, in lint (`DocumentSummary.in_force_once_merged`, read by the relationship checks) and in the context index (whose schema moves to 10, so it rebuilds once). `standings.py` maps a computed standing to a source's. `engine-context-retrieval` shows a source's standing in its own words and leaves a source that is not current out of `governs`, `cited-by`, `reach`, `trace`, `gather`, `topic` and `find`, saying how many it left out, unless `--with-faded-sources` is given or the source is a subject. `artifact-types/registry.md` § Source and § Computed Standing say so. Tests: `tests/test_source_standing.py`.

## Rationale

The maintainer approved a computed standing for sources that fades them from usual answers, with the design reusing the kernel's relationship fields and standings where the meaning matches, and ratified the Decision.

## Consequences

A superseded or discarded source no longer comes back as guidance in context, and the answer counts what it left out. A merged source shows as `current` rather than draft.
