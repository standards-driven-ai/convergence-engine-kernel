---
decision_uuid: 20de4edd-61ce-4074-9da9-8eb5cbad93ac
decision_slug: 2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave
title: "A Decision carries its reasons in its options and Rationale, and records hold only what serves them"
record_schema_version: 1
scope: repository
decided_on: 2026-12-03
concerns: [decision-records, documentation, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: f380b5b6-3310-4dea-a305-a71944883c33, record_title: "The kernel's record kinds and their fields"}
  - {record_kind: decision, record_uuid: f6d405ed-53de-48f2-a8bc-d4b7b172ec33, record_title: "A Decision's slug is its date and words, and it is filed by scope, year and month"}
related_paths: [templates/records/decision.template.md]
---

# A Decision carries its reasons in its options and Rationale, and records hold only what serves them

## Challenge Statement

A member who rules on a Decision often explains the ruling at length: the questions explored, the options weighed and why one wins. Those reasons are what a later reader needs when circumstances change and the ruling is reconsidered; without them an overturn is a guess, and the member's time spent explaining is wasted. A review of the kernel's Decisions found that many reasons never reached a record, and that where they did, the options' advantages and disadvantages often held a line or two on each side, never the full case. An attempt to fix this by adding a line quoting the ratifier's words to each Decision stood apart from the Rationale and the options instead of filling them, carried transcription errors into the record, and put a member's direct words from a working session into records that may be published. Over the same weeks the members also ruled on what records should leave out: names never released, template comment lines, long references to other repositories in backlog items, lint rules written against a mistake made once, and detail a Decision's point does not need. Decisions also drifted toward history: where a rule had first lived, which engine first built a mechanism, how content was moved between repositories. A reader years later needs none of that, but does need the circumstances that made the ruling necessary, and the two were being told apart by instinct alone.

## Decision

- **The reasoning lives in the template's own sections.** Every reason a member gives for or against an option is written into that option's advantages or disadvantages, in full; the Rationale states the overall perspective and connects, compares and contrasts those reasons so the detail reads as one argument. The reasoning is rewritten as clear prose of the record's own, correcting transcription errors, and is never quoted, attributed or credited inline.
- **Authors and Contributors names the members**, by `member_uuid`: the authors who made the ruling, and any contributors whose options or reasons were weighed.
- **A session's words are not kept for later.** What should be recorded is recorded, in the record kind it belongs to; nothing else from a session is stored as a record for possible later use.
- **No standard is written without a Decision behind it**, and rulings reach Decisions through the usual practice of writing a Decision from the template, not a separate process.
- **Records hold only what serves them:** no names never released, no template comment lines, short pointers in backlog items to other repositories, no lint rule for a mistake made once, and nothing in a Decision its point does not need.
- **A Decision gives the context a future reader needs, and leaves out history.** It says what made the ruling necessary in terms that still make sense when everything around it has changed ("the rules were spread across places that are about to disappear or were never meant to last"). It leaves out historical trivia: lists of where things came from, which engine something was first built in, the migration that moved it, who did what first. Its title names the ruling concisely.

How each rule is applied: `guideline:writing-records`.

## Rationale

The Decision template already holds a member's reasoning when it is used fully. The options name the questions explored; each option's advantages and disadvantages hold the reasons that apply to it; the Rationale holds the perspective that weighed them and the connections between them, so the detail beneath is bridged into one argument. The template has captured this reasoning well for a year of use. What failed was filling it: thin lists of advantages and disadvantages left the reasons out. The fix is to fill the template, not to add a section beside it. A separate line of quoted reasons would compete with the Rationale and the options when it should supply their content, and would read as an appendix rather than an argument.

Quoting is the wrong form for three further reasons. Spoken rulings are transcribed, and a transcript carries errors that a quotation preserves; rewriting the reasoning lets the record say what was meant. A record should stand on its own, persuading by its argument rather than by who made it, so it neither quotes nor credits anyone inline. And a member's direct words from a working session do not belong in records that may become public. Naming the members who made a ruling by their `member_uuid`, in one section, keeps the record traceable to its authors without any of these costs, and a member's own configuration can later choose whether a name appears beside the UUID.

The same reasoning rules out keeping sessions' words for later. A record exists because someone will need it; a store of statements kept in case they prove useful grows without bound, costs output tokens to write, and holds words their speaker did not mean to publish. If a past statement is ever needed, the session's transcript can be read directly.

