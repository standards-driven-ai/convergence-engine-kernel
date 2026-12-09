---
guideline_uuid: 59c08b9a-2dde-4691-9640-8fae2ef86ca3
guideline_slug: engine-messages
title: "Messages between an engine and its steward"
record_schema_version: 2
standing: draft
backed_by_decisions:
  - {record_kind: decision, record_uuid: 4a93bdc1-b32e-49f8-8509-d42c1bb0679e, record_title: "An engine frames its messages to the steward to a standard, and checks them before sending"}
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
- **`inbox`** prints unread mail in the stream's order. Mail that cannot be read, or that carries an older holder epoch than the newest seen for the request, is rejected with an acknowledgement the steward sees. A gap in the sequence is reported, and later mail waits until it arrives.
- **`ack MESSAGE --note TEXT`** and **`defer MESSAGE --reason TEXT`** close a message; a message already acknowledged is refused.
- **`wait`** blocks until mail is unread, prints one sentence naming the request, and exits.
- **No steward.** With neither variable set, `send` checks the message as usual and keeps it in the git-ignored `.engine-signal/outbox/`, telling the person the need is theirs to carry; `inbox` and `wait` refuse, since nothing can arrive.

Passing on a member's words in an `origin` is not yet supported by the tool (`backlog:engine-signal-relays-an-origin`); until it is, a message refers to the received message by its `message_uuid` instead of repeating the words.

## Enforcement

`engine-signal` refuses to send a message whose fixed fields are missing or malformed, writes the header itself, and runs the check before it sends.
