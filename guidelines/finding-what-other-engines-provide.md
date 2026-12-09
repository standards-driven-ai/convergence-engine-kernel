---
guideline_uuid: b5a1480e-9f60-41ea-a15c-3f47d34d3c37
guideline_slug: finding-what-other-engines-provide
title: "Finding What Other Engines Provide"
record_schema_version: 1
standing: draft
related_records:
  - {record_kind: decision, record_uuid: 265e38b6-4662-48c6-94b9-e971e5246be7, record_title: "Engines beyond those installed are found through one generated catalog per list"}
---

# Finding What Other Engines Provide

How a session learns that a tool, a standard or a result kind it is about to build already exists in another engine or in a standard module, and how a list's publisher builds the catalog that makes this possible. Read it before building a tool or writing a standard in an engine, and when publishing a list of engines and standards repositories. Why it is shaped this way: `decision:2026-11-25-engines-beyond-the-installed-are-found-through-one-catalog-per-list` and `decision:2026-11-25-engines-beyond-the-installed-are-found-through-one-catalog-per-list`.

## Before Building a Tool or a Standard

1. Run `engine-catalog find <words>` (from the kernel, `task catalog -- find <words>`) with the words that name what you are about to build. Every word must appear in a hit's name or title, so start with one or two.
2. A hit is a tool, a standard (`guideline:{slug}` or `pattern:{slug}`), a result kind, or an engine or standard module (`standard-module:{slug}`) whose name or purpose matches, with the engine or standard module that provides it, the repository and commit it was read at, and the date of its source.
3. A hit marked `STALE` has a source older than `--stale-after-days` (30 by default) or, with `--check-current`, a repository that has moved past the commit cached. Read that repository directly before relying on it: `engine-catalog read-engine <repository>` (an engine or a standards repository) (the hit prints the command), then `find` again. No local clone is needed: a repository named by its https or ssh URL is read from the remote, and a local directory is read in place.
4. When another engine provides what you need, do not build a second copy. Raise its extraction to the kernel, or to `convergence-engine-standards` for a standard shared between engines, as a backlog item routed per `guideline:repository-routing`.
5. Nothing found is evidence only for the catalogs fetched; `engine-catalog list` shows which engines and standard modules the cache holds.

## Fetching Catalogs

- `engine-catalog fetch <https URL or path>` brings a list's catalog into this machine's cache; `engine-catalog refresh` fetches every cached catalog again. Discovery runs on demand: fetch or refresh when you are about to search, not on a schedule.
- A catalog is fetched only over https or from a local file, and is parsed strictly: anything outside the catalog's shape is refused, naming what is wrong. A source that fails on refresh keeps its cached copy and is reported.
- The cache is one SQLite file per machine (`$XDG_CACHE_HOME/convergence-engine/catalogs.sqlite`, else `~/.cache/…`; `--cache` names another). It holds only what catalogs and engines published, and is rebuilt empty when its schema changes.
- An engine read by URL is read through a partial clone kept beside the cache (`repositories/`): `git ls-remote` names its head, and only that commit's directory listing and the files an entry is built from are fetched. Deleting the directory loses nothing but time.

## Publishing a List's Catalog

1. Write the list, in the shape `pattern:engine-list`.
2. Run `engine-catalog generate --list <list> --out <catalog>`. For each engine it reads, from git objects at the head of `ref`: `engine.yaml` (identity, `produced_result_kinds` and any `bounds`), every guideline in `guidelines/` and pattern in `patterns/` (its citation and title), and the commands each `pyproject.toml` at the root or one level down installs. A listed repository without `engine.yaml` is read as a standards repository: each standard module's `module.yaml` below its standard modules directory (`module_uuid`, `module_slug`, `module_name`, `module_purpose`) and the guidelines and patterns in that standard module's own `guidelines/` and `patterns/`, listed under `standards_repositories`. Nothing read is run.
3. Two engines of the list that produce the same result kind overlap: `generate` names each such result kind and its engines, writes no catalog and exits with status 2 (§ Bounds and Overlap).
4. A repository that cannot be read (neither an engine nor a standards repository) is named under `unreadable` with the reason, and `generate` exits with status 2; the catalog still holds everything that was read. Fix or remove the entry, then generate again.
5. Publish the catalog file where its readers fetch it, over https. Never edit it by hand; generate it again whenever a listed repository changes what it provides.

## Bounds and Overlap

Why: `decision:2026-12-09-the-engine-manifest-states-its-bounds`.

1. **An engine states what it will not do in its identity's `bounds`**: each a short statement under a stable `bound_slug`, so a misroute can name the bound it crossed (`artifact-types/registry.md` § Engine Identity). The catalog copies them, under the engine's entry, only for an engine that states any.
2. **Engines of one list overlap when two produce the same result kind.** The check runs before a list's catalog is published (`generate`, above), and a steward runs the same check when it installs an engine. The check compares what manifests state checkably: the result kinds produced. Bounds are statements for routing and are not compared.
3. **Read an engine's result kinds and bounds from the cache through the kernel**, never through its tables or by searching with no words: `convergence_engine_kernel.discovery.cache.engine_scope(conn, engine)` for one cached engine, `latest_engine_scopes(conn)` for each engine from its newest source, each an `EngineScope` (`engine_uuid`, `engine_slug`, `produced_result_kinds`, `bounds`); `convergence_engine_kernel.engine_bounds.result_kind_overlaps(scopes)` for the overlap check; a hit's provided kinds are the cache's `PROVIDED_RESULT_KIND`, `PROVIDED_STANDARD` and `PROVIDED_TOOL`.

An engine declares what it provides only through its own files: its identity, its guidelines and patterns, and its installed commands; a standards repository through its standard modules' manifests and the guidelines and patterns they hold. A tool another engine should find is installed under `[project.scripts]`; a standard is a guideline or pattern record.
