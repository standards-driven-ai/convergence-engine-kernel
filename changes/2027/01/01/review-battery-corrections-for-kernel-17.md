---
change_uuid: 01a2cf5d-19d3-76f8-ac2f-0d6a939597b6
change_slug: review-battery-corrections-for-kernel-17
title: "Corrections the review battery found in kernel #17"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: corrected}, {document_uuid: 93eaa837-00dc-435d-a472-2bb9c2d02562, effect: corrected}, {document_uuid: 14760402-62d2-4727-8760-9328b0f4481a, effect: corrected}, {document_uuid: 44ffa366-dff3-4585-acd6-35799c6e24e2, effect: corrected}, {document_uuid: 86aa5fe0-2245-4f49-a10b-ef823bc1cb80, effect: corrected}, {document_uuid: a2e12579-cb6c-4d1e-878a-6ea61e3b6202, effect: corrected}, {document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, effect: corrected}, {document_uuid: 7670a294-7ca8-4258-8759-7f0dbcb3c809, effect: corrected}, {document_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9, effect: corrected}, {document_uuid: 06dcfea7-20e0-40d3-854f-83bf358389a2, effect: corrected}, {document_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074, effect: corrected}, {document_uuid: 424482e2-51fd-42a4-b7fe-30ed87952d77, effect: corrected}, {document_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b, effect: corrected}, {document_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, effect: corrected}, {document_uuid: 5f9e08fb-8516-49c0-98b5-67442a77a9a4, effect: corrected}, {document_uuid: 77b5a85d-5353-431b-a66c-522aeab4ce5e, effect: corrected}, {document_uuid: 06f5f420-868a-41df-bb34-18fc19554550, effect: corrected}, {document_uuid: 89e87d36-d5e1-4329-bd53-6c181a8708fb, effect: corrected}, {document_uuid: 9867779f-ed75-4379-9b3a-ad0267db1940, effect: corrected}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
---

# Corrections the review battery found in kernel #17

## Change

The findings of the review battery's first run over kernel #17 that need no ruling are corrected, each changing no ruling:

- **Names left by the rename.** `GrantRecords` and `grant_records` become `GrantsAndMembers` and `grants_and_members`, which hold members as well as grants; docstrings name `known_documents` and `document_histories`; the version index's indexes are named `…_by_document`; the `versions` task lists the subcommands `engine-versions` has; the correcting effect is one constant, `versions.change_records.CORRECTING_EFFECT`, and `commit_checks` compares against `ALTERING_EFFECT`.
- **Owners named, drift removed.** The change template names `registry:change-effects` instead of copying its values; the grant template points to `guideline:members-and-grants` § Grants, rule 3 for the wildcard; the release-tag form in `artifact-types/registry.md` and `registry:configuration-keys` names `guideline:versioning` § Release Tags; `registry:change-effects` cites § Citations; `guideline:harness-support` points to `pattern:agent-definition-source` § Shape.
- **What the standards say.** `artifact-types/registry.md` states the record side as `decision:2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time` rules it, and a mark with no grant leaves `grant` out; `CLAUDE.md` cites both sections of `guideline:session-conduct` it rests on, gives `retitle` without its flags, and the README lists `engine-lint commit-timezone`.
- **Outside claims.** Which hooks git runs for a rebase, a merge and a cherry-pick is cited to git's githooks page, and `guideline:changes-and-commits` no longer says a merge runs no pre-commit hook: the commit that concludes a merge with conflicts runs it. The backlog items cite what they rest on, or ask it as an open question; a delegate's rendering in each harness is marked `TODO(verify)`; the models tested on the maintainer's statement cite the Decision that records it; the IETF's blocking of a dangling citation is cited to the RFC Editor Queue.
- **Decisions.** Reasons in the Decision sections of `decision:2026-12-31-an-agent-never-recommends-deferring-decided-work-and-reports-each-item-built-or-blocked` and `decision:2026-12-31-a-default-that-adds-friction-says-how-to-change-it-and-the-risk` move to their Rationale; `decision:2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut` drops a reason from its ruling and two restatements from its Rationale; `decision:2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time` point 7 drops the spent instruction to rename in place and the schema-version sentence its Consequences own; `decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap` drops the measurements no reader can check; `decision:2026-12-28-our-own-files-are-cited-by-repository-and-path` gives its reason for any host without a claim about other organizations; `decision:2026-12-31-commits-are-dated-in-utc-unless-a-group-names-its-zone` cites git for the hooks a rebase runs. Each mark names the correcting commit (`guideline:members-and-grants` § Ratifying a Record, 4).

## Rationale

The battery gates the merge: a `violation` is corrected before the pull request is ready. These corrections change no ruling, so each ratified Decision keeps its mark under `decision:2027-01-01-a-correction-keeps-a-decisions-mark-and-the-mark-names-the-correcting-commit`; the findings that ask for a ruling are put to the maintainer instead.

## Consequences

- The version index's cache is rebuilt under new index names only where it is made afresh; an existing one keeps its old names until its format mark changes, which no query reads.
- The battery runs again over these corrections.
