---
backlog_item_uuid: d2c79c8f-947f-450d-8d4e-ff3e0a6790ce
backlog_item_slug: merging-stacked-pull-requests-in-every-engine
title: "A kernel tool merges a pull request with others stacked on it, in every engine"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [idea]
discovered_on: 2027-01-02
discovered_by: "The steward-threads review battery, on the steward's own merge command"
trigger: "When an engine's kernel pin reaches the branch-deletion Decision, or the first time an agent outside the steward merges a pull request with others stacked on it"
concerns: [change-control]
related_records:
  - {record_kind: guideline, record_uuid: caa73328-4f82-42eb-a609-68ee87951f18, record_title: "Repository Routing"}
  - {record_kind: decision, record_uuid: da097983-fd37-4d60-9be3-18ca5ee9012d, record_title: "An agent that merges a pull request deletes its branch in the same step, in every engine"}
---

# A kernel tool merges a pull request with others stacked on it, in every engine

## What

The branch-deletion rule binds every engine: an agent that merges a pull request with others based on its branch first moves each of them to the merging pull request's base, and merges only once every move has succeeded (`decision:2026-12-15-an-agent-that-merges-a-pull-request-deletes-its-branch-in-the-same-step`, point 3). Only the steward has a command that does it (`steward-convergence-engine` `patterns/interface/steward-merge-commands.md`); any other engine's agent does the steps by hand.

## Why It Matters

The known gap meanwhile: an agent outside the steward that merges a stacked pull request runs three kinds of `gh` command by hand, and a step missed or done out of order closes the stacked pull requests instead of moving them (the test in the branch-deletion Decision's Rationale, point 3).

## Context to Resume

- Raised by the steward-threads review battery, which found that the rule is the kernel's while its only tool is the steward's, and approved as recommended.
- The steward's command is the model: it reads the pull request, lists the open pull requests based on its branch (refusing when the listing may be cut short), moves each in number order, then merges with `--delete-branch`; a failed move stops it and names the pull requests already moved.
- Open questions: whether the kernel's tool replaces the steward's or the steward keeps its own for the request log's merge method; how it finds the repository's merge method.

## Intended Shape

An `engine-` command, with its interface pattern, that carries out points 1 to 3 of the branch-deletion Decision for any repository on the kernel, tested with a stubbed `gh`; the steward then calls it or retires its own.