Context and history are told apart by what a future reader can use. That reader is weighing whether the ruling still holds, so the circumstances that made it necessary are part of the argument: if those circumstances return or vanish, the ruling should be revisited. Where an idea first appeared, which engine carried it before the kernel, and how files were moved are facts about the past the ruling does not rest on; they age into noise, invite a reader to treat an accident of history as a reason, and name engines the record need not depend on. Git holds that history for anyone who needs it. A concise title serves the same reader, who scans the registry of Decisions to find the one that bears on a question.

The rules on what records leave out share one aim with the rest: every sentence in a record is read each time the record is loaded, so a sentence that serves no reader costs tokens and dilutes the point. A name never released has no holder of a reference to it and only records a change of mind; a template comment line repeats the template; a backlog item needs only a pointer to the repository it depends on; a lint rule against a one-off mistake becomes clutter that blocks courses of action nobody will take again.

**When to revisit:** if Decisions written to this standard are still found to miss reasons their ratifier gave, which would call for a check; or if a recurring mistake calls for a lint rule this Decision would otherwise refuse.

## Options Considered

### Fill the template's options and Rationale, and name members in Authors and Contributors (chosen)

Each reason is written into the option it bears on; the Rationale bridges them; members are named by `member_uuid` in their own section.

**Advantages**

- Uses a template proven over a year of rulings to capture a member's reasoning, with no new section or process.
- The record stands on its own as one argument: options, their full advantages and disadvantages, and the perspective that weighed them.
- Rewriting in the record's own prose corrects transcription errors and keeps a member's direct words out of records that may be published.
- A later overturn finds every reason beside the option it bears on, which is where it is weighed.
- Members are traceable without inline credit, and a member's configuration can decide whether a name is shown beside the UUID.

**Disadvantages**

- Writing full advantages and disadvantages takes more care than a line or two per side, on every Decision.
- Nothing checks automatically that every reason a member gave reached the record; the reviewing member is the check for now.

### A Reasons given line quoting the ratifier

A line in the Rationale carrying the members' reasons, quoted or closely paraphrased, attributed and cited to the statement.

**Advantages**

- A member's weight is kept visibly apart from the agent's reasoning.
- A check could test that the line is present.

**Disadvantages**

- It stands beside the Rationale and the options instead of filling them, so the reasons and the argument separate.
- Quotations carry transcription errors into the record.
- It credits and cites the member inline, so the record leans on who said something rather than standing on its own argument, and it places a member's session words in records that may be published.
- Finding and quoting each statement costs time and tokens on every Decision.

### Keep the members' session words as records for later harvest

Save what members say in sessions, so reasons can be found and written into Decisions later.

**Advantages**

- A reason missed at the time could still be recovered.

**Disadvantages**

- It builds a pile of context kept only because it might prove useful, which nobody is accountable for reading.
- Writing it out costs output tokens on every statement.
- A member's direct words would sit in records that may be published.
- The transcript already holds them if they are ever needed.

### Context a future reader needs, without historical trivia (chosen)

**Advantages**

- A Decision keeps the circumstances that justify it, so a reader can tell when they have changed.
- No record depends on engines, repositories or migrations that may no longer exist, and none names an engine the point does not need.
- Every sentence still serves the ruling, so the record stays short to load.

**Disadvantages**

- The line between context and trivia takes judgement; the guardrails flag what slips through, and a writer must sometimes reword history as circumstance.

### Record how each ruling came about

**Advantages**

- A reader can trace where an idea or a mechanism first appeared without reading git history.

**Disadvantages**

- The history ages: names, engines and repositories it mentions change or disappear, leaving sentences that mean nothing.
- Provenance reads as justification, so an accident of history can be mistaken for a reason.
- Every loaded Decision costs the tokens of that history.

### A separate process to break rulings out into Decisions

**Advantages**

- A dedicated step could catch rulings that never became Decisions.

**Disadvantages**

- The practice of writing each ruling as a Decision from the template already works; a second process overhauls it without need and risks breaking it.

## Consequences

- The Decision template drops nothing and gains the Authors and Contributors section; its guidance asks for full advantages and disadvantages and a Rationale that bridges them.
- Every kernel Decision is held to this standard: no quotations, the reasoning in its options and Rationale, its authors named, and the context a reader needs without historical trivia.
- No lint check or review question looks for a reasons line. Lint instead flags any standard that names no Decision behind it (`STANDARD_BACKED`).
- The group's configuration holds each member's choice of being cited by UUID alone or by name and UUID (`records.decision_citation`, in the group workspace's `.engine-configuration/group-managed/records.yaml` and a member's `members/{member_uuid}/records.yaml`, `member-uuid-only` by default), applied by name only in a repository that may hold personal data (`guideline:configuration` § A Member's Own Value).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
