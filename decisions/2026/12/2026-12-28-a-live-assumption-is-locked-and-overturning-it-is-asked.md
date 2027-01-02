---
decision_uuid: d32bf388-83f1-419a-b777-612071c43cf5
decision_slug: 2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked
title: "A live Assumption is locked, and overturning it is asked"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [decision-records, change-control, session-conduct]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: d47f9844-f1c1-4ef7-9ad7-41132eab3a91, document_title: "An Assumption records a gap filled without its owner, and its standing is computed", section: Decision}
  - {document_kind: decision, document_uuid: 63848919-76e6-4434-a8d0-80ab2f5d920d, document_title: "Spend is chosen by the group, fast mode passes only reversible contained assumptions, and a stalled step pauses", section: Decision}
cites_decisions:
  - {document_kind: decision, document_uuid: ba321dd1-142b-4a07-a463-95ee4c07a9ab, document_title: "An Assumption's overturn is kept as a mark naming the member, the agreement, its time and the Change that applies it"}
  - {document_kind: decision, document_uuid: 7934639c-7232-4ade-870b-862920e29611, document_title: "An ask and its answer are kept as a record holding the agent's own text"}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 5ae25f4f-5710-4805-9d4e-3bae949c3e83, document_title: "Where a request is silent, an agent asks or records an assumption by the group's preference, and a recorded assumption reaches a person"}
  - {document_kind: backlog_item, document_uuid: a276030a-ba46-4fb9-a6a8-0d6fdb1c3420, document_title: "Classify every setting as group or personal, and let a member override only personal ones"}
---

# A live Assumption is locked, and overturning it is asked

## Challenge Statement

An Assumption records a gap an agent filled without the member who owns the answer (`decision:2026-12-08-an-assumption-records-a-gap-filled-without-its-owner`). Nothing decided whether an agent may later change one, or when a member is asked about it.

Assumptions often go unnoticed. People who review work approve its result, and so the assumptions inside it, without knowing they did. Others then build on that work. An agent that later changes an assumption can break what people approved and what others depend on, and nobody would see it happen. Two gaps in the records made this worse: an Assumption nobody accepted carries no mark, so nothing seals it once merged; and only a marked record ends an Assumption, so one nobody accepted stays a draft whatever replaced it. The guideline also said a later standard could end an Assumption, though standards carry no field for it and the code ignored them.

Asking has costs of its own. A member asked again and again about one setting learns to agree unread; a non-specialist asked a security question may not be able to answer it; and when to ask, how to read an answer that declines to choose, and which choices may be filled without asking at all were each left to the agent. The rulings for this were given as points in the maintainer's requests, over several rounds, and this record states them.

## Decision

1. **Words.** A *recorded* Assumption is an Assumption record. An *open* Assumption is in a change that has not merged to the default branch; a *live* one has merged. An *accepted* Assumption carries its owner's mark under `accept-assumption`, given only when the owner genuinely reviewed it and said so: by answering an ask about it and not afterwards changing their setting for being asked about overturns, or by reviewing it themselves. Merging never accepts, and nor does approving or merging a change, signing a Change record, looking at work on a branch, or an answer that declines to review.

2. **In flight, an Assumption is free.** While the change that adds it has not merged, its agent may edit or delete it. An Assumption already marked on the branch needs a new mark when it changes.

3. **Once live, it is locked.** A live Assumption, marked or not, is never deleted; every edit to it is declared by a Change in `covers_documents`. A correction that keeps the meaning is declared `corrected` and is not asked; where it is unclear whether the meaning changed, it is `altered`, which is an overturn.

4. **Overturning a live Assumption is asked.** Overturning is replacing it or ending it. A replacement fills the same gap and names the old one in `supersedes`, which the Assumption kind gains, limited to Assumptions; the Change that moves reliance lists the new one in `relies_on_assumptions`. An Assumption is ended by a ratified Decision that lists it in `retires`, or by an accepted replacement that supersedes it. Standards no longer end Assumptions by themselves: a standard that settles a gap is adopted by a Decision, and that Decision ends it. An agent asks before every overturn of a live Assumption it starts itself; documents that trace dependents do not remove the ask, and a dependent they trace is updated as part of the overturn, never asked on its own. A Change's signature never stands in for the owner's answer.

