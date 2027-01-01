---
registry_uuid: 6701a625-58ee-43ba-aaab-9577fb86f7ae
registry_slug: configuration-layers
title: "Configuration Layers"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
---

# Configuration Layers

The layers the configuration resolver reads, lowest first: a higher layer's value replaces or adds to a lower one's, as the key's `combines` says (`registry:configuration-combining-rules`). A key's `set_in` among its facts in `registry:configuration-keys` names some of them, the kernel's excepted, in this order (`guideline:configuration` § Layers; why: `decision:2026-12-19-every-configuration-key-is-read-through-one-layered-resolver-from-one-configuration-directory`).

| Value | Meaning |
| --- | --- |
| `kernel` | The kernel's defaults, `configuration-defaults/` in the kernel |
| `engine` | `.engine-configuration/engine-managed/` at the repository's root, then at a project's root: how the engines' tools work here |
| `module` | The folder a selected standard module's manifest declares as `provides.configuration` |
| `group-preset` | `.engine-configuration/presets/{preset_slug}/` in the group workspace |
| `group` | `.engine-configuration/group-managed/` in the group workspace |
| `member` | `.engine-configuration/members/{member_uuid}/` in the group workspace |
| `preset` | `.engine-configuration/presets/{preset_slug}/` at the repository's root |
| `repository` | `.engine-configuration/group-managed/` at the repository's root; in the group workspace this is the group's own |
| `folder` | `.engine-configuration/group-managed/` in a folder of the repository, for the keys that cascade |
| `local` | `.engine-configuration/local/`, git-ignored: the main checkout's, then a linked worktree's |
| `machine` | `machine.yaml` in this machine's configuration directory, outside every repository |
