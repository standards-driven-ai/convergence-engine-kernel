---
decision_uuid: 95e60498-bf97-4e93-ad1e-639354733694
decision_slug: 2026-12-28-questions-belong-to-the-session-and-interfaces-bridge-sessions
title: "Questions belong to the session that raised them; the steward, or an engine worked with directly, brings them to the right member, and interfaces bridge sessions to a common view"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [session-conduct]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-31, stated_at: "2026-12-31T23:11:01Z"}
---

# Questions belong to the session that raised them; the steward, or an engine worked with directly, brings them to the right member, and interfaces bridge sessions to a common view

## Challenge Statement

Agent sessions raise questions for members as they work: a choice that belongs to a person, a gap whose side is unclear (`guideline:session-conduct` § Standards and Tools), a ruling needed before work can go on. Nothing said where such a question lives or who carries it to the member who can answer it. Sessions had begun to put questions in pull request descriptions, which reach whoever reads the pull request rather than the member the question is for, are lost once the pull request merges, and give a fleet of agents no common place to find what is still open. The kernel's planned interfaces, a graphical one among them, will show many sessions' work at once, and need to know where a question comes from.

## Decision

1. **A question belongs to the session that raised it.** It is held and asked there, with its full context, until it is answered.
2. **The steward brings questions to the appropriate member**, and so does an engine when a member works with it directly: the session the member is working with is the one responsible for putting each question to the member who can answer it.
3. **Interfaces bridge sessions to a common view.** An interface, the planned graphical one and those shared fleets of agents use, gathers what sessions raise so a group sees it in one place; it does not own the questions, which stay with their sessions.
4. **A pull request description carries no questions.** It says what was requested and what was done.

The rule a session follows is `guideline:session-conduct` § Questions. The standard way an interface organises a session's outputs is deferred to `backlog:session-outputs-reach-the-group-through-any-interface`.

## Rationale

A question is part of the work of the session that met it: that session holds its context and acts on the answer, so it is where the question is kept and from where it is asked. Who asks the member follows from who the member is working with: through the steward, the steward; with an engine directly, that engine. A pull request description is the wrong home: it is addressed to reviewers, it freezes once the pull request merges, and a question there waits on someone happening to read it. Interfaces are where many sessions meet, so they are the bridge to a common view; making them the owner would split a question from the session able to act on its answer.

**When to revisit:** once an interface is built to the standard the backlog item asks for, if sessions cannot hold their questions long enough for it to show them, or if members ask to answer questions where they were not raised.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:session-conduct` gains § Questions.
- A pull request description that still holds questions has them moved to the session that raised them when it is next edited.
- The kernel's backlog gains the standard way any interface organises a session's outputs for the group, related to the steward's member interface.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