5. **The ask.** It is delivered to the owner, never left in the pull request, batched with the others an agent has, at its next natural stop and always before sign-off, at once where much later work would be built on the answer; each says what a "no" would cost in redone work. It has eight parts, in order: what would be different for people; who chose what is there now; why the change is proposed; what it risks; what the agent recommends and why; how it is undone; the choices; what waits. It names each of the six losses below the agent found relevant and no others. The choices are the values of `registry:ask-answers`: go ahead; keep it as it is; something else; anything within a range the owner states; hand it to a standard that covers the case, where the agent knows one; someone else should answer; I have no view, go with your recommendation; don't ask me about this one again. An ask and its answer are always kept, as an ask record holding the agent's own text (`decision:2026-12-28-an-ask-and-its-answer-are-kept-with-the-agents-own-text`).

6. **What an answer accepts.** "Keep it" accepts what is there: it is recorded as an acceptance, never as an overturn. "Go ahead", "something else" and a range accept the replacement, within what was stated. "No view" and "don't ask again" let the overturn proceed and accept nothing. A handed-over choice ("pick whatever you settle on in this piece of work") lets the agent choose without stopping, and the owner's answer on the value chosen is still taken before merge. Where the owner's request already answers part of an ask, the ask shows that part as the request put it and asks only the rest. "Don't ask me about this one again" lasts, for that gap and whatever later replaces its fill, until the owner takes it back; each overturn under it is told, and it is never offered for a fill that is not easily undone and kept contained.

7. **When it is asked again.** The ask is put when the fill is final. A fill the owner accepted that changes before merge is asked again. A revision inside a range the owner gave is told; outside it, asked. Under "no view", a changed recommendation is told when it lies between the value in force and the value the owner was shown, and asked when it goes further, in another direction, or cannot be ordered; a group may set every such change asked, or every one told (`advanced.assumptions.no_view_revisions`, `registry:configuration-keys`). A reason that replaces or revises the one the owner was shown is asked again; a reason added beside it that does not change the outcome is not. Where the owner gave no view and the recommendation and its reason both change, the rule for "no view" governs, not the rule for a reason. An overturn dropped before its Change merges is asked where the owner's own request directed it, since dropping it leaves the request unmet, and told otherwise. An overturn the owner refused is not proposed again unless a fact the earlier ask did not hold has appeared, and then once, saying it was declined before. The owner is not asked separately whether they reviewed: what they were shown (the ask, and the commit they were last shown) and what they answered are kept, and nothing tracks what they opened. When an agent asks a member to look again or to sign off, it lists the Assumptions added, changed or removed since the commit it last showed that member, with one kernel command that stores nothing.

8. **A request that directs an overturn.** A request from the owner that names the old behaviour as unwanted directs the overturn, and the agent does not stop to ask whether; one from anyone else is put to the owner. A new value the request does not state is a new fill, and the owner's answer on it is taken before the replacement merges.

9. **What may be filled without asking.** A gap is filled by an Assumption, recorded and passed, only when the fill is easily undone and kept contained and, while it is wrong, exposes nobody to a loss of security, privacy, money, data, a legal duty kept, or safety; unsure counts as not. Any other fill is asked, and the ask leads with the agent's recommendation, says in one sentence what the choice protects, and offers a standard that settles it where the agent knows one. The agent's judgement is written on every Assumption and every ask, both ways: the losses it found, or `none` alone (`losses_if_wrong`, `registry:loss-kinds`).

