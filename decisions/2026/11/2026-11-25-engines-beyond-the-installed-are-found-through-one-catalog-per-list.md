---
decision_uuid: 265e38b6-4662-48c6-94b9-e971e5246be7
decision_slug: 2026-11-25-engines-beyond-the-installed-are-found-through-one-catalog-per-list
title: "Engines beyond those installed are found through one generated catalog per list"
record_schema_version: 1
scope: repository
decided_on: 2026-11-25
concerns: [repository-structure, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, record_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
---

# Engines beyond those installed are found through one generated catalog per list

## Challenge Statement

A session in one engine needs to learn that a tool or standard it is about to build already exists in another engine, so that it can be extracted and shared rather than built twice (`backlog:cross-engine-discovery`). `engine-context-retrieval` indexes and searches, in SQLite, only the engines installed on the machine, so finding engines that are not installed is new behaviour. Groups may pass their stewards lists of engines and standards, official and unofficial, and a list may name many engines: a thousand repositories is a plausible size.

This Decision rules one generated catalog per list, a steward's cache in SQLite and a direct query of one engine as the fallback, to be used while engines are built in parallel. Building them needs answers the ruling leaves open: what a catalog entry holds beyond the identity, where an engine says what tools and standards it provides, where the cache lives before any steward exists, and when an entry "looks stale" enough to read the engine directly. The backlog item proposed a new `provides` list in `engine.yaml` for the second question, which every engine would have to keep in step with its own files.

## Decision

1. **One catalog file per list.** Each list publisher builds one file holding, for each engine on its list, that engine's manifest: its `engine.yaml` identity, its `produced_result_kinds`, and its standards index, with the date the catalog was generated.
2. **A kernel tool generates the catalog**, so a publisher need not work out the format.
3. **A steward fetches one file per list**, caches it in SQLite, and refreshes it on demand.
4. **Querying one engine directly is the fallback** when a catalog's entry looks stale.

**A catalog copies what each engine already holds, and an entry is stale by age or by a moved head.**

1. **What an entry holds.** For each engine: the repository and commit read, the identity fields of `engine.yaml`, `produced_result_kinds`, every guideline record in `guidelines/` (its `guideline:{slug}` and title), and the commands each `pyproject.toml` at the root or one level down installs. The catalog carries `catalog_version`, `list_name`, `generated_at` (UTC) and, for engines that could not be read, `unreadable` with the reason.
2. **No `provides` field.** An engine's tools and standards are read from the files that already define them, never declared a second time.
3. **The generator reads git objects, never runs anything**, at the head of the listed ref, and needs no local clone. A local repository is read in place, the fast path. An https or ssh URL is read from the remote with git alone: `git ls-remote` names the head, and a partial clone kept in the machine's cache fetches that commit's directory listing and then only the files an entry is built from, in one batch. The same holds for `read-engine`, so a steward finds and reads engines it has never cloned.
4. **The cache is one SQLite file per machine**, shared by every repository on it, until a steward owns it. Its rows are derived; another schema version is rebuilt empty.
5. **Stale means old or moved.** A hit is stale when its source is older than a limit (30 days by default) or, when asked, when one `git ls-remote` shows the engine's head past the commit cached. A direct read is cached as a source of its own and wins over any older catalog entry.
6. **The tool is `engine-catalog`**, with `generate`, `fetch`, `refresh`, `find`, `read-engine` and `list`.

How a session uses it is `guideline:finding-what-other-engines-provide`.

## Rationale

Discovery has to be quick to search and cheap to keep, for a list of any length, without asking each publisher to do more than publish. Visiting each engine's repository costs little in tool work but meets the hosting service's rate limits at the scale of a long list, so one file per list turns many repository visits into one fetch. Generating that file with a kernel tool means it happens practically on its own, and every steward can read every publisher's catalog because no publisher has to work out or match the format. A catalog is a snapshot, so it carries the date it was generated, and a session that doubts an entry can still go to the engine itself; the direct visit is kept as the fallback rather than the path. Most members will never propose a change to the kernel, so discovery runs on demand rather than continuously, and the steward caches what it fetched so that a repeat search costs nothing. Lists may be official or unofficial, so a catalog is only as trustworthy as its publisher; proving an official list is left to signing releases.

Every part follows one principle: the catalog is a copy, and the engine stays the only home of what it provides. Reading guidelines and installed commands needs nothing from an engine author and cannot drift, which a declared list could. Reading git objects rather than a checkout keeps the generator from running or trusting anything in another party's repository, which matters once lists include unofficial engines. A machine-wide cache serves every repository a person works in, as a steward will, and moves into the steward unchanged. The two staleness tests are complementary: age needs no network and suits the on-demand use this Decision describes, and the head check costs one request per engine hit, not per engine listed, so it stays within the rate limits that ruled out visiting every repository.

**When to revisit:** when catalogs go stale often enough that the fallback becomes the common path, or when a list grows past what one file serves well; when an engine provides something other engines need that is neither a guideline nor an installed command (then the entry gains that kind, read from its own home); when the steward exists (the cache moves under it); if heads move so often that most hits are stale.

## Options Considered

### One generated catalog per list, cached by the steward (chosen)

**Advantages**

- One fetch per list, whatever its length, so a long list meets no rate limit.
- A tool generates every catalog in one format, so publishing one needs no format work and every steward reads every catalog.
- The generation date tells a reader how fresh a catalog is, and the direct query covers a stale entry.
- The steward's SQLite cache spares a repeat search the fetch, and the on-demand refresh spends nothing for members who never search.

**Disadvantages**

- A catalog is only as fresh as its publisher keeps it; hence its date and the direct fallback.
- A list is a claim about who publishes it, and unofficial lists will exist beside official ones; an official list is proven by signing it (`backlog:release-identity`).

### Visit each engine's repository

**Advantages**

- Always current.

**Disadvantages**

- Slow at scale, and meets GitHub's API rate limits: roughly 60 requests an hour unauthenticated and 5,000 authenticated (TODO(verify) at GitHub's REST API documentation, "Rate limits for the REST API").
- Spends those requests on every search, though most members search rarely.

