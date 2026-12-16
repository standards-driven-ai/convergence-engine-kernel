---
backlog_item_uuid: 12d00538-fcc9-4497-9cde-fdc47479ceb5
backlog_item_slug: lint-checks-a-grants-module-capabilities
title: "Lint checks a hand-edited grant's module capabilities as creation does"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "The maintainer, answering a question on the pull request that added the creation check"
trigger: "Change support has merged, or a hand-edited grant is found naming a capability its module does not sign with"
concerns: [guardrails]
related_records:
  - {record_kind: decision, record_uuid: 8380415d-1699-4136-93e2-310cebaca7d9, record_title: "A grant's qualified capability is checked where it is written when its module is selected there, and warned of otherwise"}
---

# Lint checks a hand-edited grant's module capabilities as creation does

## What

`decision:2026-12-15-a-grants-qualified-capability-is-checked-where-written-when-its-module-is-selected` refuses a qualified capability whose module is selected but does not sign with it. That check runs only in `engine-record new grant` (`records/create.py` `grant_capabilities`). `engine-lint`'s `GRANT_STATEMENTS` (`grants/model.py` `statement_problems`) checks a qualified capability's shape only.

## Why It Matters

The known gap meanwhile: CI does not catch a hand-edited grant. CI runs `task pre-commit` (`.github/workflows/pre-commit.yml`), which runs `engine-lint`, not `engine-record`, so a capability typed or changed by hand in a grant file passes CI even where the selected module does not sign with it. Only a grant written through `engine-record` is checked today. This item is what makes CI catch it.

## Context to Resume

- Raised as KFU-Q2 on the pull request that added the creation check; the maintainer answered yes, as a follow-up.
- `LoadedModules.signing_capabilities_by_module` (`modules/loading.py`) already gives each selected module's signing capabilities, and `split_qualified_capability` (`grants/model.py`) splits a name. Creation and lint should share these, so the two checks cannot drift.
- Lint's grant checks are in `lint/grant_checks.py`; lint is being changed on the Change-support branch, so this waits for that to merge.

## Intended Shape

**Defined target:** `GRANT_STATEMENTS` reports a qualified capability whose module the repository selects but which that module does not sign with, using the same unit creation uses. A module that is not selected leaves the name unchecked, as at creation. Tests cover a hand-edited misspelling with the module selected (a finding), the same name with the module not selected (none), and a correct name (none).
