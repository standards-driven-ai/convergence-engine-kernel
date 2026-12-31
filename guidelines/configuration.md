---
guideline_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5
guideline_slug: configuration
title: "Configuration"
record_schema_version: 3
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 99cc99cc-3e2c-457a-9858-ac3c3facb11a, record_title: "Every configuration key carries a description in its registry"}
  - {record_kind: decision, record_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, record_title: "Measurement that costs tokens or time is an advanced opt-in"}
  - {record_kind: decision, record_uuid: 35b870ed-c707-4535-a884-868858a11cd1, record_title: "Configuration cascades by directory, the deepest file deciding"}
  - {record_kind: decision, record_uuid: 962d60ad-9d81-4cfe-91df-5509a8f56a91, record_title: "The group's configuration is one file in its workspace, read by one reader in a fixed order"}
  - {record_kind: decision, record_uuid: 77b5a85d-5353-431b-a66c-522aeab4ce5e, record_title: "A default that adds friction says, when it is first met, that settings can change it and what turning it off risks", backs_section: "Defaults That Add Friction"}
---

# Configuration

How a setting is added to, changed in or explained from a configuration file the kernel reads, how a file in a subdirectory overrides it, and how the group's and each member's settings are kept and read. Read it before adding or renaming a key, before setting a key for part of a repository, before reading or setting a member's preference, before adding a default that adds a step to someone's work, before acting in a workspace, and when someone asks what a setting does. Why every key is described: `decision:2026-12-06-every-configuration-key-carries-a-description`.

## Every Key Is Described

1. **Every key a configuration file accepts has a row in its registry**: the kernel's in `registry:configuration-keys`, under the file that holds it; an engine's own files in a registry of its own. The row gives the key, the values it takes, its default (or that it is required) and a description.
2. **A description is written for someone without the context of its making.** It says what the setting controls and what each value does, in plain words, short enough to show as a tooltip beside the key. A key whose name could be read another way says so: `change_signer` takes `person` or `none`, not a member's name.
3. **A key inside another key's mapping is written `parent.child`** and described like any other. A parent whose children are names the repository chooses (a surface, a guardrail, a check ID) is described once, and its description names what its children are.
4. **A key is added or renamed in the same change as its row.** A reader that accepts a key nobody described is incomplete.

`engine-lint` flags any key in a repository's configuration files that has no row, or a row with no description (`CONFIGURATION_DESCRIBED`); the kernel's tests check that every key its readers accept has a row.

## Presented or Advanced

1. **A setting is advanced unless a member needs it up front.** An advanced setting exists, is described in its registry and can be found, but setup does not present it. Each option of the group's configuration is in one of three tiers (`registry:configuration-option-tiers`): asked at setup, given a default setup points to, or advanced.
2. **Setup presents only what must be chosen at the start**, points to where the rest can be reviewed, and walks through them only on request.
3. **A fixed safety value ships as a safe default** (a stall-detection threshold, for example) and is configurable as an advanced setting. Why: `decision:2026-11-24-most-configuration-options-are-advanced`.

## Defaults That Add Friction

A default that adds a step to someone's work, so that something else is kept safe, says so where the step is met. Why: `decision:2026-12-31-a-default-that-adds-friction-says-how-to-change-it-and-the-risk`.

1. **Its row states the friction and the risk.** The description of a friction-adding key ends with `Friction: {the step it adds}.` and `The risk of turning it off: {what is lost}.` (or `The risk of {value}:` where a key has more than two values), each a plain sentence a member can weigh without context. The kernel's tests refuse a row of `registry:configuration-keys` that names its friction without its risk.
2. **The friction-disclosure notice is given when the friction is first met**, in this form:

   > {The step}. This is a default: `{key}` in `{file}` changes it. The risk of changing it: {the risk}.

   For a setting that is on or off, changing it is turning it off; for one with other values, such as a zone, it is choosing another. Code builds it with `convergence_engine_kernel.friction_notices.friction_disclosure_notice`, so the form is written once.
3. **A tool gives the notice in the message that imposes the step**, a refusal or a stop, every time, since it cannot know whether this is the first. An agent passes the notice to the member the first time the friction arises in its session, with the step it explains, and not again in that session.

