---
guideline_uuid: aeae9424-3d8c-472d-9b4b-d91c83391e5c
guideline_slug: assumptions-objections-and-waivers
title: "Assumptions, Objections and Waivers"
record_schema_version: 3
standing: active
governed_by:
  - {record_kind: decision, record_uuid: d47f9844-f1c1-4ef7-9ad7-41132eab3a91, record_title: "An Assumption records a gap filled without its owner, and its standing is computed"}
  - {record_kind: decision, record_uuid: 3fdda03b-f1e6-4f60-b232-80eb294b71c6, record_title: "An objection asks for a second look at a Change or a Decision, and blocks nothing else"}
  - {record_kind: decision, record_uuid: 1a37cb35-0951-4b92-ad35-0e31bcabe26e, record_title: "A waiver lets one lint or guardrail finding pass, signed, with an optional expiry"}
  - {record_kind: decision, record_uuid: 2150fe1d-6081-4c1d-82fd-62468b0fc999, record_title: "A waiver names what it waives by reference or check ID, and its hashes, commits and paths are typed", backs_section: "Waivers"}
  - {record_kind: decision, record_uuid: ba321dd1-142b-4a07-a463-95ee4c07a9ab, record_title: "An Assumption's overturn is kept as a mark naming the member, the agreement, its time and the Change that applies it", backs_section: "Assumptions"}
  - {record_kind: decision, record_uuid: 761cbdd8-aad2-412d-8ef5-abecec1c423a, record_title: "A record names what made it: an agent definition at a version and the model, or a member", backs_section: "Assumptions"}
  - {record_kind: decision, record_uuid: 761cbdd8-aad2-412d-8ef5-abecec1c423a, record_title: "A record names what made it: an agent definition at a version and the model, or a member", backs_section: "Objections"}
  - {record_kind: decision, record_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, record_title: "A record names its harness, its effort, a delegate and a known model, or why what made it is not known", backs_section: "Objections"}
---

# Assumptions, Objections and Waivers

The three records that account for exceptions to settled work: a gap filled without the person who owns the answer, a request to look again at something in force, and a finding let pass. Read it before filling a gap the standards and the request leave open, before objecting to a Change or a Decision, and before letting a lint or guardrail finding pass. Their fields and homes are in `record-kinds.yaml` and `artifact-types/registry.md`.

## Assumptions

1. **What an Assumption is.** A gap the standards do not settle, filled without the person who owns the answer. Record one when two independent agents, given the same standards and request, could reasonably have filled it differently; when they could not, nothing needs recording.
2. **Record it with the tool, beside the Change that relies on it:** `task record -- new assumption --slug … --title … --gap-kind …`, in the repository of that Change, then list it in the Change's `relies_on_assumptions`. `gap_kind` is a value of `registry:gap-kinds`. The tool stamps `assumed_at`, the moment in UTC to the second, and writes `recorded_by`: the agent definition the agent ran under, at its version, and the model, which the harness supplies; a member filling a gap gives `--member-uuid …` instead (`artifact-types/registry.md` § What Made a Record).
3. **Fill it in full:** the Gap (what is unsettled, where, and who owns the answer, in `answer_owned_by_member_uuid` when known), the Assumption, the Alternatives an independent agent could have chosen, and Why Reversible and Contained.
4. **Until its owner accepts it, it names what lets it stand** in `permitted_by`: the Decision or setting that allows filling such a gap without asking, such as fast mode (`decision:2026-11-24-spend-is-chosen-by-the-group-and-fast-mode-passes-only-reversible-assumptions`). Without either, lint fails it (`ASSUMPTION_GATE`).
5. **Acceptance is a mark.** The owner accepts it with `task record -- ratify` under `accept-assumption` (`guideline:members-and-grants` § Ratifying a Record). **So is an overturn.** When the member who owns the answer is asked and answers otherwise, and the overturn is agreed, record it with `task record -- overturn-assumption PATH --member-uuid … --stated-at … --change UUID`, naming the Change that applies the answer: it writes `overturned: {member_uuid, agreed: true, stated_at, applies_to_change}`, the time in UTC, and never the member's words (`ASSUMPTION_OVERTURN`). Where members and grants govern, it counts only under the member's signed statement (`guideline:members-and-grants` § Signed Statements; why: `decision:2026-12-28-an-assumptions-overturn-is-kept-as-a-mark`).
6. **Its standing is computed, never stored:** draft without a mark; active once accepted; retired or superseded when a later Decision or standard lists it in `retires` or `supersedes`, which is how an Assumption is overruled or made a standard (`artifact-types/registry.md` § Computed Standing).
7. **Cite it** as `assumption:{slug}` in records, code and tests that depend on it.

