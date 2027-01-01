---
decision_uuid: 962d60ad-9d81-4cfe-91df-5509a8f56a91
decision_slug: 2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order
title: "The group's configuration is one file in its workspace, read by one reader in a fixed order"
record_schema_version: 1
scope: repository
decided_on: 2026-12-08
concerns: [repository-structure, privacy]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: c0c5bbfc-f2ed-46b0-9733-90c7ba97c59c, record_title: "Most configuration options are advanced: findable, not presented"}
  - {record_kind: decision, record_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, record_title: "Measurement that costs tokens or time is an advanced opt-in"}
  - {record_kind: decision, record_uuid: 99cc99cc-3e2c-457a-9858-ac3c3facb11a, record_title: "Every configuration key carries a description in its registry"}
  - {record_kind: decision, record_uuid: 35b870ed-c707-4535-a884-868858a11cd1, record_title: "Configuration cascades by directory, the deepest file deciding"}
  - {record_kind: decision, record_uuid: 20de4edd-61ce-4074-9da9-8eb5cbad93ac, record_title: "A Decision carries its reasons in its options and Rationale, and records hold only what serves them"}
---

# The group's configuration is one file in its workspace, read by one reader in a fixed order

## Challenge Statement

Several settings had been ruled configurable without anywhere to set them: a member's opt-in to each costly measure (`decision:2026-11-26-measurement-is-an-advanced-opt-in`), how a member is cited in a Decision (`decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave`), and how a member ratifies, which the steward's initialization Decision places in the first of three tiers. Those rulings say that member configuration lives in the workspace that holds the group's members and grants, that options are advanced unless needed up front (`decision:2026-11-24-most-configuration-options-are-advanced`), and that every key is described in a registry (`decision:2026-12-06-every-configuration-key-carries-a-description`). None said in which file the settings sit, in what shape, how a member's own choice and a section's directory relate to the group's, how a reader finds the workspace from another repository, or what happens to a key nobody described. Until that is settled, every engine that reads a setting answers those questions for itself, and two could read the same setting differently.

## Decision

- **One file, `group-configuration.yaml` (now the group workspace's `.engine-configuration/group-managed/`, a member's own values in `members/{member_uuid}/`), at the root of the group workspace** (the workspace that holds the group's members and grants) holds the group's settings under one section per tier (`set_at_initialization`, `other`, `advanced`; `registry:configuration-option-tiers`), each member's own under `members.{member_uuid}`, and each engine's own under `engines.{engine_slug}`.
- **The registry is the options' one home.** `registry:configuration-keys` § group-configuration.yaml (now a section per setting's section, such as `records`) gives each option's key, values, default, the record that rules it and a description; the reader takes the values and defaults from it, so no default is written twice. An engine registers its own options the same way, in its own registry.
- **A setting resolves in one order, lowest first:** the registry's default; the group's setting; the member's own; then, for an option that cascades, the deepest `group-configuration.yaml` (now a folder's `.engine-configuration/group-managed/`) in a subdirectory of the group workspace that sets it for the path. An engine never redefines a kernel option's default.
- **A repository that holds no personal data limits what it applies**: there, a member is cited by `member_uuid` alone, whatever they chose. A repository declares that it may hold personal data with `personal_data_permitted` in `.engine-lint.yaml` (now `repository.personal_data_permitted`, in `.engine-configuration/group-managed/repository.yaml`); unset, it may not.
- **One reader** serves every engine. It reads the group workspace as merged on its default branch, found, for a workspace that names another, through its `members_and_grants_workspace_uuid` and this machine's workspace directory, and otherwise the repository itself; an official repository names no workspace, so it reads its own. A workspace it cannot find is reported, and every setting takes its default.
- **Readers are strict.** A key no option describes is refused, naming the migrate command, and a value outside an option's values is refused, naming them; lint reports both (`CONFIGURATION_DESCRIBED`, `GROUP_CONFIGURATION`).
- **Setup asks the first tier only**, writing the answers for the group or for one member, and points to the rest.
- **Acting in a workspace, the configuration is found, and read where it is needed.** A session acting in a workspace finds the configuration in force there through the reader, never by assumption; each tool reads the values it needs itself; an agent pulls a setting the first time its work needs it, not at the start of a session.
- **A workspace is linted by the session that changes it**: a session that creates, changes or deletes files in a workspace lints that workspace before committing there.

The rules in full: `guideline:configuration` § A Member's Own Value and § Configuration in a Workspace.

## Rationale

The settings belong to the group, so their home is the workspace the group already controls and from which its grants are read. One file there lets a member review every choice in one place, and every engine finds it by the same route as the grants, with the same guarantee that a setting counts only once the group has merged it.

Sections named by tier make the file read the way setup presents it: what was asked at the start, what has a default, and what is advanced. Keeping the values and defaults in the registry rather than in code follows the kernel's kinds-as-data precedent and the description rule together: the row a member reads to understand an option is the row the reader obeys, so the two cannot drift.

