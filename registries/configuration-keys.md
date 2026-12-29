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

Every setting the kernel reads, by section, with the values it takes, its default and a description a reader without context can act on, so `engine-config list --descriptions` and `engine-config describe` can show it beside the key (`guideline:configuration`; why: `decision:2026-12-06-every-configuration-key-carries-a-description`). A setting is named `{section}.{key}` and set in `.engine-settings/{layer directory}/{section}.yaml`. A key written `parent.child` sits inside `parent`'s mapping; a parent with such rows takes only the keys listed for it, and a parent without them takes the keys its own description names. Where each key may be set, whether a member's own value counts, whether it cascades by folder, whether it governs and which grant turns it on are the resolver's facts, in `settings-keys.yaml` at the kernel's root; `engine-config describe {section}.{key}` prints them with this row. The defaults are the kernel's files in `settings-defaults/` (`guideline:configuration` § Layers).

The last two headings name files that are not settings: a repository's selection of standard modules, and this machine's list of workspaces.

## review

How the review battery runs (`guideline:review-battery`). After changing one, run `task review -- write-reviewers`.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `base` | A branch name | Required | The branch this repository's pull requests merge into. The review battery compares a change against it, read as committed on the default branch, never as the change states it |
| `generated_files` | List of globs | Not set | Files a tool writes, such as a lock file or the reviewer files. They are left out of every reviewer's diff |
| `surfaces` | Mapping of a surface name to a list of globs | Required; `all` is built in | Named groups of the repository's paths. A guardrail runs only when a changed path is on one of its surfaces |
| `guardrails` | Mapping of a guardrail slug to a list of surface names | Required | The guardrails this repository selects, each with the surfaces it applies to |
| `agent_models` | Mapping | Required | Which model each reviewer runs on |
| `agent_models.default` | A full model ID | Required | The model every reviewer runs on unless named under `by_agent`. Always a full ID, never an alias, since an alias silently changes when a new model is released |
| `agent_models.by_harness` | Mapping of a harness to its own model name | Not set | The model every reviewer runs on in that harness, such as OpenCode where no Anthropic provider is configured, so the kernel's default model is not offered. A reviewer named for that harness under `by_agent_in_harness` runs on its own |
| `agent_models.by_agent_in_harness` | Mapping of a harness to a mapping of a reviewer's name to the harness's own model name | Not set | A reviewer's own model in one harness, over that harness's `by_harness` model. The two readers of a blind-reading guardrail must run on different models in every harness, so on OpenCode one reader is named here |
| `agent_models.by_agent` | Mapping of a reviewer's name to a full model ID | Not set | A reviewer's own model. The two readers of a blind-reading guardrail each need a different model |
| `forbidden_strings` | List of strings, or `{text, paths}` | Not set | Strings no change may add, everywhere or only under the given globs. Each layer adds its entries to those beneath it and removes none. Only strings safe to publish go in `engine-managed/`; a private one goes in the git-ignored `local/review.yaml`, read from the main checkout, with a worktree's own file adding to it |
| `engine_guardrails` | Mapping | Not set: only the kernel's hybrid guardrails run | Where this engine's own hybrid guardrails are, so the review battery runs them beside the kernel's. The code is read from the repository's files, never installed |
| `engine_guardrails.python_path` | A directory inside the repository | Required with `engine_guardrails` | The directory the guardrails' package is imported from; the scaffold's is `guardrails` |
| `engine_guardrails.entry_point` | `package.module:function` | Required with `engine_guardrails` | The function that returns the engine's hybrid guardrails, keyed by slug. A slug the kernel's own guardrails already use stops the run |
| `closed_questions` | Mapping | Not set | The closed-question service the hybrid guardrails ask. Without it, every guardrail runs as its own agent |
| `closed_questions.model` | A model ID | Required when `closed_questions` is set | The service's model. Its prefix chooses the client that calls it |
| `closed_questions.input_price_per_million_tokens` | A decimal, quoted | Required when `closed_questions` is set | The price of a million input tokens, used to estimate what a run costs |
| `closed_questions.confidence` | Mapping of `default` and `by_guardrail` | `default` 0.8 | How sure an answer must be to stand. Below it, the item goes to the guardrail's own agent. `by_guardrail` sets a guardrail's own threshold |
| `closed_questions.maximum_questions_per_request` | A positive whole number | 48 | The most questions sent in one request |
| `closed_questions.maximum_parallel_requests` | A positive whole number | 8 | The most requests in flight at once |
| `closed_questions.reask_with_options_reversed` | `true` or `false` | `false` | Whether an uncertain choice is asked again with its options in reverse order, and the two answers averaged |
| `default_mode` | `agentic`, `hybrid` or `shadow` (`registry:battery-modes`) | `agentic` | The battery mode a run uses when none is given |
| `change_signer` | `person` or `none` | `person` | Who must sign a Change before it merges: `person`, a member; `none`, nobody, so every guardrail marked `unsigned_changes_only` gates the Change and its pass is recorded on the Change record (`guardrail_passed`) in place of a signature. It cascades: a folder's `.engine-settings/group-managed/review.yaml` sets it for that subtree, over the value above it, and a Change needs a signature only for the files whose setting requires one |

