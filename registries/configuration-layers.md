---
registry_uuid: 6701a625-58ee-43ba-aaab-9577fb86f7ae
registry_slug: configuration-layers
title: "Configuration Layers"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every setting is read through one layered resolver, from one settings directory per repository"}
---

# Configuration Layers

The layers the settings resolver reads, lowest first: a higher layer's value replaces or adds to a lower one's, as the key's `combines` says (`registry:configuration-combining-rules`). A key's `set_in` among its facts in `registry:configuration-keys` names some of them, the kernel's excepted, in this order (`guideline:configuration` § Layers; why: `decision:2026-12-19-every-setting-is-read-through-one-layered-resolver-from-one-settings-directory`).

| Value | Meaning |
| --- | --- |
| `kernel` | The kernel's defaults, `settings-defaults/` in the kernel |
| `engine` | `.engine-settings/engine-managed/` at the repository's root, then at a project's root: how the engines' tools work here |
| `module` | The folder a selected standard module's manifest declares as `provides.settings` |
| `group-preset` | `.engine-settings/presets/{preset_slug}/` in the group workspace |
| `group` | `.engine-settings/group-managed/` in the group workspace |
| `member` | `.engine-settings/members/{member_uuid}/` in the group workspace |
| `preset` | `.engine-settings/presets/{preset_slug}/` at the repository's root |
| `repository` | `.engine-settings/group-managed/` at the repository's root; in the group workspace this is the group's own |
| `folder` | `.engine-settings/group-managed/` in a folder of the repository, for the keys that cascade |
| `local` | `.engine-settings/local/`, git-ignored: the main checkout's, then a linked worktree's |
| `machine` | `machine.yaml` in this machine's configuration directory, outside every repository |
