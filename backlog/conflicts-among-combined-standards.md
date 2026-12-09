---
backlog_item_uuid: 19556d23-3f29-4933-bf35-2675293e9d22
backlog_item_slug: conflicts-among-combined-standards
title: "Finding and ruling conflicts among combined standards"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
discovered_by: "The kernel's early planning"
trigger: "The first group that combines two or more standard modules or packages for one discipline"
concerns: [standards-packages]
related_records:
  - {record_kind: decision, record_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, record_title: "Standards packages are selected and composed by each group"}
related_paths: [guidelines/repository-routing.md]
---

# Finding and ruling conflicts among combined standards

## What

A way to identify the conflicts among standards a group has combined from several standard modules or packages, to guide the group's override rulings that resolve them, and, if the group wants, to make the result shareable: combine the standard modules, rule the conflicts, and publish the whole as a new standards package.

## Why It Matters

A group may now combine several standard modules or packages for one discipline, and its rulings settle conflicts between them (`decision:2026-11-25-standards-packages-are-selected-and-composed`). A conflict nobody notices is ruled differently by each session, which is the variance an engine exists to remove. Without a way to publish the result, every group that wants the same combination rules the same conflicts again.

## Context to Resume

- The first engine built stops on a conflict between packages and checks its playbooks with `PLAYBOOK_COMPLETE`. That covers one ruling package per action; it does not compare what two packages say about the same thing.
- Overrides and their precedence: `guideline:repository-routing` § Selecting, Combining and Overriding Standards.
- Open: whether conflicts can be found by a program (packages declaring what they govern) or need a judgment step, and where the tool lives (kernel, or `convergence-engine-standards` once it exists).

## Intended Shape

1. **Identify.** Given the standard modules and packages a group combines, list every pair of standards that govern the same action or the same result and say different things.
2. **Guide the rulings.** Present each conflict to the group with the options, and record the group's ruling as an override in its workspace.
3. **Share, if wanted.** Package the combination and its rulings as a new standards package, publishable like any other.
