---
decision_uuid: 718c69c3-dd85-47e5-b48a-441b29aacb1b
decision_slug: 2026-11-27-a-release-starts-fresh-and-goes-through-a-dedicated-release-repository
title: "A release starts from a fresh commit and goes through a dedicated release repository"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-27
concerns: [change-control, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [da5c65098fce506c99e46bda0730e2cad24755c8]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 976cda7a-d97c-45ae-a20b-3a65d985b01c, document_title: "Release identity: a signed official list of engines and standard modules"}
---

# A release starts from a fresh commit and goes through a dedicated release repository

## Challenge Statement

The kernel, the standards repository and the engines are being built in private repositories whose history holds working names, retired terms and work later replaced. Once released, people download and verify what is published, so they need one place that lists releases and one process that turns a commit into a release they can trust. Without a decision, each repository would release in its own way, carrying its working history with it, and nothing would tell a downloader which bytes are the official ones.

## Decision

- **Fresh start.** Before release, Decisions and materials are updated to the terms used at release, and each released repository starts from a fresh commit in a fresh repository, leaving the working history out.
- **A dedicated release repository**, `convergence-engine-releases`, holds the list of releases and the release workflow, apart from the repositories it releases.
- **Promotion.** A process promotes a commit on `main` to a tagged release. Release bundles are signed. A `latest` tag names the newest release, and GitHub holds earlier versions.
- **Downloads.** The project's site may offer a release and its signature for download, but GitHub serves the bytes, not the site.
- **Contribution section.** At launch, each public repository's README has a Contribution section that says only that it is in progress.

## Rationale

What is released should be clean, trustworthy and listed in one place. A fresh start releases the work in the terms it is released under, so a newcomer reads a cleaner slate rather than a history that teaches retired names and replaced work; the full history stays in the private repositories for those who built it. A dedicated repository gives the list of releases and its workflow one owner, so no engine has to carry release machinery and there is one list to check, where releasing from each engine would repeat the machinery and scatter the list. Promoting a commit on `main` and signing the bundle let anyone check that what they downloaded is what was released. Letting the site offer the download and the signature, while GitHub serves the bytes, gives readers a convenient path without making the site part of what must be trusted: a compromised site could not substitute a bundle. Until contribution guidelines exist, a Contribution section that says the work is in progress tells a reader where contribution will be described without promising a process that does not exist yet.

**When to revisit:** when contribution guidelines exist; when a release needs a second channel besides GitHub.

## Options Considered

### A dedicated release repository, fresh repositories, signed promotion from main (chosen)

**Advantages**

- The released history is clean: it uses the release's own terms and does not teach retired names or replaced work.
- The list of releases and the release workflow have one owner, apart from the repositories released, and there is one list to check.
- Signed bundles promoted from `main` can be verified by anyone who downloads them.
- The site can offer downloads without serving bytes itself, so it stays out of the trust path.

**Disadvantages**

- One more repository to maintain.
- The working history stays only in the private repositories, so the public record starts at release.
- Decisions and materials must be updated to release terms before the fresh start.

### Release from the working repositories as they are

**Advantages**

- No migration step and no update of terms before release.

**Disadvantages**

- Retired names and replaced work ship with the history, where readers can learn them as current.

### Each engine releases itself

**Advantages**

- No shared repository to maintain.

**Disadvantages**

- The release machinery is repeated in every engine.
- There is no one list of releases to check.

### The site serves the release bytes

**Advantages**

- Downloads come from one familiar place.

**Disadvantages**

- The site becomes part of the trust path: anyone who could change the site could change what people download.

## Consequences

- Signing identities are kept from agents (`backlog:release-identity`).
- Before release, Decisions and materials are reworded to the terms used at release.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
