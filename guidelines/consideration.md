---
guideline_uuid: 6762184e-f919-4d75-93be-675d8ab99b40
guideline_slug: consideration
title: "Consideration"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: d517ab6a-f9d0-4432-97b9-66f1ae3e966a, document_title: "The consideration process is a kernel procedure, and models are pinned by discipline and capability grade"}
  - {document_kind: decision, document_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, document_title: "An experiment's subjects receive only what the experiment gives them"}
---

# Consideration

How a session considers or evaluates anything: the kernel procedure `procedure:consideration` (`procedures/consideration.yaml`), its roles, and the rules every run keeps. Every engine runs it, through the kernel it pins, and runs it before asking for a proposal to be ratified. The steward owns it. Which model each role runs on: `guideline:model-pinning`.

## When It Runs

When anyone asks for something to be considered or evaluated; the word "consider" is not required. Start a run with `uv run --frozen engine-procedure start consideration --session-id "$CLAUDE_CODE_SESSION_ID"` (in OpenCode, `"$OPENCODE_SESSION_ID"`), and record each step as it closes.

## The Steps

In the procedure's order:

1. `state-variant`: say which variant runs. The default is one researcher and one critic; the requester may extend it in the moment with several critics from named angles, or several researchers branching with independent proposals from the start.
2. `assign-models`: the lead runs `uv run --frozen engine-harness models` (with `--discipline` when the work belongs to one) and records what it prints in the working papers. When any grade fell back, record the step `completed-on-fallback-model`.
3. `scope-scale-testing`: testing at scale is a default part of a relevant consideration when the project's posture is `long-term`, and then becomes one of the experiments; otherwise skip it as `experimental-posture` or `no-scale-dimension`.
4. `research`, once per researcher: research in depth (options, advantages, disadvantages, costs and a comparative analysis, `write-research`). The lead frames each experiment before it starts (`frame`: the hypothesis, the procedure, the measures, the result format, and the runner's grade and model); a runner runs it (`run`) and reports back to the lead (`report-back`). Heavy, model- or token-intensive runs go to runners; the lead may run one itself when it only starts scripts.
5. `critique`, once per critic: a critic separate from the researchers criticizes the research and its evidence (`criticize`). It is told to continue until finished and is never stopped early by a token budget.
6. `respond`: the original researcher responds.
7. `joint`: researcher and critic work together, without arguing their own positions, grounded in current circumstances and goals (and the site's vision where relevant), to propose what is optimal now.
8. `harvest-options`: the options and arguments of the back-and-forth become the options of the Decision records the consideration informs, harvested from the transcript where not already captured; skip it as `no-decision-informed` when it informs none.
9. `final-report`: one report, the joint report, naming the differences that persist and the ideas overturned, ending with the decisions the requester must make, each with its options, their advantages and disadvantages, and a recommendation, so the requester's reasons can be written into the options and Rationale of the Decision that records the ruling; and an implementation plan sized for doing now. The requester reads only this; the individual turns are shown on request.

## Roles and Grades

A role names a capability grade (`registry:capability-grades`) or `standard`, never a model, and runs through its agent definition. The kernel ships these definitions, and `engine-harness install` renders them in every repository that pins it.

| Role | Grade | Agent definition |
| --- | --- | --- |
| Lead: researches, frames every experiment, responds, writes the joint report | `frontier` | `agent-definition:consideration-lead` |
| Critic | `frontier` | `agent-definition:consideration-critic` |
| Runner | `standard` for the work's discipline | `agent-definition:consideration-runner` |
| Runner on a named grade | `frontier`, `advanced`, `proficient` or `light` | `consideration-runner-{grade}` |
| Subject: the model an experiment measures | named by the frame | `agent-definition:experiment-subject` |

- A runner runs on `standard` by default; on a lower grade only when the lead is confident it can do the work; on a higher one when it is expected to produce clearly better results. The lead records each runner's grade and model in the frame, with the reason whenever the grade is not `standard`.
- A grade may offer several models. The runner's own definition runs on the first; the lead chooses another by starting `{definition}-{model}` (`consideration-runner-light-claude-haiku-5-5`, say), rendered for each further model the grade offers, and records the choice in the frame.
- A lead starts runners and critics by their agent definitions, never by a model alias.
- A subject is started by `agent-definition:experiment-subject`, with the model the frame names (in a Claude Code workflow, named as the agent's type: `guideline:harness-support` note 14), so the experiment's prompt is the only instruction it receives: the definition names no model, starts it without the `CLAUDE.md` files where the harness allows (`guideline:harness-support` § Agent and Skill Definitions), and the stop guard neither instructs nor holds it (`guideline:stop-guard` § Subagents). Why: `decision:2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them`.
- The frame states what still reaches its subjects from outside it (`guideline:harness-support` notes 20 and 21). Where the experiment allows, its subjects run outside the harness's agent machinery instead, headless in safe mode from a throwaway directory, which leaves them less still (secondhand, from the Decision below; TODO(verify)). Why: `decision:2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them`.

## Standing Rules

- **Working papers** (the brief, the frames, the results and every turn) go to a workspace, never only to a scratchpad, and are removed once their value is captured in the Decision they weigh on. A background process may clear finalized papers after a configurable time, 30 days by default.
- **Under a usage limit**, considerations run one after another, and each lead caps its parallel runners.
- **No session approves a permission prompt** in any session the consideration starts or runs. A prompt that blocks a runner is reported to the lead, and the step it blocked is skipped as `blocked-by-permission-prompt`.
- **A withdrawn request.** A step closed because the requester withdrew or narrowed the request is skipped as `requester-withdrew`, only on the requester's own words.