## lint

What `engine-lint` checks, and where.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `governed_dirs` | List of directory paths | Not set | The directories whose Markdown files are records. Every Markdown file in them must be a record kind the kernel knows in that place |
| `index_registries` | Mapping of a registry path to a record kind | Not set | Each index registry and the kind it lists. Lint checks that the index lists exactly the records of that kind in its directory |
| `engine_identity_file` | A path | Not set, for a repository that is not an engine | The engine's identity file, normally `engine.yaml`, checked against the engine identity fields |
| `forbidden_terms` | List of `{term, say_instead}` | Not set | Words that must not appear in any scanned file, each with what to say instead |
| `scanned_suffixes` | List of file suffixes | Not set | Which files lint reads for forbidden terms, secrets, links and citations, by their suffix |
| `excluded_dirs` | List of directory names | Not set | Directories lint never enters, wherever they sit, such as `.git` and `.venv` |
| `forbidden_term_exempt_files` | List of paths | Not set | Files exempt from the forbidden-term check, beyond the lint configuration itself, which always is |
| `prose_citation_exempt_dirs` | List of directory paths | Not set | Directories whose Markdown is not checked for broken links and unresolved citations, such as evidence kept word for word |
| `pending_citations` | List of `kind:slug` | Not set | Records cited before they exist. Each is listed only until its record is created, and lint says when to remove it |
| `members_and_grants_workspace_uuid` | A workspace's version 4 UUID | Not set: this repository holds its own members and grants | In a workspace only, never an official repository: the workspace whose members and grants this workspace's marks rely on. Lint reads its default branch through this machine's workspace directory (`guideline:members-and-grants` § Where Members and Grants Are Read) |
| `workspace_identity_file` | A path | Not set, for a repository that is not a workspace | The workspace's identity file, normally `workspace.yaml`, checked against the workspace identity fields |
| `content_exempt_paths` | List of paths | Not set | Files and directories whose Markdown is not content, such as test fixtures, or is waiting for its record kind; each listed with its reason. Lint does not flag their Markdown as content outside the record kinds |
| `extensions` | List of check provider slugs | Not set | The check providers, from selected standard modules or standard modules this repository holds, that lint runs here. A provider not listed never runs; a listed provider that none offers, or one offered twice, stops lint |
| `decisions_require_principles` | `true` or `false` | `false` | Whether every Decision must name the principles that ground it (`DECISION_PRINCIPLES` fails on one that does not). Set where principles exist, such as a standards repository or an engine; elsewhere a notice counts the Decisions without them |
| `module_placement_root` | A directory, relative to the root | Not set | Where the repository's classified standard modules sit. When set, lint checks each held standard module's classification values against `registries/domains.md` and the sub-classification registries it names, and that the standard module's directory follows them (`MODULE_CLASSIFICATION`) |
| `checks` | Mapping of a check ID to `blocking`, `warning`, `notice` or `off` | Every check `blocking`, except `GRANT_MISSING`, which warns, and the notices (`GRANT_UNRESOLVED`, `MODULE_DEPTH`, `DECISION_PRINCIPLES`, `TENSION_UNDECLARED`, `PRINCIPLE_ENDED`) | How severe each lint check is in this repository. A `warning` is reported without failing the run unless `--strict`; a `notice` is reported and never fails; `off` hides the check |

