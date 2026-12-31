---
decision_uuid: bc2a406f-0839-48d8-b61f-104372424fe9
decision_slug: 2026-11-25-untrusted-input-is-read-in-quarantine-before-any-response
title: "Untrusted input is read in quarantine, in traceable batches, and a separate flag can halt the response"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [privacy, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# Untrusted input is read in quarantine, in traceable batches, and a separate flag can halt the response

## Challenge Statement

Agents read email, web pages and research that someone else wrote. Any of it may carry instructions meant to redirect an agent (prompt injection). The engines expose no AI interface that invites people to send input and expect a response; they reach out and read. Where they do respond, today's senders have little reason to expect an agent reads their words, but that will change as agents become common. Reading each item in its own sub-agent would be safe but wasteful at scale: research that reads ten thousand articles need not start ten thousand sub-agents.

## Decision

- A fetching session saves untrusted content unread.
- A second session, with no tools and no private data, is given the content and its stated purpose and asked whether anything in it would change that purpose. Only content that clears goes to the session that writes a response, which handles it under rules fixed before the reader started.
- Content is read in batches. When a batch raises a challenge, the challenge is traced to its batch and the batch is read again without the challenging items. A strong reason to split further may be raised.
- The injection flag is raised separately from the agent that formulates the response. A tool checks the flag before any response is processed; a raised flag shuts the whole process down and raises it for review.
- A reader that changes course or tries new actions after reading is itself an alarm.
- For mail, a read-only connector limited to that use is preferred over driving a browser.

## Rationale

The design rests on separation: the session that reads untrusted content can do nothing, and the session that can act never reads content that has not cleared. Fetching without reading, judging in a session with no tools and no private data, and responding under rules fixed in advance means an injected instruction meets only a reader with nothing to misuse. The reader is asked one narrow question, whether anything in the content would change the purpose it is being read for, so its judgment is tied to how the content will be used.

Batching keeps that protection affordable. One reader per item isolates a challenge by itself but multiplies sessions with the volume of reading; a batch costs one session, and because each challenge can be traced to its batch and the batch read again without the challenging items, nothing is lost by grouping. Should a strong reason appear to split batches further, it can be raised then.

The halt sits outside the responding agent on purpose. If the agent that might be redirected were also the one judging whether it had been, an injection could talk it out of raising the alarm; a flag raised by a separate reader and checked by a tool before any response is processed cannot be argued with, and stopping the whole process for review fails closed. A reader that changes course or reaches for new actions after reading gives a second, independent signal.

For mail, a read-only connector exposes only the one capability needed and is more efficient than driving a browser, which would hand the reading session a general tool it does not need.

**When to revisit:** when an attack set, tested from a variety of angles, finds an injection that clears the reader; when senders begin to expect agents to read them.

## Options Considered

### Quarantined batch reader, a separate flag, a tool that halts (chosen)

Fetch unread, judge in a tool-less session per batch, and let a tool halt the process on a raised flag before any response.

**Advantages**

- An injection never reaches a session that can act: the reader has no tools and no private data, and the responder sees only cleared content.
- Cost scales with batches, not items, so reading ten thousand articles needs a handful of readers.
- A challenge stays traceable: the batch that raised it is read again without the challenging items.
- The flag is checked by a tool, not by the agent that might be redirected, so it cannot be talked out of; the process fails closed and goes to review.
- A reader's change of course is a second alarm, independent of the flag.

**Disadvantages**

- An extra session per batch, and a step between fetching and responding.
- A challenge in a batch means reading that batch again.

### One reader per item

Each item of untrusted content is read in its own sub-agent.

**Advantages**

- A challenge isolates itself to one item with no tracing.

**Disadvantages**

- Wasteful at scale: one session per article, message or page, when batches with tracing give the same isolation.

### The responding agent judges the content itself

The agent that writes the response decides whether the content is safe.

**Advantages**

- Cheapest: no extra session and no extra tool.

**Disadvantages**

- The agent that might be redirected is the one deciding whether it was, so a successful injection can suppress its own detection.

### Read mail by driving a browser

The reading session opens the mailbox in a browser it controls.

**Advantages**

- Works with any mail service a browser can open.

**Disadvantages**

- Gives the reading session a general tool with far more reach than reading mail needs, and is less efficient than a connector limited to read access.

## Consequences

- Engines that read outside content (correspondence, research) build on this before they read real mail.
- An attack set tests the reader from a variety of angles before it is relied on.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
