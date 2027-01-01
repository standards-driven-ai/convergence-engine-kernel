---
guideline_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5
guideline_slug: configuration
title: "Configuration"
record_schema_version: 2
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 99cc99cc-3e2c-457a-9858-ac3c3facb11a, record_title: "Every configuration key carries a description in its registry"}
  - {record_kind: decision, record_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, record_title: "Measurement that costs tokens or time is an advanced opt-in"}
  - {record_kind: decision, record_uuid: 35b870ed-c707-4535-a884-868858a11cd1, record_title: "Configuration cascades by directory, the deepest file deciding"}
  - {record_kind: decision, record_uuid: 962d60ad-9d81-4cfe-91df-5509a8f56a91, record_title: "The group's configuration is one file in its workspace, read by one reader in a fixed order"}
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
  - {record_kind: decision, record_uuid: 8a5608f6-980c-4278-941b-43c0af264442, record_title: "A member's own value counts by the key's class: never, always, when the group allows, or only to turn it on"}
---

# Configuration

How the settings the kernel's tools read are kept, layered, read and changed: where each lives, which value applies, who may change it, and how a repository moves to the configuration directory. Read it before adding or renaming a setting, before setting one for part of a repository, before reading or setting a member's preference, before acting in a workspace, and when someone asks what a setting does. Why it is shaped so: `decision:2026-12-19-every-configuration-key-is-read-through-one-layered-resolver-from-one-configuration-directory`.

## Every Key Is Described

1. **Every key a configuration file accepts is described in its registry**: the kernel's in `registry:configuration-keys`, under its section; an engine's own sections in a registry of its own. Each key has its own heading, its description and its facts (`pattern:configuration-directory` § A key's facts); its default is the kernel's value in `configuration-defaults/`, which `engine-config describe` prints.
2. **A description is written for someone without the context of its making.** It says what the setting controls and what each value does, in plain words, short enough to show as a tooltip beside the key. A key whose name could be read another way says so: `change_signer` takes `person` or `none`, not a member's name.
3. **A key inside another key's mapping is written `parent.child`** and described like any other. A parent whose children are names the repository chooses (a surface, a guardrail, a check ID) is described once, and its description names what its children are.
4. **A key is added or renamed in the same change as its registry entry, and a default in the same change in `configuration-defaults/`.** A reader that accepts a key nobody described is incomplete.

`engine-lint` flags any key in a repository's configuration files that the kernel does not describe, and in the kernel a key with no description (`CONFIGURATION_DESCRIBED`); every tool refuses to run while a setting's facts do not parse or fit their shape.

## Presented or Advanced

1. **A setting is advanced unless a member needs it up front.** An advanced setting exists, is described in its registry and can be found, but setup does not present it. Each setting is in one of three tiers (`registry:configuration-option-tiers`), among its facts (`tier`): asked at setup, given a default setup points to, or advanced.
2. **Setup presents only what must be chosen at the start**, points to where the rest can be reviewed, and walks through them only on request.
3. **A fixed safety value ships as a safe default** (a stall-detection threshold, for example) and is configurable as an advanced setting. Why: `decision:2026-11-24-most-configuration-options-are-advanced`.

## The Configuration Directory

1. **Every repository keeps its settings in `.engine-configuration/`**, one file per section, in a folder named for who manages it; the paths, the facts kept of each key and the forms a value takes: `pattern:configuration-directory`.
   - **`engine-managed/`** is how the engine's tools work here. Every repository has it, an engine, the kernel, the standards repository and a workspace alike. It changes with the engine or the kernel, rarely, and the root signs it (§ Permissions), so most people never change it; it names only what differs from the kernel's defaults.
   - **`group-managed/`** is the owners' choices: in the group workspace's root the group's; at any other repository's root its owners' (in a workspace the group, in an official repository its maintainers); in a folder, that folder's values for the keys that cascade.
   - **`members/{member_uuid}/`** is a member's own values, in the group workspace only (§ A Member's Own Value); **`presets/{preset_slug}/`** a named set of choices; **`local/`** this checkout's own values, never committed: private forbidden strings and terms, models a plan cannot run, paths on this machine.