## Objections

1. **Any member holding `raise-objection` may object** to a Change or a Decision in force, and sign it with `task record -- ratify` under `raise-objection`. The member records it from their own terminal (`task record -- new objection --slug … --title … --objects-to UUID --member-uuid …`, which writes the member in `recorded_by`), or states it to an agent, which records it for them with `--raised-by MEMBER_UUID --stated-at TIME`: `recorded_by` is then the agent's form and `raised: {member_uuid, stated_at}` names the member and when they stated it, in UTC (`OBJECTION_RAISED`). `raised` names a member as actor, so where members and grants govern it counts only under that member's signed statement. An agent never raises an objection of its own, and never writes the member form of `recorded_by`; it records a backlog item instead.
2. **The record objected to stays in force.** An objection blocks no work it does not concern; only the work it names may be held while it is open.
3. **Urgent or not.** Mark it `urgent: true` when waiting would cause harm; it then goes to whoever may resolve it now. A non-urgent objection waits in the queue the members who may resolve it read.
4. **It is resolved by a later record:** a Change or Decision that lists it in `resolves_objections` and says in its Rationale whether it is upheld or dismissed, and why. An objection no record resolves is open. A raiser who withdraws one resolves it the same way, with a Change saying so.

## Waivers

1. **A waiver lets one finding pass** and changes nothing else: a lint finding (`waives_lint_check` is its check ID) or a guardrail's finding (`waives_guardrail` is a reference to the guardrail's record, and covers the findings reported as `guardrail:{slug}`), exactly one of the two, at one repository path (`applies_to_path`).
2. **Write it with the tool:** `task record -- new waiver --slug … --title … --check … --path … [--finding "…"]`. `--check` is the check ID the finding carries: a lint check ID, written as `waives_lint_check`, or `guardrail:{slug}`, resolved to the guardrail in force under that slug and written as `waives_guardrail`. The guardrails in force are the pinned kernel's, the selected standard modules' and the repository's own; a slug two of them hold is refused as ambiguous. The tool records the file's SHA-256 in `content_sha256`, and with `--finding`, the finding's message as lint printed it, the fingerprint of that one finding (`finding_fingerprint`, 12 lowercase hex digits); without it, the waiver covers every finding of that check at that path. Write the finding and why it is right to let it pass in its sections.
3. **It applies only once a member holding `waive-check` signs it** with `task record -- ratify`. Lint then reports each finding it covers as a notice (`WAIVED`).
4. **It lapses when the file changes.** A waiver covers only the content that was signed; once the file differs, lint reports the finding again and the waiver as lapsed (`WAIVER_LAPSED`). Fix the finding or sign a new waiver.
5. **A waiver names a check that exists and a file that exists.** Each field's form is its type's, checked once (`FIELD_VALUE`, `REFERENCE_OBJECT`, `REFERENCE_RESOLVES`, `FIELDS_ALLOWED`); `WAIVER_TARGET` reports a guardrail not in force here, a guardrail whose slug another guardrail in force also holds, a file that is not here, and a check no waiver may cover: the checks that keep waivers honest and those that fail closed. A waiver with any of these faults covers nothing.
6. **A guardrail's finding** covered by a signed waiver that is not lapsed is reported by the review as waived, naming the waiver, and does not hold the merge.
7. **An optional `expires_on`** is the last day the waiver holds, in UTC. Lint never reads today's date, so an expired waiver still applies in lint; a query that passes the date reports it, and whoever reads that report fixes the finding or signs a new waiver.
