---
backlog_item_uuid: 84d7052e-f0a4-4be9-bbf5-ac648be46c56
backlog_item_slug: incremental-lint-index
title: "An incremental lint index keyed on git blob IDs"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-11-27
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Lint of one repository takes more than 10 seconds in the pre-commit hook, or a repository holds more than 10,000 Assumptions"
concerns: [efficiency, guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: 23e42655-b1ef-4393-b86f-00c5767d0016, document_title: "Living documents store a status named for its vocabulary; a sealed record's standing is computed"}
---

# An incremental lint index keyed on git blob IDs

## What

Keep each document's per-file lint result (its findings and the summary the checks across documents read) in a cache keyed on the file's git blob ID, so a lint run parses and checks only the files whose content changed and reruns the checks across documents over cached summaries.

## Why It Matters

A repository may hold 10,000 to 100,000 Assumptions. Measured on 2026-11-27 with `benchmarks/lint_at_scale.py` (synthetic Decisions, one machine, single runs):

| Documents | Pure-Python loader, quadratic index check | Pure-Python loader, linear index check | libyaml C loader, linear index check |
| --- | --- | --- | --- |
| 10,000 | 9.6 s | 7.8 s | 3.5 s |
| 100,000 | 421 s | 79 s | 39 s |

The C loader, single read of each file and linear index check bring lint to roughly linear time, about a third of a millisecond per document. At 100,000 documents that is still too slow for a pre-commit hook that runs on every commit, and almost all of it is spent re-reading documents that did not change.

## Context to Resume

Found during: The measurement of lint at 10,000 and 100,000 documents (benchmarks/lint_at_scale.py).

- Where the time goes at 10,000 documents with the C loader (cProfile): about a quarter in YAML, mostly PyYAML's Python-side constructor; the rest in the per-document checks and the per-file text checks (citations, links, secrets). The checks across documents (UUIDs, slugs, references, relationships, `compute_standings`) are a small share.
- A faster parser alone does not change the shape: `yaml-rs` 0.1.6 (PyPI, released 2026-07-07, read 2026-11-27) parsed 10,000 front-matter blocks in 0.14 s against the C loader's 0.94 s, which would save under a quarter of a lint run. It is pre-1.0 and about a year old, so it was not adopted.
- Considered and not built with the loader rewrite, because it is not small enough to be safe without its own review:
  - **What goes in the key.** The blob ID alone is not enough: a document's findings also depend on the kernel version, `document-kinds.yaml`, every vocabulary, `.engine-lint.yaml`, whether the title check runs for it, and, for the text checks, the set of citable slugs. The key has to hash all of these, or a stale result passes a document that now fails.
  - **Files git does not know yet.** Modified and untracked files have no committed blob ID; they need `git hash-object` (or a content hash) on each run, which is itself a read of every changed file.
  - **Storage.** Plain data, never pickle, so a cache file cannot run code; written atomically, and discarded whole when its schema version changes. Summaries go in one SQLite file, not one JSON file per blob, for the capacity estimate below.
  - **Fail closed.** Any doubt (a missing or unreadable entry, a version mismatch) re-checks the file; `--no-cache` and CI runs always check everything.
- **Remember the last build.** Remember the commit the index was last built at. `git diff --name-only <that commit> HEAD`, plus `git status --porcelain` (modified and untracked), lists the files that may need re-indexing.
- **Combined, as answered.** That list is the fast path to the candidates. The blob ID stays in the cache key, so switching branches or worktrees, and rebasing, reuse entries. If the remembered commit no longer exists (after a rebase or `git gc`), lint falls back to comparing `git ls-files -s` blob IDs with the cache.
- **Capacity (estimates, not measured).** Each run parses only the changed files and runs the checks across documents over cached summaries. A commit would then cost seconds at around a million documents, if the summaries load from one SQLite file rather than one JSON file per blob. The first build costs about a full lint today, paid once: about 39 s per 100,000 documents with the C loader, so roughly 6 to 7 minutes per million.
- **Shared stores.** A group may later want a durable shared store other than a remote git repository, for people who are not technical, or may make git invisible to them. Git stays the local change-control layer either way. The index reads files and git locally, so it does not depend on the remote. Design constraint: the store sits behind an interface.
- **Fresh at merge, not after every commit.** The index is current at every merge without spending time rebuilding it after every commit; a post-commit hook builds it only if a build costs tiny fractions of a second.

## Intended Shape

`engine-lint` gains a cache in one SQLite file under `.engine-lint-cache/` (git-ignored), keyed on `(blob ID, check_title, configuration hash)` with the configuration hash covering the kernel version, the declaration, the vocabularies and `.engine-lint.yaml`. It records the commit it was last built at and finds candidates from git's diff and status, falling back to `git ls-files -s` when that commit is gone. It reads files and git locally and never the remote, and the shared store, whatever it becomes, sits behind an interface. Per-file text findings are cached separately, keyed also on a hash of the citable slugs. The checks across documents always run over every summary. A test proves that changing any input in the key re-checks the file, and CI lints without the cache. The same index can later serve `engine-context-retrieval`, which already stores standings and is rebuilt from files.
