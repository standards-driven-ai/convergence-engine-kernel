---
decision_uuid: 9241613d-8b3e-4a41-92e3-679ec4791f24
decision_slug: 2026-12-05-the-context-tool-is-built-in-the-kernel-and-every-context-file-has-metadata
title: "The context tool is built in the kernel now, and every kind of file holding context has a template with metadata"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-05
concerns: [efficiency, documentation]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, document_title: "Source documents: a form, a source field, a template per form, and research management"}
---

# The context tool is built in the kernel now, and every kind of file holding context has a template with metadata

## Challenge Statement

The context tool, `engine-context-retrieval`, was planned for the kernel only as a stretch item that could be cut, though a working version of it already existed. An audit of 2026-12-04 found over 360 Markdown files with no metadata the tool could use (`backlog:source-documents`, Audit), so even a built tool could find them only by their text.

## Decision

- `engine-context-retrieval` is built in the kernel now, not deferred.
- Every kind of file that holds context for agents has a template with defined metadata, so the tool can find it when needed.
- The tool's goal is to give agents all relevant context in few turns and tokens, never hiding any. How it searches is settled by a separate consideration.

## Rationale

There was no reason to defer it. A working version already existed, so the cost of building it was known, while every engine launched without it would find its context by memory or guesswork, which is the variance the engines exist to remove. Building it now means every engine finds context the same way from the start.

A tool is only as good as what it can see. A file without metadata can be found only by its text, so a search for a kind of document, a subject or a standing misses it. Giving every kind of context file a template with defined metadata is what lets the tool find each file when it is needed, and the audit shows the gap is large enough to need the rule.

The goal bounds both choices: agents should find all the context they need in few turns and few tokens, and no search mechanism may ever hide relevant context from them. Efficiency is pursued through better ranking and narrower results, never by blocking an agent from context. The search methods themselves are left to the consideration on how the tool searches.

**When to revisit:** when the context-tool consideration reports a different approach to finding context.

## Options Considered

### Build it now, with metadata for every context file (chosen)

Build `engine-context-retrieval` in the kernel before launch, and give every kind of context file a template with metadata.

**Advantages**

- Every engine finds context the same way from the start, instead of by memory or guesswork.
- The tool already works in an engine and its kernel name is chosen, so building it is a known, bounded cost.
- Metadata lets the tool find files by kind, subject and standing, not only by text.
- Agents reach the context they need in fewer turns and tokens.

**Disadvantages**

- Each kind of context file needs a template and its files a header, across the hundreds of files the audit found.

### Keep it as a stretch item

Launch without the tool in the kernel and build it if time allows.

**Advantages**

- Less work before launch.

**Disadvantages**

- Engines launch without a reliable way to find their context, and agents work from memory or guesswork.
- Leaves unbuilt a tool already proven in an engine and already named for the kernel.

### Build the tool, but leave metadata for later

Build `engine-context-retrieval` and let it search files as they are.

**Advantages**

- The tool arrives without the work of templates and headers.

**Disadvantages**

- Files without metadata can be found only by their text, so searches by kind, subject or standing miss them.

## Consequences

- Each kind of file the audit lists gains a template with metadata, through the item or migration that owns it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
