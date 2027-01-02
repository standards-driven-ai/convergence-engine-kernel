---
change_uuid: 01a2d42b-c56c-776b-8280-43ef9e01878c
change_slug: a-merge-resolves-conflicts-mechanically
title: "A merge resolves conflicts mechanically, and a change of meaning is its own commit under a Change"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: dfea4f3f-0b11-4bcc-8f7d-ef790f119a5c, effect: added}, {document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T02:03:14.082000Z"}
---

# A merge resolves conflicts mechanically, and a change of meaning is its own commit under a Change

## Change

Adds `decision:2027-01-02-a-merge-resolves-conflicts-mechanically-and-a-change-of-meaning-is-its-own-commit`, unratified, extending `decision:2027-01-01-merge-commits-count-toward-no-change`, and states it in `guideline:changes-and-commits` § Merges, Squashes and Rebases: a merge resolves conflicts mechanically only, and a change of meaning is made in a commit of its own under its Change.

## Rationale

The maintainer ruled that a merge may proceed without touching a Change only where its resolution is purely mechanical, and that a change of meaning is part of the Change. The Decision's text waits for the maintainer's approval.

## Consequences

A session resolving a conflict has a test for what the merge may do; no tool checks it, since telling a mechanical resolution from a change of meaning takes reading both sides.
