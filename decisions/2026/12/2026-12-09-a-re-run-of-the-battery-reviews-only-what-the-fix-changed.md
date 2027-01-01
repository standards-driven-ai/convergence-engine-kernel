---
decision_uuid: 1713ae1b-36f2-4818-a690-679ececbab22
decision_slug: 2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed
title: "A re-run of the review battery after fixes reviews only what the fixes changed"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-09
concerns: [guardrails, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T15:48:27Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# A re-run of the review battery after fixes reviews only what the fixes changed

## Challenge Statement

The review battery is expensive (`guideline:review-battery` § When the Battery Runs): one reviewer per selected guardrail, each reading the review context and the hunks its checklist needs (§ The Review Battery). When its findings send work back, the battery runs again. Until now `engine-review scope`, `write-context` and `explain-back` could only diff from the change's merge base, so a re-run read the whole change again: every reviewer re-reviewed text it had already passed, every guardrail whose surfaces the original change touched was selected again, and a one-line fix to a registry cost as much as the first run. The guideline already said a re-run ran only the guardrails whose surfaces the fixes touch, but nothing let the tools find what the fixes touched, and no record kept the head the battery last reviewed.

## Decision

1. **A re-run reviews only what the fixes changed**, never the whole change again: the diff from the head the battery last reviewed to the head under review. The guardrails selected are those whose surfaces that diff touches, and each reads only that diff.
2. **`--since-reviewed-head <commit>`** on `engine-review scope`, `write-context`, `explain-back`, `run-hybrid` and `new-run-log` names the head last reviewed. It must be an ancestor of the head under review and hold the change's merge base; otherwise the tool refuses, naming the commit.
3. **The run log records the head reviewed** (`reviewed_head`, and `reviewed_since` on a re-run), written by `new-run-log`, so the next re-run passes it as `--since-reviewed-head`.
4. **What belongs to the request stays the request's.** The Change records and the sign-off a request's paths require are still read from the whole change, and the base's configuration from the merge base, so a re-run never weakens what the first run checked.

How to run it: `guideline:review-battery` § When the Battery Runs and § Run Log.

## Rationale

The perspective that decided it is that review effort should follow what is new. A reviewer that passed a hunk has nothing to add on reading it again, while the fixes are exactly what no reviewer has read; the earlier text stays as reviewed because the earlier run's findings were fixed or waived before the re-run began. Restricting the diff and the selection together keeps the two consistent: a guardrail whose surfaces only the earlier change touched has nothing new to read, so it is not selected.

The refusal guards the one way a narrowed diff could hide work. A commit that is not an ancestor of the head (a sibling branch, or a head rewritten by a rebase) would produce a diff that leaves out or adds changes nobody reviewed, and a commit before the merge base would pull the base branch's own history into the review; both are refused, naming the commit, so the session either finds the right head or runs the battery whole. Request-level facts are kept whole because they answer a different question, whether the request as a whole is signed, not what a reviewer reads.

**When to revisit:** the first time a defect is found in text a re-run left out because an earlier run passed it while a fix changed its meaning elsewhere; or when rebasing a branch between runs becomes common enough that `--since-reviewed-head` is routinely refused.

## Options Considered

### Re-run over the diff since the head last reviewed, recorded in the run log (chosen)

**Advantages**

- A re-run costs in proportion to the fixes, not to the change, which is where the battery's cost was going on every change with findings.
- The guardrails selected and the diff they read come from one range, so a reviewer is never launched with nothing new to read.
- The head reviewed is in the committed run log, so any later session can find it without the conversation that ran the first battery.

**Disadvantages**

- A fix whose effect depends on text outside its own diff is reviewed without that text unless the reviewer reads it; the review context still lists what governs and cites each changed document, which narrows the gap.
- A branch rebased between runs has no reviewed head among its ancestors, so the re-run is refused and the battery runs whole.

### Re-run the whole change, as before

**Advantages**

- Every reviewer sees the final change whole.

**Disadvantages**

- Every re-run costs as much as the first, for text already passed, and the guideline's promise to run only the guardrails the fixes touch could not be kept.

### Re-run the whole diff but only the guardrails the fixes touch

**Advantages**

- Fewer reviewers, with the whole change still in view.

**Disadvantages**

- Each reviewer selected still reads the whole change again, so most of the cost remains, and the selection and the diff disagree about what is under review.

## Consequences

- `engine-review scope`, `write-context`, `explain-back`, `run-hybrid` and `new-run-log` take `--since-reviewed-head`; the review context names the commit it re-reviews from.
- The run log kind gains the optional fields `reviewed_head` and `reviewed_since`, each a full commit hash (`RUN_LOG`); logs written before stay valid.
- The run log kind stays at `document_schema_version: 1`: a run log states no version, and the kind has no template and no migration step that states or raises one, so a raised version would change nothing. Giving run logs a stated version is `backlog:run-log-schema-version`.
- The `review-battery` skill passes the last run log's `reviewed_head` as `--since-reviewed-head` on a re-run.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
