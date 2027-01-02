---
change_uuid: 01a2d48a-6eb6-76ca-863a-121b7156951f
change_slug: a-mark-records-no-source-and-ratify-takes-no-source
title: "A mark records no source, and ratify takes no --source"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [vocabulary, decision-records]
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
covers_documents: [{document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, effect: altered}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}]
requested_in: member-request
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
---

# A mark records no source, and ratify takes no --source

## Change

Builds rule 2 of `decision:2027-01-02-each-of-the-document-tools-flags-is-named-for-the-field-it-fills`: a mark is `{member_uuid, capability, ratified_on, stated_at}`, with `grant` and `covered_as` under a grant and `corrected_in` after a correction, and records no `source`. `RATIFICATION_MARK` refuses a mark that carries `source`, naming `stated_at`, and requires `stated_at` on every mark (`lint/checks.py`, `document_kinds.py`); lint no longer resolves a mark's `source` (`lint/runner.py`). `engine-document ratify` requires `--stated-at`, takes `ratified_on` from its UTC day unless `--date` is given, and refuses `--source` with exit 2, naming `--stated-at` (`documents/cli.py`, `documents/ratify.py`). No record in any repository of the organization carries a mark with `source`, so none is migrated. `guideline:members-and-grants` § Ratifying a Record, `artifact-types/registry.md` § Decision and § Change, and the decision, change and attestation templates say so. Tests: the mark tests in `tests/test_lint.py` and `tests/test_grants.py`, and each test that wrote a mark with `source`.

## Rationale

The maintainer asked for the naming pass on the document tool's `--source` flags; the drafted Decision recommends removing `ratify --source` and the mark's `source`, since every mark records `stated_at` and none names where it was signed. Kept in a Change of its own so it could be taken out had the maintainer preferred renaming the field; the maintainer approved the removal and ratified the Decision.

## Consequences

A mark has one form, and the flag that filled a field no record holds is gone. A caller passing `ratify --source` is stopped and told to give `--stated-at`.
