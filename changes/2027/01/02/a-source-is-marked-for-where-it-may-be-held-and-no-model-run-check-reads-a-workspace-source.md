---
change_uuid: 01a2d4bb-c351-74f2-b88d-8cafaf37c495
change_slug: a-source-is-marked-for-where-it-may-be-held-and-no-model-run-check-reads-a-workspace-source
title: "A source is marked for where it may be held, and no model-run check reads a workspace source"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing, privacy]
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
covers_documents: [{document_uuid: d786a9e5-76db-4770-ab23-ac8dc35026d6, effect: added}, {document_uuid: 48a10d6d-80c9-4fac-b6a2-7ab2dc65862a, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: f08474f1-bad5-4b1c-a301-064b09226542, effect: altered}, {document_uuid: 01a2d349-3846-70f3-a110-febe1958cce8, effect: migrated}, {document_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, effect: altered}, {document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, effect: altered}, {document_uuid: bf604c0c-0bc7-496a-84f8-7575c4f107ef, effect: added}, {document_uuid: 547b7564-fa9d-4c48-a27f-8459f8822275, effect: altered}, {document_uuid: baff4ef4-f583-4492-8f10-b1eec3923d8d, effect: altered}, {document_uuid: 34db04c8-e60f-4478-902b-e2aa3e7fa1e8, effect: altered}, {document_uuid: ddf9647e-ee94-41a7-9382-e39005900fdd, effect: altered}, {document_uuid: 2451fd4a-0237-46f2-b61b-7d8fbdff4493, effect: altered}, {document_uuid: 1dc0951f-b0dd-4d4b-af15-547f5496781a, effect: altered}, {document_uuid: d8cb43b9-6acc-444f-bf1c-e124534f3b89, effect: altered}, {document_uuid: 0eee0a4c-8b95-40a0-b1fc-3a2565d0dc13, effect: altered}, {document_uuid: 6f8c47f4-8b78-4dc5-9e22-91d375f97537, effect: altered}, {document_uuid: f99232d2-c560-4412-81a8-1928dec1b56b, effect: altered}, {document_uuid: e55798d0-ebf2-4e66-8306-81cddfd8279b, effect: altered}, {document_uuid: 6ffc9abf-b555-4c8e-aa5f-60da94dd98a8, effect: altered}, {document_uuid: 4009fe65-90e6-459f-8e38-517403563aaf, effect: altered}, {document_uuid: 8390e387-6e18-4442-8665-c6957c90fca6, effect: altered}, {document_uuid: 38affd2b-60f4-4944-8424-5c6cb7c085a7, effect: altered}]
requested_in: member-request
---

# A source is marked for where it may be held, and no model-run check reads a workspace source

## Change

Adds `decision:2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-no-model-run-check-reads-a-workspace-source`, unratified, and `registry:repository-classes` (`engine`, `workspace`, `group`). The source kind rises to version 2 with a required `repository` marking, written by `engine-document new source` (`workspace` in a workspace, `engine` elsewhere, or as `--repository` gives it, refusing a marking for a workspace outside one) and added to existing sources by the `engine-migrate` step `sources-carry-a-repository-marking`; the kernel's one source is migrated to `repository: engine`. `KIND_REPOSITORY` refuses a source marked for a workspace outside one. The review battery holds workspace sources (any source in a workspace, or one marked `workspace` or `group`) apart from the files it reviews: out of the diff, the closed questions and every reviewer's reading, listed by path in the review context and `engine-review scope`, and still scanned for forbidden strings (`review/hybrid/disclosure.py`, `review/battery.py`, `review/selection.py`, `review/context.py`, `review/forbidden.py`); the reviewer templates, and the agent definitions rendered from them, say never to open one. The disclosure gate no longer takes a workspace's lint configuration for framework content. `artifact-types/registry.md` § Source writes the privacy rule in with the kind, and `guideline:review-battery` says what the battery holds apart. Tests: `tests/test_source_privacy.py`. `backlog:source-documents` records what the kind's second part built and what stays open, and `backlog:source-unedited-checks-nothing-without-a-default-branch` records a gap found on the way, with the behaviour unchanged.

## Rationale

The maintainer approved a privacy marking on each source read by the disclosure check, with the agreed privacy rule written into the kernel with the kind, and ruled that no model-run check reads a workspace source's content, which the program checks check instead; the Decision's text waits for the maintainer's approval.

## Consequences

A workspace's received text reaches no model through the review battery, and an official repository cannot hold a source marked for a workspace. A workspace whose `.engine-lint.yaml` names its identity file now needs its owner's permission before the battery sends anything to the closed-question service.
