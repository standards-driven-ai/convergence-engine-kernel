---
decision_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb
decision_slug: 2026-12-19-every-configuration-key-is-read-through-one-layered-resolver-from-one-configuration-directory
title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"
record_schema_version: 1
scope: repository
decided_on: 2026-12-19
concerns: [repository-structure, change-control, efficiency]
decision_form: weighed
revises:
  - {record_kind: decision, record_uuid: 962d60ad-9d81-4cfe-91df-5509a8f56a91, record_title: "The group's configuration is one file in its workspace, read by one reader in a fixed order", section: Decision}
  - {record_kind: decision, record_uuid: 35b870ed-c707-4535-a884-868858a11cd1, record_title: "Configuration cascades by directory, the deepest file deciding", section: Decision}
  - {record_kind: decision, record_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, record_title: "Measurement that costs tokens or time is an advanced opt-in", section: Decision}
  - {record_kind: decision, record_uuid: fe7ab568-c5de-48b0-8388-75f00818b7bb, record_title: "A workspace override may only narrow the kernel and a safeguard, and may adjust a package either way", section: Decision}
  - {record_kind: decision, record_uuid: 9763ff34-76f3-48b7-93af-43bc1e4de430, record_title: "The kernel finds the group workspace from a machine setting, and group files are never written into engine repositories", section: Decision}
  - {record_kind: decision, record_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, record_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent", section: Decision}
related_records:
  - {record_kind: guideline, record_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, record_title: "Configuration"}
  - {record_kind: registry, record_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074, record_title: "Configuration Keys"}
---

# Every configuration key is read through one layered resolver, from one configuration directory per repository

## Challenge Statement

The kernel read its settings from eight files of three shapes: `.engine-review.yaml` and its git-ignored local copy, `.engine-lint.yaml`, `.engine-stop-guard.yaml`, `.engine-harness.yaml` and its local copy, the group's `group-configuration.yaml`, and the kernel's own `model-grades.yaml`, each with its own reader and its own rules for what a lower file may change. Three problems followed.

- **A kernel advance meant rewriting an engine's files.** An engine's `.engine-review.yaml` was a full copy of the scaffold's template, so a guardrail the kernel added, or a default it changed, reached an engine only when someone edited that engine's copy, and every such edit risked dropping the engine's own changes.
- **No one place knew the order.** Whether the group's value, a member's, a folder's or the repository's own applied was decided separately in each reader, so the same key could resolve differently on two machines or in two tools.
- **Nothing recorded who may change what.** A value that loosens a rule (sending a workspace's content to a service) was turned on by a field one reader checked, and the files that set the rules a change is reviewed under were protected by name, one name at a time.

## Decision

1. **One configuration directory per repository, `.engine-configuration/`**, holding one file per section (`{section}.yaml`) in these folders, each named for who manages it (`guideline:configuration` § The Configuration Directory):
   - `engine-managed/`: how the engine's tools work in this repository: what the battery reviews, what lint checks, the stop guard's conditions, the harness's model names. Only what differs from the kernel's defaults is written.
   - `group-managed/`: the owners' choices. At the group workspace's root, the group's; at any other repository's root, that repository's owners' (`repository.*` among them); in a folder, that folder's for the keys that cascade.
   - `members/{member_uuid}/`: a member's own values, in the group workspace only.
   - `presets/{preset_slug}/`: a named set of choices, at most one preset per section.
   - `local/`: this checkout's own values, git-ignored: private forbidden strings and terms, models a plan cannot run, paths on this machine.
2. **The kernel's defaults are files too**, `configuration-defaults/{section}.yaml` in the kernel, the kernel layer's own values. Everything else known of a key has one home, `registry:configuration-keys`: under the key's heading, its description, then the facts the resolver needs (where it may be set, how it combines, whether it governs, which grant turns it on, whether a member's value counts, the names it had before) in one fenced YAML block, which the resolver parses and every tool refuses to run on when it does not parse or fit the facts' shape (`pattern:configuration-directory` § A key's facts). A key's description, values and facts change together, so they share one home, and an agent looking a key up reads one section. The closed vocabularies those facts use are registries, as every kernel vocabulary is: the layers in their order (`registry:configuration-layers`), how a layer's value combines with the one beneath (`registry:configuration-combining-rules`) and the member classes (`registry:configuration-member-classes`); the facts name them and repeat none.
3. **One resolver reads every setting**, through the layers lowest first (`registry:configuration-layers`): the kernel's defaults; `engine-managed/` (a project's after the repository's); the selected standard modules; the group's presets, its `group-managed/` and the member's own; the repository's presets and its `group-managed/`; each folder's down to the path; `local/`; the machine's settings. A mapping is merged child by child and a null child removes one; anything else replaces; a guard list (`forbidden_strings`, `forbidden_terms`) gains each layer's entries and loses none. A key set where its facts do not allow it is refused, never passed over. The standard modules are those the lock in force names, read from the cache; a locked module missing there stops the read.
4. **One way to ask**: `engine-config get KEY [KEY …]` answers every key named in one call, `--section` answers a section, `list` every setting without descriptions unless asked, `describe` one key's facts and description, and `--json` is for tools. A tool reads through the same resolver from Python, so no agent is needed for a tool to read its settings. `engine-config set` changes a member's own value, or the group's, at the member's request and within what the member's grants allow; a tool that meets a setting a member may want changed offers it once, with three answers (on, off, or remind me later, which makes it again seven days on), as the battery does while nobody has chosen whether to measure its costs.
5. **Permissions.** A value that loosens a rule is turned on only with the mark of a member whose grant holds the key's capability (`{value, enabled_by: mark}`), checked against the grants wherever it is read. A file that sets the rules a change is reviewed under is root-signed, matched by its directory, and the root may delegate signing it with a grant holding `change-governing-configuration`. In a workspace the measurement switches are set by the group, in a root-signed file, and a member may turn one on for themselves but never off, so a measurement the root turns on cannot be turned off below it. A governing key is never read through the group workspace this machine acts for.
6. **The group may set anything for its own workspaces.** In the group workspace's root `group-managed/` or a group preset it may set a key the engines set and take an entry out of a guard list, except a key of one checkout or one machine. Taking a guard out, a kernel guard included, loosens the guards an engine runs on its output in the group's own workspaces, so the group can forgo a check it does not want on its own work; the resolver applies it only where members and grants govern. The guards on work on an engine or the kernel itself are never loosened: not in an official repository, and not in a contribution back to one; whoever wants them changed for their own work on an engine forks a copy and changes that. Each such value carries a warning, from the resolver, from lint (`GROUP_ENGINE_OVERRIDE`) and from `engine-config set`, since it could break an engine, and the group's `lint.yaml` and `stop-guard.yaml` are root-signed.
7. **An official repository holds its own settings.** The kernel, the standards repository and the engines read the group workspace this machine acts for only for a key that follows the member (`follows_member`: today how a member chooses to be cited, still capped by the repository's limit), so no one's workspace settings bear on how official repositories are worked on. Each official repository turns every measure on in its own settings, so every contribution to it is measured; a member trying it out may turn a measure off locally, and refusing a contribution made so is a backlog item. A session starting in one is told, before its first turn, where the group workspace is laxer (`engine-config notices`), and the repository's settings apply.
8. **The move rides the pin move.** `engine-migrate` moves a repository's old files into the directory in the pull request that moves its kernel pin, so the repository's files and the kernel that reads them change together. The working tree in the old layout is refused, naming the command; a commit in it holds no settings of its own, so the strictest defaults apply there. Two things are read in both layouts for a time, because a pin move cannot carry them: the group workspace, read by other repositories' kernels, which may move first, so the new reader also reads a group workspace still in the old layout until every group workspace has moved; and each checkout's git-ignored local files, which never travel in a pull request, so they are read as the new layout names them until that checkout runs `engine-migrate` (`backlog:remove-the-old-configuration-layout-reader`).
9. **No environment variable names a setting.** The workspace directory is `local.workspace_directory`, defaulting to `~/.config/convergence-engine/workspaces.yaml`. Workspaces are found only through that local, untracked configuration: no repository commits a pointer to a workspace, which would work only on the machine that wrote it and would name private paths to everyone who reads it, and lint refuses one (`WORKSPACE_PATH_TRACKED`). The workspace a session acts in follows the project being worked on, never the engine: one engine serves projects in many workspaces and has none of its own, and the group workspace this machine acts for gives an official repository only what follows the member.
10. **A member is defined once**, in the workspace that holds the members and grants. A workspace that names that workspace (`lint.members_and_grants_workspace_uuid`) holds no member record of its own, and lint refuses one there (`MEMBER_DEFINED_ONCE`), so a member who owns several workspaces is one record, their own settings have one home (`members/{member_uuid}/` in the group workspace), and no copy can drift from the record its grants are checked against.
11. **Framework content is an official repository's, by the one test of an official repository.** The first gate of the closed-question service (`decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates`) took a lint configuration as the mark of framework content; every repository now has `.engine-configuration/`, so it marks nothing. An official repository is the kernel, an engine or the standards repository, read from the identity or manifest file each already carries: the kernel its root `pyproject.toml`, naming the project `convergence-engine-kernel`; an engine its identity file, `engine.yaml`, at its root; the standards repository the manifest of a standard module under `standard-modules/`. Members and grants must also not govern it: it holds no `workspace.yaml`, and its settings name no identity file (`lint.workspace_identity_file`) and no members-and-grants workspace (`lint.members_and_grants_workspace_uuid`) (`guideline:members-and-grants` § Where Members and Grants Are Read, 1). The one test serves every tool that asks: a repository's content is framework content only when it passes at both the base commit and the change, and files or settings that cannot be read there make it none. Any other repository is treated as a workspace, and is sent only with its owner's permission.

## Rationale

The resolver is justified by correctness more than by tokens: one place knows the order, so every tool and every machine gets the same answer, and an engine writes only what it changes, so a kernel advance reaches every key the engine left alone without anyone editing its files. Folders named for who manages them make the rarely changed files visibly separate from the owners' choices: most people never change `engine-managed/`, and the name says so. Putting permissions into the grant system, rather than a second list of who may change what, keeps one authority for every capability. Letting the group change anything for its own workspaces, with a warning and never a refusal, respects that the workspaces are the group's while keeping its members from breaking an engine unknowingly; a guard the group loosens applies only to an engine's output in its own workspaces, never to work on the engine or the kernel, so the guards on that work hold for everyone who contributes to them; keeping official repositories on their own settings means a member who loosened their workspace still proposes changes under the rules the official repository holds, and the notice before the first turn tells them so before they write, not in review. Making the move part of the pin move removes the straddle for every file a repository owns; only the group workspace, which other repositories read before it moves, needs a reader of both layouts, for a bounded time.

**When to revisit:** if engines need settings sections of their own checked by the kernel's lint; if presets need to combine; if a third thing appears that must be read in both layouts because a pin move cannot carry it.

## Options Considered

### One configuration directory, layered by one resolver (chosen)

Every setting in `.engine-configuration/`, by section and by who manages it, read through one resolver over the kernel's default files.

**Advantages**

- A kernel advance reaches every key an engine left unset, with no edit to the engine.
- One answer for a key on every machine and in every tool, with `--explain` naming each layer that set it.
- An agent asks for every value it needs in one call, and a tool reads the same values with no agent.
- Who may change a file follows from its folder, and a loosening value carries the grant that permits it.

**Disadvantages**

- Every repository's configuration files move once, in its pin-move pull request.
- Longer paths in listings and diffs.
- The group workspace needs a reader of both layouts until it moves.

### Keep the files; let an engine override a copy assembled by a tool

A tool assembles `.engine-review.yaml` from the kernel's template and an engine's overrides.

**Advantages**

- No file moves.

**Disadvantages**

- A generated file must be regenerated and committed at every advance, and a hand edit to it is lost.
- Each reader still decides its own order; the group's file and the machine's stay separate mechanisms.
- With layering, no case remains that needs the assembled file.

### One configuration file per repository

Every key of every section in one file.

**Advantages**

- One file to open.

**Disadvantages**

- Who manages a key is not visible from where it sits, so the root-signed parts cannot be told from the owners' choices by path.
- Sessions rarely open a configuration file; a single file saves nothing they spend.

## Consequences

- `.engine-review.yaml`, `.engine-lint.yaml`, `.engine-stop-guard.yaml`, `.engine-harness.yaml`, their local copies, `group-configuration.yaml` and `model-grades.yaml` are gone; `engine-migrate` moves each repository's.
- `engine-config` replaces the group configuration's reader; the steward's code that reads the group's options adapts at its pin move.
- The keys are renamed `{section}.{key}`; an old name is refused naming the new one.
- The group's other settings no longer follow its members into an official repository; only the citation choice does.
- Each official repository turns every measure on in its own `group-managed/measurement.yaml`: the kernel's in this change, the standards repository's, each engine's and the steward's at their pin moves.
- A member's measurement switch in the old `group-configuration.yaml` moves to their own `members/{member_uuid}/measurement.yaml`.
- A repository with a lock reads settings only once its standard modules are synced.
- The flags that stand in for settings not yet built (`engine-migrate --existing-records-follow-templates`, `--number-pending-citations`, `--kernel-clone`) become settings when their pull requests land.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
