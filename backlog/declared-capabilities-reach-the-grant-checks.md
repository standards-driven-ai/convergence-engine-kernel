---
backlog_item_uuid: 9d2e8263-1993-4cea-ad44-225e851236ba
backlog_item_slug: declared-capabilities-reach-the-grant-checks
title: "Capabilities an engine or standard module declares reach the grant checks"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
discovered_by: "Review battery on the module-signing change, 2026-12-09"
trigger: "An engine's own capability (such as prioritize-requests or ratify-ruling) must be granted, or two selected standard modules sign kinds under one capability name"
concerns: [decision-records]
related_records:
  - {record_kind: decision, record_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052, record_title: "A grant names a standard module's capability qualified by its slug"}
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
---

# Capabilities an engine or standard module declares reach the grant checks

## What

The grant checks (lint's `GRANT_STATEMENTS` and `GRANT_CHAIN`, `engine-record new grant` and `ratify`) know the kernel's capabilities and the `signed_by` of the selected standard modules' kinds. Two kinds of declared capability are still unknown to them, and one collision is unguarded:

- a capability an engine declares (its own kinds' `signed_by`, or one that signs no kind, such as `prioritize-requests`), so no grant can give it and `ratify` refuses a mark on an engine's own sealed kind;
- a capability a standard module declares that signs no kind;
- two selected standard modules, or a module and the kernel, signing kinds under one name, which widens every grant that lists the name bare.

## Why It Matters

Until an engine's capabilities are known, its sealed kinds cannot be signed under a grant, and its permissions (the steward's defaults) cannot be granted as `guideline:members-and-grants` § Grants describes. The collision lets selecting a module silently give a member more than their grant was written for.

## Context to Resume

- Where it came from: the review of `decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug`, which leaves these open in its Consequences and When to revisit.
- Engines register their own capabilities in their declaration (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`); the kernel does not yet read them for grants.
- A precedent for the collision: a value declared twice in a vocabulary modules add to is refused (`VOCABULARY_EXTENSION`; `guideline:record-kind-standard` § Pattern Types).

## Intended Shape

- The repository's own declaration's capabilities, and an engine's when its records are checked, join the known capabilities as a selected module's `signed_by` does.
- A capability name declared by two selected standard modules, or by a module and the kernel, is refused where the lock is written, naming both.
