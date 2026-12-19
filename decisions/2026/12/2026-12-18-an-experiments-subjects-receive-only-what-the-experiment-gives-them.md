---
decision_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9
decision_slug: 2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them
title: "An experiment's subjects receive only what the experiment gives them"
record_schema_version: 1
scope: repository
decided_on: 2026-12-18
concerns: [session-conduct]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-19, stated_at: "2026-12-19T00:30:00Z"}
revises:
  - {record_kind: decision, record_uuid: a25e3e89-4fac-46a3-992e-5cb6ab74e43c, record_title: "A stop guard blocks a session that still owes work", section: Decision}
  - {record_kind: decision, record_uuid: d517ab6a-f9d0-4432-97b9-66f1ae3e966a, record_title: "The consideration process is a kernel procedure, and models are pinned by discipline and capability grade", section: Decision}
related_records:
  - {record_kind: decision, record_uuid: ae648dca-9fbb-4bd2-ab13-c010e0ced55e, record_title: "Agents and skills are defined once and rendered for each harness"}
related_paths: [guidelines/stop-guard.md, guidelines/consideration.md, guidelines/model-pinning.md, guidelines/harness-support.md, .kernel-agent-definitions/agents/experiment-subject.md, src/convergence_engine_kernel/stop_guard/adapters.py]
---

# An experiment's subjects receive only what the experiment gives them

## Challenge Statement

An experiment that measures agents measures what its subjects do with what it gives them. A subject is the model an experiment measures (`guideline:consideration` § Roles and Grades). Whatever else reaches a subject is an unplanned part of every arm: a bias the frame never states and the results cannot separate out.

Such text was reaching every subject. In Claude Code, each subagent of a repository that pins the kernel receives the instruction files of the repository and the person (`guideline:harness-support` note 20), and the SubagentStart hook's instruction to start procedure runs with `engine-procedure start` (`guideline:stop-guard` § Subagents). Some subjects tried to run that command (observed 2026-12-18 in a consideration's experiments; TODO(verify): not yet attested by a member). Because the text was the same in every arm, comparisons between arms were not skewed. But every measure was taken through it, and nothing in the subject's role called for it.

Of the documented SubagentStart and SubagentStop inputs, only the agent type can tell a subject apart: the `name` of the agent definition it was started by (Hooks reference, Anthropic, https://code.claude.com/docs/en/hooks § SubagentStart input, read 2026-12-18). A workflow's agent started without one was observed to report `workflow-subagent`, the value any untyped workflow agent would then carry (`guideline:harness-support` note 14). Until now no definition named a subject.

## Decision

1. **The kernel ships an `experiment-subject` agent definition** among its own (`.kernel-agent-definitions/agents/`), rendered in every repository that pins the kernel. Its instructions are only to do exactly what its prompt asks. It names no model, since each experiment's frame names the subject's model, and no tools, leaving the harness's default set. A subject is started by it (in a Claude Code workflow, by naming it as the agent's type: `guideline:harness-support` note 14).
2. **The stop guard leaves a subject alone.** For a subagent whose agent type is `experiment-subject`, the SubagentStart hook adds nothing to its context and the SubagentStop hook lets it stop without asking the guard. Every other subagent, a workflow's agent started without an agent type included, is told its identity and held as before.
3. **A definition may start its agent without the instruction files.** An agent definition source takes `omits_instruction_files`; Claude Code renders it as `omitClaudeMd: true`, and OpenCode, whose agents page names no such field (`guideline:harness-support` note 21), records it as a gap. The subject's definition sets it.

The rules: `guideline:stop-guard` § Subagents, `guideline:consideration` § Roles and Grades, `guideline:model-pinning` § Agent Definitions, `pattern:agent-definition-source`, `guideline:harness-support` § Agent and Skill Definitions.

## Rationale

The perspective that decided it: a subject's prompt is the whole of what the experiment tells it, so everything else that reaches the subject is either removed or stated in the frame. A definition of its own is the one place that can do both halves. It keeps the instruction files out, and it gives the hooks the only documented input that can mark a subject, so the guard stays silent for subjects without releasing any agent that does the engine's own work. Recognizing the generic `workflow-subagent` type would have released runners and review agents along with the subjects. Naming the definition makes isolation the experiment's explicit choice, at the cost of one option on each `agent()` call.

What the documented definition fields don't remove stays (the environment details, `guideline:harness-support` note 20; TODO(verify): the tool descriptions and a workflow's own framing), and is listed under Consequences so a frame can state it. Where an experiment can start its subjects outside the harness's agent machinery, they receive less still. Such a subject can be run headless, in safe mode, from a throwaway directory (TODO(verify): read in `claude --help` for `-p`, `--safe-mode` and `--system-prompt`, Claude Code 2.1.346, 2026-12-18, not yet attested by a member).

**When to revisit:**
- An engine needs subjects whose definition differs from the kernel's. The hooks should then recognize a subject by a field of its definition rather than by one name.
- Claude Code reports a distinct agent type for a workflow's agents.
- OpenCode documents a per-agent way to leave out project instructions.

## Options Considered

### A shipped `experiment-subject` definition, recognized by name in the hooks (chosen)

**Advantages**

- An experiment opts in explicitly, so no agent doing engine work is released from the guard by accident.
- The definition also carries what a subject should not receive (the instruction files), so one choice removes both kinds of foreign text.
- The decision is made in code the kernel tests, and the committed hook settings stay as they are, so an engine needs only to move its pin and install again.

**Disadvantages**

- A subject started without the agent type still receives the instruction; a workflow author must remember the option.
- An engine cannot yet name a subject definition of its own; only the kernel's name is recognized.

### Exempt every workflow agent (`workflow-subagent`)

**Advantages**

- Existing workflows would need no change.

**Disadvantages**

- Every untyped workflow agent would lose the guard, those doing engine work as well as subjects, so a workflow that hands an agent procedure steps could no longer hold it to them.
- Workflow agents would still load the instruction files.

### Match agent types in the hook settings instead of in the code

A matcher on the SubagentStart and SubagentStop handlers that excludes the subject's name, as a negated regular expression.

**Advantages**

- The guard would not even start for a subject.

**Disadvantages**

- The rule would live in every repository's committed settings rather than in tested code, would change those settings in every repository, and depends on a regular-expression lookahead that Claude Code's hooks reference does not mention (Hooks reference, Anthropic, https://code.claude.com/docs/en/hooks, read 2026-12-18).

### Mark a subject in its prompt

**Advantages**

- No definition to choose.

**Disadvantages**

- The documented hook inputs carry no prompt (Hooks reference, Anthropic, https://code.claude.com/docs/en/hooks § SubagentStart input, § SubagentStop input, read 2026-12-18), so the hooks could not see the mark, and any mark would itself be text from outside the experiment.

## Consequences

- The kernel renders one more agent in every repository that pins it, `experiment-subject`; each repository's `.gitignore` lists its rendered copies beside the consideration's, which the engine repository template now does and an existing repository adds by hand when it moves its pin.
- `engine-stop-guard hook claude-code-subagent-start` and `… claude-code-subagent-stop` read `agent_type`; an input without it is an ordinary subagent's, and one whose `agent_type` is not a string is refused.
- Subjects still receive what the documented definition fields don't leave out: in Claude Code, the environment details appended to the prompt, a git status snapshot, the roster of the session's named agents, and managed policy files (`guideline:harness-support` note 20); in OpenCode, the project's instructions (note 21).
- OpenCode's plugin does not yet recognize a subject: it does not read which agent a child session runs as, so a subject there is held as any child session is.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
