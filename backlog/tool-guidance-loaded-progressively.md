---
backlog_item_uuid: 18c99053-a9bc-4937-8c67-c60b31862e0d
backlog_item_slug: tool-guidance-loaded-progressively
title: "Tool guidance is loaded progressively: a small core always in context, the rest just in time"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [improvement, idea]
discovered_on: 2026-12-16
discovered_by: "Kernel review of how much tool guidance a session carries in context"
trigger: "Per-request token use is recorded, so the cost of calling a command's --help and the cost of using a tool inappropriately can both be measured"
concerns: [efficiency, documentation]
related_records:
  - {record_kind: guideline, record_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, record_title: "Finding Context"}
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
---

# Tool guidance is loaded progressively: a small core always in context, the rest just in time

## What

Load tool guidance progressively. A small core of tools, those nearly every session uses, stays in context with what each is for; the rest is loaded just in time, when a session reaches for a tool. Today a guideline that covers a tool says both when to use each command and what each command prints: `guideline:finding-context` § Ask the Tool by Task, for example, gives each `engine-context-retrieval` subcommand and the bundle it returns, and `guideline:review-battery` describes what each `engine-review` subcommand writes. A session that reads the guideline to learn when to use a command also reads every output description, whether it runs that command or not.

## Why It Matters

Guidance kept in context is carried by every request of every session, whether or not the session uses the tool it describes. Guidance read only when a tool is used is carried instead by a `--help` call in the sessions that use the tool. How each of these is charged varies by model and provider, so this item compares them by the tokens each request carries, not by price. The saving is worth taking only if sessions still choose the right tool: a tool used inappropriately is expected to cost far more work than a `--help` call, so a change that saves context but leads to more misuse is a loss. The known gap meanwhile: guidance is loaded whole, and nothing measures either how often a session calls `--help` or how often it uses a tool inappropriately, so the trade cannot be judged.

## Context to Resume

- Each `engine-` tool already has argparse `--help` for every subcommand, so the output descriptions have a home to move to; `CLAUDE.md` § Working Agreements already points sessions at `--help` for `task record -- new …`.
- Constraints: one home per fact, so an output description moved to `--help` is deleted from the guideline, not copied; the guideline keeps when to use each command and the rules that bind its use. Harnesses differ in how they load skills and guidance on demand (`guideline:harness-support`).
- Open: which tools form the core; how inappropriate tool use is detected (a wrong command for the task, a search done by hand that a tool answers, a tool re-run because its output was misread), and whether a reviewer or a tool counts it.
- Depends on per-request cost data: the measurement compares sessions request by request, which needs each request's tokens recorded.

## Intended Shape

**Defined target:** a named core of tools whose when-to-use guidance stays in context; every other tool's guidance loaded when a session first uses it. **Experiment first:** move each command's output description from the guidelines to that command's `--help`, keep in each guideline only when to use the command, and run comparable sessions before and after. Measure the `--help` calls per session and the tokens they carry, and the inappropriate tool uses per session, and keep the change only if misuse does not rise by more than the saving. Record the result in a Decision either way.
