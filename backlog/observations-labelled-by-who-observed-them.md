---
backlog_item_uuid: e5b135c8-bfbb-4442-97ed-434662005d88
backlog_item_slug: observations-labelled-by-who-observed-them
title: "Observations are kept as sources, labelled by who observed them, with their figures, and pulled only when relevant"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap, idea]
discovered_on: 2026-12-16
discovered_by: "Kernel review of how session observations are kept as sources"
trigger: "The kernel supports Change records for every commit, and that work has merged"
concerns: [sourcing, efficiency]
related_records:
  - {record_kind: backlog_item, record_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, record_title: "Source records: a form, a source field, a template per form, and research management"}
  - {record_kind: decision, record_uuid: bda7b6b3-0567-4c60-8e59-ea4f3543d601, record_title: "A member's observations are sources in a workspace, and are restated in general terms elsewhere"}
---

# Observations are kept as sources, labelled by who observed them, with their figures, and pulled only when relevant

## What

Keep observations as sources, clearly labelled. An observation is something noticed while work was done: a cost seen in a run, a tool that misbehaved, a pattern across sessions. It may be made by an agent, by a member, or by something else, such as a tool's own report. Today a member's observation may become a source in a workspace (`guideline:sourcing-and-citation` § Observations), but nothing says who or what made an observation, nothing keeps its figures beside it, and nothing tells the context tool when one is worth pulling.

## Why It Matters

Observations carry evidence the framework would otherwise lose: the figures behind them (counts, sizes, costs, dates) are what make a later decision checkable. Kept carelessly, they do harm. Unlabelled, an agent's guess reads like a member's report. Pulled into every session, a growing pile of observations bloats context and drags sessions down. The known gap meanwhile: observations are kept, if at all, as loose notes or inside working papers, their figures are restated or dropped, an agent's observation is not told apart from a member's, and the context tool has no way to pull them only when they bear on the work.

## Context to Resume

- `backlog:source-records` plans the `source` kind: a `source_form` from a starter list of eight (`statement` and `surface-capture` among them), a required `source` field saying where the information came from, subjects by links, retrieval by the context tool, and fading with a standing. This item is the observation's part of that design and should be built with it, so the two do not define the same thing twice.
- **Sub-properties today:** neither the kernel nor the standards repository lets a source classification carry sub-properties. The kernel has no `source` kind yet; `backlog:source-records` plans one flat `source_form` value, and its agreed changes accept flat fields rather than a classifications map. The use-case module's sources are written `{type}: {locator}`, the type one of `request`, `supplied-result` or `ruling` (`convergence-engine-standards` at commit a859ace424392fd0897f892cd8052146a0cde5da, `standard-modules/result-kind/use-case/definition.md` § Sources; its check reads the type as one word, `checks/src/use_case_checks/utils/locators.py` `SOURCE_ENTRY`), with no place for a further property.
- Open: whether who observed is a field of its own (such as `observed_by`, valued `agent`, `member` or `tool`, with the member's or agent role's identity where known) or a refinement of the form; what an observation must hold to be pulled later (subjects by links, the kind of work it bears on, a date after which it fades); where its figures live (in the record, or in a capture it cites); and how this fits the source taxonomy as a whole. The last may be the larger question.
- Constraint: an official repository never cites a session observation and restates the point in general terms instead (`decision:2026-12-15-a-members-observations-are-sources-in-a-workspace-and-restated-in-general-terms-elsewhere`); this item changes where observations are kept and how they are found, not that rule.

## Intended Shape

**Defined target:** an observation is a source of a registered kind or form, in a workspace, that says who or what observed it (agent, member or other) and keeps its figures with it, whole. Its subjects are links to the records it bears on, plus whatever the context tool needs to judge relevance, so the context tool pulls it when the work touches those records and at no other time. The labels fit the source taxonomy `backlog:source-records` defines, so an observation sits beside every other source and is read the same way. Tests cover an observation by each kind of observer, its figures surviving retrieval, and an observation left out of a context request it does not bear on.
