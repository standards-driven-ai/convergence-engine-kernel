---
decision_uuid: d786a9e5-76db-4770-ab23-ac8dc35026d6
decision_slug: 2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-a-model-run-check-reads-a-workspace-source-only-where-its-model-is-cleared
title: "A source is marked for where it may be held, and a model-run check reads a workspace source only where its model is cleared"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [sourcing, privacy]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:37:25.787000Z"}
extends:
  - {document_kind: decision, document_uuid: 0bfa7e9a-f571-4c60-8047-3cd5032f21c6, document_title: "A source records its form, where its information came from, and a standing that lets it fade"}
  - {document_kind: decision, document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, document_title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources"}
---

# A source is marked for where it may be held, and a model-run check reads a workspace source only where its model is cleared

## Challenge Statement

A source holds what was received, as received, and a workspace's sources hold its own content, personal data among it. `backlog:source-documents` records the privacy rule the source proposal set and the maintainer agreed, to be sealed in the kernel with the kind, and `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources` declared the kind for any repository, since the kernel and the engines keep sources of their own. Nothing yet tells an official repository's source from a workspace's, nothing stops a workspace's source being committed to an engine, and the review battery sends every changed file to its reviewers and to the closed-question service, a source's received text included.

## Decision

1. **Each source carries a `repository` marking**, one value of `registry:repository-classes`: `engine` (may be held anywhere, and holds no personal data), `workspace` or `group` (held only in a workspace). It is required, and `engine-document new source` writes `workspace` in a workspace and `engine` elsewhere unless `--repository` says otherwise. The source kind rises to version 3; `engine-migrate` marks an existing source the same way. A source marked `workspace` or `group` outside a workspace is refused, as a workspace kind's document is (`KIND_REPOSITORY`).
2. **No reviewer or closed question whose model isn't cleared for that workspace's private information reads a workspace source. No model is cleared until a clearance is recorded** (`backlog:a-workspace-owner-clears-models-for-its-private-information`). This holds for a review-battery reviewer, any guardrail a model runs and the closed-question service alike, whatever else a workspace's owner has permitted: the permission to send a workspace's content clears no model for its sources. A workspace source is a source in a workspace, or a source marked `workspace` or `group` wherever it sits. It is checked by the program checks alone: lint and the forbidden strings. A source in an official repository, marked `engine`, is read by the reviewers as any changed file is. The battery holds workspace sources apart from the files it reviews, leaves them out of the diff and of every closed question, lists them in the review context by path for the reviewers never to open, and still scans them for forbidden strings (`review/hybrid/disclosure.py`). A reviewer's shell allows the context tool only as `engine-context-retrieval --for-model-run-check`, which leaves every workspace source out of its answers and refuses an answer that would still carry one's text.
3. **The privacy rule, sealed with the kind:** a session may read a source to check or to learn; nothing derived from a source leaves its workspace except through a cleared document or, where the engine defines none, a result ratified by a member who can speak for that workspace; a program's sign-off never counts; whatever a session that read a source hands on is workspace content until then.

The rules a session follows: `artifact-types/registry.md` § Source.

## Rationale

The marking is the source's own statement of where it may go, read by a program, so the check that keeps a workspace's source out of an engine, and the gate that keeps it from a model, need no judgment. It reuses the kernel's existing classes of repository and the check that already keeps a workspace kind's documents out of an official repository, so a source marked for a workspace is held to the same rule as any workspace document. The kind stays declared for any repository, since the kernel and the engines hold sources of their own, which the marking `engine` names.

A model-run check reads what it is sent, and its output is a model's account, which cannot be shown to carry nothing of what it read; the privacy rule lets only a cleared document or a member's ratified result carry anything out of a workspace, and a program's sign-off never counts. So a workspace source is checked by the checks whose behaviour is fixed and whose output carries no content: lint and the forbidden strings. The gate fails closed: it takes every source in a workspace as a workspace source, whatever its marking, and a source marked for a workspace as one wherever it sits, so neither a wrong marking nor a misplaced file opens it. Whether a repository is a workspace is read at both ends of the change, so a change can neither hide nor expose its own sources.

**When to revisit:** when a model-run check is found that can be shown to carry nothing of a source out, such as one run inside the workspace whose output stays there; when a harness can keep a reviewer's own file-reading tools from a path, so no instruction is needed; or when a source needs a marking finer than where it may be held.

## Options Considered

### A marking on each source, read by lint and the review battery (chosen)

**Advantages**

- One field says where a source may go, and programs enforce it both ways: lint where it is held, the battery what reads it.
- The kernel and engines keep their own sources, marked `engine`, read by reviewers as before.

**Disadvantages**

- A required field on every source, and a migration for those already saved.
- A reviewer's own file-reading tools are still kept from a workspace source by its instructions; its shell and its context tool refuse one.

### The source kind held only in workspaces (`repository: workspace`)

**Advantages**

- The existing kind-level check keeps every source out of an official repository with nothing new.

**Disadvantages**

- The kernel and the engines could hold no sources, though they rely on them (a test result, a vendor's page).

### Leaving privacy to the workspace permission the battery already reads

**Advantages**

- Nothing new: a workspace whose owner permits sending content sends its sources too.

**Disadvantages**

- A model would read a workspace's received text whenever its owner permits the rest, which the privacy rule does not allow.

## Consequences

Until a clearance is recorded, a workspace's sources reach no model through the battery, and an official repository cannot hold one marked for a workspace. Every source carries `repository`; the kernel's own is marked `engine`. The review context and `engine-review scope` list workspace sources by path. Since the battery must tell a workspace to hold its sources apart, the disclosure gate reads the same signal: a repository whose `.engine-lint.yaml` names a `workspace_identity_file`, at the base or in the change, is a workspace and no longer framework content, so it sends nothing to the closed-question service without its owner's permission.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
