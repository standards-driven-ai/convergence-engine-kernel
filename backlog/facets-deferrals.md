---
backlog_item_uuid: 49d256bb-15e3-4a5c-ba33-6bfdf1036aad
backlog_item_slug: facets-deferrals
title: "The facets Decision's deferrals, each with its target, trigger and known gap"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
discovered_by: "The review battery's re-run over the facet type and instance change"
trigger: "Any one of the triggers listed in the item fires"
concerns: [standards-packages]
related_records:
  - {record_kind: decision, record_uuid: 6410e4fe-75a8-4dd3-8e4a-ffab63839199, record_title: "Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force"}
---

# The facets Decision's deferrals, each with its target, trigger and known gap

## What

The facets Decision defers nine pieces of work. Each is held here with its target, its trigger and the gap that stays open until it is done.

| Deferred | Target | Trigger | Known gap meanwhile |
| --- | --- | --- | --- |
| Replacing statements | A conditional part may replace a core statement, with a new identifier | The first core statement that cannot be split into per-instance parts | A statement that differs by instance is split into parts |
| Exclusive facet types | The lock refuses two instances of one type in force at once | The first pair of facet instances that cannot both occur in one project | Nothing stops a selection holding instances that cannot coexist |
| Automatic closure over `cites_modules` | The lock brings in a part's cited modules itself | The second time a selector must add a part's cited module by hand | The selector adds them; the lock refuses until they do |
| Handling variants | Alternative parts for one instance, exactly one chosen per selection | The first facet instance whose modules must offer alternative parts that cannot be separate instances | Alternatives are instances of one facet type |
| Integration points | Rules that apply where two or more facet instances meet | The first shared rule that cannot be stated with a citation, `requires` and a part keyed to one instance | Such a rule sits in the narrower instance's part, naming the other in words |
| Facet retirement | The tools retire a facet type or instance | The first retired facet type or instance | A retired slug stays defined; it is never reused |
| The lock's report of statements moving between core and parts | `engine-module lock` reports a statement that became conditional, or core | The first release that moves a statement between core and a part (ruled on the maintainer\'s stated approval of 2026-12-09T13:13:18Z) | Authors treat the move as an altered statement by hand (`guideline:standard-modules` § Facets) |
| Telltale-word notices | Lint notices a core that names a facet instance's product or format | The second `guardrail:standard-form` finding of a core that assumes a facet instance (ruled on the maintainer\'s stated approval of 2026-12-09T13:13:18Z) | `guardrail:standard-form` asks it of each changed record |
| Facet-conditional guardrails and Conformance Questions | A guardrail or question that applies only while a facet instance is in force | The first guardrail or question that is wrong for a project without the instance (ruled on the maintainer\'s stated approval of 2026-12-09T13:13:18Z) | A guardrail's reviewer reads the parts in force |

## Why It Matters

The Decision states triggers for the first six. Its Consequences also say the last three are deferred "each with its trigger above", but it gives them no trigger. Without this item, nothing would reopen them.

## Context to Resume

- Why each one was deferred: `decision:2026-12-09-facets-make-standard-modules-composable` § Rationale and § Consequences.
- What holds meanwhile: `guideline:standard-modules` § Facets; the shapes and refusals: `artifact-types/registry.md` § Facets and Conditional Parts.

## Intended Shape

Each row is closed by its own change once its trigger fires, and removed from this table when that change merges. When every row is closed, this item is done.
