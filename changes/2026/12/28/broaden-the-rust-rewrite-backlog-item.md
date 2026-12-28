---
change_uuid: 01a2bdd7-2117-73f8-8135-9e77971809eb
change_slug: broaden-the-rust-rewrite-backlog-item
title: "The Rust backlog item covers stable kernel tooling, measured first"
record_schema_version: 1
scope: repository
concerns: [efficiency]
changed_paths: [backlog/rule-based-checks-in-rust.md]
covers_records:
  - {record_uuid: 302fb527-d15b-4bb2-8e5c-1c2ba09d2638, effect: altered}
---

# The Rust backlog item covers stable kernel tooling, measured first

## Change

`backlog:rule-based-checks-in-rust` covers rewriting stable kernel tooling in Rust where a measured gain is worth it, not only the rule-based checks: it measures the available gains on real repositories first, keeps Python while the tooling changes often, triggers on the tooling stabilizing or a tool's speed starting to matter, weighs the change to the build, and keeps the side-by-side run. Its title follows; its slug is kept, since the record tools have no rename for a backlog item.

## Rationale

The maintainer asked for the idea to be widened from the rule-based checks to the kernel's tooling generally (request 01a27cc1-6a21-72aa-b14b-cdf3a0253245). An implementing agent would now build something different, so the Change declares the backlog item `altered`.

## Governing Standards

`guideline:versioning` § A Record's Number, rules 2 and 3: the backlog item's intent changed, so this Change declares it `altered`, which raises its number.

## Consequences

A later session picks the tools to rewrite from a measurement rather than rewriting the checks by default, and weighs packaging, per-platform builds, CI and contributor setup before any rewrite. Citations of the backlog item read before this Change are out of date once it merges.
