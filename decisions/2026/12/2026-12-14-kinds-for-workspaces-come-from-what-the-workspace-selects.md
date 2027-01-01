---
decision_uuid: 8d75e3b4-9921-42a1-8d5c-b081fba6f804
decision_slug: 2026-12-14-kinds-for-workspaces-come-from-what-the-workspace-selects
title: "A kind held in workspaces comes from what the workspace selects"
record_schema_version: 1
scope: repository
decided_on: 2026-12-14
concerns: [repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks", part: "Decision, Declarations: an engine's root declaration may no longer hold a kind whose repository is workspace or group"}
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks", part: "Consequences, engines may declare kinds without waiting for a standard module: not a kind held in workspaces"}
related_records:
  - {record_kind: decision, record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, record_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {record_kind: decision, record_uuid: 04ab2a95-94d7-434e-9d8b-302d09d45cca, record_title: "Clearance and personal data are kernel kinds, held only in workspaces"}
---

# A kind held in workspaces comes from what the workspace selects

## Challenge Statement

An engine may define a kind whose records belong in its members' workspaces, declared `repository: workspace` in the engine's own root `record-kinds.yaml`; one engine does so today (`writing-convergence-engine` `record-kinds.yaml`, owned by the standards-driven-ai organization, https://github.com/standards-driven-ai/writing-convergence-engine/blob/78b6bb36fd64335a5339bcc5da1faa851b9ac21a/record-kinds.yaml). Every tool reads a repository's own declaration only from the repository it works on, so in a workspace nothing could create such a record (`engine-record new` offered no such kind) and nothing could check one (`engine-lint` in the workspace never read the engine's declaration). Two standard modules in the standards repository already declare kinds held in workspaces (`convergence-engine-standards`, owned by the standards-driven-ai organization, `standard-modules/result-kind/use-case/record-kinds.yaml` and `standard-modules/result-kind/technical-design/record-kinds.yaml` at commit 345522b873164c81cf2080ca367d343c317d0dc3, https://github.com/standards-driven-ai/convergence-engine-standards/tree/345522b873164c81cf2080ca367d343c317d0dc3/standard-modules/result-kind), and a workspace that selects them reads those kinds with both tools, since both read the kinds in force there, every selected standard module's included (`guideline:record-kind-standard` § Reading Declarations, rules 1 and 6).

## Decision

- **A kind held in workspaces (`repository: workspace` or `group`) is declared by the kernel, by a workspace itself, or by a standard module the workspace selects.** An engine, or the standards repository, that defines one puts it in a standard module it holds; a workspace selects that module at a pinned release, and both tools then read the kind there.
- **Lint refuses a kind held in workspaces in any other repository's own declaration** (`KIND_REPOSITORY`, which fails closed), naming the module route.

The rules: `guideline:record-kind-standard` § Reading Declarations, rule 6, and `artifact-types/registry.md` § Content Uses the Record Kinds, where a kind's records may sit. This narrows `decision:2026-11-26-record-kinds-are-extended-by-declaration`, under which an engine's root declaration could hold a kind of any repository.

## Rationale

The workspace is where these records live, so the workspace has to be able to read their kind, pinned, without depending on where a tool is run from. Selecting a standard module already gives exactly that, for every tool at once, with the version recorded in the workspace's lock; the standards repository's two modules already work this way. The alternatives each fixed only creation: reading the kinds of the repository a tool runs from made the current directory a hidden second input, and an explicit flag naming the declaring repository made it visible but still left lint unable to check the records. Neither pins the kind's version for the workspace.

A tripwire keeps the route from eroding: an engine's root declaration of a kind for workspaces declares something no workspace can see, so it is refused where it is written rather than discovered when the first record cannot be created. It uses `KIND_REPOSITORY`, the check that already keeps workspace kinds out of other repositories, so it cannot be configured away.

**When to revisit:** when an engine needs a kind for workspaces that cannot be released as a standard module; when a workspace needs many engines' kinds and selecting each module becomes a burden.

## Options Considered

### The workspace selects a standard module that declares the kind (chosen)

The defining engine (or the standards repository) holds a standard module declaring the kind and its template; the workspace selects it at a release.

**Advantages**

- `engine-record` and `engine-lint` both read the kind in the workspace, with no change to either.
- The kind's version is pinned in the workspace's lock, like every other standard it uses.
- Follows the existing route: the standards repository's `use-case` and `technical-design` modules already declare kinds for workspaces.
- No hidden input: the same command gives the same result wherever it is run.

**Disadvantages**

- The defining engine releases a module and the workspace syncs it before the first record can be made.
- Nothing yet generates a workspace ready to select such a module (`backlog:sample-workspace-from-the-kernel`, a template workspace the kernel would generate).

### `engine-record new` also reads the kinds the repository it runs from declares for workspaces

When `--root` is a workspace and the tool runs from another repository, it adds that repository's kinds held in workspaces.

**Advantages**

- Works at once, from the engine, with no module or selection.
- Needs no release step from the defining engine.

**Disadvantages**

- The current directory becomes a hidden second input: the same command succeeds from the engine and fails from the workspace.
- Lint in the workspace still cannot check the records.
- Nothing pins the version of the kind a record was made from.

### An explicit `--declared-by` flag naming the declaring repository

`engine-record new` takes a flag naming the repository whose own declaration supplies the kinds held in workspaces, and adds those kinds to the ones in force at `--root`.

**Advantages**

- The second input is stated; an engine's Taskfile can pass its own path.
- Keeps today's loading of one repository's declarations unchanged when the flag is absent.

**Disadvantages**

- Fixes creation only; lint still cannot check the records, and the version is still unpinned.
- One more argument to get right on every call.

## Consequences

- The engine that declares a kind for workspaces at its root (the Writing engine's `brief`, in the file cited above) moves it into a standard module it holds; until it does, its lint reports `KIND_REPOSITORY` on that declaration once it pins this kernel.
- `guideline:engine-extensions` § Declaring the Engine's Own Kinds and `guideline:record-kind-standard` § Where a Kind Lives and § Adding a Kind name the standard module route for a kind held in workspaces.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
