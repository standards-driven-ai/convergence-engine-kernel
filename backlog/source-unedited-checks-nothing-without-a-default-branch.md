---
backlog_item_uuid: bf604c0c-0bc7-496a-84f8-7575c4f107ef
backlog_item_slug: source-unedited-checks-nothing-without-a-default-branch
title: "SOURCE_UNEDITED checks nothing where git finds no default branch"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
trigger: "a clone or CI job is found running lint with neither origin/HEAD nor main, or a second check comes to read the default branch through the same fallback"
concerns: [sourcing, change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: e9c8197c-157c-4585-bd4a-95747c5a034d, document_title: "A source is sealed once it reaches the default branch, and is checked in full before"}
---

# SOURCE_UNEDITED checks nothing where git finds no default branch

## What

`SOURCE_UNEDITED` checks nothing in a clone where git finds no default branch. `check_sources_unedited` (`lint/source_checks.py`) asks `default_branch_ref` (`versions/index.py`) for the branch whose first-parent line seals a source; with no branch named and no `origin/HEAD`, it falls back to `main`. Where `main` does not exist either (a clone whose default branch has another name and whose remote head was never set, or a repository with no remote), `sealing_commit` (`change_trailers/git.py`) finds no branch, reads that as nothing having reached it, and returns None for every source: every source is treated as not yet on the default branch, nothing is compared, and nothing says so. A git failure reading a branch that does exist is raised (`HistoryUnavailable`); only the missing branch is silent.

## Why It Matters

A source is sealed once it reaches the default branch, and `SOURCE_UNEDITED` is what holds it sealed (`decision:2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-in-full-before`). Where the check passes silently, an edit to a merged source's received text goes unreported in that clone. A normal clone and CI, which have `origin/HEAD` or `main`, still report it, so the gap is local; but it fails open and says nothing.

## Context to Resume

Recorded on 2027-01-02 with the source kind's second part, with the behaviour left unchanged.

**Known gap meanwhile:** in a clone with neither `origin/HEAD` nor `main`, `SOURCE_UNEDITED` reports nothing for any source. Six other callers read the default branch through the same fallback (the pre-push ranges in `lint/cli.py`, `change_trailers/branch_changes.py`, `change_trailers/repair.py`, the version index, `context_retrieval/ratified_texts.py` and `documents/retitle.py`); how each behaves without a default branch is not checked here.

## Intended Shape

When no default branch can be found, the check says so rather than passing: a notice naming the branch it looked for and how to set one (`git remote set-head origin --auto`), or a failing finding where sources must be sealed. One signal for every caller of `default_branch_ref` that cannot resolve its branch, so each fails loud the same way.
