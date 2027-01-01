---
decision_uuid: f380b5b6-3310-4dea-a305-a71944883c33
decision_slug: 2026-11-26-the-kernel-document-kinds-and-their-fields
title: "The kernel's document kinds and their fields"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [decision-records, vocabulary, change-control, privacy]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b, da5c65098fce506c99e46bda0730e2cad24755c8]}
cites_decisions:
  - {document_kind: decision, document_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, document_title: "Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks"}
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {document_kind: decision, document_uuid: 6c5a68c0-c7a3-44f6-9652-26ce39427a7d, document_title: "A guardrail may run only where nobody signs each Change"}
---

# The kernel's document kinds and their fields

## Challenge Statement

Two shapes of the same document kinds were in use. In the minimal one, a Decision had no scope, no decision date outside its slug, no subject classification and no relationship but supersession, and a backlog item had a less descriptive identity field, a date field without the date suffix, and no status. The fuller one had all of these, each added for a reason and some already ruled on. Rulings already made had to hold, and the first merge to the default branch had to rest on a healthy foundation that accounts for every known case, because every engine generated afterwards copies it. The kernel also lacked any record of why a change was made, as opposed to why a ruling was made.

The record-kinds Decision settles what a Change, an Assumption, an objection and a waiver are, and leaves their fields and homes open. Where a Change lives decides whether its commits can name it locally and whether a public engine needs a public workspace for its own development. What a Change records decides whether it duplicates git or can be read cheaply. A Change often answers a request, and requests may be private while the repository the Change lives in is public. Assumptions will far outnumber every other document, so their shape has to hold up at scale. These open points need ruling before the four kinds are built.

Change records are also the records that grow fastest: at the planned rate of 1,000 merged requests a day, one folder gains 1,000 Change records a day, and 2,000 entries a day when each Change has a paths file beside it. Measured at 40,000 commits, one flat folder of Change records gave a packed repository of 814 MB against 128 MB with dated folders, a version index build of 113 seconds against 5.6, and 4.6 seconds against 0.15 to read the last 1,000 commits; each doubling of history multiplied the flat folder's cost by three to four. GitHub recommends at most 3,000 entries in one folder, three days of Changes at that rate.

The record-kinds Decision defines an objection as a request for a second look at "a change in force", and the design that followed applied objections to Changes only, with a Decision challenged through a backlog item. A Decision needs a formal way to be objected to as well. But objections to Changes block until they are addressed, and an objection to a Decision may need a different person to review it depending on where the work came from (a use case, technical debt, another source); if it blocked meanwhile, everyone else's work would stop while that person was found.

## Decision

**Where kinds live**

- **Kernel**: Decision, backlog item, registry, grant, member and `engine.yaml`; and Change, Assumption, objection and waiver, built before the first merge.
- **Shared standard modules** in the standards repository, for kinds two engines need: `publication` (publication plans and published pointers) and `use-case`.
- **Engine extensions**: every other kind, declared by the engine that owns it.

**Decision**

| Group | Fields |
| --- | --- |
| Identity | `decision_uuid`, `decision_slug`, `title` |
| Scope and date | `scope` (`repository` or a package slug); `decided_on`, equal to the slug's date |
| Subject | `concerns` (`registry:concerns`) |
| Mark | `ratified`, optional; its `source` says where the ruling was made |
| Relationships | `supersedes`, `revises`, `extends`, `retires`, `carries_forward`; `related_records`; `related_paths` |

Sections, in order: Challenge Statement, Decision, Rationale (ending with a "When to revisit" line), Options Considered, Consequences, Authors and Contributors. A Decision is sealed and stores no status.

**Backlog item** (cited as `backlog:`)

| Group | Fields |
| --- | --- |
| Identity | `backlog_item_uuid`, `backlog_item_slug`, `title` |
| Scope and status | `scope`; `backlog_item_status` (`open` only) |
| Categories | `categories`: a list of the item's categories (`registry:backlog-kinds`: `idea`, `improvement`, `gap`, `debt`) |
| Discovery | `discovered_on`; `discovered_by`, or `discovered_by_document` in its place |
| Work | `trigger`; `concerns`; `related_records` (required); `related_paths` |

A backlog item's slug is words only, with no scope label and no category (an item about linting workspaces is `workspace-linting`). It is unique within its repository. `categories` can change without renaming anything. Prose in another repository cites a backlog item with a reference object carrying its UUID, so equal slugs in two repositories never collide.

Sections: What, Why It Matters, Context to Resume, and Intended Shape when known. An item is retired by deleting it, in the change that resolves it, with what resolved it attested.

**Registry**: `registry_uuid`, `registry_slug`, `title`, `standing`.