## stop-guard

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `conditions` | List of `{condition_slug, callable}` | Not set | The conditions this repository adds to the kernel's, asked in order after them before a session may stop. Each names a slug and the function that returns what the session still owes, as `package.module:function` |

## harness

Which model each capability grade runs on in each harness (`guideline:model-pinning`). The kernel's defaults are `settings-defaults/harness.yaml`; a repository replaces any list or standard grade under the same keys.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `model_grades` | Mapping of a discipline (or `default`) to a harness to a capability grade to a list of models | The kernel's defaults | Which models hold each capability grade (`registry:capability-grades`) for a kind of work in a harness, most preferred first. A list given here replaces the kernel's default for that discipline, harness and grade |
| `standard_grade` | Mapping of a discipline (or `default`) to a capability grade | The kernel's defaults | Which capability grade counts as standard for that kind of work here. A role that asks for `standard` gets the models of this grade |
| `models` | Mapping of a harness to a mapping of the kernel's model ID to the harness's name for it | Not set | The name a harness uses for a model, for example a local model in OpenCode. A model a harness has no name for stops the install with an error |
| `unavailable_models` | Mapping of a harness to a list of model names | Not set | Models one person's plan or provider cannot run, set only in the git-ignored `local/harness.yaml`. A grade whose models are all unavailable falls to another grade, in the order `models.grade_fallback_order` sets |

## repository

The owners' choices for one repository, in its root `group-managed/repository.yaml`: in a workspace the group's, in an official repository its maintainers'. None is set by a group or a member for every repository.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `personal_data_permitted` | `true` or `false` | `false` | Whether this repository may hold personal data, such as a member cited by name beside their `member_uuid`. The kernel, an engine and the standards repository never do; a group's own workspace may. Off, every member is cited by `member_uuid` alone, whatever they chose (`records.decision_citation`) |
| `grants_required_from_on` | A date | Not set: a mark may always name no grant | In a workspace only: from this day, every mark names the grant it was signed under. A mark dated earlier may name none; a later one that names none is reported as `GRANT_MISSING` |
| `grant_expiry_required` | `true` or `false` | `false` | Whether every grant in this repository, except a root, must say when it ends (`expires_on`). Off, a grant holds until it is superseded or retired or its holder leaves |
| `signing_trial` | Mapping | Not set | A period during which guardrails marked `unsigned_changes_only` also run beside each Change a member signs. Their findings are recorded and never block |
| `signing_trial.started_on` | A date | Required in a trial | The trial's first day, included |
| `signing_trial.ends_on` | A date | Required in a trial | The trial's last day, included. Moving it earlier ends the trial early |
| `workspace_content_permitted` | `true` or `false` | `false` | In a workspace only: whether its content may be sent to the closed-question service (`review.closed_questions`). Turned on only as `{value: true, enabled_by: mark}`, the mark of a member whose grant holds `permit-workspace-content`; without it, a workspace's questions are never sent |

## records

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `decision_citation` | `member-uuid-only` or `name-and-member-uuid` | `member-uuid-only` | How a member is cited in a Decision's Authors and Contributors: by `member_uuid` alone, or by name beside it. A repository that holds no personal data (`repository.personal_data_permitted` off) always cites by `member_uuid` alone. A member's own value counts where the group's value lets members' own values take precedence for this key, and the choice follows the member into an official repository, the one setting there read from the group workspace. It cascades: a folder sets it for its own subtree, over each member's choice; a section that will be published sets `member-uuid-only` (ruled by `decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave`) |