The order follows whose choice each layer is. Defaults are nobody's choice; the group's setting is the group's; a member's own is narrower, so it wins over the group's for that member. A subdirectory's setting is about the work that lives there rather than about any one person, which is why the cascade Decision's own example, a section whose Changes must be signed, binds everyone working there; a member's preference yielding to it is the same strictness. Letting an engine redefine a kernel option's default would give one option two defaults, which is the drift the registry exists to prevent.

The personal-data limit is not a preference but a property of the place: a repository that must never hold personal data cannot honour a choice to be named, so the choice is recorded and applied only where it can be. Assuming a repository holds no personal data until it says otherwise fails closed, as the kernel's other privacy defaults do.

Refusing an unknown key instead of ignoring it follows the shapes guideline: a misspelt or outdated key that was silently ignored would leave a member believing a choice was in force.

Work in a workspace needs the same guarantees as work in the repository a session started in. A session that assumed a setting, or carried a value it read earlier into a tool, would act on a choice the group may have changed, so the configuration is found through the reader and each tool reads its own values when it runs, which keeps one route to every setting. Pulling a setting when the work first needs it, rather than loading the whole configuration at the start, spends tokens only on settings the work turns on, and most sessions need few or none. A workspace is the group's record, so a session that changes it leaves it as checked as the repository it came from; a file added in a workspace without lint is a defect found later by someone else, while the session that made it has the context to fix it now.

**When to revisit:** when an engine needs a kernel option's default changed for its own work; when a setting must apply before the group workspace has a default branch; when a settings interface edits the file and comments must survive setup's rewrite; when the steward registers its first-tier review preferences.

## Options Considered

### One file in the group workspace, tier sections, the registry as the data, member over group, directory over member (chosen)

**Advantages**

- One place for a member to review every setting, the group's and their own, in the workspace the group controls.
- Every engine reads settings through one reader by the same route as grants, so two engines never disagree on where a setting lives or whether it is merged.
- The description a member reads and the values the reader enforces are the same row, so neither drifts.
- A section's own rule binds everyone working in it, as the cascade Decision's sign-off rule already does.
- A repository that holds no personal data never names a member, whatever is configured.
- A session acting in a workspace reads each setting through the reader when its work first needs it, so it spends nothing on settings it does not use and never acts on a stale copy, and leaves every workspace it changes linted.

**Disadvantages**

- Moving an option to another tier changes its key, so it is a migration.
- A member who wants to be named finds that some repositories still cite them by UUID alone.
- Setup rewrites the file, so comments in it are not kept.
- A session that changes files in another workspace runs that workspace's lint as well as its own.

### Settings in each member's own record

**Advantages**

- A member's settings sit beside the member's keys and status.

**Disadvantages**

- Every change to a member record needs the member's signed statement, so changing an opt-in would need a signature.
- The group's own settings would still need another home, so there would be two places to look.

### Settings in each engine's own configuration

**Advantages**

- Each engine reads only its own file.

**Disadvantages**

- A member's choices are scattered across engines and can disagree, which the measurement Decision already rejected.
- An engine's repository holds no personal data and no member's choices.

### The whole configuration loaded at the start of every session

**Advantages**

- Every setting is at hand before any work begins, with no lookup later.

**Disadvantages**

- Every session pays for every setting, though most need few or none.
- A value read at the start can be stale by the time it is used, if the session or a merge changes the configuration.

### A workspace linted only by its own sessions or its continuous integration

**Advantages**

- A session working elsewhere spends nothing on another repository's lint.

**Disadvantages**

- A defect added by a session from another repository is found later, by someone without the context to fix it.
- A workspace without continuous integration would not be checked at all.

### Defaults written in code beside the registry

**Advantages**

- A reader needs no table parsing.

**Disadvantages**

- Every default is written twice and the two can drift; a test catches it only after the fact.

### Member over directory

**Advantages**

- A member's choice holds wherever they work.

**Disadvantages**

- A section that will be published could not require its members to be cited by UUID alone, and a section's rules would hold only for those who had not chosen otherwise.

## Consequences

- `group-configuration.yaml` (now the group workspace's `.engine-configuration/group-managed/`) is described in `registry:configuration-keys`, checked by lint wherever it sits, and read by `engine-config` (`get`, `list`, `setup`).
- `engine-review report-costs` reports only when the member running the battery has opted in to `advanced.measurement.battery_costs` (now `measurement.battery_costs`).
- The steward registers its own options, its first-tier review preferences among them, in its own registry under `engines.steward`; its draft tiers registry gives way to the kernel's `registry:configuration-option-tiers`.
- A repository that may hold personal data sets `personal_data_permitted: true` (now `repository.personal_data_permitted`).
- A session that changes files in a workspace runs `engine-lint` there before committing, and reads settings through `engine-config` as its work needs them.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
