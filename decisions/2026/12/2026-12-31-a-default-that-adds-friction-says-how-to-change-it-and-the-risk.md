---
decision_uuid: 77b5a85d-5353-431b-a66c-522aeab4ce5e
decision_slug: 2026-12-31-a-default-that-adds-friction-says-how-to-change-it-and-the-risk
title: "A default that adds friction says, when it is first met, that settings can change it and what turning it off risks"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [repository-structure, session-conduct]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-31, stated_at: "2026-12-31T23:11:01Z", corrected_in: [bced71adb972646ab714b5a409f2d737f8f7386b]}
---

# A default that adds friction says, when it is first met, that settings can change it and what turning it off risks

## Challenge Statement

Several of the kernel's defaults add a step to someone's work so that something else is kept safe: asking a member again, naming a gap's record, refusing a commit. Each such row of `registry:configuration-keys` already names its friction, and most name the risk of turning it off, but nothing said what a member is told, or when. A member who meets the step without being told it is a default may take it as fixed, work around it, or stop; one told only that it can be turned off learns nothing of what that would cost.

## Decision

1. **A default that adds friction gives the friction-disclosure notice when the friction is first met.** The notice says what the step is, that it is a default a named setting changes, and the risk of turning it off.
2. **The tool that imposes the step gives the notice in the message that imposes it**; an agent passes it to the member the first time the friction arises in its session, and not again.
3. **Every friction-adding row of a configuration registry states the friction and the risk**, from which the notice is written. The form, the row's wording and the one function tools build it with are `guideline:configuration` § Defaults That Add Friction.

## Rationale

The step is there because the default protects something; the member who meets it should learn both halves at once, so the choice to keep or change it is made knowingly and once. Giving the notice where the friction is first met puts it beside the step it explains, when it is relevant, rather than at setup, where most settings are deliberately not presented (`decision:2026-11-24-most-configuration-options-are-advanced`). One form, built by one function from the registry row, keeps the notice the same wherever it appears and keeps the friction and risk in the row that already describes the setting.

The tool gives the notice every time it imposes the step, since it cannot know whether this is the first time; the agent, which can, passes it on once.

**When to revisit:** if members report the notice repeated often enough to be noise, which would call for the tool to remember it was given.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:configuration` gains § Defaults That Add Friction, with the notice's form.
- Each friction-adding row of `registry:configuration-keys` states its friction and its risk; a test refuses a row that names its friction without the risk.
- The tools that refuse or stop work for a default (the commit-timezone check, an untested code host) end their message with the notice.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
