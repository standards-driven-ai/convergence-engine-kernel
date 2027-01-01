---
decision_uuid: f786046c-8cd6-4575-b570-348b4993ef6c
decision_slug: 2026-12-28-an-agent-asks-when-a-gap-may-be-the-standards-or-the-tools
title: "An agent asks when it cannot tell whether a gap is the standard's or the tool's"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [session-conduct]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-31, stated_at: "2026-12-31T23:11:01Z"}
---

# An agent asks when it cannot tell whether a gap is the standard's or the tool's

## Challenge Statement

The kernel's tools support its standards and those of the standard modules a repository selects. When a standard asks for something a tool cannot do yet, an agent can close the gap from either side: extend the tool, or bend the standard to what the tool does today. Bending the standard is quicker and lets the tool's current state set the rule. Where it is plain that the tool is behind, the agent fixes the tool; where it is unclear which side is wrong, nothing told an agent of the kernel or an engine what to do, so it chose for itself.

The standards repository has drafted the same rule as part of the principle that work conforms to its standards and never the reverse: its Decision `2026-12-19-tools-conform-to-standards-never-the-reverse` (repository `convergence-engine-standards`, `standard-modules/general/principles/decisions/2026/12/2026-12-19-tools-conform-to-standards-never-the-reverse.md`, not yet merged, read 2026-12-28) says an agent that cannot tell whether a gap belongs to the standard or the tool asks, and that the rule belongs in the kernel's session conduct, since it is how an agent session works. That Decision is not in force, so the kernel takes the rule on its own ruling, given by the maintainer for this request.

## Decision

1. **Tools follow standards.** What a tool does not support yet is a gap in the tool, never a reason to change a standard; the tool is fixed or extended in the repository that owns it (`guideline:repository-routing`), and the gap is recorded until it is.
2. **Ask when in doubt.** An agent that cannot tell whether a gap belongs to the standard or the tool asks the person directing the work, stating the gap and the options, rather than choosing for itself. A standard found wrong on its merits is still changed, by its own review, and never to fit a tool.

The rule a session follows is `guideline:session-conduct` § Standards and Tools.

## Rationale

A standard trimmed to what a tool does today would be set by whoever last changed the tool, and every limit of the tooling would become a rule. Treating the limit as a gap keeps the standard as the reference the tool is built to meet. When it is unclear which side is wrong, guessing in favour of the tool is the drift the first point forbids, and guessing in favour of the standard can build a tool against a rule that was itself mistaken; only the person directing the work can tell, so the agent asks. The kernel states the rule as session conduct, where an agent reads it at the start of every session, rather than waiting for the standards repository's principle to be selected.

**When to revisit:** once the standards repository's principle is in force and selected by default, cite it from the guideline in place of restating the first point; or if a tool's gap blocks work long enough that a recorded, temporary waiver is needed.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:session-conduct` gains § Standards and Tools.
- A change that would alter a standard only because a tool lacks support is refused in review; the tool is changed instead.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
