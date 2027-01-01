---
decision_uuid: ae648dca-9fbb-4bd2-ab13-c010e0ced55e
decision_slug: 2026-12-05-agents-and-skills-are-defined-once-and-rendered-per-harness
title: "Agents and skills are defined once and rendered for each harness"
record_schema_version: 1
scope: repository
decided_on: 2026-12-05
concerns: [repository-structure, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_paths: [guidelines/harness-support.md, guidelines/review-battery.md, src/convergence_engine_kernel/harness/definitions.py, src/convergence_engine_kernel/harness/renderers.py]
related_records:
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
  - {record_kind: decision, record_uuid: a25e3e89-4fac-46a3-992e-5cb6ab74e43c, record_title: "A stop guard blocks a session that still owes work"}
---

# Agents and skills are defined once and rendered for each harness

## Challenge Statement

The review battery runs on agent definitions and a skill, and until now the kernel wrote them only in Claude Code's shapes: `engine-review write-reviewers` wrote `.claude/agents/guard-*.md` and `.claude/skills/review-battery/SKILL.md`, committed in every engine. OpenCode, the other launch harness, reads agents only from its own directories (`.opencode/agents/`, the person's `~/.config/opencode/agents/`), in another shape: an ID taken from the path, `mode: subagent`, a model named `provider/model`, and ordered permission rules in place of a tool list (OpenCode v2.4.4 docs `agents.mdx` and `permissions.mdx`, source `packages/core/src/config/plugin/agent.ts`; read 2026-12-05). So in OpenCode the battery had no reviewers, and every further harness would need its own copy of each definition, which would drift. Agents and skills need definitions that adapt to Claude Code, OpenCode or whatever harness needs them, installed when that harness is used.

## Decision

- **One neutral source.** Every agent and skill a repository needs is a Markdown file under `.agent-definitions/` (`agents/{name}.md`, `skills/{name}.md`): plain data in YAML front matter from a small closed set of fields, instructions in the body. An unknown field is refused.
- **Rendered per harness, just in time.** `engine-harness install` renders every source for each harness it installs for, through one renderer per harness, into that harness's project directory, or the person's own only under `install_scope: global`. It runs at every session start through each harness's bootstrap, and the rendered files are git-ignored.
- **Models map per harness**, by a default per harness or a repository's own map in `harness.models` (`.engine-configuration/engine-managed/harness.yaml`); a model a harness has no name for stops the install.
- **Gaps are reported, never dropped.** A field a harness cannot carry is named in the rendered file, in the install's output and in `guideline:harness-support`.
- **Install owns only what it rendered**, and stops rather than overwrite any other file.
- **The battery's definitions are converted**: `engine-review write-reviewers` writes the reviewers and the skill to `.agent-definitions/`, and the battery's readers read their model and instructions from there.

The fields, the rendering per harness, model mapping, gaps and ownership: `guideline:harness-support` § Agent and Skill Definitions.

## Rationale

The engines are not to depend on one harness. They may run in several at once, one engine in each, for the variety of their models, and a feature that works in Claude Code is only Claude Code's adaptation of something defined once. An agent's purpose, which the guardrail records own, therefore lives apart from how each harness spells it, which changes with the harness: a harness renames a field or adds one, and only its renderer changes.

Rendering at install rather than committing each harness's copy follows the just-in-time install already decided (`decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work` § Decision): everything a harness needs is installed when that harness is used, a repository carries one copy, a harness nobody uses gets no files, and an install brings every session current. A person's own configuration is left alone unless they choose the global option. Both launch harnesses pick up a changed agent file without a restart (Claude Code: code.claude.com/docs/en/sub-agents § Write subagent files; OpenCode v2.4.4 `packages/core/src/config/plugin/entry-observer.ts`; read 2026-12-05), so rendering at session start is in time for the first delegation.

Fields are closed and few because each one is a promise every renderer must keep or report. `shell_commands` is admitted although Claude Code cannot carry it, because the reviewers' read-only rule is otherwise only an instruction: OpenCode can enforce it, and the gap in Claude Code is now named where it applies instead of hidden. Skills need only a name and a description: both harnesses read the same `SKILL.md` shape (code.claude.com/docs/en/skills § Frontmatter reference; OpenCode `skills.mdx` § Frontmatter; read 2026-12-05).

Mapping models in the repository, with a default per harness, keeps the kernel's one model ID in `agent_models` while letting a person run OpenCode on another provider. Refusing an unmapped model, rather than leaving the field out, follows the rule that a capability is never silently dropped: an agent left without its model runs on the session's.

**When to revisit:** when a third harness is supported; when the kernel ships a hook that limits Claude Code's shell, closing the gap; when an agent or skill needs a field outside the closed set; when a harness can read another's definitions directly (OpenCode already reads `.claude/skills/`, though not `.claude/agents/`); when committed rendered files are needed by a harness that runs no bootstrap.

## Options Considered

### A neutral source rendered by the installer (chosen)

**Advantages**

- One copy of each definition; a harness is one renderer, so supporting a further harness never means copying every agent.
- No harness is privileged: engines can run in several harnesses at once and get the same agents in each.
- Every session gets the current agents at its start, without a commit or a restart, and a harness nobody uses gets no files.
- Gaps are computed, so a new field cannot be dropped unnoticed, and an enforceable limit such as `shell_commands` is enforced where a harness can.

**Disadvantages**

- A fresh clone has no agents until a session starts or `task install` runs.
- Rendered files are not in review; a renderer change is reviewed only as code.

### Keep writing Claude Code's files and let other harnesses read them

OpenCode reads `.claude/skills/` for compatibility (`skills.mdx` § Discovery, read 2026-12-05).

**Advantages**

- No new format; nothing changes for Claude Code.

**Disadvantages**

- OpenCode does not read `.claude/agents/` (`guideline:harness-support` note 7), and Claude Code's `tools` and model names mean nothing to it, so the battery's reviewers would be missing there.
- Each further harness depends on another's shapes, so the kernel would depend on Claude Code in exactly the way it means not to.

### Write every harness's files from `write-reviewers` and commit them

**Advantages**

- Every file is reviewable and present in a fresh clone.

**Disadvantages**

- A repository carries one copy per harness, whether used or not, and each kernel update rewrites them all.
- Engine-authored agents would need the same per-harness writer, and a person's model map would be committed for everyone.

### A shared format another project defines (the Agent Skills spec)

**Advantages**

- Skills written once for many tools (code.claude.com/docs/en/skills § Using skill frontmatter outside Claude Code, read 2026-12-05).

**Disadvantages**

- It covers skills only, not agents, their tools or their models; the kernel's skill fields are already within it.

## Consequences

- `.agent-definitions/` holds the kernel's reviewers and skill; `.claude/agents/guard-*.md` and `.claude/skills/review-battery/` are no longer committed, and are git-ignored with their OpenCode counterparts, in the kernel and in the scaffold's `.gitignore`.
- An engine moving its kernel pin past this Decision runs `task review -- write-reviewers`, removes its committed `.claude/agents/guard-*.md` and `.claude/skills/review-battery/`, and adds the scaffold's ignore lines; until then the install replaces those files, since they carry `write-reviewers`' mark.
- `guardrail:explain-back` § Findings and the reviewer template say "the shell" rather than Claude Code's tool name.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
