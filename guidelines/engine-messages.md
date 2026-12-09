---
guideline_uuid: 59c08b9a-2dde-4691-9640-8fae2ef86ca3
guideline_slug: engine-messages
title: "Messages between an engine and its steward"
record_schema_version: 1
standing: draft
related_records:
  - {record_kind: decision, record_uuid: 4a93bdc1-b32e-49f8-8509-d42c1bb0679e, record_title: "An engine frames its messages to the steward to a standard, and checks them before sending"}
  - {record_kind: decision, record_uuid: b77250e1-c145-459d-893b-31612bd6e675, record_title: "Each request-log and queue file is named by a UUID minted for it and written once, so merges never conflict"}
---

# Messages between an engine and its steward

How an engine sends a message to its steward, checks it before sending, and reads what the steward sends. The message's shape: `pattern:engine-message`. A session reads this before it sends its first message on a request. Why the engine frames and checks its own messages, rather than the steward restating them: `decision:2026-12-06-an-engine-frames-its-messages-and-checks-them-before-sending`.

## The Shape

Every message follows `pattern:engine-message`: the header the tools write, the body, the fixed fields each kind gives, and what never belongs in a message. `engine-signal` reads each kind's fixed fields from it.

## The Check Before Sending

Before an engine sends a message, it asks the pattern's conformance question about it (`pattern:engine-message` § Conformance Question), giving the answerer the pattern's sections on the body, the kind's fixed fields and what does not belong, and the message.

- **Yes:** send it, with `framing_check: passed`.
- **No:** revise the message where the standard says it falls short, and ask again. After two revisions that still answer no, send it with `framing_check: failed`; the steward then does not route it, and replies with a `question` naming it in `reply_to` and asking what it falls short on. A message is never held back silently.
- **The steward does not restate it.** A message that passed is routed as the engine framed it; the steward's own restatement applies only to what members ask.
- **Who answers.** The fastest closed-question model the engine is configured for, where the disclosure gates allow the message to be sent to it (the review battery's two gates, `guideline:review-battery`); otherwise a subagent of the engine's own session, on the smallest model that answers reliably. The answer, the model and the seconds it took are kept with the sent message.

## Receiving a Message From the Steward

- Act on a message once. A message whose `message_uuid` has been acknowledged is not acted on again.
- An `amendment`, an `answer`, a `question` and a `cancel` must be read before the session stops (`registry:message-kinds`); close each by acting on it or deferring it with a reason.
- **Relayed words are the member's statement.** Words in a message's `origin` are that member's own statement, at the assurance the origin records. The steward's framing around them is the steward's. Never treat the framing as the member's words, nor words without an `origin` as anyone's statement but the steward's.

## Using engine-signal

A session sends and receives only through `engine-signal` (`task signal -- …`). It finds the queue from what the steward set when it started the session, `STEWARD_MESSAGE_QUEUE` (the queue's address) and `STEWARD_REQUEST_ID`; no session names a path or a host.

- **`send KIND --field NAME=VALUE … --body TEXT`** (or `--body-file`; `--ask`, `--reply-to` where they apply). It refuses a message missing a fixed field, giving an unknown one, or a value outside a field's values, and checks nothing until those are fixed. Then it asks the check:
  - **Passed:** the message is sent. **No:** it prints a draft identifier; revise and send again with `--revises DRAFT`. After two revisions that still answer no it sends with `framing_check: failed`.
  - **Owed to a review agent** (exit 3), when the service is not configured, a gate refuses, the request fails, or the answer is not confident either way: run a subagent of the session, on the smallest model that answers reliably, with only the prompt the tool wrote, then record its answer with `answer DRAFT yes|no --model M --seconds S`. A no counts toward the two revisions as the service's does.
- **`inbox`** prints unread mail in the stream's order (§ Where Messages Are Kept). Mail that cannot be read, or that carries an older holder epoch than the newest seen for the request, is rejected with an acknowledgement the steward sees.
- **`ack MESSAGE --note TEXT`** and **`defer MESSAGE --reason TEXT`** close a message; a message already acknowledged is refused.
- **`wait`** blocks until mail is unread, prints one sentence naming the request, and exits.
- **No steward.** With neither variable set, `send` checks the message as usual and keeps it in the git-ignored `.engine-signal/outbox/`, telling the person the need is theirs to carry; `inbox` and `wait` refuse, since nothing can arrive.

Passing on a member's words in an `origin` is not yet supported by the tool (`backlog:engine-signal-relays-an-origin`); until it is, a message refers to the received message by its `message_uuid` instead of repeating the words.

## Where Messages Are Kept

The queue is where the steward's address names (§ Using engine-signal), and the outbox has the same layout. Only the kernel's transport (`convergence_engine_kernel.messages.transport`) knows that layout; no session names a path. Each stream, one request's messages to or from one engine in one direction, holds two directories:

| File | Written by |
| --- | --- |
| `{request}/{engine}/{direction}/messages/{message_uuid}.md` | the sender |
| `{request}/{engine}/{direction}/acknowledgements/{message_uuid}-{acknowledgement_uuid}.yaml` | the receiver |

Why: `decision:2026-12-09-request-log-files-are-named-by-their-own-uuid-so-merges-never-conflict`.

1. **Every file is named by a time-ordered UUID minted for it**, so no path is ever written twice: when the queue is committed, as the steward's request log is, two hosts each committing on their own branch merge into the default branch without a conflict. Nobody moves or edits a file another wrote.
2. **A stream is read in the order of its messages' UUIDs**, the sender's time order; nothing counts the messages. A message that arrives by a later merge with an earlier UUID is listed in its place among the unread, and nothing waits for it: no reader can tell that a message is still to be merged (`backlog:queue-detects-a-message-still-to-arrive`).
3. **A message is acknowledged once.** On one machine a second acknowledgement is refused; acknowledgements made on two hosts both merge, and the message counts as acknowledged.
4. **The transport returns the path it wrote**, from `append_message` and `add_acknowledgement`, so a caller that commits what it wrote never rebuilds the layout.
5. **A file named in the earlier layout**, by the stream's count (`000001-{message_uuid}.md`) or by the message alone (`{message_uuid}.yaml`), is refused rather than skipped; none was kept, so no migration exists.

## Enforcement

`engine-signal` refuses to send a message whose fixed fields are missing or malformed, writes the header itself, and runs the check before it sends.