**Concerns.** The kernel holds the baseline values: `repository-structure`, `decision-records`, `change-control`, `guardrails`, `session-conduct`, `privacy`, `sourcing`, `standard-modules`, `vocabulary`, `documentation`, `efficiency`. Engines add their own.

**Terms.** The kernel adds `member` (one of the people a group's engines serve), `the-individual` (how a document refers to a person without storing their details; an engine may override it), `the-maintainer` and `the-maintainers`, and removes the term the kernel used before for the person the engines served.

**Change, Assumption, objection and waiver.** What is already settled about them:

- A Change records one change that was made, why, and how the governing standards were applied; it is time-ordered and records an event.
- An Assumption records a choice two independent agents might have made differently, which a Change lists; it is sealed.
- An objection asks for a second look at a change in force, whose effect stays in force meanwhile; raising one takes `raise-objection`.
- A waiver is a kind of its own. It records that a lint finding or a guardrail finding is overridden by someone holding `waive-check`, with a reason.

Their fields, homes and checks are decided in their own Decisions before the first merge.

The fields and sections each kind uses day to day are in `document-kinds.yaml` and `artifact-types/registry.md`; the terms in `registry:terms`, the concerns in `registry:concerns`.

**Changes live where their content changed, carry a baseline engines extend, and link a request by UUID only.**

- **Homes.** A Change to the kernel lives in the kernel repository; a Change to an engine lives in that engine's repository; a Change an engine makes to a member's work lives in a workspace. An Assumption lives with the Change that relies on it. A Decision specific to an engine lives with the engine.
- **Dated folders.** Within its repository a Change record lives in `changes/{YYYY}/{MM}/{DD}/`, the UTC day its time-ordered UUID was minted, so the folder is worked out from the UUID alone and holds one day of Changes. This holds from the first Change record written.
- **Fields.** Every Change carries a kernel baseline of fields, including what it touched; each engine adds the kinds of information it needs to track its own changes.
- **Code.** For a coding change, commits identify what changed rather than stored file paths, so a commit belongs to exactly one Change.
- **Request link.** A Change may link the request that asked for it. A Change in a public repository links a private request by the request's UUID only, plus any other non-private information usually stored.
- **Assumptions.** One definition, pairing the gap with the test for recording it: an Assumption is a gap the standards do not settle, filled without the person who owns the answer, recorded when two independent agents given the same standards and request could reasonably have filled it differently. Assumptions are sealed, with a computed standing (formalized, overruled and so on), checked for cost at scale because they far outnumber other documents.
- **Waivers** may carry an optional expiry date.

**A Decision may be objected to as a Change is, without blocking unrelated work.**

- An objection may be raised against a Decision as against a Change, with the same kind and the same `raise-objection` capability.
- An objection never blocks work it does not concern; the Decision's effect stays in force while the objection is open.
- An objection is marked urgent or not. A non-urgent objection waits in a queue that members authorized to resolve it can find. An urgent one reaches whoever is authorized to resolve it.

## Rationale

The perspective that decided this is consolidation, not replacement. The fuller shape's fields were added on purpose and several were already ruled on: `scope` says whether a Decision governs the repository or one package; the decision date is a field a tool can sort by; `concerns` classifies what a ruling is about so a session can find the rulings on a subject; and `supersedes`, `revises` and `extends` say three different things about how a later record changes an earlier one. A foundation that drops them throws that work away and quietly overturns rulings that hold. Taking the fuller shape as the base and applying the rulings on top keeps every purposeful field, and each departure from it has a stated reason, so the first merge starts from the most complete known shape rather than the smallest.

The departures follow the field-name rule. `backlog_item_slug` is more descriptive than a shorter form, and avoids a `backlog_uuid` that would read as the whole backlog's. `discovered_on` reads more clearly than a bare date field and follows the `_on` suffix for dates. `related_records` fits because the field holds reference objects that relate the item to records; `related_paths` holds citations of repository paths, which a reference object cannot. With scope and categories in fields of their own, a backlog slug that repeated them would be a second home for each, and an item whose category changed would have to be renamed; words alone keep the slug stable, and the UUID, not the slug, identifies an item across repositories, so no scope label is needed to tell two repositories' items apart.

Where a ruling was made is held once, in the `ratified` mark's `source`. A separate field naming where a decision was made duplicated git when it named the pull request that introduced the Decision, and was useful only for an origin git cannot see. That origin is the statement or review in which the ruling was ratified, which the mark already records; the discussion that led to a ruling may be spread over many places and is not what a reader needs to trace the ruling's authority.

Building Change, Assumption, objection and waiver before the first merge means every engine starts with the records that explain changes, not only rulings, and that a merge on a foundation meant to account for every known case does not leave the four known kinds for later. The terms give the kernel a word for the people engines serve and for referring to a person without storing their details; a word that belongs to one engine's discipline is that engine's override, not the kernel's word.

Each ruling places information where its content lives and keeps private content out of public places. A Change belongs in the repository whose content it changed: there its commits name it locally, its history travels with the code it describes, and contributors to a public engine work without needing a shared or public workspace. Changes an engine makes to a member's work belong with that work, in the workspace. Weighed against keeping every Change in the publisher's workspace, which would put all Changes in one kind of place, local homes win because links resolve within one repository and nothing about a public engine's development has to become public. The cost is that one request's Changes spread across repositories, and the request link answers it.

That link is safe because a UUID carries no title or text: it is unique, so it groups every Change made for one request, and it discloses nothing about a private request when the Change sits in a public repository. Linking a Change to its request poses no difficulty otherwise; the request is simply another record.

What a Change records follows the same economy. A common baseline lets every tool read any Change, while each engine adds what its own kind of work needs, so the kernel does not guess every engine's fields. For code, git already holds what changed; naming commits rather than storing file paths keeps git the one home of that fact, and the price, that a commit cannot span two Changes, is a discipline worth having. Assumptions get one definition pairing the gap with the test for recording it, so an agent reads in one place both what an Assumption is and when one is recorded. Their standing is computed, like other sealed records, and because they will far outnumber other documents, that computation is checked for cost before it is relied on. An expiry date on a waiver is simple to add and useful when a waiver should lapse, so it is offered as an option, not imposed.

Dated folders follow from the measurements: a single folder's cost grows with the square of history, while a folder per day keeps every folder under the host's recommended size and every cost linear. Working the folder out from the Change's time-ordered UUID means no tool has to be told where a Change lives, and the folder can never disagree with the UUID. Starting with dated folders costs nothing now, whereas moving thousands of records later would touch every citation by path.

From a high level, objecting to a Decision is the same act as objecting to a Change: asking for a second look at something in force. One kind for both keeps one way to ask and one queue to read, and a backlog item is the wrong vehicle for it, since it carries neither urgency nor anyone authorized to resolve it.

What differs is the cost of waiting. The person authorized to resolve an objection may depend on where the objected work came from, and may not be at hand; there is no reason to block unrelated work while they review it. So the Decision's effect stays in force while the objection is open, and only the work the objection concerns can be held. Urgency then decides how the objection travels: an urgent objection should reach whoever is authorized to address it, while a non-urgent one waits where those authorized can find it, without interrupting anyone.

**When to revisit:** when a second engine adopts a kind that today is one engine's extension (it moves to a shared standard module); if a backlog item needs a second status; when the four kinds are built and a field proves unneeded or missing; if computed standing proves too slow at the number of Assumptions a workspace holds; if objections to Decisions behave differently enough from objections to Changes that one kind strains to hold both.

## Options Considered

### The fuller shape as the base, with the rulings applied (chosen)

**Advantages**

- Keeps every ruled field and relationship, so no ruling already made is overturned by omission.
- Keeps fields with distinct, purposeful meanings: scope, a sortable decision date, subject classification, and three kinds of relationship besides supersession.
- Each departure from the base has a stated reason, so the result can be reviewed field by field.
- The first merge starts on a foundation that accounts for every known case, which every later engine copies.

**Disadvantages**

- More fields than the minimal shape, each checked by lint and each to be learned.

### The minimal shape

Scope and date in the slug only; supersession by slug; no relationships beyond it.

**Advantages**

- Fewer fields.

**Disadvantages**

- Drops fields ratified Decisions rely on (revisions, extensions, concerns) and rulings already made on them.
- Scope and date held only in the slug cannot be queried or checked as fields.

### Backlog slugs that keep a scope label and a category

`{scope}.{category}.{words}`.

**Advantages**

- A slug alone tells a reader the item's scope and category.

**Disadvantages**

- Scope and category would each have two homes, the slug and a field, held equal by a check.
- An item whose category changes would have to be renamed, with every citation of it.
- The scope label is not needed to tell two repositories' items apart: a citation across repositories carries the item's UUID.

### A separate field naming where a ruling was made

Beside the mark, a field naming the pull request or discussion in which a Decision was made.

**Advantages**

- A reader could follow a link to the discussion behind a ruling.

**Disadvantages**

- When it names the pull request, it repeats what git already records.
- The discussion behind a ruling may be spread over many places; the place that matters for authority is the statement or review that ratified it, which the mark's `source` holds.

### Change, Assumption, objection and waiver later

**Advantages**

- A smaller first merge.

**Disadvantages**

- Engines would start without a record of why each change was made.
- The first merge would not account for every known case, and every engine generated before the four kinds landed would need them added afterwards.

### Changes in the repository whose content changed (chosen)

A Change to the kernel or an engine lives in that repository; a Change an engine makes to a member's work lives in a workspace.

**Advantages**

- A commit's Change resolves locally, in the same repository as the commit.
- A public engine needs no public workspace for its own development, and its contributors need no shared workspace.
- The history of why a repository's content changed travels with the repository.

**Disadvantages**

- A request's Changes are spread over several repositories and are found by the request's UUID.

### Changes in the publisher's workspace

Every Change, whatever it touched, lives in the workspace of the group that made it.

**Advantages**

- Every Change is in one kind of place.

**Disadvantages**

- A commit's Change link resolves across repositories into a workspace.
- A public engine would need a public development workspace, or its Changes would be unreachable to its contributors.

### Change records in dated folders worked out from the UUID (chosen)

`changes/{YYYY}/{MM}/{DD}/`, the UTC day the Change's version 7 UUID was minted.

**Advantages**

- Every cost measured grows linearly with history, and no folder passes one day of Changes.
- The folder is worked out from the UUID, so no tool is told where a Change lives and the two cannot disagree.

**Disadvantages**

- Three more path levels, and a working copy holds many small folders.

### Change records in one folder, split later when it grows

**Advantages**

- The simplest layout while there are few Changes.

**Disadvantages**

- Cost grows with the square of history: 20 times slower to index at 40,000 commits, and past the host's recommended folder size in three days at the planned rate.
- Moving the records later touches every path that names one.

### Paths stored on every Change

Each Change lists the file paths it touched, whatever the kind of work.

**Advantages**

- Survives any merge method, including squash merges that rewrite commits.

**Disadvantages**

- Restates what git already holds for code, so two homes must agree.
- Lets a commit span several Changes, so which Change a commit belongs to becomes ambiguous.

### A Change in a public repository links its private request by title or content

The link carries enough of the request to be read without it.

**Advantages**

- A reader sees what was asked without opening the request.

**Disadvantages**

- Publishes private content from the request in a public repository.

### Two separate definitions of an Assumption

One definition names the gap the standards leave; another, separately, the test for when one is recorded.

**Advantages**

- Each definition is shorter on its own.

**Disadvantages**

- An agent must read and reconcile two definitions to know both what an Assumption is and when to record one; paired, they form one rule to apply.

### Objections for Decisions as for Changes (chosen)

The objection kind accepts a Decision as its target; objections never block unrelated work and are marked urgent or not.

**Advantages**

- One kind, one capability and one queue for every request for a second look.
- Unrelated work continues while the right person reviews the objection.
- Urgent objections reach someone authorized to act; non-urgent ones are findable by everyone authorized to resolve them, without interrupting anyone.

**Disadvantages**

- An objection's target can be either kind, which its checks must allow.
- Someone must judge whether an objection is urgent.

### A backlog item for each objection to a Decision

Challenge a Decision by raising a backlog item against it.

**Advantages**

- Uses an existing kind, with nothing new to build.
- Non-urgent objections would sit where other future work is found.

**Disadvantages**

- A backlog item carries no urgency and names no one authorized to resolve it, so an urgent objection has no way to reach anyone.
- Gives objections two homes, one for Changes and another for Decisions.

### Objections to Decisions that block, as objections to Changes do

Use the objection kind, and hold the Decision's effect until the objection is resolved.

**Advantages**

- Nothing proceeds under a Decision that someone has challenged.

**Disadvantages**

- Blocks unrelated work while a reviewer, who may be a different person for each source of work, is found and reviews it.

## Consequences

- `artifact-types/registry.md`, the templates, `registry:terms`, `registry:concerns` and `registry:backlog-item-statuses` follow this Decision when the kinds are built as data.
- `registry:backlog-kinds` describes the values of `categories`, not a slug segment.
- An engine whose own Decisions cover kinds the kernel now owns supersedes them with a Decision of its own that cites the kernel's.
- The fields, homes and checks of Assumption, objection and waiver are `decision:2026-12-08-an-assumption-records-a-gap-filled-without-its-owner`, `decision:2026-12-08-an-objection-asks-for-a-second-look-and-blocks-nothing-else` and `decision:2026-12-08-a-waiver-lets-one-finding-pass`.
- The four-kinds design builds these rulings, with Change records in dated folders from the first one written; the version index reads them there (`decision:2026-12-08-the-kernel-keeps-a-local-version-index`). Later rulings on squash merges, paths files and signatures are recorded in the steward's Decisions on squash and sign-off.
- Built with the four kinds: a waiver is its own kind and covers guardrail findings; the capability `accept-assumption` is added and `waive-check` is switched on; the checks launch as designed, with their listed deferrals, each with its trigger in `backlog:four-record-kinds`.
- The objection kind's `objects_to` accepts a Decision as well as a Change.
- The steward routes an urgent objection to a member holding the capability to resolve it, and lists non-urgent ones on request.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