2. **The kernel's defaults and its facts about each key are the kernel's own**: the defaults in `configuration-defaults/`, and each key's facts under its heading in `registry:configuration-keys`, beside its description (`pattern:configuration-directory` § A key's facts); a repository changes a value, never a fact. A renamed key's old name is refused naming the new one.
3. **An engine's own settings** sit in a section named for the engine (`group-managed/{engine_slug}.yaml`), described in the engine's own registry; the kernel's lint does not check them.

## Layers

1. **A setting resolves through its layers, lowest first** (`registry:configuration-layers`), each layer that sets it changing the value beneath:
   1. the kernel's default;
   2. `engine-managed/`, the repository's, then a project's;
   3. each selected standard module's settings, in the folder its manifest declares (`provides.configuration`; `pattern:configuration-directory` § The directory);
   4. the group's presets, the group's `group-managed/`, and the member's own;
   5. the repository's presets and its root `group-managed/` (in the group workspace, that is the group's, step 4);
   6. each folder's `group-managed/` from the root down to the path, for a key that cascades;
   7. `local/`, the main checkout's then a linked worktree's;
   8. this machine's settings (§ This Machine's Settings).
2. **A key is set only in the layers its facts list**, apart from the group's own choices (§ A Group's Own Choices). A value anywhere else is refused, by the reader and by lint (`SETTINGS_FILE`), never passed over; every file is checked whole whichever key is asked for.
3. **How values combine** is the key's `combines` fact, whose values and meanings are `registry:configuration-combining-rules`. A guard list (`review.forbidden_strings`, `lint.forbidden_terms`) is an `adds` key, so no repository removes a guard set beneath it; only the group may, for its own workspaces (§ A Group's Own Choices).
4. **A key that cascades** is set for a folder and everything beneath it by that folder's `.engine-configuration/group-managed/{section}.yaml`, until a deeper folder sets it again. A setting that spans several folders says how their values combine: a Change needs a signature only for the files whose own `review.change_signer` is `person` (`decision:2026-12-07-configuration-cascades-by-directory`).
5. **The repository applying a setting may limit it.** A repository that holds no personal data (`repository.personal_data_permitted` off) cites every member by `member_uuid` alone, whatever `records.decision_citation` says. The kernel, an engine and the standards repository never hold personal data.

## A Group's Own Choices

1. **The group may set any key for its own workspaces**, in the group workspace's root `group-managed/` or a group preset, a key the engines set included, and it applies in every workspace whose group workspace it is. A key that describes one checkout or one machine (`local.*`, `machine.*`, `harness.unavailable_models`) stays with that checkout or machine. A workspace of the group's still keeps to the facts in its own files.
2. **The group may loosen the guards an engine runs on its output** in the group's own workspaces, taking an entry out of a guard list with `removes` (`pattern:configuration-directory` § A value's forms), so it can forgo a check it does not want on its own work. The resolver applies it only where members and grants govern. The guards on work on an engine or the kernel itself are never loosened: not in an official repository, and not in a contribution back to one, where that repository's guards apply (`guideline:repository-routing` § Selecting, Combining and Overriding Standards).
3. **Every such choice is warned of, never refused**, since it changes how the engines' tools work and could break an engine: the resolver carries the warning with the value (`engine-config get` prints it), lint reports it in the group workspace (`GROUP_ENGINE_OVERRIDE`, a warning), and `engine-config set` says so as it writes. The group's `lint.yaml` and `stop-guard.yaml` are root-signed, like the rest of its files that set rules (§ Permissions, 2).
4. **None of it reaches an official repository** (§ Configuration in an Official Repository).

## Reading a Setting

