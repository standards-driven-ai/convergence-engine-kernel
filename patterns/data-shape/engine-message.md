---
pattern_uuid: 28b8b2b9-d84a-46d8-aede-f95f209c878e
pattern_slug: engine-message
title: "An Engine's Message to Its Steward"
record_schema_version: 2
scope: repository
standing: active
pattern_type: data-shape
related_paths: [src/convergence_engine_kernel/messages/kinds.py, src/convergence_engine_kernel/messages/framing_check.py]
---

# An Engine's Message to Its Steward

## Applies To

A message an engine sends its steward, and a message the steward sends an engine: YAML front matter (the header) and a Markdown body. `engine-signal` writes the header and reads each kind's fixed fields from § Fixed Fields by Kind below; the session supplies the kind, the fixed fields and the body. How a message is sent, checked and received: `guideline:engine-messages`. Why the engine frames its own messages: `decision:2026-12-06-an-engine-frames-its-messages-and-checks-them-before-sending`.

## Shape

### The Header

Every message carries these fields. The tools write the header; a session supplies only the kind, the `ask` and `reply_to` where they apply, the fixed fields of the kind and the body.

| Field | Holds |
| --- | --- |
| `message_uuid` | A version 7 UUID, minted by the tool when it sends the message; it names the message's file (§ Where It Is Kept) |
| `request` | The request's identifier |
| `ask` | The ask's identifier, when the message concerns one ask |
| `engine` | The engine's slug |
| `direction` | `to-steward` or `to-engine` |
| `kind` | A value from `registry:message-kinds` |
| `reply_to` | The `message_uuid` this message answers, when it answers one |
| `holder_epoch` | In every message the steward sends: the request's holder epoch. An engine refuses a message whose epoch is older than the newest it has seen for the request |
| `authentication` | Always present; empty while messages stay on one machine |
| `framing_check` | In every message an engine sends: `passed`, or `failed` when the check below still fails after two revisions |
| `framing_check_answers` | In every message an engine sends: each answer the check gave, in order, with the revision it judged, who answered (`service` or `review-agent`), the model and the seconds it took |
| `fields` | The kind's fixed fields, as the session gave them |
| `sent_at` | The time sent, in UTC (`2026-12-04T11:36:00Z`) |
| `origin` | Only when the message carries a person's words: the channel, the inbound message, the member, the assurance, and the words exactly as received. Written by the tools, never by a model |

### The Body

- The body holds prose and references: a branch, a commit, a pull request, a record identifier. It never holds a diff, tool output, a log, or a request's own words copied from its record.
- It says what the receiver needs to act and nothing the receiver can look up from a reference it was given.
- A message that changes what is wanted states the change with an example of each rule it adds.

### Fixed Fields by Kind

A message an engine sends gives every fixed field of its kind, each saying what the table asks of it. A field with nothing true to say is not filled with something plausible; the engine asks a `question` instead. A field marked `when …` is given only when that holds; a field with values takes one of them. `engine-signal` reads this table.

| Kind | Field | Given | Values | Says |
| --- | --- | --- | --- | --- |
| `need` | `result_kind` | always | any | The kind of result wanted, named as a result, never as an engine |
| `need` | `purpose` | always | any | What the result is for: the ask it serves and what this engine will do with it |
| `need` | `example_of_done` | always | any | One concrete example of a result that would satisfy the need |
| `need` | `follows_ask` | always | any | The ask this need follows from |
| `need` | `blocking` | always | `yes`, `no` | Whether this engine is stopped until the result arrives |
| `question` | `question` | always | any | One question, answerable by the party it is for |
| `question` | `for` | always | `member`, `steward` | Who the question is for |
| `question` | `options` | when the answer is a choice | any | The choices |
| `question` | `meanwhile` | always | any | What the engine does until it is answered |
| `ready` | `ask` | always | any | The ask the work is for, given as the header's `ask` |
| `ready` | `where` | always | any | The branch, commit or pull request |
| `ready` | `done_against` | always | any | How the work meets the ask's example of done |
| `ready` | `checks` | always | any | The checks that ran and passed |
| `blocked` | `ask` | always | any | The ask that is blocked, given as the header's `ask` |
| `blocked` | `cause` | always | any | What stops the work |
| `blocked` | `unblocks` | always | any | What would let it continue |
| `attention` | `waiting_on` | always | any | The kind of prompt the session waits on, without its contents |
| `attention` | `session` | always | any | The session's identifier in its host, so the steward can say which to attach to |
| `ended` | `outcome` | always | `complete`, `abandoned`, `failed` | How the session ended |
| `ended` | `unsent` | always | any | Anything the session knows that the record and its messages do not yet hold, or `none` |

### What Does Not Belong

- **The name of another engine, or a request to route to one.** Only the steward routes; a `need` names the result it wants.
- **Instructions to the steward** about how to do its own work.
- **Diffs, tool output and logs.** Reference the commit or the file instead.
- **A member's words**, except words received in an `origin`, passed back unchanged with that origin.
- **Personal details** beyond the identifiers the request record already holds.

### Where It Is Kept

A queue holds one directory per stream, one request's messages to or from one engine in one direction. The outbox has the same layout.

| File | Written by |
| --- | --- |
| `{request}/{engine}/{direction}/messages/{message_uuid}.md` | the sender |
| `{request}/{engine}/{direction}/acknowledgements/{message_uuid}-{acknowledgement_uuid}.yaml` | the receiver |

Every file is named by a version 7 UUID minted for it, so no path is ever written twice and a stream sorts by its messages' UUIDs. The earlier layout named a message `{sequence, six digits}-{message_uuid}.md` and an acknowledgement `{message_uuid}.yaml`.

## Example

A `need`, as `engine-signal send` writes it:

```markdown
---
message_uuid: 01a24c3e-7b10-7d42-9c6e-5f1a2b3c4d5e
request: 01a24c20-1d00-7a11-8b22-334455667788
engine: example-engine
direction: to-steward
kind: need
authentication: ''
framing_check: passed
framing_check_answers:
- revision: 0
  answer: 'yes'
  answered_by: service
  model: claude-haiku-5-5
  seconds: 1.204
fields:
  result_kind: use-case
  purpose: The ask to design checkout needs the use cases it must serve before the components are drawn
  example_of_done: Three confirmed use cases for checkout, each with its actors, trigger and success outcome
  follows_ask: 01a24c21-0000-7000-8000-000000000001
  blocking: 'yes'
sent_at: 2026-12-08T10:15:00Z
---

The checkout design waits on these use cases; the request record holds the member's goals for checkout.
```

## Conformance Question

> Does this message give every fixed field of its kind, each saying what the standard asks of that field (for a `need`: a result named as a result and not as an engine, what it is for, and one concrete example of done), and does it hold nothing the standard excludes? Answer yes or no.