10. **The value a direction leaves open.** Where a selected statement settles the value on facts on record (rule 11's test), that is the value, still checked against the trouble the owner named: if it does not plainly end the trouble, the agent says so. Otherwise the value is a new fill, and the agent proposes the smallest step that plainly meets the trouble the owner named, showing the sum. A cost is never settled by the step, and a protective value is never loosened on a direction alone: it follows a statement or the owner's answer.

11. **A standard adopted to settle gaps.** A statement settles a value only when all of these hold: the standard places it as a fixed guarantee or a firm quality (`decision:2026-11-25-trade-off-criteria-fall-in-three-tiers`); applied to the facts on record it gives exactly one answer, and the agent cites both the statement and those facts, each to a document or a file; and nothing the standard ranks higher, and no Decision, says otherwise. No mark on the statement is read: a flexible refinement, a statement the standard places in no tier, a default, advice, and a statement that permits more than one answer on the facts never settle. The Decision that adopts a standard lists each Assumption it ends in `retires`, each with its old fill, its new value, the statement, the clause and the fact it turns on; the one mark that ratifies the Decision covers the list, and the owners of those answers are told where they are not the member who ratifies. An Assumption that is accepted, that would bring a cost the standard leaves out, or that the standard does not settle is listed apart and asked. An overturn found afterwards under the same standard is asked, carrying the statement, the clause and the fact, and offering "go ahead on ones like this and tell me"; a group may instead have it told (`advanced.assumptions.settled_overturns_told`, off by default), only where the statement settles the value, the Assumption is not accepted, and the standard weighs every cost the overturn brings, the replacement naming the adopting Decision in `permitted_by` and citing the statement and the facts in its text. Otherwise the agent asks. An accepted Assumption, or an overturn bringing a cost the standard leaves out, is asked with what the standard indicates instead, why, and what the agent recommends. An ask backed by a statement that does not settle the value is an ordinary ask, with no "go ahead on ones like this" offer and no first-time notice. Where a statement does not settle a value, the agent reports the fact that is missing; where a recorded fact speaks loosely against the value in use, it tells the owner directly. An Assumption whose value the adopted standard confirms, but whose reason cites statements the standard retired, is left as it is, since nothing is overturned, and the agent notes it in its report of its work.

12. **The danger settings.** Two advanced settings let agents overturn live Assumptions without asking, one for Assumptions not accepted and one for accepted ones; turning one on never turns on the other. Each is off by default, marked dangerous in its registry row with its risk (it can break what people approved without knowing they approved the assumption under it; the second also sets aside what a person accepted by mark), turned on only under a member's mark holding `allow-unasked-overturns`, its grant checked each time the setting is read, and settable for a project or a section (`advanced.assumptions.unasked_overturns`, `advanced.assumptions.unasked_overturns_of_accepted`). The group's value takes precedence over a member's unless the group sets `member_settings_take_precedence: true` under the setting, one sub-property for every setting that allows it. A danger setting is read on the files committed under the Assumption that are present or moved (`decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap`); where no commit names an Assumption a Change relies on, on the paths of the work that relies on it; the stricter value applying. An overturn told rather than asked, under a danger setting, under the owner's "don't ask me about this one again" on an ask citing the Assumption or one it replaced, or under `settled_overturns_told` with the replacement naming the adopting Decision in `permitted_by`, writes no `overturned` mark: that mark records an owner's agreement, and none was given.

13. **Filling a gap.** One group setting decides whether an agent asks or records an Assumption and goes on (`advanced.assumptions.gap_filling`), `ask` or `record`, default `ask`, not asked at setup, the group's value taking precedence and allowing `member_settings_take_precedence`. A fill made under `record` names this Decision in `permitted_by`. A fill or refill that is not easily undone and kept contained, or names a loss, is never recorded; counting what it reaches includes every Change that relies on the Assumption it replaces. Every recorded fill and every overturn reaches a person: in the pull request's description, naming the Assumption, its replacement and its owner; with a steward, brought by the steward to the responsible members; without one, shown as a message in the session.

14. **Who the owner is:** `answer_owned_by_member_uuid` when set; else the member who made the request; else the group's ratifier. Where the owner is named, the accepting mark's member is that owner. An accepted Assumption stays an Assumption; converting it to the document kind it belongs to is a later piece of work.

The rules a session follows are `guideline:assumptions-objections-and-waivers` § Assumptions; the fields are in `artifact-types/registry.md` § Assumption, Objection and Waiver and § Ask; the settings in `registry:configuration-keys`.

## Rationale

People who approve work approve the assumptions inside it without seeing them, so once work has gone out an assumption in it is part of what was approved, marked or not. Locking it at merge protects that approval and the work built on it, and asking before an overturn keeps the promise that agents propose and people decide. While a change is in flight nobody has approved or built on its Assumptions, so leaving them free costs nothing; the gate is merge, not acceptance, because acceptance is exactly what goes unseen. A mark is the only evidence of an answer a tool can check, and a Change's signature approves the Change, not an assumption whose owner may be someone else.

The rules on asking again rest on one argument: an ask is a gate only when the owner's answer could differ from what would happen without it. The owner answers about what they were shown, so a second ask can come out differently only when what they are shown has changed, or when they said no and something new bears on it. That reasoning is sound where its condition is a fact of the record, such as a fill that is the same or a refusal on file, and unsound where it is the agent forecasting the owner: in one test, on cases where four raters would all have gone ahead, the person asked changed the outcome on four of seventeen. So asking late removes most repeats without trusting a forecast, a range and a handed-over choice use the owner's own word, and the agent's own text of each ask is kept so a later session can tell a new fact from a repeated one.

Telling an overturn in place of asking is reserved for the owner's own word, or for a group that turns on the setting knowingly. Agents given a graded statement and a case whose fact was on record chose the value it named; where the fact was missing, loose or between two options they mostly asked, but not always, and one value from every agent does not show the statement settles the case. Whether a statement settles is therefore read from what the standards already say, not from a mark its author adds: the tier a standard places a criterion in already says how far it bends, a guarantee never and a quality only by a recorded Decision, so only those two can name a value an owner did not choose, and only when the facts on record leave one answer. A refinement yields first and is the standards' own admission that the choice is open. A mark would be a second statement of the same thing, which an author could set apart from the tier and the wording, and which no statement in the standards carries today.

**The worked test** (2026-12-31, rule 11's test applied by reading each statement against stated facts; the standards repository `standards-driven-ai/convergence-engine-standards` at commit `345522b873164c81cf2080ca367d343c317d0dc3`, read only):

| Statement (file) | Tier | Facts | One answer? | So |
| --- | --- | --- | --- | --- |
| `http-apis#put-for-bounded-slots` (`standard-modules/technology/general/http-apis/guidelines/restful-endpoint-structure.md`) | none: that guideline places no statement in a tier | the slot keys are a closed list of three, recorded | yes: `PUT` by slot | ask: no guarantee or quality |
| `dynamodb-item-design#split-by-update-rate`, firm quality 3 (`standard-modules/technology/aws/dynamodb-item-design/guidelines/designing-item-schemas.md`), at 2x | firm quality | two parts change twice apart, same access pattern, no paging | no: within about three times the parts "may stay combined", so either form is allowed | ask, where the live fill is split; nothing to overturn where it is combined |
| the same, at 5x, write volume high and recorded, no item yet stored | firm quality | rates five times apart; § Weighing the Trade-Offs weighs separation heavily at high volume; nothing ranked higher against it | yes: split | tell, where the setting is on and the Assumption is not accepted |
| the same, at 5x, write volume low or unrecorded | firm quality | rates five times apart; the table weighs separation little at low volume | no: the statement and the table pull apart | ask |
| the same, at 5x, items already stored | firm quality | as the high-volume case | yes: split | ask: the split brings a backfill the statement does not weigh |
| `http-apis#record-schema-scoped-writes`, its clause "expected to stay so" (same file as the first) | none | the four conditions are the same today | no: the clause turns on a forecast, which is a fact on record only where a document states it | ask |

One case of six tells, and only on stated facts; both statements of the HTTP guideline ask, because it places nothing in a tier. The settings that loosen asking are therefore advanced, off by default except where the default would charge an owner for the agent's indecision, and each says what turning it off or on risks. The line for what may be recorded adds the six losses to "easily undone and kept contained" because a plain question let agents assume protective choices that the named losses stopped; written on every Assumption both ways, a wrong "none" can be seen in review and tracking, where a field written only for protective fills would record only what the agent already noticed.

The ruled words for the value a direction leaves open, the smallest step that plainly meets the trouble, were read as covering the trouble with its margin, and are kept; a named value is still checked against the trouble because a named value was seen to stop agents checking it.

**When to revisit:** when the measure `assumption-asks` (`registry:measures`) shows owners asked repeatedly about one Assumption, rarely using a range or a standard, or overruling the agent's view often enough to matter, which may mean these rules ask too much or too little; when early use shows most asks to overturn are answered "go ahead"; when the risk of an overturn can be told from its facts; when an owner asks to authorize overturns of their own Assumptions in advance; when a graded statement about a real setting has been tested with its facts found in a project; or when agents applying rule 11's test to one statement and one set of facts reach different answers.

## Options Considered

### Lock at merge; ask before overturning, at the end, with ranges and kept asks; settings to loosen it knowingly (chosen)

**Advantages**

- Approved work, and the work built on it, does not move without a person.
- Free iteration while the change is in flight; most repeat asks disappear because the ask comes when the fill is final.
- Every answer an owner gives is kept with what they were shown, so asking again turns on facts of the record.
- A group that wants fewer asks has named settings that say what they risk.

**Disadvantages**

- An ask for every overturn of a live Assumption until risk can be told from facts.
- The six losses turn gaps back into asks most in an application's first weeks, and near the line agents disagree.
- A long list on an adopting Decision may be confirmed unread, and one member answers for owners who are only told.

### Telling turns on the statement's tier and the facts on record, with no mark (chosen)

**Advantages**

- Reads what the standards already state: the tier says how far a criterion bends, so nothing new is written into them.
- Nothing to keep in step: no mark can disagree with the wording or the tier.
- A check can see the parts that are in the documents: an accepted Assumption, the adopting Decision, and the statement and a fact cited.

**Disadvantages**

- A standard that places nothing in a tier, as the HTTP guideline does today, backs no told overturn at all.
- Whether the facts leave exactly one answer stays the agent's judgement, which a check cannot see.

### A mark per statement, `settles` or `bounds`

**Advantages**

- The author says once, beside the words, whether a statement may settle a value; agents found such a mark wherever it was put.

**Disadvantages**

- A second statement of what the tier and the wording already say, which can disagree with both.
- A statement that settles on some facts and not on others, as the update-rate statement does between 2x and 5x, has one mark for both.

### A mark per condition of a statement

**Advantages**

- Separates the cases a statement settles from those it leaves open.

**Disadvantages**

- Multiplies the marks an author keeps in step with the wording, for the same knowledge the tier and the facts give.

### A told overturn writes no mark; the check sees what allowed it (chosen)

**Advantages**

- `overturned` keeps one meaning, an owner's agreement, and no record claims an agreement nobody gave.
- What allowed the overturn is already in the documents: the danger setting with its entitled mark, the answered ask, or the adopting Decision in `permitted_by`.

**Disadvantages**

- A reader learns that an overturn was told by reading what allowed it, not from one field.

### A `told` variant of `overturned`

**Advantages**

- One field says that the overturn happened and how.

**Disadvantages**

- Repeats what the setting, the ask or `permitted_by` already holds, and the two can disagree.

### A told overturn records an unanswered ask

**Advantages**

- The owner's later answer has a place.

**Disadvantages**

- An ask nobody answered reads as work still waiting, and a told overturn waits for nothing.

### Lock only accepted Assumptions; others follow a group setting

**Advantages**

- Fewer asks, matching what the records already mark.

**Disadvantages**

- Unaccepted Assumptions are the ones people approved without knowing, and they would be left unprotected.

### Ask at every revision

**Advantages**

- Nothing unagreed merges, and no rule of comparison is needed.

**Disadvantages**

- Charges the owner for the agent's indecision; an owner asked five times about one setting learns to agree unread.

### A selected standard tells its overturns by default

**Advantages**

- Spares owners point by point, as a good standard should.

**Disadvantages**

- Applies a statement to a case with no member's act at all; an agent was seen to set a protective value on a loose fact and tell.
- No graded statement about a real setting exists yet to rely on.

## Consequences

- The Assumption kind gains `losses_if_wrong`, required, and `supersedes`; an ask kind is added (`decision:2026-12-28-an-ask-and-its-answer-are-kept-with-the-agents-own-text`); `registry:loss-kinds` and `registry:ask-answers` are added. No Assumption record existed in any repository, so the required field needs no migration step; one made before it is reported by lint until an agent judges it, since a judgement is never invented.
- `registry:configuration-keys` gains `advanced.assumptions.no_view_revisions` and `advanced.assumptions.settled_overturns_told`, each with its friction and its risk, and `registry:measures` the measure `assumption-asks`.
- `engine-context-retrieval assumptions-since` lists the Assumptions changed since a commit, and every listing of the context tool shows an overturned Assumption as overturned.
- `guideline:assumptions-objections-and-waivers` § Assumptions states the rules.
- `registry:configuration-keys` gains `advanced.assumptions.gap_filling` and the two danger settings, which cascade; `registry:capabilities` gains `allow-unasked-overturns`, and the group's configuration reader takes `{value: true, enabled_by: MARK}` for a setting turned on only under a mark, refusing a bare `true`. Until the setting classes reach these settings, the lock's checks read the group's value of the fill setting and the danger settings and never a member's own, which is stricter than rule 12 and 13's `member_settings_take_precedence`; the classes bring that sub-property.
- Lint gains `ASSUMPTION_OWNER_MATCH` (rule 14) and `ASSUMPTION_SUPERSEDED_ACCEPTED` (an accepted Assumption is replaced only by an accepted one unless the danger setting for accepted Assumptions is on for its files); `engine-lint commits` gains `ASSUMPTION_LIVE_KEPT` (rule 3), `ASSUMPTION_OVERTURN_ASKED` (rules 4 and 12), `ASSUMPTION_FILL` (rule 13) and `ASSUMPTION_STANDARDS_GAP` (`decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap`, rule 10), each with negative tests. Under `settled_overturns_told`, `ASSUMPTION_OVERTURN_ASKED` accepts a told overturn only where the replacement names in `permitted_by` a Decision other than this one, which permits fills, and cites in its text a statement and a fact, each in backticks: those are the parts of rule 11's test a check can see. The context tool notes beside an Assumption's standing a replacement not yet in force.
- `backlog:a-recorded-assumption-reaches-a-person` closes with the fill setting built.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
