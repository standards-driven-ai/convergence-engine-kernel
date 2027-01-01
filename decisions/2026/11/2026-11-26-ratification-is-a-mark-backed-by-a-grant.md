---
decision_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f
decision_slug: 2026-11-26-ratification-is-a-mark-backed-by-a-grant
title: "Ratification is one mark, backed by a member's grant of a capability"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [decision-records, change-control, privacy]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [c41d0a5185a98b2d13959ea9ca56ba69c1233d00, 5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# Ratification is one mark, backed by a member's grant of a capability

## Challenge Statement

A document comes into force when someone entitled signs it. Approval marks had taken several shapes: one named a role (`{by_role, date, source}`), another an account (`{by, email, date}`), and material approval and wording sign-off had shapes of their own. None of them showed that the signer held the right to sign on that date, and none could be checked by a program. Groups differ in how they assign authority: a small group starts with a few roles, while a larger organization names its own roles and divides authority by scope and by area (for a design discipline, for example, by service, client or aspect of the platform). A kernel that fixed one role-based model would not fit every group. The people a group's engines serve are its **members** (`registry:terms`); agents are the short-lived part of a group that carries out its actions, and are not members. Members and their grants also need a home before any grant can exist, and organizations keep authority in different places. Checking a grant raises questions of its own, each changing what a check can prove:

- The kernel's marks are signed by members whose grants live in the group's workspace, a different repository the kernel's lint cannot see, and that workspace has no identity a reference could be checked against.
- A grant narrows by engine, package, scope and concern, but a document can move after it is signed, which would change what it appears to have been covered as.
- A `may_delegate` flag and a `grant-capability` capability would be two ways to delegate, and two cannot both be checked.
- Conditions are recorded now and evaluated only from the kernel's 1.0 release, so something must decide what an unevaluated condition does today.
- A sealed grant needs a date for its slug and a way to be ended, and a member who leaves must end every grant beneath theirs.
- The kernel's own marks need a date from which a missing grant is reported.
- The steward's `prioritize-requests`, `mark-urgent` and `lift-stall` need a default holder: every member, or the group's ratifier. Small groups and large ones want different answers.
- A member's signing keys need a home others can read, and a member's identity must not depend on a key that will change.

A grant that lists capabilities narrowed only by `applies_within` cannot be limited to repository-scoped documents. That gap matters in practice: a member may need to rule on an engine's Decisions as a whole without ruling on its packages' Decisions. The open question was whether grants should follow the shape of AWS IAM policies, an action on a scoped resource, which is familiar and may serve an enterprise, or something simpler if that works for everyone. Comparing IAM's shape with the kernel's raised further questions: whether grants expire, where conditions sit, whether denies exist, how wildcards behave and what happens when a check fails. Without one record, the answers are scattered.

## Decision

**The mark.** One shape for every signed document: Decisions, rulings, material approval, wording, grants.

```yaml
ratified: {member_uuid: …, capability: ratify-decision, ratified_on: YYYY-MM-DD, source: "<the host review's address>"}
```

- `source` is the review on the host where the member signed. A reviewer check confirms the member's bound login performed it. The grant proves entitlement only.
- **A stated ratification.** When the member ratifies by stating it to an agent, the mark holds, in place of `source`, `stated_at` (the statement's time in UTC, falling on `ratified_on`, itself the UTC date). It keeps none of the member's words: what was approved is the document the mark sits on, stated in that document's own text. It names no session: the time and the member identify the statement, and the member's signature later proves it.
- **One approval format.** Every approval uses this mark, a permission in a configuration included (such as a workspace's permission to send its content for closed questions, capability `permit-workspace-content`). A mark naming a role is refused.
- **An official repository's mark names no grant.** The kernel, the engines and the standards repository are linked to no workspace, so their marks hold only `member_uuid`, `capability`, `ratified_on` and `source` or `stated_at`; grants are checked in workspaces. In a workspace, a mark leaves `grant` out (never null) on a day before the workspace's `grants_required_from_on`; on or after it, a mark without a grant is a warning. A grant that is present must name the same member, list the capability, be valid on `ratified_on` (not yet retired, superseded or expired), cover this engine and package, and sit on an acyclic chain that ends at a root (`GRANT_CHAIN`).
- The tool that ratifies is the tool that checks the grant: it confirms the grant as it writes the mark, so ratifying needs no separate tool call and no extra model turns. Lint repeats the check on every mark.
- **One mark per document; the later replaces the earlier until merged.** A document holds one mark. A record is not sealed until it is merged to the default branch: until then, editing it and marking it again is one ongoing decision, the ratify tool replaces the earlier mark rather than refusing, and the final mark holds. Once a record is on the default branch with a mark, it is sealed, the tool refuses a new mark, and a later record changes it.

**Grant.** A sealed, standing record (version 4), ended only by a later record. Fields: `grant_uuid`, `grant_slug` (never embedding the member), `title`; `member_uuid`; optional `role_slug`; `capabilities`, always listed in full so the proof survives a later change to a role; `applies_within` (`engine_uuids`, `package_uuids`, `concerns`, `result_kinds`; see below); `conditions` as `{attribute, operator, values}` (ABAC, evaluated from version 1.0); `starts_on`; `expires_on`; `basis` (`granted` or `bootstrap`); `ratified`. Sections: Grant and Basis. A delegation is a grant signed under a grant that holds `grant-capability`; there is no `may_delegate` flag.

**Narrowing a grant.** `applies_within` limits where each capability on the grant holds. Every key is optional; an omitted or empty key means everywhere in the grant's domain, and a document is covered only when it matches every key that is present:

- `engine_uuids`: the document is in one of these engines;
- `package_uuids`: the document's `scope` is one of these packages, so repository-scoped documents are not covered;
- `concerns`: every one of the document's `concerns` is in this list, so a document that also touches another concern is not covered;
- `result_kinds`: for `ratify-result`, the result's kind is one of these.

For example, a member may ratify only the vocabulary Decisions of one writing package:

```yaml
capabilities: [ratify-decision]
applies_within: {package_uuids: [<the package's UUID>], concerns: [vocabulary]}
```

A grant limited to repository-scoped documents is expressed with a statement's `scopes` (below).

**Roots.** One root per authority domain, grounded in control of the repository that holds it: for standards, the location named for the group's members and grants; for a workspace, that workspace, over its owner's own content. A member's authority over their own content never descends from a group grant. Nobody grants themselves a capability, except that a root holder may supersede their own root grant.

**Capabilities.** `registry:capabilities` replaces the earlier registry of ratifier roles. Each capability is a verb on an object; a grant's `applies_within` narrows where it holds.

- Kernel: `ratify-decision`, `ratify-standard`, `ratify-result`, `grant-capability`, `raise-objection`, `relocate-members-and-grants`, `accept-assumption` (accept an Assumption) and `waive-check` (waive a lint or guardrail finding).
- Engines register their own: the steward's request-prioritization capability `prioritize-requests`, with `mark-urgent` and `lift-stall`, held by default as the group's posture sets (below), and grantable to any member; `ratify-ruling`, registered by an engine that records an individual's rulings on their own content.
- `registry:roles` bundles capabilities: `standards-maintainer` is `ratify-decision`, `ratify-standard`, `grant-capability` and `raise-objection`.

**Member.** A living, standing document (version 4): `member_uuid`, `member_slug` (a handle, never a name, account or address), `title`, and a status named for its vocabulary. Lint refuses a grant to anything that is not a member. The account behind a member's host login is recorded once, in the member's host binding; until members exist, that binding is the engine's `maintainer.yaml`, reduced to it. An individual's own member document lives in their own workspace.

**Where members and grants live.** Bringing a steward online names the workspace that holds the group's members, grants and member configuration (such as measurement opt-ins). A member granted `relocate-members-and-grants` may change it at any time. The workspace may delegate: a group within an organization manages members and grants scoped within its own bounds and none outside them.

**`engine.yaml`** drops `ratifier_roles`. Which capability signs a kind is stated once, in that kind's declaration.

**Checking a grant.**

1. **Members and grants are read from where they live.** A workspace whose members and grants are held in another workspace names it in `.engine-lint.yaml` (`members_and_grants_workspace_uuid`), and each mark names its grant with that `workspace_uuid`. An official repository names no workspace in its configuration, marks, documents or comments. Lint and the ratify tool read that workspace's default branch, found through this machine's workspace directory, and only after confirming the workspace's own identity file (`workspace.yaml`, with `workspace_uuid`, `workspace_slug` and `workspace_name`) names the same UUID. A workspace that is absent or does not match is reported (`GRANT_UNRESOLVED`, a notice in lint, so a clone that cannot reach a private workspace, such as an outside contributor's clone of a public repository, still passes) and never guessed at; the ratify tool refuses.
2. **A mark records what it was covered as.** A mark naming a grant carries `covered_as`: the document's engine, package, concerns and, for a result, its kind, as the tool computed them when it checked the grant. The chain is checked against those facts, and lint compares them with the document whenever the document is changed.
3. **`grant-capability` is the only way to delegate.** A grant other than a root is signed under the signer's own grant; each capability it allows must sit inside an allow statement of the signer's grant without conditions, with `grant-capability` held there too and no deny of the signer's overlapping it. Every link must hold on the day it signed the next and on the day the chain is relied on.
4. **An unevaluated condition never widens a grant.** Until conditions are evaluated, an allow statement carrying them covers nothing, and a deny statement carrying them denies as if it had none.
5. **A grant is dated and ended by documents.** Its slug starts with its `starts_on`. It holds from the later of its start and its signing until its `expires_on`, the effective day of a signed grant that supersedes or retires it (a grant that only ends another has `statements: []`), or its holder leaving, which a member document states with `member_status: left` and `left_on`. One root is in force per domain.
6. **A missing grant is reported, not refused.** On or after a workspace's `grants_required_from_on`, a mark without a grant is a warning in lint (`GRANT_MISSING`), and the ratify tool writes it with the same warning. An official repository sets no such date, so lint there says nothing about grants.
7. **The kernel registers one role.** `registry:roles` holds `standards-maintainer`; an engine's starter roles come with its own declaration. Member and grant templates are not copied into engine repositories, since engines hold neither.
8. **The group's posture sets who holds the steward's capabilities by default.** A group chooses its posture, `permissive` or `restrictive`, when it initializes (`set_at_initialization.posture` in its group configuration). The posture sets many defaults; the ones this Decision rules:

   | Default | `permissive` | `restrictive` |
   | --- | --- | --- |
   | Who holds `prioritize-requests`, `mark-urgent` and `lift-stall` | Every member: setup writes a grant of them to each member | The group's ratifier: they are bundled with `standards-maintainer` |
   | The default role setup offers each new member | A member role holding the steward's three capabilities and `raise-objection` | None: a member holds only what is granted |

   Either way any member may be granted them, and the posture writes grants; it never stands in for them.

The rules a session follows: `guideline:members-and-grants`.

**Grants are statements of capabilities over named fields, checked deny first and failing closed.**

- **Statements.** A grant holds one or more statements. Each statement names capabilities and narrows where they hold with named fields under `within` (the `applies_within` keys, plus `scopes`). Path strings are not used.
- **`scopes`.** A statement may limit itself to documents of a given scope, so a grant can cover an engine's repository-wide Decisions without its packages' Decisions.
- **One way to delegate.** Delegation is the capability to give out grants; a member gives only what they hold.
- **What a mark was covered as.** Each ratification mark records the facts the grant was checked against, so moving a document later does not invalidate past marks.
- **Holders.** Permissions are always grants per member: at launch, grants go to individual members only, and groups hold grants once the membership kind is designed. Setup offers default roles, so a small group that does not want to manage grants still gives its members basic permissions; choosing a role writes the grants.
- **Conditions** sit on each statement. They are recorded, and enforced from the kernel's 1.0 release.
- **Denies** are statements inside the same grant. They are checked first, then allows; anything not allowed is refused.
- **Failing closed.** An error while checking a grant refuses the action.
- **Wildcards.** `"*"` stands for any value of one field, never part of a word. It is allowed on engines, result kinds and concerns, never on capabilities, packages, scopes or the member.
- **Unlisted concerns.** A statement limited to some concerns does not cover a document that lists no concerns.
- **Expiry is opt-in.** A grant has no expiry by default; `expires_on` is optional and configurable, and lint does not warn when it is absent. A member's grants stop applying when the member leaves the group.
- **`ratify-change`** is a capability of its own, separate from `ratify-decision`.
- **Starter roles.** Each engine ships an optional bundle of simple roles that work at once, as templates a root gives to other members, never to itself.
- **One tool.** The ratify tool checks the grant in the same call that writes the mark. The kernel keeps its own checker, written so its results match Cedar's rules, and adopts Cedar when a trigger in the consideration fires.

**A mark counts only when a statement its member signed covers it.** The tool that merges runs a gate (`engine-review gate`) on the merge result:

- **The statement.** A small file under `statements/`, new in the request and signed over its exact bytes with an SSH key (`ssh-keygen -Y sign`, one fixed namespace), its signature beside it. It names the member and, for each document it covers, the SHA-256 of the document's bytes before the request (or null) and after it (or null), and the statement that last covered it; `engine-document sign-statement` writes and signs it.
- **What must be covered, and by whom.** A document whose mark is new, changed or removed, or whose content changes under a mark: the member the mark names after the request, and the member it named before when that differs or the mark is removed. A changed member document, its keys among it: that member. A new member document, a member document whose every key is replaced (re-founding lost keys), and the files that decide how documents are read and checked (the review and lint configuration wherever they sit, `document-kinds.yaml`, `.gitattributes`): the root. A member document is retired, never removed, and keeps its UUID.
- **Keys.** A member document lists the member's public signing keys (`signing_keys`), a backup among them. A member who contributes to public repositories publishes those public keys in a public repository; for private repositories they may be published somewhere private that the members can reach. The member's UUID is minted, never derived from a key. A signature counts only by a key the document listed before the request; a member adds or retires a key in a statement signed by a key already listed, so a new key counts from the next request and a retired one stops at once.
- **Append only, once each, chained, no surplus.** A merged statement is never changed, moved or removed; a statement UUID counts once; each entry names the last merged statement covering its document; every entry matches something the request needed covered.
- **Files only.** A symbolic link or a submodule in a request is refused.
- **A guardrail's pass on a Change** names the run log, added in the same request, that shows each named guardrail run, gating, at the pass's time.

## Rationale

Ratification should prove entitlement, and proof needs something a program can check. A mark that names a member, a capability and the grant that gave it can be checked against documents, where a role name or an account can only be trusted. Authority is therefore founded on capabilities: granular, generic responsibilities that every group shares. Roles stay what they are good at, a default bundle of capabilities that lets a new group start without configuring anything, and a group that wants attribute-based rules adds conditions instead; neither model is forced on a group that does not fit it. Listing capabilities in full on each grant keeps a past signature provable after a role is redefined, because the proof never depends on what a role meant later.

Capabilities are named verb-on-object (`raise-objection`, `mark-urgent`), the form the rulings already used. A closed list of verbs with the object in the grant's scope said the object twice, and allowed pairs that made no sense, such as a grant of `ratify-decision` scoped to rulings. `applies_within` then narrows where a capability holds, so `ratify-decision` can be granted for some Decisions and not others, by engine, package or concern; a grant with no narrowing holds everywhere in its domain, which covers whole-repository authority without a key of its own.

A proof is only useful if it is never skipped and costs nothing to produce. The tool that writes the mark checks the grant as it writes, so a mark is never written without its proof and ratifying takes no extra tool call or model turn; lint repeats the check on every mark. The mark itself is the one record of who ratified and when, so a Decision needs no field of its own for it. A stated ratification records the time and the member and nothing of what was said: the document it signs already states what was approved, the member's signature is the proof, and the words themselves, kept in documents that may be published, would carry a person's own phrasing where only the ruling belongs. One shape for every approval, a configuration permission included, means one check covers all of them. The cutoff keeps historic marks, which predate any grant, from warning forever.

Authority has to start somewhere. One root per domain, grounded in control of the repository that holds it, gives each root a way to renew itself; keeping a member's authority over their own content in their own workspace means their rulings never depend on a maintainer's grant. Naming the location of members and grants when a steward comes online, rather than creating a group repository now, lets each organization put them where it already keeps authority, and an authorized member can move them later. Delegation lets a group within an organization manage its own members and grants without reaching beyond its bounds.

Agents are not members. They carry out a group's actions and come and go; a member is a person who answers for what they sign. Keeping agents out of the member model means no agent can be granted a signing capability, and an agent's review is recorded by name, never as a mark.

Checking a grant follows from the same perspective: a grant check is worth only what it can prove, so every gap is closed toward refusing rather than toward trusting. Reading grants from the workspace that holds them, rather than from a copy, means the proof is the group's own record; confirming the workspace's identity file before reading means a wrong path in a machine's directory cannot substitute another group's grants. Reading the default branch means a grant counts only once the group has merged it, which is the same rule references across workspaces already follow.

Recording `covered_as` answers the moving document. Without it, a Decision moved into a package after signing would appear never to have been entitled, and every past mark would depend on where its document sits today. Checking the recorded facts against the document whenever the document changes keeps the field honest without reopening marks on documents nobody touched.

One delegation mechanism is what makes delegation checkable: a flag and a capability that both grant the right to give would need two checks that could disagree. Requiring containment capability by capability, and every link to hold both when it signed and when it is relied on, is what makes a member who leaves end everything beneath them. Treating an unevaluated condition as covering nothing on an allow, and as absent on a deny, is the same fail-closed rule applied to something the kernel cannot yet read.

Who should hold the steward's request-prioritization, urgent-marking and stall-lifting capabilities depends on the group. A small group of people who trust one another loses time if only one member can reprioritize or unblock work; a large group needs that power with the member who already answers for its rulings, or every member could reorder everyone's work. No single default fits both, so the group chooses its posture once, at initialization, when it knows which it is, and the posture writes the matching grants. Writing grants, rather than letting a setting confer capabilities, keeps one way for a member to hold a permission, so the grant check proves every mark and action the same way; default roles give a small group basic permissions without it ever managing a grant by hand.

A member's signing keys are published where those who must check them can read them: a public repository for members who contribute to public repositories, so anyone holding a clone can check a signature, and a private place the members can reach for private repositories. The member UUID is not derived from a key, because keys rotate, a lost key is replaced, and post-quantum migration will replace today's key types, while a member's identity must outlive all of these; a UUID derived from a key could also lose the protection it was meant to carry once that key type is weakened.

Reporting a missing grant as a warning, in the tool as in lint, matches the mark's own severity and keeps work moving while the group's first grants are merged; a mark that names a grant, by contrast, is refused whenever the grant does not entitle it.

The aim is a grant that an enterprise reviewer recognizes and that is still simple for a single member, checked by a tool rather than by reading. The statement shape meets both: it reads the same as AWS, Google Cloud and Cedar policies (TODO(verify): their policy references), so a reviewer used to cloud policies recognizes it, and who may do what can be answered by a query. The one place it departs from AWS is the resource: named fields instead of path strings, because a path string breaks when a document moves and a wildcard inside a path can match across segments, while a whole-value wildcard on a named field cannot over-match. Named fields also close the engine-wide gap through `scopes`, which `applies_within` alone could not.

The checking rules all lean toward refusal when in doubt. Denies are checked before allows, anything not allowed is refused, and an error refuses the action, so a fault never grants anything. Wildcards stay useful, especially for the optional default roles, but are kept off the fields where a match on everything would be dangerous. Being explicit is the same instinct: ratifying a Change is a different act from ratifying a Decision, so it is a different capability.

Expiry goes the other way on purpose. Grants here are policies, not access keys: a member's permissions should not vanish on a date no one expected. What should end a member's grants is leaving the group, so that is what ends them, and an expiry date stays available for a group that wants one.

Adopting a policy engine would save writing a checker, and using an existing tool is preferable where one fits. Cedar is the closest fit, so the kernel's checker is written to match Cedar's rules, which keeps adoption a swap rather than a redesign once a trigger shows it is worth the dependency.

A mark is a line of text, so its proof has to be evidence that travels with the content, survives every history operation, and can be checked by anyone holding the official member document. A signed file does all three; a signed commit loses its signature on rebase, squash and cherry-pick, and in the fresh repositories planned for release. Digests of the stored bytes before and after tie a signature to exactly what the member saw, so a statement cannot be replayed onto a later edit, a rollback or a copy, and naming the statement before it orders statements where history is gone. Reading keys as they stood before the request stops a request from planting the key that signs it, and covering the member documents and the files that decide how documents are read closes the ways a forger could plant that key or change what the gate reads in an earlier, harmless-looking request. One statement per member per request covers any number of documents, so a sweep costs one signature. A guardrail's pass has no member behind it, so the most the gate can hold it to is the run log that shows it; that log is written by whoever ran the battery, which is why a pass stands in only where the group chose not to require a signature.

Sealing protects readers who rely on a record's exact text, and nobody relies on a record before it is merged: until then it is still being decided. Editing it and marking it again on the branch is the same decision carried forward, so the earlier mark is replaced rather than kept beside the later one; two marks would record two approvals of texts of which only the last exists. Tying the seal to the merge gives the tool a fact it can check, the record on the default branch with a mark, instead of a judgment about when drafting ended.

**When to revisit:** when marks must be trusted in copies outside the official repositories, which needs a fork rule between statements; when a withdrawn approval is replayed; when the steward signs its own run logs; when the host login binding or several groups are designed (the open questions below); when ABAC conditions start being evaluated at 1.0; when package scopes resolve to their UUIDs, so package-scoped documents can be covered; when a steward holds the workspace directory in the group workspace instead of a file per machine; when several groups need grants across one another's workspaces; when a group needs to hold a grant; when a Cedar trigger fires; when the kernel reaches 1.0 and conditions are enforced.

## Options Considered

### Mark backed by a grant of verb-on-object capabilities, narrowed by `applies_within` (chosen)

Every approval is one mark naming a member, a capability and the grant behind it; grants list capabilities in full and are narrowed by engine, package, concern and result kind; roles bundle capabilities as a default.

**Advantages**

- Entitlement is checkable by lint against documents, rather than trusted from a name.
- One mark shape everywhere, so one check covers every approval, configuration permissions included.
- Capabilities are a foundation every group shares; roles are a default bundle that gets a new group started without configuration, and attribute conditions are there for groups that need them, so no single model is forced on anyone.
- Larger organizations can name their own roles and divide authority by scope and area through `applies_within`.
- A capability can be granted for some Decisions but not all, and a grant with no narrowing covers the whole domain.
- Listing capabilities in full keeps a past signature provable after a role is redefined.
- Checking the grant in the tool that ratifies means a mark always carries its proof, at no extra tool call or model turn.

**Disadvantages**

- Proves entitlement, not that the member performed the review; that rests on the host review and its reviewer check.
- Members and grants need a location before any grant exists.
- An official repository's marks carry no grant, so the proof of entitlement for them rests on signed statements and the host review, not on a grant lint can check there.

### Verb times object capabilities

A closed list of verbs (`request`, `review`, `ratify`, `contest`, `act`, `delegate`, `configure`) with the object named in the grant's scope.

**Advantages**

- A small, closed verb list.

**Disadvantages**

- The object is said twice, once in the scope and once implied by the document, and inconsistent pairs are possible, such as `ratify-decision` scoped to rulings.

### Keep the role in the mark

**Advantages**

- No new document kinds.
- Roles are the easiest way for a new group to start.

**Disadvantages**

- Says what someone was called, not that they were entitled on that date.
- A role redefined later changes what every past signature appears to have proved.
- Fixes a role-based model in the kernel, which may not fit every group.

### A separate tool to check the grant

The ratifying tool writes the mark, and a second tool checks the grant behind it.

**Advantages**

- Each tool has one job.

**Disadvantages**

- Ratifying would take another tool call and more model turns each time.
- A mark could be written without its check ever running.

### A field on the Decision naming where the ruling was made

The Decision records where it was decided, apart from its mark.

**Advantages**

- The place of the ruling is visible without reading the mark.

**Disadvantages**

- Two fields record where a ruling was made, and they can disagree; the mark, which already names its source, is enough.

### A stated ratification records its time alone (chosen)

The mark holds `stated_at` in place of `source` and nothing of what the member said.

**Advantages**

- What was approved is stated once, in the document the mark signs, so the mark and the document can never disagree about it.
- No member's own words sit in documents that may be published.
- The member's signature, made later, proves the approval; the words add no proof.

**Disadvantages**

- A reader cannot see from the mark how the approval was phrased; a document whose text leaves its scope unclear must be made clear in its own text.

### A stated ratification keeps a brief quote of the approval

The mark adds `quote`: the approval in the member's words, on one line.

**Advantages**

- The approval's wording is visible at a glance beside the mark.

**Disadvantages**

- A second statement of what was approved, which can drift from the document's own text or narrow it without the document saying so.
- Keeps a person's words in documents that may be published, where only the ruling is needed.
- Proves nothing a signature does not; a quote can be written by anyone.

### Create a group repository now holding members

**Advantages**

- A fixed home from day one.

**Disadvantages**

- Imposes one layout on every organization, where each already keeps authority somewhere of its own.
- Leaves no way to move members and grants, or to delegate them to a group within an organization.

### Agents as members

**Advantages**

- One identity model for every actor.

**Disadvantages**

- Agents are the short-lived part of a group that carries out its actions, not people who answer for what they sign.
- An agent identified as a member could be granted a signing capability.

### Read members and grants from their workspace's default branch, through a machine directory, after checking its identity (chosen)

**Advantages**

- The proof is the group's own merged record, never a copy that can drift from it.
- A machine directory pointing at the wrong repository is caught by the identity file, so another workspace's grants cannot stand in.
- An absent workspace is reported plainly, and the ratify tool refuses rather than writing an unchecked mark.
- Matches how references across workspaces already resolve, so there is one rule for both.

**Disadvantages**

- Each machine needs a directory entry before lint can check a mark whose grant is elsewhere; until then those marks are reported as unresolved.
- A workspace needs an identity file it did not have before.

### Copy each grant into every repository that relies on it

**Advantages**

- Lint needs nothing outside the repository it checks.

**Disadvantages**

- Every copy can drift from the group's record, and a revoked grant would live on in the copies.
- Group content would spread into public repositories.

### Read the other workspace's working tree

**Advantages**

- No git reading; whatever is on disk is used.

**Disadvantages**

- An unmerged, unreviewed grant would entitle a mark.

### Check marks against the document's current facts only, with no `covered_as`

**Advantages**

- One less field on every mark.

**Disadvantages**

- Moving a document after signing would make its past mark appear unentitled, so every move would reopen old signatures.

### Keep `may_delegate` beside `grant-capability`

**Advantages**

- One more way to read who may delegate, on the grant itself.

**Disadvantages**

- Two ways to give grants that could disagree, each needing its own check.

### Evaluate conditions now, with attributes defined ad hoc

**Advantages**

- Conditional grants would work at once.

**Disadvantages**

- No ruled vocabulary of attributes or operators exists, so the evaluation would be invented, against the ruling that conditions are enforced from 1.0.

### The group's posture, chosen at initialization, sets who holds the steward's capabilities (chosen)

**Advantages**

- A small group chooses `permissive` and every member can reprioritize, mark urgent and lift stalls at once, with no grant managed by hand.
- A large group chooses `restrictive` and keeps reordering and unblocking everyone's work with its ratifier.
- The choice is made once, when the group knows its size and trust, and it writes ordinary grants, so the grant check is the same either way.

**Disadvantages**

- One more question at setup.
- A group that changes character later changes grants rather than a setting.

### The group's ratifier always holds the steward's capabilities by default

**Advantages**

- Reordering and unblocking everyone's work stays with the member who answers for the group's rulings.

**Disadvantages**

- A small group of peers must grant every member the capabilities before anyone but the ratifier can reprioritize or unblock work.

### Every member always holds the steward's capabilities by default

**Advantages**

- Any member could mark work urgent or lift a stall without asking for a grant.

**Disadvantages**

- Reordering or unblocking the whole group's work would sit with everyone, which a large group cannot accept, and taking the capabilities back would need a deny for each member.

### A setting that gives every member some capabilities by default

**Advantages**

- No grant to write for a small group's basic permissions.

**Disadvantages**

- Two ways to hold a permission, a grant and a setting, so the grant check would no longer prove every mark and action; a default role written as grants gives the same ease with one way.

### Derive the member UUID from the member's first signing key

**Advantages**

- The identity and the key are bound without a record: anyone holding the key can confirm the UUID.

**Disadvantages**

- Keys rotate and are replaced when lost, so the identity would either change with them or stay tied to a key no longer in use.
- Post-quantum migration will replace today's key types; a key-derived identity may lose the protection it was meant to give once its key type is weakened.

### Refuse a missing grant in the ratify tool after the cutoff

**Advantages**

- No mark without a grant could be written by the tool once grants are required.

**Disadvantages**

- Stricter than the mark's own warning severity, and would stop every ratification until the group's grants are merged and every machine's directory is set.

### Statements with named fields (chosen)

**Advantages**

- Familiar to anyone who reads cloud policies, which serves an enterprise reviewer, while staying simple enough for one member.
- Survives documents moving, so past marks stay valid.
- Closes the engine-wide gap with `scopes`.
- Holds denies and per-statement conditions in the same shape as allows.
- Who holds what can be answered by a query rather than by reading.

**Disadvantages**

- The kernel keeps its own checker until Cedar is adopted.
- Differs from AWS in its resource fields, so an AWS policy cannot be copied in as it is.

### AWS path strings

An action on a pathed resource, exactly as AWS writes it.

**Advantages**

- Identical to AWS, so it is the most familiar form for an enterprise.

**Disadvantages**

- Breaks when documents move, invalidating grants and past marks.
- A wildcard inside a path can match across path segments and grant more than was meant (TODO(verify): AWS IAM JSON policy reference, Resource).

### `applies_within` alone

**Advantages**

- Already written and in use.

**Disadvantages**

- Cannot express the engine-wide gap, denies or per-statement conditions.

### Grants expire by default

**Advantages**

- A forgotten grant eventually stops applying.

**Disadvantages**

- A member's permissions would vanish on a timeline no one expected, interrupting work.
- Grants are policies, not access keys; what should end them is a member leaving the group, which is handled directly.

### Adopt Cedar now

**Advantages**

- An existing, tested policy engine instead of a checker of the kernel's own.

**Disadvantages**

- A new dependency before its value is shown; the kernel's needs are small enough for its own checker today, and matching Cedar's rules keeps adoption open.

### Proving a mark: a signed statement file per member per request (chosen)

**Advantages**

- Refuses a forged mark, a replayed or edited statement, a planted key, a removed or replaced mark, and a change to how documents are read, while accepting every honest request with one signature per member.
- Survives squash, rebase, cherry-pick, export and fresh repositories, because the evidence is a file.
- No shared key and no index: the gate reads only the members the request names.
- A contributor who ratifies nothing does nothing.

**Disadvantages**

- A reformat of a marked document, or a revert, needs the member's signature again.
- Two honest requests that amend the same ratified document from one base: the second is refused until re-signed on the new base.
- Each member makes a dedicated key and a backup; every change to the configuration needs the root's signature.

### Proving a mark: a signed commit covering the request

**Advantages**

- Uses git's own signing; no new files.

**Disadvantages**

- Rebase, squash and cherry-pick drop the signature silently; exports and fresh repositories lose all evidence.
- The member must sign again after every rebase by the steward.

### Proving a mark: a signature inside each mark

**Advantages**

- The evidence sits in the document it covers.

**Disadvantages**

- One signature per document in every sweep.
- Accepted rollbacks, byte copies and edits under an unchanged mark in the trials, because the signature did not bind the document's bytes before and after.

### Proving a mark: its shape and the grant check alone

**Advantages**

- Nothing to sign.

**Disadvantages**

- Accepts every forgery that names a member who holds the grant.

## Consequences

- `engine-document ratify` replaces a mark on a document not yet merged to the default branch with a mark, and refuses one that is; `guideline:members-and-grants` § Ratifying a Record and `artifact-types/registry.md` § Decision state when a record is sealed.
- The grant and member kinds, `registry:capabilities` and `registry:roles` are built in the kernel; the registry of ratifier roles goes.
- Lint gains `MEMBER_STATUS`, `GRANT_STATEMENTS`, `GRANT_ROOT`, `GRANT_EXPIRY`, `GRANT_CHAIN`, `GRANT_MISSING`, `GRANT_UNRESOLVED` and `WORKSPACE_IDENTITY`; `engine-document` gains `new member`, `new grant` and `ratify`; the review battery's disclosure gate checks the grant behind a workspace's permission.
- A package-scoped document cannot be signed under a grant until package scopes resolve to their UUIDs.
- Official repositories' marks carry no grant and lint there reports nothing about grants; `engine-migrate` drops a `grant: null` left on a mark (`mark-without-null-grant`).
- An agent reviewer is recorded as `reviewed_by_agent_name`, never as a mark.
- `quote` is refused on every mark (`RATIFICATION_MARK`).
- Whether `permit-workspace-content` covers all of a workspace's content, or only what the model called cannot protect, is open.
- Open, for a kernel backlog item on declaring members: how a host login is bound to a member; how several groups work; who may declare a member; how references to members and grants resolve across repositories.
- The statement shape, deny-first evaluation and the failing-closed check are built (`guideline:members-and-grants`).
- The design of the record kinds for changes, assumptions, objections and waivers already uses these rulings.
- `src/convergence_engine_kernel/statements/` holds the statement, its signing and the gate; `engine-review gate` and `engine-document sign-statement` use them, and the member kind gains `signing_keys` (`MEMBER_KEYS`). Marks merged before a member records keys are not re-checked: the gate checks what each request changes. The gate is run by the tool that merges, from its own pinned copy; a check run from the request itself could be rewritten by it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
