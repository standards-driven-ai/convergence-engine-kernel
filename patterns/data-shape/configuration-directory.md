---
pattern_uuid: 7e0bb864-f9fa-4daa-818c-6fa35ff4bd93
pattern_slug: configuration-directory
title: "The Configuration Directory and Its Values"
record_schema_version: 2
scope: repository
standing: active
pattern_type: data-shape
related_paths: [registries/configuration-keys.md, src/convergence_engine_kernel/configuration/descriptions.py, src/convergence_engine_kernel/configuration/keys.py, src/convergence_engine_kernel/configuration/resolution.py]
governed_by:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
---

# The Configuration Directory and Its Values

## Applies To

A repository's configuration files, the kernel's facts about each key, and the forms a value takes in them. A repository's owners, its engine and `engine-config` write the files; the configuration resolver reads them, and `engine-lint` checks them (`SETTINGS_FILE`). Who manages each folder, the order the layers apply in, and who may change a file: `guideline:configuration`. What each key means, its values and its default: `registry:configuration-keys`.

## Shape

### The directory

`.engine-configuration/` at a repository's root, and in a folder for the keys that cascade. Each file is one section, `{section}.yaml`, a mapping of that section's keys.

| Path | Holds |
| --- | --- |
| `engine-managed/{section}.yaml` | How the engine's tools work here; only what differs from the kernel's defaults |
| `group-managed/{section}.yaml` | The owners' choices: the group's in the group workspace's root, a repository's owners' at any other root, a folder's values for the keys that cascade in a folder |
| `members/{member_uuid}/{section}.yaml` | A member's own values; in the group workspace only |
| `presets/{preset_slug}/{section}.yaml` | A named set of choices; at most one preset holds each section |
| `local/{section}.yaml` | This checkout's own values; git-ignored, never committed |
| `group-managed/{engine_slug}.yaml` | An engine's own settings, described in the engine's own registry |

The kernel's defaults are `configuration-defaults/{section}.yaml` in the kernel, a file for every section but `machine`, whose values only this machine's settings hold. A standard module's settings are `{section}.yaml` files in the folder its manifest declares as `provides.configuration` (`artifact-types/registry.md` § Standard Module Manifest), `settings/` by convention; a module that declares none sets nothing. Nothing else belongs in `.engine-configuration/`.

### A key's facts

Under each setting's heading in `registry:configuration-keys` (`### \`{key}\``, beneath its section's `## {section}`), after its description: one fenced `yaml` block, a mapping of these facts and nothing else. A key headed `parent.child` is a child of `parent` and carries no block, and a section naming a file (`selected-modules.yaml`) holds keys with none.

| Fact | Holds | Present |
| --- | --- | --- |
| `set_in` | The layers that may set it, lowest first (`registry:configuration-layers`) | Always |
| `values` or `values_from` | The values it takes, or the kernel vocabulary they come from | For a key with a fixed set |
| `combines` | A value of `registry:configuration-combining-rules` | Left out: `replaces` |
| `cascades` | `true`: a folder's own file may set it for that folder and below | Left out: `false` |
| `governing` and `strictest_last` | `true`, and its values from loosest to strictest | For a key that governs the change under review |
| `capability` | The capability a mark must hold to turn it on | For a key a grant turns on |
| `member_values` | A value of `registry:configuration-member-classes` | Left out: `never` |
| `tier` | A value of `registry:configuration-option-tiers` | Left out: `advanced` |
| `renamed_from` | The names the key had before; each is refused, naming this one | For a key that was renamed |
| `follows_member` | `true`: the group workspace's value is read in an official repository too | Left out: `false` |
| `local_counts_only_in_official_repositories` | `true`: a checkout's local value counts only where no members and grants govern | Left out: `false`; only with `local` in `set_in` |

### A value's forms

| Form | Where | Meaning |
| --- | --- | --- |
| `value` | Any layer the key's facts list | The value itself, combined with the value beneath as the key's `combines` says (`registry:configuration-combining-rules`) |
| `{value: …, enabled_by: mark}` | A key with a `capability` | The value, turned on by the mark of a member whose grant holds the capability |
| `{value: …, member_settings_take_precedence: true}` | The group's value of a `when-group-allows` key | Members' own values win for this key |
| `{removes: [entry, …], value: [entry, …]}` | The group's value of an `adds` key | Entries taken out of the list beneath, then entries added; an entry given as a mapping takes out the entry holding every pair it gives |

## Example

The group workspace's `.engine-configuration/group-managed/records.yaml`:

```yaml
decision_citation: {value: member-uuid-only, member_settings_take_precedence: true}
```

A member's `.engine-configuration/members/{member_uuid}/records.yaml` beside it:

```yaml
decision_citation: name-and-member-uuid
```

## Conformance Question

> Is every file of this configuration directory at one of the paths in § The directory, and is every value in it in one of the forms in § A value's forms, used only where that form's row allows?