## models

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `grade_fallback_order` | `more-capable-first` or `less-capable-first` | `more-capable-first` | Where an agent runs when no model of the capability grade it asks for is available, in the group's harnesses. `more-capable-first`: on the next more capable grade, then each above it, and only then on less capable grades, so work never runs on a weaker model while a stronger one is offered. `less-capable-first`: on the next less capable grade first, then each below it, then the more capable ones, which spends less. `engine-harness install` reads it and names every fallback it makes (ruled by `decision:2026-12-06-the-consideration-process-is-a-kernel-procedure-and-models-are-pinned-by-discipline-and-grade`) |

## measurement

One switch for each measure that costs tokens or time, each off until it is turned on (guideline:configuration § Measurement Settings). In a workspace the group sets them, in the group workspace's `group-managed/measurement.yaml`, which the root signs; a member may turn one on for themselves in their own `members/{member_uuid}/measurement.yaml`, and never turns off one the group turns on; a checkout's local value is passed over. An official repository measures by its own settings: its root `group-managed/measurement.yaml` turns every measure on, and a member trying it out may turn one off in its git-ignored `.engine-settings/local/measurement.yaml`.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `battery_costs` | `true` or `false` | `false` | Whether a review battery's run reports what it cost, read from the harness's transcripts by `engine-review report-costs`. Off, the run log carries no `cost` block (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in`) |
| `intake_attestations` | `true` or `false` | `false` | Whether the measure `intake-attestations` (`registry:measures`) is taken: on, it records each session's intake attestation and whether a guardrail had to prompt it. Off, `engine-measure` neither records nor reports it (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in`) |
| `requests_and_outcomes` | `true` or `false` | `false` | Whether the measure `requests-and-outcomes` (`registry:measures`) is taken: on, it records each request a session receives and what became of it. Off, `engine-measure` neither records nor reports it (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in`) |
| `questions_standards_answered` | `true` or `false` | `false` | Whether the measure `questions-standards-answered` (`registry:measures`) is taken: on, it records each question asked of a person that a standard already answered, naming the standard. Off, `engine-measure` neither records nor reports it (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in`) |
| `decisions_sent_for_ratification` | `true` or `false` | `false` | Whether the measure `decisions-sent-for-ratification` (`registry:measures`) is taken: on, it reports new Decisions over time from the records themselves; records nothing. Off, `engine-measure` neither records nor reports it (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in`) |
| `review_send_backs` | `true` or `false` | `false` | Whether the measure `review-send-backs` (`registry:measures`) is taken: on, it reports what review sent back from the run logs; records nothing. Off, `engine-measure` neither records nor reports it (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in`) |
| `blind_reader_agreement` | `true` or `false` | `false` | Whether the measure `blind-reader-agreement` (`registry:measures`) is taken: on, it records whether the two blind readers agreed each time they are compared. Off, `engine-measure` neither records nor reports it (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in`) |
| `unused_standards` | `true` or `false` | `false` | Whether the measure `unused-standards` (`registry:measures`) is taken: on, it reports standards nobody loaded or cited, from the call logs; records nothing. Off, `engine-measure` neither records nor reports it (ruled by `decision:2026-11-26-measurement-is-an-advanced-opt-in`) |

## initialization

The choices `engine-config setup` asks when the group starts; every other setting keeps its default until someone sets it. A member's own `ratification` counts; `posture` is the group's alone.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `ratification` | `read-the-record` or `state-to-an-agent` | `read-the-record` | How the member ratifies a record. `read-the-record`: a session shows the member the record and the member ratifies it after reading it. `state-to-an-agent`: the member may state the ruling to an agent, and the statement counts as the ratification; the mark records its time as `stated_at`, never the words (`guideline:members-and-grants` § Ratifying a Record) (ruled by `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`) |
| `posture` | `permissive` or `restrictive` | `restrictive` | The group's posture, chosen once when it initializes; it sets many defaults, recorded in that Decision's table. `permissive`: every member holds the steward's request-prioritization, urgent-marking and stall-lifting capabilities, by a grant setup writes to each, and setup offers each new member a role holding them. `restrictive`: the group's ratifier holds them, bundled with `standards-maintainer`, and a member holds only what is granted (ruled by `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`) |

## local

This checkout's own settings, in the git-ignored `.engine-settings/local/`; never committed.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `workspace_directory` | A path; `~` is the home directory | `~/.config/convergence-engine/workspaces.yaml` | The file listing the workspaces this machine can reach (`workspaces.yaml` below). `machine.yaml`, this machine's own settings, sits beside it |
| `offers_postponed_until` | A mapping from a setting's name to a date (`YYYY-MM-DD`) | `{}` | The offers a member asked to hear again later, each with the day it is made again: `remind-later` on an offer sets it, seven days on (guideline:configuration § Measurement Settings) |

## machine

This machine's own settings, in `machine.yaml` beside the workspace directory (`local.workspace_directory`) and never in a repository, written by `engine-config machine` (`guideline:configuration` § This Machine's Settings).

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `group_workspace_uuid` | A workspace's version 4 UUID | Not set: a repository that is not a workspace takes the registry's defaults, and a tool that needs the group refuses, naming the command to run | The group workspace this machine acts for, by its `workspace_uuid`, found through `workspaces.yaml`. Engines and the steward find the group they act for through it (`guideline:configuration` § This Machine's Settings). Set it with `engine-config machine set-group-workspace` |
| `host_uuid` | A version 4 UUID | Not set until minted | This machine's identifier, random so it says nothing about the machine or its owner, for records an engine writes that name the host that wrote them. Minted once by `engine-config machine mint-host-uuid`, or by `set-group-workspace` when there is none, and never changed |

## selected-modules.yaml

The standard modules a repository selects, at its root or in a project (`artifact-types/registry.md` § Standard Module Selection and Lock). `engine-module` writes it; its reader refuses any other key, naming the migrate command.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `sources` | List of `{source_slug, url}` | Required | Where standard modules are fetched from: each source's slug and its repository URL (`https://`, `ssh://`, `user@host:path` or `file:///`). A project may name the root's sources instead |
| `modules` | List of `{module_slug, module_uuid, source_slug, rev}` | Required | The standard modules selected here, each pinned by its own release tag (`{module_slug}-{MAJOR.MINOR.PATCH}`) or a full commit, never a branch |
| `bundles` | List of `{bundle_slug, bundle_uuid, source_slug, rev}` | Not set | Published selections whose standard modules join this one, each pinned by a tag or a full commit |
| `facet_instances` | List of `{facet_instance_slug}` | Not set | The facet instances in force here beside those the standard modules in force assert (`artifact-types/registry.md` § Facets and Conditional Parts). A project adds to the root's |
| `without` | List of `{module_uuid, module_slug}` | Not set | Standard modules left out: a bundle's member, or, in a project, a standard module the root selects |
| `engines` | List of `{engine_slug, engine_uuid, required_slots}` | Not set | The engines that work here and the slots each requires, written by `engine-module defaults`; the slot rules check them |


## workspaces.yaml

This machine's workspace directory: the file `local.workspace_directory` names, by default `~/.config/convergence-engine/workspaces.yaml`, never in a repository (`guideline:members-and-grants` § Where Members and Grants Are Read). `engine-config machine set-group-workspace`, given a checkout, adds an entry.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `workspaces` | List of `{workspace_uuid, path}` | Not set: this machine knows no workspace | Each workspace this machine can reach: its `workspace_uuid` and the absolute path of its checkout. A workspace is found only when its checkout's `workspace.yaml` names the same UUID on its default branch |
