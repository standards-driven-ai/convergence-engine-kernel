---
decision_uuid: 6c5a68c0-c7a3-44f6-9652-26ce39427a7d
decision_slug: 2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned
title: "A guardrail may run only where nobody signs each Change"
record_schema_version: 1
scope: repository
decided_on: 2026-11-27
concerns: [guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
  - {record_kind: guardrail, record_uuid: 858a7878-9979-4474-927f-dd6ae620d901, record_title: "Hidden Choice"}
  - {record_kind: decision, record_uuid: 35b870ed-c707-4535-a884-868858a11cd1, record_title: "Configuration cascades by directory, the deepest file deciding"}
---

# A guardrail may run only where nobody signs each Change

## Challenge Statement

A member who signs a Change reads it, and in reading it sees the choices it makes. Signing every Change suits a member who wants to confirm all work while the engines are young; it may stop being worth the time once an engine is well developed, and each group will choose for itself what its members sign and where. Without a signer, a change can embed a choice that belongs to a person (a policy, a scope, a value with consequences) and nobody notices: no standard settles it, two independent agents might have chosen differently, and nothing records it. A guardrail that asks whether a change hides such a choice can stand in for the signer, but it is wasted where a person already reads every choice.

Whether a person read a given Change is a fact about that Change, not about the repository: a group may require signatures for its policies and not for its notes, and a Change that merges unsigned where signing is required is exactly where an unseen choice passes. Whether signing is worth a member's time is also to be tested, by trying it for a period and comparing what the signer catches with what the guardrail catches on the same Changes.

## Decision

- **Whether a member must sign a Change is resolved for that Change from the paths it touches**: `review.change_signer`, `person` (the default) or `none`, in `.engine-configuration/group-managed/review.yaml`, cascading by directory, each file taking its own setting, so a Change needs a signature only for the files whose setting requires one (`decision:2026-12-07-configuration-cascades-by-directory`). It is read as committed at the Change's merge base.
- **A Change record carries its sign-off, one of two and never both.** Where any of its paths requires a signature, the member's signature: the mark every signed record carries, under `ratify-change`, saying who signed (`member_uuid`), on which day in UTC (`ratified_on`) and where (`source`: the pull request), or, for a stated approval, when and in what words (`stated_at` and `quote`). Where none does, that signature or `guardrail_passed`, a mark that the guardrails for unsigned Changes passed it (`{guardrails, passed_at, source}`, the time in UTC). A Change carrying neither is a draft.
- **Who may sign a Change is decided by grants**, never by configuration: a member whose grant allows `ratify-change` for the Change's concerns, checked along the grant chain when the mark is written and when it is linted (`guideline:members-and-grants`).
- **A guardrail may be marked `unsigned_changes_only: true`.** It gates every Change nobody signs (one whose paths require no signature and that carries none), and its pass is what lets that Change merge in place of a signature.
- **A Change a member signs skips it** (one whose paths require a signature, or that carries one where none is required): held, and reported as not applicable for that reason.
- **During a signing trial it also runs beside each Change a member signs.** Its findings are recorded (the review report, and the run log's `guardrails.not_blocking`) and never block. A trial is stated in `.engine-configuration/group-managed/repository.yaml` as `signing_trial: {started_on, ends_on}` (`repository.signing_trial`), both days included; opting out early moves `ends_on`, and no key means no trial.
- **`guardrail:hidden-choice` is the first.** It asks whether the change makes a choice that belongs to a person and leaves it unrecorded. Until Change records exist, it reviews the branch diff and the draft pull request description.
- **It is measured in use and disabled if it never adds value.** Each run's verdicts, and whether a verdict changed the change, go in the battery's run log. If over a stated span it has never changed a change, it is proposed for disabling.
- **A guardrail's fixtures measure it.** Changes whose right answer is known, on both sides, are sent to the guardrail by `engine-review run-fixtures`, which reports the hit rate.

The keys are described in `registry:configuration-keys`, the Change's sign-off in `artifact-types/registry.md` § Change, the field in § Guardrail, when the guardrail runs in `guardrail:hidden-choice` § Checklist, fixtures in `pattern:guardrail-fixture`, and `not_blocking` in § Run Log.

## Rationale

The guardrail exists to take the signer's place, so it should run exactly where there is no signer and nowhere else, and whether there is a signer is decided for each Change. Resolving the requirement from the Change's own paths lets a group sign where a person must read every choice and stop where the guardrail suffices, without one setting speaking for the whole repository; reading it from the merge base keeps a Change from waiving its own requirement. A Change whose paths require a signature cannot merge without one, so the guardrail is not needed there; a Change whose paths require none merges on the guardrail's pass instead, so it gates. A member who signs where nothing requires it has read the choices too, so the guardrail is held there as well.

A Change records its own sign-off because the fact belongs to the Change: who read it, when and where, or that the guardrail passed it in their place. A Decision is ratified with one mark; a Change takes the same mark rather than a second mechanism, so the tool that signs, the grant check behind it and the lint that verifies it are shared, and the protection planned for marks (small signed statement files that cover each mark) covers signatures on Changes with no further design. Recording the guardrail's pass, rather than nothing, separates a Change that merged on the guardrail from a draft nobody signed off. Leaving who may sign to grants lets a group give the authority, or keep it with one member, without touching configuration, and keeps the authority over Changes apart from the authority over Decisions.

Holding the guardrail rather than deselecting it keeps it selected and its reviewer generated, so changing where signing is required needs one value changed, not a reselection; selecting it only where signing has stopped would leave nothing to tie the selection to the fact. Running it everywhere would spend a reviewer on every Change whose choices a person already reads.

The trial asks whether signing is worth a person's time, and the only way to answer is to compare what signing catches with what the guardrail catches on the same Changes; held on signed Changes, the guardrail would give nothing to compare. Its findings never block, so the trial measures the guardrail without changing what merges, and recording them apart from the guardrails that gate keeps the comparison countable. An end date, rather than a length, makes an early opt-out one edit.

A guardrail that stands in for a person must show that it is worth its cost, like every other check. Fixtures with both kinds of case show whether it separates the two before anyone relies on it, and measuring it in use, with a path to disabling it, keeps it from running forever on faith.

**When to revisit:** on 2026-12-22 and again on 2027-01-05, whether the hidden-choice guardrail adds value, from its run logs' verdicts and catches; at the end of a signing trial, or when one is stopped early; when a second guardrail needs a condition other than sign-off; when fixtures from real unsigned Changes are available; if the guardrail, run beside signatures, is found to catch everything the signers caught, or nothing.

## Options Considered

### The requirement resolved per Change from its paths; the guardrail gates Changes nobody signs, and runs beside signed ones in a trial (chosen)

`change_signer` cascades by directory and is resolved for each Change; a guardrail marked `unsigned_changes_only` gates a Change nobody signs, is held where a member signs, and runs beside a signature, never blocking, during a stated trial.

**Advantages**

- The guardrail runs exactly where nobody signs, the case it exists for, and activates as soon as signing stops for any path, with no separate decision about when to start.
- Each group, and each section within a workspace, keeps signing or stops as its own preference, without changing the guardrail.
- A Change cannot loosen its own requirement, because it is read from the merge base.
- The record and the configuration each own their own fact: the guardrail says it depends on sign-off, and the configuration says where signing is required.
- The guardrail stays selected and its reviewer generated while held, so nothing has to be reselected or regenerated when signing changes.
- The trial yields both verdicts on the same Changes, the only way to see whether signing catches anything the guardrail misses, without changing what merges; an early end is one edit.

**Disadvantages**

- A configuration key that cascades, a trial key and a guardrail field to maintain.
- During a trial a reviewer runs on every Change, signed or not.
- A guardrail's pass has no member behind it: the gate holds it to the run log added with it, which whoever ran the battery writes, so it is only as trustworthy as that run until the steward signs its own run logs; a Change requiring a signature is held to one only where the steward runs the gate before merging.

### A Change carries a signature where required, and nothing otherwise

The Change record holds only a member's signature; a Change that needs none carries no sign-off.

**Advantages**

- One kind of sign-off, nothing new to record.

**Disadvantages**

- A Change that merged on the guardrail's pass looks the same as a draft nobody signed off, so neither a reader nor lint can tell them apart.
- What passed the Change, and when, is recorded nowhere but the run log.

### One repository setting decides for every Change

`change_signer` speaks for the whole repository, and every Change in it is treated as signed or unsigned alike.

**Advantages**

- One value switches the guardrail for the repository; nothing to resolve per path.

**Disadvantages**

- A group signs everything or nothing; a section of policies cannot require signatures beside notes that do not.
- A Change that merges unsigned where signing is expected is never reviewed by the guardrail.
- A trial has nothing to compare signing against.

### Select the guardrail only in repositories that stop signing

The guardrail is an ordinary one, selected in `review.guardrails` (`.engine-configuration/engine-managed/review.yaml`) by a repository that stops signing.

**Advantages**

- No new key or field.

**Disadvantages**

- Nothing ties the selection to the fact; a repository that stops signing can forget to select it, and its unsigned Changes then merge with no stand-in for the signer.
- Starting and stopping signing needs a reselection and regenerated reviewers each time.

### Run it on every Change, blocking, signed or not

The guardrail gates every Change in every repository.

**Advantages**

- Simplest: nothing to state.
- The comparison with signing is always available.

**Disadvantages**

- Spends a reviewer, and can block, wherever a person already reads every choice, for as long as signing lasts.

## Consequences

- The kernel selects `guardrail:hidden-choice` with `change_signer: person`, so it is held for every kernel Change; new engines start the same way. A section opts out with its own `.engine-configuration/group-managed/review.yaml`.
- The Change kind is declared in `record-kinds.yaml`, its template offers both sign-offs, and `engine-record new change` creates a draft; lint checks each Change's sign-off against its paths (`CHANGE_SIGN_OFF`, and `CHANGE_UNSIGNED` for a draft).
- For the kernel, the engines and the shared standards, member `d34b098e-07cd-4331-9010-6bf509f0f0dc` alone signs their Changes until another member is given `ratify-change`. These repositories are linked to no workspace, so their marks name no grant; a signed statement proves the signature (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`).
- A signature on a Change counts only when a statement its member signed covers it, checked by `engine-review gate` before each merge (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`); the battery reads whether the request's Change records carry signatures.
- `engine-review scope` and the review context name the requirement, the path that decided it and the file that set it; a guardrail run beside a signature is marked `recorded, not blocking`, and the battery's gate skips its findings.
- No trial is stated in the kernel. When one starts, its dates go in the repository's `.engine-configuration/group-managed/repository.yaml` (`repository.signing_trial`).
- Its ten fixtures live in `tests/fixtures/guardrails/hidden-choice/`. Written by the session that wrote the guardrail, they show it separates their cases, not that it generalizes; fixtures from real Changes should replace them.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