1. **Ask the resolver, never open a file:** `engine-config get KEY [KEY …]` (from the kernel, `task config -- get …`) answers every key named in one call, with the file whose value applies; `--section NAME` adds a whole section; `--member-uuid`, `--path` and `--explain` (every layer that set it) as needed; `--json` for tools. `engine-config list [--section …]` prints every setting, and `--descriptions` adds each one's description (long). `engine-config describe KEY` prints one key's description and facts.
2. **An agent asks once for everything it knows it needs**, the first time its work needs a value, and again only when the session or a merge it pulled changes a configuration file.
3. **A tool reads through the same resolver**, with no agent: `convergence_engine_kernel.configuration.read_settings(root)` returns the settings, and `.get(name)`, `.values(names)` and `.section(section)` answer as `engine-config` does.
4. **The group workspace is found, never assumed**: the one `lint.members_and_grants_workspace_uuid` names, through this machine's workspace directory (`guideline:members-and-grants` § Where Members and Grants Are Read); the repository itself, when it is a workspace naming no other; else the one this machine acts for (§ This Machine's Settings). Another repository's group workspace is read as merged on its default branch. The group workspace's own settings are read where it is read, as any repository's own files are: a change to them counts within that change, and a governing key still takes the stricter of the base and the change (§ A Change Cannot Loosen Its Own Rules). A workspace that cannot be found is reported with what to run, and its layers are empty.

## A Member's Own Value

1. **Each key has a member class** (`member_values`, a value of `registry:configuration-member-classes`): `never`, a member's value is refused; `always`, a personal setting, the member's own value wins over the group's; `when-group-allows`, the member's own value wins only when the group's value carries `member_settings_take_precedence: true`; `turn-on-only`, a member's `true` turns the key on for them, and their `false` never turns off a `true` beneath it (`decision:2026-12-19-a-members-own-value-counts-by-the-keys-class`).
2. **A layer above the member still binds it**: the repository's or a folder's value applies over a member's own.
3. **A governing key takes a member's value only through a grant.** When one is added, a member's own value for it counts only for a member whose grant holds the key's capability, and the value that applies to a change is that of the member who signs it, so every machine reaches the same verdict. Until then the facts refuse a governing key that a member may set.
4. **Each setting is delegated on its own.** `member_settings_take_precedence` sits in the group's value of one key, so the group lets members' own values win for that key alone; there is no switch for every key at once.
5. **Setup asks the first tier.** In the group workspace, and only there, `engine-config setup [--member-uuid …]` asks each `set-at-initialization` setting and writes the answers to `group-managed/` or the member's own folder. An agent passes the member's answers with `--set KEY=VALUE`; without them, setup prints the questions and writes nothing.
6. **A setting is changed at a member's request**: `engine-config set KEY=VALUE … --member-uuid UUID` writes the member's own value in the group workspace, for a key that takes one; with `--for-group`, the group's value. A root-signed file is written only for the group's root or a member it delegated `change-governing-configuration` to, read from the group workspace's default branch; a key turned on by a grant is never turned on this way (§ Permissions). Each value is checked as the resolver would check it before anything is written, and the member commits the file in the group workspace, where it applies once merged. A tool that meets a setting a member may want changed offers this command rather than naming the setting.

## Permissions