## Configuration Cascades by Directory

1. **A configuration file at the repository root sets a key for every path; a file of the same name in a subdirectory sets it for that subdirectory and everything beneath it**, until a deeper file sets it again for its own subtree. So a repository (a group's workspace among them) keeps its global settings at the root, and a project or section opts into or out of them where it lives.
2. **Only keys that cascade may be set below the root.** A file's registry lists them under its own heading, `{file} in a subdirectory`; a subdirectory's file holding any other key is refused by the tool that reads it and flagged by lint (`CONFIGURATION_DESCRIBED`). Today two keys cascade: `change_signer` in `.engine-review.yaml`, and `other.decision_citation` in `group-configuration.yaml`.
3. **The deepest file that sets a key wins for each path**, and a value replaces the one above it whole; a mapping is never merged key by key. A key no governing file sets takes its registry default.
4. **A setting that governs something spanning several subtrees says how their values combine.** Each file takes its own setting and none overrides another: a Change touching paths under several subtrees needs a member's signature only for the files whose own resolved `change_signer` is `person`; its files in a subdirectory that allows unsigned Changes need none (`decision:2026-12-07-configuration-cascades-by-directory`).
5. **A setting that governs the change under review is read as committed at its merge base**, so a change never loosens what applies to it; the files it adds or edits apply from the next change.
6. **One resolver serves every cascading key**: `src/convergence_engine_kernel/configuration_cascade.py`. A new cascading key is declared by its reader and described under its file's subdirectory heading, in the same change.

Why it works this way: `decision:2026-12-07-configuration-cascades-by-directory`.

## Group Configuration

The group's settings and each member's own. Why it is shaped so: `decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order`.

1. **One file, `group-configuration.yaml`, at the root of the group workspace**: the workspace that holds the group's members and grants. It holds the group's settings under a section per tier (`set_at_initialization`, `other`, `advanced`), each member's own under `members.{member_uuid}` in the same sections, and each engine's own options under `engines.{engine_slug}`.
2. **Every option is a row of `registry:configuration-keys` § group-configuration.yaml**: its key (the tier's section first), its values in backticks, its default in backticks, the record that rules it, and a description. The reader takes the values and the default from that row, so an option is added, changed or given a new default there and nowhere else. An engine registers its own options the same way in its own registry, under its own slug; it never redefines a kernel option's default.
3. **A setting resolves in this order, each step replacing the one before when it sets the option:**
   1. the registry's default;
   2. the group's setting, at the file's top level;
   3. the member's own, under `members.{member_uuid}`;
   4. for an option that cascades, the deepest `group-configuration.yaml` in a subdirectory of the group workspace that sets it for the path in question. A section's setting binds every member working there.
4. **The repository applying a setting may limit it.** A repository that holds no personal data cites every member by `member_uuid` alone, whatever `other.decision_citation` says. A repository may hold personal data only when its `.engine-lint.yaml` sets `personal_data_permitted: true`; the kernel, an engine and the standards repository never do.
5. **Read a setting with the reader, never by opening the file:** `task config -- get KEY [--member-uuid …] [--path …]` prints the value and where it was set; `task config -- list [--member-uuid …]` prints every option. The reader reads the group workspace as merged on its default branch, found in this order: the one the repository's `.engine-lint.yaml` names in `members_and_grants_workspace_uuid`, through this machine's workspace directory (`guideline:members-and-grants` § Where Members and Grants Are Read); the repository itself, when it is a workspace (it holds `workspace.yaml`) naming no other; else the group workspace this machine acts for (§ This Machine's Settings), so an engine or the steward acting for a group reads that group's settings wherever it runs. An official repository depends on none of them (`guideline:members-and-grants` § Where Members and Grants Are Read, 1). A workspace it cannot find, or a machine that names none, is reported with what to run, and every setting takes its default. Code reads a setting through `convergence_engine_kernel.group_configuration.reading.read_group_settings`.
6. **The reader is strict.** A key no option describes is refused, naming the migrate command (`guideline:shapes-and-migrations` § Reading a File); a value outside an option's values is refused, naming them; a subdirectory's file holding an option that does not cascade is refused. Lint reports the same in every `group-configuration.yaml` it finds (`CONFIGURATION_DESCRIBED`, `GROUP_CONFIGURATION`).
7. **Setup asks the first tier.** In the group workspace, and only there (never in an official repository, which holds no group's files), `task config -- setup [--member-uuid …]` asks each `set_at_initialization` option, showing its description, values and default, and writes the answers for the group, or for one member with `--member-uuid`. An agent passes the member's answers with `--set KEY=VALUE`; without them, setup prints the questions and writes nothing. Every other option keeps its default until someone sets it, and setup points to where they are listed.

## Configuration in a Workspace

How a session acting in a workspace (a group's workspace or any other repository that holds a group's or a person's work) comes by the settings that govern its work. Why: `decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order`.

1. **The configuration is found, never assumed.** The group's settings are found by the reader (§ Group Configuration, 5): the group workspace the repository's `.engine-lint.yaml` names, else the repository itself when it is a workspace, else the one this machine acts for. The repository's own configuration files are those at its root and, for a path, the deeper copies that govern it (§ Configuration Cascades by Directory). A setting no file sets takes its registry default; a workspace the reader cannot find is reported, never guessed at.
2. **Each tool reads the values it needs itself**, through the reader, when it runs. An agent never copies a value into a tool's arguments or into a file, and never relies on what it remembers of a setting.
3. **An agent pulls the configuration the first time its work needs a value**, not at the start of the session: `task config -- get KEY [--member-uuid …] [--path …]` for one setting, `task config -- list` when the work turns on several. It reads again when the session itself, or a merge it pulled, changes a configuration file.
4. **A workspace is linted by the session that changes it.** A session that creates, changes or deletes any file in a workspace runs `engine-lint` over that workspace before it commits there, and fixes or reports every blocking finding, as it would in the repository it started in. A session that only reads a workspace does not lint it.

## This Machine's Settings

Which group workspace a machine acts for, and the identifier records name it by, are the machine's, not any repository's. Why: `decision:2026-12-09-the-kernel-finds-the-group-workspace-from-a-machine-setting`.

1. **They live in `machine.yaml`**, in the machine configuration directory beside the workspace directory `workspaces.yaml` (`guideline:members-and-grants` § Where Members and Grants Are Read, 3), never in a repository. Its keys: `registry:configuration-keys` § machine.yaml. No environment variable names the group workspace, and an engine's `.engine-lint.yaml` never does (`guideline:members-and-grants` § Where Members and Grants Are Read, 1).
2. **The group workspace is named by its `workspace_uuid`** and found through the workspace directory, so the setting holds no path: `engine-config machine set-group-workspace <checkout or workspace_uuid>` (from the kernel, `task config -- machine set-group-workspace …`). Given a checkout, it reads the UUID from the checkout's `workspace.yaml` on its default branch and lists the checkout in the workspace directory when it is not there; given a UUID, the workspace must be listed already. A name the directory cannot find is refused and nothing is written.
3. **The host UUID is minted once per machine**, as a random version 4 UUID, so it names the machine without saying anything about it or its owner: `engine-config machine mint-host-uuid` prints it, minting it the first time; `set-group-workspace` mints it too when there is none. It never changes.
4. **`engine-config machine show`** prints the file, the group workspace named and where it was found, and the host UUID.
5. **An engine reads them through the kernel, never by opening the file.** It reads the group's settings with `read_group_settings` like any tool; one that acts for the group finds the workspace with `convergence_engine_kernel.machine_settings.machine_group_workspace()`, and names the host with `host_uuid()`. Each refuses, naming the command to run, when the setting is absent, names a workspace this machine cannot find, or the file is malformed.

## Measurement Settings

A measure of engine performance that spends tokens or time has its own switch under `advanced.measurement` in `group-configuration.yaml`, off by default; `advanced.measurement.battery_costs` is the review battery's cost report. A lightweight measure, such as a misroute, is recorded locally by default. Nothing is sent anywhere unless the group opts in (`decision:2026-11-26-measurement-is-an-advanced-opt-in`). The measures of intake, review and standards use each have a switch here too, off by default (`registry:measures`); a member turns on the ones they want in their own `members.{member_uuid}` section, and `engine-measure --member-uuid` records and reports only those.
