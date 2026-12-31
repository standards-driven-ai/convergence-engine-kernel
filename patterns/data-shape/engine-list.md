---
pattern_uuid: 9119497a-5670-40d1-b746-6dc1ccc2f0bd
pattern_slug: engine-list
title: "A List of Engines"
record_schema_version: 2
scope: repository
standing: active
pattern_type: data-shape
related_paths: [src/convergence_engine_kernel/discovery/catalog.py]
---

# A List of Engines

## Applies To

The file a list's publisher writes to name the engines on the list, which `engine-catalog generate --list` reads to build the list's catalog. How catalogs are generated, published and searched: `guideline:finding-what-other-engines-provide`. Why: `decision:2026-11-25-engines-beyond-the-installed-are-found-through-one-catalog-per-list`.

## Shape

A YAML mapping with exactly two keys:

| Key | Holds |
| --- | --- |
| `list_name` | The list's name, one line |
| `engines` | One entry per engine or standards repository (a repository without `engine.yaml`, whose standard modules the catalog lists): `repository`, an https or ssh git URL or a local repository; and, optionally, `ref`, a branch or tag (the default branch otherwise) |

## Example

```yaml
list_name: Example engines
engines:
  - repository: https://example.org/example-engine.git
  - repository: ssh://git@example.org/another-engine.git
    ref: main
```