### Copy what engines already hold; stale by age or moved head (chosen)

**Advantages**

- Nothing new for an engine to maintain; the catalog cannot disagree with the engine at the commit it names.
- A session sees exactly how old each hit is and how to refresh it.

**Disadvantages**

- A tool an engine runs only through its Taskfile, not installed as a command, is not found.
- Guidelines are found by title; a standard held only in a Decision is not.

### A declared `provides` list in `engine.yaml`

**Advantages**

- An engine chooses what to advertise, with a purpose sentence per item.

**Disadvantages**

- A second home for facts the engine's files already hold, kept in step only by a lint check yet to be written.

### Read a remote engine through a partial clone kept in the cache (chosen)

**Advantages**

- Works from a URL alone, so a steward reads engines it has never cloned.
- Fetches one commit's directory listing and only the identity, guideline and `pyproject.toml` files, however large the engine, in one batch; a later read fetches only what changed.
- Uses the same partial-clone reader the kernel already uses for standard module sources, so there is one way to read another party's repository.

**Disadvantages**

- The cache holds one small clone per engine read; deleting it costs only a refetch.
- A server that does not support filtering sends the commit's files whole: slower, still correct.

### A temporary shallow clone per read

**Advantages**

- Nothing is kept on disk between reads.

**Disadvantages**

- Downloads every file at the head of each engine, though an entry needs a handful, and downloads it again on every read.

### Read only engines cloned on the machine

**Advantages**

- No network access while generating or reading.

**Disadvantages**

- A steward could never find an engine it had not already cloned, which defeats discovery.

### Read each engine's checkout files, not git objects

**Advantages**

- Uncommitted changes are visible.

**Disadvantages**

- A catalog would describe a state no commit has, and the generator would read a working tree another tool may be changing.

### A cache per repository

**Advantages**

- Each repository controls its own catalogs.

**Disadvantages**

- The same catalog fetched and stored once per repository, and searches that disagree between repositories on one machine.

## Consequences

- The catalog generator, the steward's cache and the fallback query are built under `backlog:cross-engine-discovery`, now rather than later, so that they serve while the engines are built in parallel.
- `backlog:cross-engine-discovery` is resolved: the generator, the cache and the fallback exist, and the guideline tells a session to search before building.
- Engines become findable as soon as a list's publisher generates a catalog; engines whose `engine.yaml` predates the kernel's identity fields are reported unreadable until migrated.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
