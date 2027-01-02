---
decision_uuid: 96e29958-62cb-4163-8571-bc576c083c5f
decision_slug: 2026-12-22-agent-definitions-are-living-documents
title: "Agent definitions are living documents, and a reviewer cites its guardrail at a version"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-22
concerns: [repository-structure, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: ae648dca-9fbb-4bd2-ab13-c010e0ced55e, document_title: "Agents and skills are defined once and rendered for each harness"}
---

# Agent definitions are living documents, and a reviewer cites its guardrail at a version

## Challenge Statement

An agent's harness-neutral source (`pattern:agent-definition-source`) was a Markdown file with a `name`, outside every document kind. Nothing could cite it: a document made by an agent could name the agent only as text (an Assumption's `assumed_by_agent_name`), with no identity and no version, so a reader could not tell which instructions the agent ran under, or whether they have changed since. A reviewer generated from a guardrail named its guardrail only in a comment, so whether a reviewer file was written from the guardrail as it stands now could be told only by rewriting it and comparing. The main session that leads an engine's work had no definition at all. The rulings for this were given as points in the maintainer's request (AS-2).

## Decision

1. **An agent definition is a document** of the living kind `agent_definition` (`document-kinds.yaml`, cited as `agent-definition`), at `.agent-definitions/agents/{slug}.md` in a repository and `.kernel-agent-definitions/agents/{slug}.md` for the kernel's own. Its header opens with `agent_definition_uuid`, `agent_definition_slug` (which replaces `name`, with the same value: the file's name and the agent's name in every harness) and `title`; its body opens with the title as its H1, then the instructions. It stores no standing: it is not a standard. Its other fields are those it had (`guideline:harness-support` § Agent and Skill Definitions). A skill's source stays outside the document kinds.
2. **A reviewer cites its guardrail** in `applies_guardrail`, a reference object at the version `engine-versions cite` gives when `engine-review write-reviewers` writes it, `v{n}+{tag}` while an open Change covers the guardrail. A rewrite keeps the reviewer file's UUID; a new file takes a minted one.
3. **The main session has a definition**, `agent-definition:engine-lead`, shipped with the kernel. It names no model: `guideline:model-pinning` pins the model a subagent runs on, and a main session runs on the model the person chooses. It is the main session's identity and carries no instructions of its own: its body says only that it is the main session and that the repository's own instructions and the standards it selects shape its work.
4. **The main session's definition is never rendered as a subagent file**, in any harness. It is told apart by its slug, the slug a document made in a plain main session already names (`ENGINE_AGENT_NAME` empty); no field is added. `engine-harness install` renders it where a harness documents a place for the main session's own instructions that no subagent takes: in OpenCode, an agent file with `mode: primary`, which runs as the main agent of a session where a subagent runs only in a child session (opencode.ai, "Agents" § Modes, https://opencode.ai/docs/agents/, read 2026-12-23). There it is rendered with an empty body: a non-empty body replaces the provider's base prompt while the project's instructions are still added (same page, § Options, System, read 2026-12-28). The page does not say what an empty body does; OpenCode's source keeps the base prompt when the system prompt is empty (`packages/core/src/session/model-request.ts` in github.com/anomalyco/opencode, which uses the agent's `system` when it is non-empty and the base prompt otherwise, at commit aaf4475, read 2026-12-28). The project's instructions are the repository's `AGENTS.md` files, or its `CLAUDE.md` where a directory has none (opencode.ai, "Instructions" § Scope, https://opencode.ai/docs/rules/, read 2026-12-28), so the session keeps OpenCode's own prompt and takes the repository's instructions. The definition's source keeps its one-line body, as every agent definition's does; only the rendering leaves it out. Claude Code documents no such place, so there it is rendered nowhere and install names it as a gap. A file in Claude Code's `agents/` is both a subagent and, through `--agent` or the `agent` setting, the main session (code.claude.com, "Create custom subagents" § Run the whole session as a subagent, https://code.claude.com/docs/en/sub-agents, read 2026-12-23); and every subagent loads the project's instructions, project rules included (same page, § What loads at startup), so a `.claude/rules/` file or a block in `CLAUDE.md` would reach every subagent as well (code.claude.com, "How Claude remembers your project" § Organize rules with `.claude/rules/`, https://code.claude.com/docs/en/memory, read 2026-12-23). A lead rendered as a subagent by an earlier install is removed by the next one.
5. **Lint reaches the homes under a dot-directory** that a kind declares, without a repository listing them in `governed_dirs`, and reports what `engine-harness install` would refuse in a definition (`AGENT_DEFINITION`).
6. **A pin move migrates hand-written definitions**: the step `agent-definitions-as-records` turns `name` into the document's identity, minting its UUID and taking its title from the name's words, and leaves each reviewer's file to `engine-review write-reviewers`, which rewrites it in the same pin move (`guideline:shapes-and-migrations` § Migrating).
7. **A definition is created by the document tools**, as every document is: `engine-document new agent-definition --slug --title --description`, with `--identity`, `--model` (a known model) or `--model-grade`, which exclude one another. It writes the template at the repository's home, `.agent-definitions/agents/`, or `.kernel-agent-definitions/agents/` in the kernel itself, mints the UUID, and refuses a slug the kernel's own definitions already use. `agent-definition:engine-delegate` was written by hand once, from a UUID minted by `engine-document mint-uuid standing`, before this creator existed; nothing was re-created with it.

The rules a session follows are in `guideline:harness-support` § Agent and Skill Definitions and `pattern:agent-definition-source`.

## Rationale

A document kind is how the kernel gives anything an identity, a version and a place lint checks; an agent definition already had a home, a template-like shape and an owner, and lacked only the header. Making it a document lets another document cite the definition an agent ran under at the version it ran under, which is what the record of who made a document needs (`decision:2026-12-22-a-document-names-what-made-it`), and lets a reviewer state which version of its guardrail it was written from, so a stale reviewer is visible from its own header. Keeping `agent_definition_slug` equal to the name the harnesses use keeps every rendered file as it was. Skills are left out because nothing yet needs to cite one.

The main session's definition describes the session itself, so a harness that offers it to the session as a subagent invites the session to start a second lead beneath itself. The slug already identifies it wherever the kernel needs to know that a session is the main one (what made a document), so a new field would state the same fact twice. Where a harness has a place meant for the main agent alone, rendering there carries the instructions to the session; where it has none, rendering nowhere is the only choice that keeps them out of subagents, and the repository's own `CLAUDE.md` already carries what the session needs. A definition that held instructions of its own would be a second home for how a session works, beside the repository's instructions and the standards it selects, and the two would drift; so the lead names what the session is and leaves the how to the repository.

**When to revisit:** if a skill comes to need citing; if a harness requires an agent name that cannot be a document slug; or if Claude Code documents a place for the main session's instructions that subagents do not load.

## Options Considered

### Agent definitions as a living document kind (chosen)

The definition gains the document header and a kind; the harness parser reads the header and renders as before.

**Advantages**

- Any document can cite the definition an agent ran under, at a version, through the reference objects every tool already reads.
- A reviewer's header shows the guardrail version it was written from, so drift is visible without regenerating.
- Lint checks definitions where they are written, rather than only when `engine-harness install` runs.

**Disadvantages**

- Every hand-written definition in every engine changes shape at its next pin move; the step mints UUIDs, so it is the one migration step that is not a pure function of the text.
- Prose that names an agent by its slug must now cite it as `agent-definition:{slug}`.

### Keep definitions outside the document kinds and cite them by name

**Advantages**

- No migration and no change to the parser.

**Disadvantages**

- A name carries no version, so a document cannot say which instructions the agent ran under.
- A reviewer still cannot show which guardrail version it was written from.

## Consequences

- `engine-harness install` reads the document header; the rendered files do not change, except the main session's: a primary agent in OpenCode, nothing in Claude Code.
- `engine-review write-reviewers` reads the version index to write `applies_guardrail`, and its `--check` reports a reviewer file stale once its guardrail's version moves.
- The kernel's consideration agents and reviewers are documents; `agent-definition:engine-lead` is added.
- `guidelines/consideration.md` and the consideration lead's instructions cite the definitions by kind.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
