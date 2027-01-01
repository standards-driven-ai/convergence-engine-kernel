---
decision_uuid: d517ab6a-f9d0-4432-97b9-66f1ae3e966a
decision_slug: 2026-12-06-the-consideration-process-is-a-kernel-procedure-and-models-are-pinned-by-discipline-and-grade
title: "The consideration process is a kernel procedure, and models are pinned by discipline and capability grade"
record_schema_version: 1
scope: repository
decided_on: 2026-12-06
concerns: [session-conduct, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_paths: [procedures/consideration.yaml, configuration-defaults/harness.yaml, .kernel-agent-definitions/agents]
related_records:
  - {record_kind: decision, record_uuid: 07fe331f-ee4b-4675-9537-a35bb80221bc, record_title: "A procedure declares its steps, and a run records each one"}
  - {record_kind: decision, record_uuid: ae648dca-9fbb-4bd2-ab13-c010e0ced55e, record_title: "Agents and skills are defined once and rendered for each harness"}
---

# The consideration process is a kernel procedure, and models are pinned by discipline and capability grade

## Challenge Statement

When anyone asked for something to be considered, sessions ran a fixed process (research, critic, response, joint) whose rules no kernel record held, so each session rebuilt it from memory and dropped rules added one ruling at a time, and no engine could run it through the kernel it pins. The rules named models, but Fable is offered only by Anthropic and not on every plan, and OpenCode sessions may have no Anthropic model at all. Models were pinned only for guardrail reviewers; every other agent ran on whatever a session or an alias resolved to. A first answer named three model classes (top, standard, light), one list of models each per harness. It could not pin Haiku and Sonnet apart, could not say that one group's standard for coding is Sonnet and another's Opus, and offered one model per class where plans, providers and people's mixes of models differ.

## Decision

- The consideration process is the kernel procedure `procedure:consideration`, run by every engine through the kernel it pins; its steps, roles and standing rules are `guideline:consideration`.
- Models are pinned by discipline and capability grade, with `standard` a per-discipline tag naming a grade, several models allowed per grade with the lead choosing among them, and the kernel shipping defaults; the grades, pins, fallback and rendering are `guideline:model-pinning`.
- A grade with nothing available falls to a more capable grade first, then to a less capable one; the group may reverse the direction in its configuration.
- The critic takes the top grade. Guardrail reviewers on OpenCode run on Kimi K3.1 Pro, except the second blind reader, on GLM-5.4, so the two blind readers run on different models there as in Claude Code.
- The kernel ships the consideration's agent definitions, and `engine-harness install` renders them in every repository that pins the kernel.

## Rationale

Two aims decide this: every session and every engine runs the same consideration, and each role in it runs on a model chosen on purpose, wherever the session runs and whatever its plan offers. A model chosen on purpose is part of convergence: two runs of one role on different, unchosen models do not behave alike.

A declared procedure in the kernel gives every session the same steps, reaches every engine when it moves its pin without copies to keep the same, and lets the stop guard hold a session to the steps it has not closed. Naming grades in the procedure, not models, keeps it unchanged when a model changes or a harness offers other models; only the pins change.

Grades had to describe capability and nothing else. Whether a model is "standard" depends on the work and on who is asking: some people treat Sonnet as standard for coding and others Opus, and if Sonnet is standard, Opus is not light, though it may not be top either. A label that mixes capability with expectation cannot hold both views. So four grades describe capability alone, letting Haiku-, Sonnet-, Opus- and Fable-level models be pinned apart; a pin to the lowest grade names a model a person chose, where "light" alone would mean whatever happened to resolve, which does not drive convergent behaviour. `standard` becomes a tag on a grade, per discipline, so each group shifts its own standard without renaming a grade, and the kernel ships defaults so nobody has to configure anything to start.

No single model per grade works across every subscription, every API user and every preference: people mix models, open-source models among them, from several providers at once. Several models per grade, with the lead choosing among them, fits that; the choice is recorded with the frame so a result is read against the model that made it.

Fable is offered only by Anthropic and not on every plan (TODO(verify)), so a grade with nothing available falls to another, Fable to Opus, and OpenCode has its own pins, Kimi K3.1 Pro among them. Falling to a more capable grade first keeps a role from running on a weaker model than its work was graded for while a stronger one is offered; a group that would rather spend less on a fallback than keep that floor reverses the direction, which is why the direction is the group's setting and not fixed. Recording each fallback keeps a result made on Opus from being read as Fable's. Claude Code's documentation, as searched for `guideline:model-pinning`, describes no way to read which models a plan offers before a request (TODO(verify)), so availability stays configured by the person, in a file that is not committed because it differs per person. Rendering through agent definitions keeps one mechanism for every pinned agent: in Claude Code a subagent runs on a pinned version only through its agent definition (TODO(verify)).

The critic takes the top grade, the same as the lead whose research it criticizes. Reviewers on OpenCode run on Kimi K3.1 Pro until more models are tested there; the second blind reader runs on GLM-5.4, because two readers on one model share its blind spots, which is what the explain-back guardrail exists to avoid.

**When to revisit:** when a harness reports which models a plan offers; when a harness is added, which is when its grades are pinned; when either OpenCode reviewer model is graded against the others.

## Options Considered

### Capability grades per discipline, standard as a tag, several models per grade (chosen)

**Advantages**

- Haiku-, Sonnet-, Opus- and Fable-level models are pinned apart, so a person who wants Haiku pins Haiku rather than whatever "light" resolves to.
- Each group says what is standard for each discipline, without renaming a grade or disputing another group's view.
- Several models per grade fit people who use different plans, providers and mixes of models, including open-source ones, and the lead picks the one that fits the work.
- A plan without Fable, or a harness without Anthropic models, still runs every role, with each fallback recorded, falling to a stronger model first unless the group chooses otherwise.
- One mechanism pins reviewers, consideration roles and general agents, and the kernel ships defaults so nothing must be configured to start.

**Disadvantages**

- More configuration to read than three classes.
- A lead choosing among several models adds a choice to record.

### Fallback to a less capable grade first, fixed

**Advantages**

- A fallback never costs more than the grade asked for.

**Disadvantages**

- A role graded for demanding work runs on a weaker model while a stronger one is offered, so its result may fall below what the work was graded to need.
- A group that would rather pay for the stronger model cannot say so.

### Fallback to a more capable grade first, fixed

**Advantages**

- A role never runs below the capability its work was graded for while a stronger model is offered.

**Disadvantages**

- A group that would rather spend less on a fallback cannot say so.

### Three model classes, one list each per harness

**Advantages**

- Small, and already built.

**Disadvantages**

- Cannot pin Haiku and Sonnet apart, so a pin to the lowest class does not name a chosen model.
- Fixes one meaning of standard for everyone, where groups disagree on what is standard for the same work.
- One list per class cannot serve every plan, provider and preference.

### Model names in the procedure

**Advantages**

- Nothing to resolve.

**Disadvantages**

- Fails on a plan without Fable and in OpenCode, and every model change edits the procedure.

### Detect availability by trying the top model first

**Advantages**

- Nothing for a person to configure.

**Disadvantages**

- Each session pays a failed delegation, and a failure for another cause would be read as a missing model.

### Keep the consideration in the steward's backlog and memory

**Advantages**

- Nothing to build.

**Disadvantages**

- Each session rebuilds the process from memory and drops rules added since, and engines, which run it before asking for a proposal to be ratified, have no shared copy to run.

## Consequences

- The model-classes registry and `model-classes.yaml` give way to `registry:capability-grades` and the grades' models (`harness.model_grades`); agent definitions name `model_grade` instead of `model_class`, and the harness settings set `harness.model_grades` and `harness.standard_grade`.
- The consideration's agent definitions move to the kernel's `.kernel-agent-definitions/`, which the wheel carries.
- The review settings gain `review.agent_models.by_harness` and `review.agent_models.by_agent_in_harness`, which the kernel's defaults set for OpenCode.
- The group's settings gain `harness.grade_fallback_order`, `more-capable-first` by default.
- Both OpenCode reviewer names, `zhipuai/glm-5.4` and `moonshotai/kimi-k3.1-pro`, are in the catalog OpenCode reads; neither has been run by a session (`guideline:model-pinning` § Guardrail Reviewers, which cites the catalog).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
