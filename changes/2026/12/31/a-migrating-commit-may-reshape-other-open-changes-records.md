---
change_uuid: 01a2cc6e-d64b-75e9-ae14-1a1324e43aef
change_slug: a-migrating-commit-may-reshape-other-open-changes-records
title: "A migrating commit may reshape other open Changes' records as the migration writes them"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: d97ccb4a-54d5-48a6-b1ca-ee518ad666a1, effect: added}, {document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, effect: altered}, {document_uuid: 077d8bb3-7cd3-49a7-9445-303ba052a088, effect: retired}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v4+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A migrating commit may reshape other open Changes' records as the migration writes them

## Change

A commit whose Change declares a record `migrated` may also change other open Changes' own records, each only as the migration chain writes it from its text in the commit's parent, with citations of records and headings the same commit renames rewritten to their new names, as `decision:2026-12-31-a-migrating-commit-may-reshape-other-open-changes-records-as-the-migration-writes-them` rules, revising § Decision of `decision:2026-12-15-each-commit-names-its-one-change-by-trailer`.

- The `commit-msg` hook leaves such records out when it chooses the commit's Change (`change_trailers.assignment`, `change_trailers.hook`, with the comparison in `change_trailers.record_reshaping` and the commit's renames read by `change_trailers.commit_renames`).
- `CHANGE_COMMIT_TRAILED` reports a commit that changes another open Change's record beyond what the chain and the commit's renames write, or under a Change that migrates nothing.
- `guideline:changes-and-commits` states the exception in § Which Change a Commit Belongs To and § The Checks. § Commits That Fail Lint on Their Own Tree no longer names it as pending.
- The backlog item that recorded the exception is retired.

## Rationale

The maintainer ruled that every commit of the pull request must pass the hook on its own tree, and that this exception is built now because the rename of governed files needs it. The exception is the one the backlog item set out: a migrating commit may reshape another open Change's own record, never a record that Change covers, checked over the range by running the migration on the record's earlier text. The maintainer then widened it to the citations a rename rewrites, since lint refuses a former name and the rename of governed files rewrites them in other Changes' records; each new name is read from the commit's own renames.

The Decision is written as the conforming standard's section on Decisions asks.

## Consequences

- A shape change, a pin move's `engine-migrate` included, is committed whole with the other open Changes' records in it, and every commit passes the hook on its own tree.
- A commit that edits another Change's record in any other way is still refused by the hook and reported by the range check.