1. **A value that loosens a rule is turned on only by a grant.** Such a key names its `capability`; its value carries `enabled_by`, the mark of a member whose grant holds that capability (`pattern:configuration-directory` § A value's forms), and the mark is checked against the grants wherever the setting is read. Without a valid mark the value is refused. Only a repository that members and grants govern can turn one on.
2. **Who Changes a Configuration File.** A file that sets the rules a change is reviewed under is root-signed, by its directory: every `engine-managed/` file but `harness.yaml`, the `group-managed/` files `review.yaml`, `repository.yaml`, `measurement.yaml`, `lint.yaml` and `stop-guard.yaml` at any depth, and every preset. In a workspace, a change to one needs a statement from the root, or from a member the root delegated it to with a grant holding `change-governing-configuration` (`guideline:members-and-grants`). An official repository is governed by its host's permissions and signed commits for now.
3. **Who turns a measure on.** In a workspace the group's `group-managed/measurement.yaml`, which the root signs, sets the `measurement.*` switches for everyone; a member may turn one on for themselves (`turn-on-only`), never off where the group turns it on, and a checkout's local value is passed over, so a measurement the root turns on is not turned off below it. An official repository sets its own (§ Configuration in an Official Repository, 2).
4. **A governing key is never read through the group workspace this machine acts for**, only through one the repository names or the repository itself, so a machine's setting never changes the rules a repository's changes are reviewed under (§ Configuration in an Official Repository).

## A Change Cannot Loosen Its Own Rules

1. **A setting that governs the change under review is read as committed at its merge base**, and for a governing key the stricter of its value there and within the change applies, so a change never loosens what applies to it; what it changes applies from the next change.
2. **A commit in the layout before the configuration directory holds no settings of its own**, so the strictest defaults apply when it is read (§ Moving to the Configuration Directory).

## Configuration in a Workspace

How a session acting in a workspace comes by the settings that govern its work.

1. **Each tool reads the values it needs itself**, through the resolver, when it runs. An agent never copies a value into a tool's arguments or into a file, and never relies on what it remembers of a setting.
2. **A workspace is linted by the session that changes it.** A session that creates, changes or deletes any file in a workspace runs `engine-lint` over that workspace before it commits there, and fixes or reports every blocking finding. A session that only reads a workspace does not lint it.
3. **The workspace a session acts in follows the project being worked on, never the engine.** A project in a workspace is governed by that workspace and the group workspace it names (§ Reading a Setting, 4). One engine serves projects in many workspaces, and none has a workspace of its own or names one (§ This Machine's Settings, 6). An official repository is in no workspace, and the group workspace this machine acts for gives it only what follows the member (§ Configuration in an Official Repository, 1).

## Configuration in an Official Repository

The kernel, the standards repository and the engines hold their own settings, and how they are worked on never depends on anyone's workspace. Which repository is an official one is read from the identity or manifest file each carries, with members and grants not governing it (`guideline:members-and-grants` § Where Members and Grants Are Read, 1).

1. **Only the repository's own settings apply**, with the kernel's defaults, its standard modules', its local files and the machine's. The group workspace this machine acts for is read for a key that follows the member (`follows_member`) and nothing else: a choice that changes no engine's safety, trust or function and loosens nothing. Which keys follow the member is among their facts (`engine-config describe`); `records.decision_citation`, how a member chooses to be cited, is one, still capped by the repository's own limit (§ Layers, 5).
2. **Every contribution is measured.** An official repository turns every `measurement.*` switch on in its own root `group-managed/measurement.yaml`: the kernel's does, and the standards repository, each engine and the steward do as they move to the kernel commit that carries this. A member trying one out, or a fork, may turn a measure off in the checkout's git-ignored `.engine-configuration/local/measurement.yaml`, which counts only where no members and grants govern. Refusing a contribution made with a measure off is a backlog item (`backlog:official-repositories-refuse-unmeasured-contributions`).
3. **A session starting there is told where the group workspace is laxer.** `engine-config notices` compares every governing key and guard list as the group workspace sets them for itself with the repository's committed values, and prints each one looser by the key's order or leaving out a guard, saying the repository's apply. It prints nothing when there is nothing to say, and never prints a checkout's local values. Claude Code runs it before the first turn (`guideline:harness-support` note 16), so an honest proposal is not sent back for settings its author did not know were stricter here.
4. **A fork may change anything**; what it changes reaches no official repository unless the official repository's own review takes it.

## This Machine's Settings

Which group workspace a machine acts for, and the identifier records name it by, are the machine's, not any repository's. Why: `decision:2026-12-09-the-kernel-finds-the-group-workspace-from-a-machine-setting`.

1. **They live in `machine.yaml`**, beside the workspace directory `local.workspace_directory` names (by default `~/.config/convergence-engine/workspaces.yaml`), never in a repository. Its keys: `registry:configuration-keys` § machine. No environment variable names a setting.
2. **The group workspace is named by its `workspace_uuid`** and found through the workspace directory: `engine-config machine set-group-workspace <checkout or workspace_uuid>`. Given a checkout, it reads the UUID from the checkout's `workspace.yaml` and lists the checkout in the workspace directory when it is not there; given a UUID, the workspace must be listed already. A name the directory cannot find is refused and nothing is written.
3. **The host UUID is minted once per machine**, as a random version 4 UUID: `engine-config machine mint-host-uuid`; `set-group-workspace` mints it too when there is none. It never changes.
4. **`engine-config machine show`** prints the file, the group workspace named and where it was found, and the host UUID.
5. **An engine reads them through the kernel**: `convergence_engine_kernel.machine_settings.machine_group_workspace(directory)` and `host_uuid(directory)`, with `directory` from `settings.sources.workspace_directory_file(root)`. Each refuses, naming the command to run, when the setting is absent, names a workspace this machine cannot find, or the file is malformed.
6. **Workspaces are found only through local, untracked configuration**: this machine's workspace directory, which `local.workspace_directory` names, and `machine.yaml` beside it. No repository commits anything for finding a workspace, since a committed pointer works only on the machine that wrote it and names private paths and workspaces to everyone who reads it: no local file (`.engine-configuration/local/`, or a file named `.engine-*.local.yaml`), no workspace directory, and outside a workspace no workspace's identity file, the sign of workspace content checked in. An engine names no workspace in `lint.members_and_grants_workspace_uuid`. Lint refuses each (`WORKSPACE_PATH_TRACKED`, which `lint.checks` cannot lower), over what git tracks or would commit.

## Measurement Settings

A measure of engine performance that spends tokens or time has its own switch, `measurement.{measure}`, off by default; `measurement.battery_costs` is the review battery's cost report. While nobody has chosen, the battery offers the member the change once, when it meets the switch off, with three answers and what turning it on costs: on, for themselves, or for everyone by the group's root or a member it delegated (§ A Member's Own Value, 6); off, which records their answer; or remind me later, `engine-config remind-later KEY [--days N]`. Making the offer puts it off for seven days, as remind me later does by default, so an offer left unanswered is made once more a week later; when it is next made is the checkout's git-ignored `local.offers_postponed_until`, never committed. It stops once the group or the member records a choice. A lightweight measure, such as a misroute, is recorded locally by default. Nothing is sent anywhere unless the group opts in (`decision:2026-11-26-measurement-is-an-advanced-opt-in`). The group turns a switch on for everyone, a member for themselves (§ Permissions, 3), and an official repository for every contribution to it (§ Configuration in an Official Repository, 2); `engine-measure` records and reports only the measures switched on (`registry:measures`).

## Moving to the Configuration Directory

1. **A repository's own files move in the pull request that moves its kernel pin**: `engine-migrate` (`guideline:shapes-and-migrations` § Migrating, 3) moves `.engine-review.yaml`, `.engine-lint.yaml`, `.engine-stop-guard.yaml`, `.engine-harness.yaml`, a folder's copy of the review file and a group workspace's `group-configuration.yaml` into `.engine-configuration/`, writing in `engine-managed/` only what differs from the kernel's defaults, and adds `.engine-configuration/local/` to `.gitignore`. It never overwrites a file of the new layout; it stops and names it. So the repository's settings and the kernel that reads them change together, with no straddle.
2. **The working tree in the old layout is refused**, by every reader and by lint, naming `engine-migrate`.
3. **Two things are read through the move until they move:** a group workspace still in the old layout, which other repositories' kernels read before it moves its pin; and a checkout's git-ignored local files (`.engine-review.local.yaml`, `.engine-harness.local.yaml`), which no pull request carries. Each checkout moves its own by running `engine-migrate`. The group workspace moves its pin last, and the reading of the old layout is then removed (`backlog:remove-the-old-configuration-layout-reader`).
