---
use_case_uuid: {a version-4 UUID from the kernel's tool: engine-record mint-uuid standing}
use_case_slug: {the goal in words joined by hyphens, equal to the file's name}
title: "{The Actor's Goal in Their Own Words}"
record_schema_version: 1
written_on: {YYYY-MM-DD}
# Template guidance, never kept in a use case: delete every line starting `#` here. Add a field below only when it applies.
# supplied_by_member_uuid: {your member UUID, when you supply this use case yourself; never a name or contact detail}
# supersedes:
#   - {record_kind: use_case, record_uuid: {the earlier version's UUID}, record_title: "{its title}"}
# related_records:
#   - {record_kind: {kind}, record_uuid: {UUID}, record_title: "{title}"}
---

# {The Actor's Goal in Their Own Words}

## Goal

{What the actor wants to achieve, and why, in one or two sentences in the actor's terms.} [S1]

## Actor

**{The one role pursuing the goal}** {what about them bears on this use case: context, device, prior knowledge, constraints}. [S1]

## Assumptions

- {What is taken as true without being checked here.} [S1]

## Preconditions

- {What is true before the use case starts.} [S1]

## Triggers

- **T1** {The event that starts the use case.} [S1]

## Main Flow

1. {An actor's action or the product's observable response, when nothing varies.} [S1]
2. {…} [S1]

## Alternative Flows

### A1. {Name of the variation}

- **Branches from:** {step n | trigger Tn | An step n}
- **Rejoins at:** {step n | An step n}

1. {…} [S1]

## Error Flows

### E1. {Name of the failure}

- **Branches from:** {step n | trigger Tn | An step n}
- **Ends:** {goal met | goal not met}

1. {…} [S1]

## Acceptance Criteria

### AC-1: {Short name of the behaviour}

- **Given** {the context}
- **When** {the action or event}
- **Then** {exactly one outcome the actor or an outside system can observe}
- **Not** {what must not happen, where Given, When and Then do not already determine it; otherwise delete this line}
- **Covers:** {Main | An | En, separated by commas}
- **Sources:** {S1, …}

## Quality Criteria

### QC-1: {Short name of the quality}

- **Given** {the context}
- **When** {the measurement or condition}
- **Then** {a measure, threshold or check: a number, a standard's level, a tool's verdict}
- **Sources:** {S1, …}

## Constraints

### C-1: {Short name of the constraint}

- **Constraint:** {What a member requires of how this is built; or replace this part's body with None.}
- **Reason:** {Why, so whoever builds can tell what it protects and when it would no longer apply.}
- **Sources:** {S1, …}

## Out of Scope

### OS-1: {What is left out}

- **Target:** {What it would do, precisely enough that nobody has to work it out again.}
- **Reopens when:** {The condition that brings it back.}
- **Gap meanwhile:** {What is missing until then, and what the actor does instead.}
- **Sources:** {S1, …}

## Open Questions

### Q-1: {The question}

- **Affects:** {every part or identifier the answer could change, or None}
- **Settles it:** {who or what answers it}

## Sources

- **S1** {request | supplied-result | ruling}: {a record UUID, a reference object, a URL, a repository path, or the member's statement of YYYY-MM-DD and where it was made}
