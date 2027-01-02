---
backlog_item_uuid: 4cf8f1be-76fd-4192-94f1-749c76d4e27a
backlog_item_slug: one-name-per-meaning-for-the-document-tools-source-flag
title: "One name per meaning for the document tool's --source flag"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2027-01-01
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "Before the kernel's first release tag, after which renaming a flag breaks every caller; sooner if a Decision names the flags"
concerns: [vocabulary]
cites_decisions:
  - {document_kind: decision, document_uuid: 302ff8b5-e6a3-4609-8231-f948de6c3b7c, document_title: "The kernel declares the source kind, never edited once saved, and a fact cites only sources"}
---

# One name per meaning for the document tool's --source flag

## What

`engine-document` gives `--source` three meanings:

1. **`new source --source TEXT`**: where a source's information came from, written to the source's required `source` field.
2. **`new fact --source UUID`** (repeated): a document the fact was concluded from, written to `cited_sources`; only a source is accepted.
3. **`ratify --source REF`**: where the member signed, a pull request's URL, a repository path or `kind:slug`, written to the mark.

## Why It Matters

One flag name holding a text, a UUID and a reference misleads a reader and an agent alike: a value that is right for one command is refused by another, or, for `ratify`, accepted with a different meaning. A key in a file keeps one type and meaning under its name (`guideline:shapes-and-migrations` § Changing a Shape, 1); no rule yet asks the same of a command's flags.

## Context to Resume

Found by the review battery on the source work, 2027-01-01, when `new source` and `new fact` were added beside `ratify`. The field names are settled and stay: a source's `source` (`decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources`) and a fact's `cited_sources`. Renaming a flag changes the tool's interface, so it needs a Decision of its own before it is built.

**Gap meanwhile:** each command's help text says what its `--source` holds, and `new fact` refuses a UUID that names no source; nothing stops a value meant for `ratify` being passed elsewhere.

## Intended Shape

A Decision names each flag for what it holds, for example `new fact --cites-source UUID` (after the field it fills) and `ratify --signed-at REF`, with `new source --source` kept as the field's name; the tool, its help, the guidelines that quote the commands and the tests move together, and the old flags are refused with a message naming the new ones.
