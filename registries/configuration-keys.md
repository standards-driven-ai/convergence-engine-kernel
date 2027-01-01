---
registry_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074
registry_slug: configuration-keys
title: "Configuration Keys"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 99cc99cc-3e2c-457a-9858-ac3c3facb11a, record_title: "Every configuration key carries a description in its registry"}
  - {record_kind: guideline, record_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, record_title: "Configuration"}
---

# Configuration Keys

Every setting the kernel reads, by section, each under a heading of its own: a description a reader without context can act on, then, for a setting, the facts the configuration resolver reads, in one fenced YAML block (`pattern:configuration-directory` § A key's facts), so `engine-config list --descriptions` and `engine-config describe` can show both beside the key (`guideline:configuration`; why: `decision:2026-12-06-every-configuration-key-carries-a-description`). A setting is named `{section}.{key}` and set in `.engine-configuration/{layer directory}/{section}.yaml`. A key headed `parent.child` sits inside `parent`'s mapping and carries no facts of its own; a parent with such keys takes only those, and a parent without them takes the keys its own description names. A setting's default is the kernel's own value, in `configuration-defaults/`, which `engine-config describe {section}.{key}` prints beside its facts (`guideline:configuration` § Layers); the description says what an unset key means where the kernel sets none.

The last two sections name files that are not settings, so their keys carry no facts: a repository's selection of standard modules, and this machine's list of workspaces.

## review

How the review battery runs (`guideline:review-battery`). After changing one, run `task review -- write-reviewers`.

### `base`

The branch this repository's pull requests merge into. The review battery compares a change against it, read as committed on the default branch, never as the change states it. Values: A branch name.

```yaml
set_in: [engine]
governing: true
```

### `generated_files`

Files a tool writes, such as a lock file or the reviewer files. They are left out of every reviewer's diff. Values: List of globs.

```yaml
set_in: [engine]
governing: true
```

### `surfaces`

Named groups of the repository's paths. A guardrail runs only when a changed path is on one of its surfaces. Values: Mapping of a surface name to a list of globs.

```yaml
set_in: [engine]
governing: true
```

### `guardrails`

The guardrails this repository selects, each with the surfaces it applies to. Values: Mapping of a guardrail slug to a list of surface names.

```yaml
set_in: [engine]
governing: true
```

### `agent_models`

Which model each reviewer runs on. Values: Mapping.

```yaml
set_in: [engine]
governing: true
```

### `agent_models.default`

The model every reviewer runs on unless named under `by_agent`. Always a full ID, never an alias, since an alias silently changes when a new model is released. Values: A full model ID. Required.

### `agent_models.by_harness`

The model every reviewer runs on in that harness, such as OpenCode where no Anthropic provider is configured, so the kernel's default model is not offered. A reviewer named for that harness under `by_agent_in_harness` runs on its own. Values: Mapping of a harness to its own model name.

### `agent_models.by_agent_in_harness`

A reviewer's own model in one harness, over that harness's `by_harness` model. The two readers of a blind-reading guardrail must run on different models in every harness, so on OpenCode one reader is named here. Values: Mapping of a harness to a mapping of a reviewer's name to the harness's own model name.

### `agent_models.by_agent`

A reviewer's own model. The two readers of a blind-reading guardrail each need a different model. Values: Mapping of a reviewer's name to a full model ID.

### `forbidden_strings`

Strings no change may add, everywhere or only under the given globs. Each layer adds its entries to those beneath it and removes none. Only strings safe to publish go in `engine-managed/`; a private one goes in the git-ignored `local/review.yaml`, read from the main checkout, with a worktree's own file adding to it. Values: List of strings, or `{text, paths}`.

```yaml
set_in: [engine, local]
combines: adds
governing: true
```

### `engine_guardrails`

Where this engine's own hybrid guardrails are, so the review battery runs them beside the kernel's. The code is read from the repository's files, never installed. Values: Mapping. When not set: only the kernel's hybrid guardrails run.

```yaml
set_in: [engine]
governing: true
```

### `engine_guardrails.python_path`

The directory the guardrails' package is imported from; the scaffold's is `guardrails`. Values: A directory inside the repository. Required with `engine_guardrails`.

### `engine_guardrails.entry_point`

The function that returns the engine's hybrid guardrails, keyed by slug. A slug the kernel's own guardrails already use stops the run. Values: `package.module:function`. Required with `engine_guardrails`.

### `closed_questions`

The closed-question service the hybrid guardrails ask. Without it, every guardrail runs as its own agent. Values: Mapping.

```yaml
set_in: [engine]
```

### `closed_questions.model`

The service's model. Its prefix chooses the client that calls it. Values: A model ID. Required when `closed_questions` is set.

### `closed_questions.input_price_per_million_tokens`

The price of a million input tokens, used to estimate what a run costs. Values: A decimal, quoted. Required when `closed_questions` is set.

### `closed_questions.confidence`

How sure an answer must be to stand. Below it, the item goes to the guardrail's own agent. `by_guardrail` sets a guardrail's own threshold. Values: Mapping of `default` and `by_guardrail`. When not set: `default` 0.8.

### `closed_questions.maximum_questions_per_request`

The most questions sent in one request. Values: A positive whole number. When not set: 48.

### `closed_questions.maximum_parallel_requests`

The most requests in flight at once. Values: A positive whole number. When not set: 8.

### `closed_questions.reask_with_options_reversed`

Whether an uncertain choice is asked again with its options in reverse order, and the two answers averaged. Values: `true` or `false`. When not set: `false`.

### `default_mode`

The battery mode a run uses when none is given.

```yaml
set_in: [group, preset, repository]
values_from: battery-modes
```

### `change_signer`

Who must sign a Change before it merges: `person`, a member; `none`, nobody, so every guardrail marked `unsigned_changes_only` gates the Change and its pass is recorded on the Change record (`guardrail_passed`) in place of a signature. It cascades: a folder's `.engine-configuration/group-managed/review.yaml` sets it for that subtree, over the value above it, and a Change needs a signature only for the files whose setting requires one.

```yaml
set_in: [preset, repository, folder]
values: [none, person]
cascades: true
governing: true
strictest_last: [none, person]
```

## lint

What `engine-lint` checks, and where.

### `governed_dirs`

The directories whose Markdown files are records. Every Markdown file in them must be a record kind the kernel knows in that place. Values: List of directory paths.

```yaml
set_in: [engine]
```

### `index_registries`

Each index registry and the kind it lists. Lint checks that the index lists exactly the records of that kind in its directory. Values: Mapping of a registry path to a record kind.

```yaml
set_in: [engine]
```

### `engine_identity_file`

The engine's identity file, normally `engine.yaml`, checked against the engine identity fields. Values: A path. When not set: for a repository that is not an engine.

```yaml
set_in: [engine]
```

### `forbidden_terms`

Words that must not appear in any scanned file, each with what to say instead. Values: List of `{term, say_instead}`.

```yaml
set_in: [engine]
combines: adds
```

### `scanned_suffixes`

Which files lint reads for forbidden terms, secrets, links and citations, by their suffix. Values: List of file suffixes.

```yaml
set_in: [engine]
```

### `excluded_dirs`

Directories lint never enters, wherever they sit, such as `.git` and `.venv`. Values: List of directory names.

```yaml
set_in: [engine]
```

### `forbidden_term_exempt_files`

Files exempt from the forbidden-term check, beyond the lint configuration itself, which always is. Values: List of paths.

```yaml
set_in: [engine]
```

### `prose_citation_exempt_dirs`

Directories whose Markdown is not checked for broken links and unresolved citations, such as evidence kept word for word. Values: List of directory paths.

```yaml
set_in: [engine]
```

### `pending_citations`

Records cited before they exist. Each is listed only until its record is created, and lint says when to remove it. Values: List of `kind:slug`.

```yaml
set_in: [engine]
```

### `members_and_grants_workspace_uuid`

In a workspace only, never an official repository: the workspace whose members and grants this workspace's marks rely on. Lint reads its default branch through this machine's workspace directory (`guideline:members-and-grants` § Where Members and Grants Are Read). Values: A workspace's version 4 UUID. When not set: this repository holds its own members and grants.

```yaml
set_in: [engine]
```

### `workspace_identity_file`

The workspace's identity file, normally `workspace.yaml`, checked against the workspace identity fields. Values: A path. When not set: for a repository that is not a workspace.

```yaml
set_in: [engine]
```

### `content_exempt_paths`

Files and directories whose Markdown is not content, such as test fixtures, or is waiting for its record kind; each listed with its reason. Lint does not flag their Markdown as content outside the record kinds. Values: List of paths.

```yaml
set_in: [engine]
```

### `extensions`

The check providers, from selected standard modules or standard modules this repository holds, that lint runs here. A provider not listed never runs; a listed provider that none offers, or one offered twice, stops lint. Values: List of check provider slugs.

```yaml
set_in: [engine]
```

### `decisions_require_principles`

Whether every Decision must name the principles that ground it (`DECISION_PRINCIPLES` fails on one that does not). Set where principles exist, such as a standards repository or an engine; elsewhere a notice counts the Decisions without them.

```yaml
set_in: [engine]
values: [false, true]
```

### `module_placement_root`

Where the repository's classified standard modules sit. When set, lint checks each held standard module's classification values against `registries/domains.md` and the sub-classification registries it names, and that the standard module's directory follows them (`MODULE_CLASSIFICATION`). Values: A directory, relative to the root.

```yaml
set_in: [engine]
```

### `checks`

How severe each lint check is in this repository. A `warning` is reported without failing the run unless `--strict`; a `notice` is reported and never fails; `off` hides the check. Values: Mapping of a check ID to `blocking`, `warning`, `notice` or `off`. A check it does not name: `blocking`, except `GRANT_MISSING`, which warns, and the notices (`GRANT_UNRESOLVED`, `MODULE_DEPTH`, `DECISION_PRINCIPLES`, `TENSION_UNDECLARED`, `PRINCIPLE_ENDED`).

```yaml
set_in: [engine]
```

## stop-guard

### `conditions`

The conditions this repository adds to the kernel's, asked in order after them before a session may stop. Each names a slug and the function that returns what the session still owes, as `package.module:function`. Values: List of `{condition_slug, callable}`.

```yaml
set_in: [engine]
```

## harness

Which model each capability grade runs on in each harness (`guideline:model-pinning`). The kernel's defaults are `configuration-defaults/harness.yaml`; a repository replaces any list or standard grade under the same keys.

### `model_grades`

Which models hold each capability grade (`registry:capability-grades`) for a kind of work in a harness, most preferred first. A list given here replaces the kernel's default for that discipline, harness and grade. Values: Mapping of a discipline (or `default`) to a harness to a capability grade to a list of models.

```yaml
set_in: [engine]
```

### `standard_grade`

Which capability grade counts as standard for that kind of work here. A role that asks for `standard` gets the models of this grade. Values: Mapping of a discipline (or `default`) to a capability grade.

```yaml
set_in: [engine]
```

### `models`

The name a harness uses for a model, for example a local model in OpenCode. A model a harness has no name for stops the install with an error. Values: Mapping of a harness to a mapping of the kernel's model ID to the harness's name for it.

```yaml
set_in: [engine]
```

### `unavailable_models`

Models one person's plan or provider cannot run. A grade whose models are all unavailable falls to another grade, in the order `harness.grade_fallback_order` sets. Values: Mapping of a harness to a list of model names.

```yaml
set_in: [local]
```

### `grade_fallback_order`

Where an agent runs when no model of the capability grade it asks for is available, in the group's harnesses. `more-capable-first`: on the next more capable grade, then each above it, and only then on less capable grades, so work never runs on a weaker model while a stronger one is offered. `less-capable-first`: on the next less capable grade first, then each below it, then the more capable ones, which spends less. `engine-harness install` reads it and names every fallback it makes (ruled by `decision:2026-12-06-the-consideration-process-is-a-kernel-procedure-and-models-are-pinned-by-discipline-and-grade`).

```yaml
set_in: [module, group-preset, group]
values: [more-capable-first, less-capable-first]
renamed_from: [advanced.grade_fallback_order]
```

## repository

The owners' choices for one repository, in its root `group-managed/repository.yaml`: in a workspace the group's, in an official repository its maintainers'.

### `personal_data_permitted`

Whether this repository may hold personal data, such as a member cited by name beside their `member_uuid`. The kernel, an engine and the standards repository never do; a group's own workspace may. Off, every member is cited by `member_uuid` alone, whatever they chose (`records.decision_citation`).

```yaml
set_in: [repository]
values: [false, true]
governing: true
strictest_last: [true, false]
renamed_from: [lint.personal_data_permitted]
```

### `grants_required_from_on`

In a workspace only: from this day, every mark names the grant it was signed under. A mark dated earlier may name none; a later one that names none is reported as `GRANT_MISSING`. Values: A date. When not set: a mark may always name no grant.

```yaml
set_in: [repository]
renamed_from: [lint.grants_required_from_on]
```

### `grant_expiry_required`

Whether every grant in this repository, except a root, must say when it ends (`expires_on`). Off, a grant holds until it is superseded or retired or its holder leaves.

```yaml
set_in: [repository]
values: [false, true]
renamed_from: [lint.grant_expiry_required]
```

### `signing_trial`

A period during which guardrails marked `unsigned_changes_only` also run beside each Change a member signs. Their findings are recorded and never block. Values: Mapping.

```yaml
set_in: [repository]
renamed_from: [review.signing_trial]
```

### `signing_trial.started_on`

The trial's first day, included. Values: A date. Required in a trial.

### `signing_trial.ends_on`

The trial's last day, included. Moving it earlier ends the trial early. Values: A date. Required in a trial.

### `workspace_content_permitted`

In a workspace only: whether its content may be sent to the closed-question service (`review.closed_questions`). Turned on only as `{value: true, enabled_by: mark}`, the mark of a member whose grant holds `permit-workspace-content`; without it, a workspace's questions are never sent.

```yaml
set_in: [repository]
values: [false, true]
governing: true
strictest_last: [true, false]
capability: permit-workspace-content
renamed_from: [review.closed_questions.workspace_content_permitted_by]
```

## records

### `decision_citation`

How a member is cited in a Decision's Authors and Contributors: by `member_uuid` alone, or by name beside it. A repository that holds no personal data (`repository.personal_data_permitted` off) always cites by `member_uuid` alone. It cascades: a folder sets it for its own subtree, over each member's choice; a section that will be published sets `member-uuid-only` (ruled by `decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave`).

```yaml
set_in: [module, group-preset, group, member, preset, repository, folder]
values: [member-uuid-only, name-and-member-uuid]
cascades: true
member_values: when-group-allows
follows_member: true
tier: other
renamed_from: [other.decision_citation]
```

## measurement

One switch for each measure that costs tokens or time, each off until it is turned on (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in` and `decision:2026-12-19-a-members-own-value-counts-by-the-keys-class`). Who turns one on, for whom: `guideline:configuration` § Permissions, 3 and § Configuration in an Official Repository, 2.

### `battery_costs`

Whether a review battery's run reports what it cost, read from the harness's transcripts by `engine-review report-costs`. Off, the run log carries no `cost` block.

```yaml
set_in: [group, member, repository, local]
values: [false, true]
member_values: turn-on-only
local_counts_only_in_official_repositories: true
renamed_from: [advanced.measurement.battery_costs]
```

### `intake_attestations`

Whether the measure `intake-attestations` (`registry:measures`) is taken: on, it records each session's intake attestation and whether a guardrail had to prompt it. Off, `engine-measure` neither records nor reports it.

```yaml
set_in: [group, member, repository, local]
values: [false, true]
member_values: turn-on-only
local_counts_only_in_official_repositories: true
renamed_from: [advanced.measurement.intake_attestations]
```

### `requests_and_outcomes`

Whether the measure `requests-and-outcomes` (`registry:measures`) is taken: on, it records each request a session receives and what became of it. Off, `engine-measure` neither records nor reports it.

```yaml
set_in: [group, member, repository, local]
values: [false, true]
member_values: turn-on-only
local_counts_only_in_official_repositories: true
renamed_from: [advanced.measurement.requests_and_outcomes]
```

### `questions_standards_answered`

Whether the measure `questions-standards-answered` (`registry:measures`) is taken: on, it records each question asked of a person that a standard already answered, naming the standard. Off, `engine-measure` neither records nor reports it.

```yaml
set_in: [group, member, repository, local]
values: [false, true]
member_values: turn-on-only
local_counts_only_in_official_repositories: true
renamed_from: [advanced.measurement.questions_standards_answered]
```

### `decisions_sent_for_ratification`

Whether the measure `decisions-sent-for-ratification` (`registry:measures`) is taken: on, it reports new Decisions over time from the records themselves; records nothing. Off, `engine-measure` neither records nor reports it.

```yaml
set_in: [group, member, repository, local]
values: [false, true]
member_values: turn-on-only
local_counts_only_in_official_repositories: true
renamed_from: [advanced.measurement.decisions_sent_for_ratification]
```

### `review_send_backs`

Whether the measure `review-send-backs` (`registry:measures`) is taken: on, it reports what review sent back from the run logs; records nothing. Off, `engine-measure` neither records nor reports it.

```yaml
set_in: [group, member, repository, local]
values: [false, true]
member_values: turn-on-only
local_counts_only_in_official_repositories: true
renamed_from: [advanced.measurement.review_send_backs]
```

### `blind_reader_agreement`

Whether the measure `blind-reader-agreement` (`registry:measures`) is taken: on, it records whether the two blind readers agreed each time they are compared. Off, `engine-measure` neither records nor reports it.

```yaml
set_in: [group, member, repository, local]
values: [false, true]
member_values: turn-on-only
local_counts_only_in_official_repositories: true
renamed_from: [advanced.measurement.blind_reader_agreement]
```

### `unused_standards`

Whether the measure `unused-standards` (`registry:measures`) is taken: on, it reports standards nobody loaded or cited, from the call logs; records nothing. Off, `engine-measure` neither records nor reports it.

```yaml
set_in: [group, member, repository, local]
values: [false, true]
member_values: turn-on-only
local_counts_only_in_official_repositories: true
renamed_from: [advanced.measurement.unused_standards]
```

## initialization

The choices `engine-config setup` asks when the group starts; every other setting keeps its default until someone sets it.

### `ratification`

How the member ratifies a record. `read-the-record`: a session shows the member the record and the member ratifies it after reading it. `state-to-an-agent`: the member may state the ruling to an agent, and the statement counts as the ratification; the mark records its time as `stated_at`, never the words (`guideline:members-and-grants` § Ratifying a Record) (ruled by `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`).

```yaml
set_in: [group, member]
values: [read-the-record, state-to-an-agent]
member_values: always
tier: set-at-initialization
renamed_from: [set_at_initialization.ratification]
```

### `posture`

The group's posture, chosen once when it initializes; it sets many defaults, recorded in that Decision's table. `permissive`: every member holds the steward's request-prioritization, urgent-marking and stall-lifting capabilities, by a grant setup writes to each, and setup offers each new member a role holding them. `restrictive`: the group's ratifier holds them, bundled with `standards-maintainer`, and a member holds only what is granted (ruled by `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`).

```yaml
set_in: [group]
values: [permissive, restrictive]
tier: set-at-initialization
renamed_from: [set_at_initialization.posture]
```

## local

This checkout's own settings, in the git-ignored `.engine-configuration/local/`; never committed.

### `workspace_directory`

The file listing the workspaces this machine can reach (`workspaces.yaml` below). `machine.yaml`, this machine's own settings, sits beside it. Values: A path; `~` is the home directory.

```yaml
set_in: [local]
```

### `offers_postponed_until`

The offers a member asked to hear again later, each with the day it is made again: `remind-later` on an offer sets it, seven days on (`guideline:configuration` § Measurement Settings). Values: A mapping from a setting's name to a date (`YYYY-MM-DD`).

```yaml
set_in: [local]
```

## machine

This machine's own settings, in `machine.yaml` beside the workspace directory (`local.workspace_directory`) and never in a repository, written by `engine-config machine` (`guideline:configuration` § This Machine's Settings).

### `group_workspace_uuid`

The group workspace this machine acts for, by its `workspace_uuid`, found through `workspaces.yaml`. Engines and the steward find the group they act for through it (`guideline:configuration` § This Machine's Settings). Set it with `engine-config machine set-group-workspace`. Values: A workspace's version 4 UUID. When not set: a repository that is not a workspace takes the registry's defaults, and a tool that needs the group refuses, naming the command to run.

```yaml
set_in: [machine]
```

### `host_uuid`

This machine's identifier, random so it says nothing about the machine or its owner, for records an engine writes that name the host that wrote them. Minted once by `engine-config machine mint-host-uuid`, or by `set-group-workspace` when there is none, and never changed. Values: A version 4 UUID. When not set: none is minted yet.

```yaml
set_in: [machine]
```

## selected-modules.yaml

The standard modules a repository selects, at its root or in a project (`artifact-types/registry.md` § Standard Module Selection and Lock). `engine-module` writes it; its reader refuses any other key, naming the migrate command.

### `sources`

Where standard modules are fetched from: each source's slug and its repository URL (`https://`, `ssh://`, `user@host:path` or `file:///`). A project may name the root's sources instead. Values: List of `{source_slug, url}`. Required.

### `modules`

The standard modules selected here, each pinned by its own release tag (`{module_slug}-{MAJOR.MINOR.PATCH}`) or a full commit, never a branch. Values: List of `{module_slug, module_uuid, source_slug, rev}`. Required.

### `bundles`

Published selections whose standard modules join this one, each pinned by a tag or a full commit. Values: List of `{bundle_slug, bundle_uuid, source_slug, rev}`.

### `facet_instances`

The facet instances in force here beside those the standard modules in force assert (`artifact-types/registry.md` § Facets and Conditional Parts). A project adds to the root's. Values: List of `{facet_instance_slug}`.

### `without`

Standard modules left out: a bundle's member, or, in a project, a standard module the root selects. Values: List of `{module_uuid, module_slug}`.

### `engines`

The engines that work here and the slots each requires, written by `engine-module defaults`; the slot rules check them. Values: List of `{engine_slug, engine_uuid, required_slots}`.

## workspaces.yaml

This machine's workspace directory: the file `local.workspace_directory` names, by default `~/.config/convergence-engine/workspaces.yaml`, never in a repository (`guideline:members-and-grants` § Where Members and Grants Are Read). `engine-config machine set-group-workspace`, given a checkout, adds an entry.

### `workspaces`

Each workspace this machine can reach: its `workspace_uuid` and the absolute path of its checkout. A workspace is found only when its checkout's `workspace.yaml` names the same UUID on its default branch. Values: List of `{workspace_uuid, path}`. When not set: this machine knows no workspace.
