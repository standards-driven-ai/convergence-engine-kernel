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

Every key the kernel's configuration files accept, under the file that holds it, with the values it takes, its default and a description a reader without context can act on, so a tool's help or a settings screen can show it beside the key (`guideline:configuration`; why: `decision:2026-12-06-every-configuration-key-carries-a-description`). A key written `parent.child` sits inside `parent`'s mapping; a parent with such rows takes only the keys listed for it, and a parent without them takes the keys its own description names.

## .engine-lint.yaml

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
| `grants_required_from_on` | A date | Not set: a mark may always name no grant | In a workspace only: from this day, every mark names the grant it was signed under. A mark dated earlier may name none; a later one that names none is reported as `GRANT_MISSING` |
| `grant_expiry_required` | `true` or `false` | `false` | Whether every grant in this repository, except a root, must say when it ends (`expires_on`). Off, a grant holds until it is superseded or retired or its holder leaves |
| `workspace_identity_file` | A path | Not set, for a repository that is not a workspace | The workspace's identity file, normally `workspace.yaml`, checked against the workspace identity fields |
| `personal_data_permitted` | `true` or `false` | `false` | Whether this repository may hold personal data, such as a member cited by name beside their `member_uuid`. The kernel, an engine and the standards repository never do; a group's own workspace may. Off, every member is cited by `member_uuid` alone, whatever they chose (`other.decision_citation` in `group-configuration.yaml`) |
| `content_exempt_paths` | List of paths | Not set | Files and directories whose Markdown is not content, such as test fixtures, or is waiting for its record kind; each listed with its reason. Lint does not flag their Markdown as content outside the record kinds |
| `extensions` | List of check provider slugs | Not set | The check providers, from selected standard modules or standard modules this repository holds, that lint runs here. A provider not listed never runs; a listed provider that none offers, or one offered twice, stops lint |
| `decisions_require_principles` | `true` or `false` | `false` | Whether every Decision must name the principles that ground it (`DECISION_PRINCIPLES` fails on one that does not). Set where principles exist, such as a standards repository or an engine; elsewhere a notice counts the Decisions without them |
| `module_placement_root` | A directory, relative to the root | Not set | Where the repository's classified standard modules sit. When set, lint checks each held standard module's classification values against `registries/domains.md` and the sub-classification registries it names, and that the standard module's directory follows them (`MODULE_CLASSIFICATION`) |
| `changes_required` | `true` or `false` | `true` | Whether every commit must name its Change in a `Change-UUID` trailer. On, the `commit-msg` hook refuses a commit it cannot assign to one open Change, and `engine-lint commits` fails a commit naming none (`CHANGE_COMMIT_TRAILED`). Off, the hook still adds a trailer it can work out. A clean merge never carries one (`guideline:changes-and-commits`) |
| `squash_merge_allowed` | `true` or `false` | `false` | Whether a pull request may land as one squash commit carrying several Changes. On, each Change stores the paths its commits change (`changed_paths`, written by `engine-record write-changed-paths`), and a squash commit's paths must be their union (`CHANGE_PATHS_MATCH_SQUASH`). Off, no Change stores them, and a commit landing with several Changes fails (`CHANGE_SQUASH_ALLOWED`). Set to match the host's merge buttons (`guideline:changes-and-commits` § Merge Policy) |
| `code_host` | `github.com` | `github.com` | The code host that serves the Standards-Driven AI repositories (the kernel, the engines, the standards repository). `OWN_FILE_BY_PATH` refuses a link to a file, tree or raw view of one of them on this host, since their files are cited by repository and path (`decision:2026-12-28-our-own-files-are-cited-by-repository-and-path`). Only a host whose file views the kernel knows may be named; another is added in the kernel with its views. It adds no step to anyone's work: it says only which links lint refuses |
| `checks` | Mapping of a check ID to `blocking`, `warning`, `notice` or `off` | Every check `blocking`, except `GRANT_MISSING`, which warns, and the notices (`GRANT_UNRESOLVED`, `MODULE_DEPTH`, `DECISION_PRINCIPLES`, `TENSION_UNDECLARED`, `PRINCIPLE_ENDED`) | How severe each lint check is in this repository. A `warning` is reported without failing the run unless `--strict`; a `notice` is reported and never fails; `off` hides the check |

## .engine-review.yaml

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
| `forbidden_strings` | List of strings, or `{text, paths}` | Not set | Strings no change may add, everywhere or only under the given globs. Only strings safe to publish go here; a private one goes under the same key in `.engine-review.local.yaml` |
| `default_mode` | `agentic`, `hybrid` or `shadow` (`registry:battery-modes`) | `agentic` | The battery mode a run uses when none is given |
| `change_signer` | `person` or `none` | `person` | Who must sign a Change before it merges: `person`, a member; `none`, nobody, so every guardrail marked `unsigned_changes_only` gates the Change and its pass is recorded on the Change record (`guardrail_passed`) in place of a signature. It cascades: a `.engine-review.yaml` in a subdirectory sets it for that subtree, and each file takes its own setting: a Change needs a signature only for the files whose setting requires one |
| `signing_trial` | Mapping | Not set | A period during which guardrails marked `unsigned_changes_only` also run beside each Change a member signs. Their findings are recorded and never block |
| `signing_trial.started_on` | A date | Required in a trial | The trial's first day, included |
| `signing_trial.ends_on` | A date | Required in a trial | The trial's last day, included. Moving it earlier ends the trial early |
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
| `closed_questions.workspace_content_permitted_by` | A member's mark with capability `permit-workspace-content` | Not set | In a workspace only: the owner's permission to send its content to the service. Without it, a workspace's questions are never sent |

## .engine-review.yaml in a subdirectory

A copy of `.engine-review.yaml` below the repository root sets keys for its own directory and everything beneath it, until a deeper copy sets them again (`guideline:configuration` § Configuration Cascades by Directory). It holds only the keys that cascade; any other key is refused.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `change_signer` | `person` or `none` | The value of the nearest file above it, else `person` | Who must sign a Change touching files in this subtree before it merges. `person` requires a signature here even where the repository's own setting is `none`; `none` lets Changes here merge on the guardrail's pass where the repository requires signing. A Change that also touches another subtree needs a signature only for the files whose own setting requires one |

## .engine-review.local.yaml

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `forbidden_strings` | List of strings, or `{text, paths}` | Not set | Strings no change may add whose presence in a committed file would itself disclose them. The file is git-ignored and read from the main checkout; a worktree's own file adds to it |

## group-configuration.yaml

The group's settings and each member's own, in the group workspace: the workspace that holds the group's members and grants (`guideline:configuration` § Group Configuration). A key's first part is its tier's section (`registry:configuration-option-tiers`, hyphens written as underscores); setup asks the `set_at_initialization` options, and every other option keeps its default until someone sets it. An option's values are the backticked words of its Values cell, and its default the backticked word of its Default cell: the reader takes both from here.

| Key | Values | Default | Ruled by | Description |
| --- | --- | --- | --- | --- |
| `set_at_initialization` | Mapping | Not set | `decision:2026-11-24-most-configuration-options-are-advanced` | The options setup asks a member to choose at the start |
| `set_at_initialization.ratification` | `read-the-record` or `state-to-an-agent` | `read-the-record` | `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` | How the member ratifies a record. `read-the-record`: a session shows the member the record and the member ratifies it after reading it. `state-to-an-agent`: the member may state the ruling to an agent, and the statement counts as the ratification; the mark records its time as `stated_at`, never the words (`guideline:members-and-grants` § Ratifying a Record) |
| `set_at_initialization.posture` | `permissive` or `restrictive` | `restrictive` | `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` | The group's posture, chosen once when it initializes; it sets many defaults, recorded in that Decision's table. `permissive`: every member holds the steward's request-prioritization, urgent-marking and stall-lifting capabilities, by a grant setup writes to each, and setup offers each new member a role holding them. `restrictive`: the group's ratifier holds them, bundled with `standards-maintainer`, and a member holds only what is granted |
| `other` | Mapping | Not set | `decision:2026-11-24-most-configuration-options-are-advanced` | Options with a default that setup points to but does not ask |
| `other.decision_citation` | `member-uuid-only` or `name-and-member-uuid` | `member-uuid-only` | `decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave` | How a member is cited in a Decision's Authors and Contributors: by `member_uuid` alone, or by name beside it. A repository that holds no personal data (`personal_data_permitted` unset in `.engine-lint.yaml`) always cites by `member_uuid` alone. It cascades: a section of the group workspace can set it for its own subtree |
| `advanced` | Mapping | Not set | `decision:2026-11-24-most-configuration-options-are-advanced` | Options most members never need, listed but never presented |
| `advanced.measurement` | Mapping | Not set | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | One switch for each measure that costs tokens or time, each off until a member turns it on |
| `advanced.measurement.battery_costs` | `true` or `false` | `false` | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Whether a review battery's run reports what it cost, read from the harness's transcripts by `engine-review report-costs`. Off, the run log carries no `cost` block |
| `advanced.measurement.intake_attestations` | `true` or `false` | `false` | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Whether the measure `intake-attestations` (`registry:measures`) is taken for this member: on, it records each session's intake attestation and whether a guardrail had to prompt it. Off, `engine-measure` neither records nor reports it |
| `advanced.measurement.requests_and_outcomes` | `true` or `false` | `false` | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Whether the measure `requests-and-outcomes` (`registry:measures`) is taken for this member: on, it records each request a session receives and what became of it. Off, `engine-measure` neither records nor reports it |
| `advanced.measurement.questions_standards_answered` | `true` or `false` | `false` | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Whether the measure `questions-standards-answered` (`registry:measures`) is taken for this member: on, it records each question asked of a person that a standard already answered, naming the standard. Off, `engine-measure` neither records nor reports it |
| `advanced.measurement.decisions_sent_for_ratification` | `true` or `false` | `false` | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Whether the measure `decisions-sent-for-ratification` (`registry:measures`) is taken for this member: on, it reports new Decisions over time from the records themselves; records nothing. Off, `engine-measure` neither records nor reports it |
| `advanced.measurement.review_send_backs` | `true` or `false` | `false` | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Whether the measure `review-send-backs` (`registry:measures`) is taken for this member: on, it reports what review sent back from the run logs; records nothing. Off, `engine-measure` neither records nor reports it |
| `advanced.measurement.blind_reader_agreement` | `true` or `false` | `false` | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Whether the measure `blind-reader-agreement` (`registry:measures`) is taken for this member: on, it records whether the two blind readers agreed each time they are compared. Off, `engine-measure` neither records nor reports it |
| `advanced.measurement.unused_standards` | `true` or `false` | `false` | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Whether the measure `unused-standards` (`registry:measures`) is taken for this member: on, it reports standards nobody loaded or cited, from the call logs; records nothing. Off, `engine-measure` neither records nor reports it |
| `advanced.measurement.assumption_asks` | `true` or `false` | `false` | `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked` | Whether the measure `assumption-asks` (`registry:measures`) is taken for this member: on, it reports from the asks and Assumptions themselves how often members are asked, how they answer, and how often the agent's own view was overruled; records nothing. Off, `engine-measure` neither records nor reports it |
| `advanced.assumptions` | Mapping | Not set | `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked` | How an agent treats a member's answers about Assumptions where the default asks more than a group wants, or less |
| `advanced.assumptions.no_view_revisions` | `told-if-between`, `asked` or `told` | `told-if-between` | `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked` | What happens when, after a member answered an ask with "I have no view, go with your recommendation", the agent's recommendation changes before the work merges. `told-if-between`: the new value is told when it lies between the value in force and the value the member was shown, and asked when it goes further, in another direction, or cannot be ordered. `asked`: every change is asked. `told`: every change is told. Friction: the default asks again when a recommendation moves past what the member was shown; the agent says so the first time it asks again, and offers the change there. The risk of `told`: a member who had no view on an hour would be taken to cover a day |
| `advanced.assumptions.settled_overturns_told` | `true` or `false` | `false` | `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked` | Whether an agent that finds, after a standard is adopted, another live Assumption a statement of that standard settles overturns it and tells the owner, in place of asking. It applies only where the statement's author marked it as settling the value, and the clause and the fact it turns on are quoted with the overturn. Off, each such overturn is asked, offering the owner "go ahead on ones like this and tell me". Friction: asking each overturn under an adopted standard; the agent says so the first time and offers the change there. The risk of turning it on: an agent may apply the statement to a case it does not settle, reading a loose fact as a firm one, and the owner learns only afterwards; no owner's answer yet shows how often that happens |
| `advanced.assumptions.gap_in_optional` | `true` or `false` | `false` | `decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap` | Whether an Assumption may leave out `gap_in`, the record and section where its gap is. Off, every Assumption names one, or the nearest record that would hold the gap, and lint refuses one without it (`ASSUMPTION_GAP_IN`). Set it under a member's own settings to make it optional only for the Assumptions whose answer that member owns; the group's value covers an Assumption that names no owner. Friction: naming the gap's record for every Assumption, which a member who never reads the link may not want. The risk of turning it on: an Assumption without the link cannot be found from the standard whose silence it fills, and is not shown as out of date when that standard changes |
| `advanced.assumptions.gaps_proposed_as_standard_changes` | `true` or `false` | `false` | `decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap` | Whether an agent that meets a gap in the standards proposes the change to the standard that would settle it, in place of recording an Assumption and going on; for a member working to create standards. The proposal is a draft change to the standard, in the repository that owns it, put to the member as any ask is. Off, the gap is filled as `guideline:assumptions-objections-and-waivers` § Assumptions says. Friction: each gap stops the work for a drafted standard and the member's answer on it, where an Assumption would have let the work go on. The risk of leaving it off for a member creating standards: the gaps they could settle once stay as Assumptions, filled again in each piece of work |
| `advanced.grade_fallback_order` | `more-capable-first` or `less-capable-first` | `more-capable-first` | `decision:2026-12-06-the-consideration-process-is-a-kernel-procedure-and-models-are-pinned-by-discipline-and-grade` | Where an agent runs when no model of the capability grade it asks for is available, in the group's harnesses. `more-capable-first`: on the next more capable grade, then each above it, and only then on less capable grades, so work never runs on a weaker model while a stronger one is offered. `less-capable-first`: on the next less capable grade first, then each below it, then the more capable ones, which spends less. `engine-harness install` reads it and names every fallback it makes |
| `advanced.context_text_budget_tokens` | `2000`, `4000`, `8000`, `16000` or `32000` | `4000` | `decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once` | The most text, in estimated tokens, that `engine-context-retrieval gather` returns in one call for a recipe whose set is decided. Under it, every text the recipe's steps take is in the answer; over it, the texts of the first steps that fit, whole steps in order, and the rest listed by ID for `read`. The default keeps a typical answer within what a harness shows a session inline by default (the measurements are in the Decision that rules it); raise it where the harness shows more. `--text` and `--manifest` override it for one call (`guideline:finding-context` § Asking About Many Subjects at Once) |
| `advanced.context_manifest_budget_tokens` | `1000`, `2000`, `3000`, `4000`, `8000` or `16000` | `3000` | `decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once` | The most manifest, in estimated tokens, that `engine-context-retrieval gather` lists in one call: its edges, items and commit lines, in that order, until the next row would pass it. The rows past it are counted, not listed, and the answer says how many of each it left out; `--all-rows` lists every row for one call. Its notice is the friction-disclosure notice (`guideline:configuration`): the default can be changed here, and raising it risks answers longer than a harness shows a session inline, which then arrive as a preview and a file. The default, with the text budget's, keeps a decided recipe's whole answer within what a harness shows inline by default (the measurements are in the Decision that rules it) (`guideline:finding-context` § Asking About Many Subjects at Once) |
| `advanced.recording` | Mapping | Not set | `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model` | What a record says about the agent that made it beyond its definition, model, harness and effort |
| `advanced.recording.delegate_brief` | `off`, `purpose-summary` or `full-brief` | `off` | `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model` | What a record made by `agent-definition:engine-delegate` holds of the brief it was started with (`artifact-types/registry.md` § What Made a Record). `off`: nothing. `purpose-summary`: one line the delegate gives with `--purpose`, in `recorded_by.brief.purpose`. `full-brief`: the brief the delegate gives with `--brief-file`, stored once as `briefs/{sha256}.yaml` and cited by its digest in `recorded_by.brief.sha256`, so a brief reused across records is stored once and its reuse can be seen. Read only in a workspace; an official repository records a delegate's brief only where the member names a workspace to keep it in (`delegate_briefs_workspace_uuid` in `.engine-harness.local.yaml`) |
| `members` | Mapping of a `member_uuid` to that member's own settings | Not set | `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Each member's own settings, in the same sections as the group's. A member's setting replaces the group's for that member |
| `engines` | Mapping of an engine's slug to its settings | Not set | `decision:2026-12-06-every-configuration-key-carries-a-description` | An engine's own options, in the same sections, described in that engine's registry; the kernel does not check them |

## group-configuration.yaml in a subdirectory

A copy of `group-configuration.yaml` in a subdirectory of the group workspace sets the options that cascade for that subdirectory and everything beneath it, until a deeper copy sets them again. It binds every member working there, over their own setting (`guideline:configuration` § Group Configuration). It holds only these keys; any other is refused.

| Key | Values | Default | Ruled by | Description |
| --- | --- | --- | --- | --- |
| `other` | Mapping | Not set | `decision:2026-12-07-configuration-cascades-by-directory` | The cascading options of the `other` tier |
| `other.decision_citation` | `member-uuid-only` or `name-and-member-uuid` | The value above it | `decision:2026-12-07-configuration-cascades-by-directory` | How members are cited in the Decisions of this subtree, over each member's own choice; a section that will be published sets `member-uuid-only` |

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

## .engine-stop-guard.yaml

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `conditions` | List of `{condition_slug, callable}` | Not set | The conditions this repository adds to the kernel's, asked in order after them before a session may stop. Each names a slug and the function that returns what the session still owes, as `package.module:function` |

## .engine-harness.yaml

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `model_grades` | Mapping of a discipline (or `default`) to a harness to a capability grade to a list of models | The kernel's defaults | Which models hold each capability grade (`registry:capability-grades`) for a kind of work in a harness, most preferred first. A list given here replaces the kernel's default for that discipline, harness and grade |
| `standard_grade` | Mapping of a discipline (or `default`) to a capability grade | The kernel's defaults | Which capability grade counts as standard for that kind of work here. A role that asks for `standard` gets the models of this grade |
| `models` | Mapping of a harness to a mapping of the kernel's model ID to the harness's name for it | Not set | The name a harness uses for a model, for example a local model in OpenCode. A model a harness has no name for stops the install with an error |
| `known_models` | List of model IDs | Not set | Models this repository knows beyond the kernel's `known-models.yaml`, never tested; pins, agent definitions and records may name them (`guideline:model-pinning` § Known Models). Never shortened, since records naming a model would then fail |

## .engine-harness.local.yaml

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `unavailable_models` | Mapping of a harness to a list of model names | Not set | Models one person's plan or provider cannot run, in a git-ignored file. A grade whose models are all unavailable falls to another grade, in the order `advanced.grade_fallback_order` in `group-configuration.yaml` sets |
| `delegate_briefs_workspace_uuid` | A workspace's version 4 `workspace_uuid` | Not set: an official repository records nothing of a delegate's brief | Read only in an official repository: the member's own workspace where the briefs of delegates working here are kept. Set, a record `agent-definition:engine-delegate` makes here cites its full brief by digest (`recorded_by.brief.sha256`) and the brief is stored as `briefs/{sha256}.yaml` in that workspace's checkout, checked against that workspace's rules; nothing committed here names the workspace. It is found through this machine's `workspaces.yaml`, and a workspace that cannot be found refuses the record. The worktree's own file replaces the main checkout's value. Friction: once set, every record a delegate makes here needs `--brief-file`, and the member commits the stored briefs in their workspace |

## known-models.yaml

The kernel's list of known models, at the kernel's root, which only grows (`guideline:model-pinning` § Known Models).

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `known_models` | Mapping of a model ID to `{tested_since: YYYY-MM-DD}`, `{tested_since: YYYY-MM-DD, tested_basis: member-statement}` or `{}` | Required | Every model a pin, agent definition or record may name; `tested_since` is the day a recorded run first used it, the day of the first record in the kernel whose `recorded_by` the harness wrote naming it, or, with `tested_basis: member-statement`, the day a member stated that sessions have used it, which needs no such record. A model run for evaluation gets `tested_since` on the branch holding the run's records |

## model-grades.yaml

The kernel's default model pins, at the kernel's root (`guideline:model-pinning`). A repository replaces any list or standard grade in `.engine-harness.yaml`, under the same keys.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `standard_grade` | Mapping of a discipline (or `default`) to a capability grade | Required | Which capability grade (`registry:capability-grades`) counts as standard for each kind of work; `default` stands for every discipline not named. A role that asks for `standard` gets the models of this grade |
| `model_grades` | Mapping of a discipline (or `default`) to a harness to a capability grade to a list of models | Required | Which models hold each capability grade for each kind of work in each harness, most preferred first; the first available is the default, and a grade with none available falls to another grade, in the order `advanced.grade_fallback_order` in `group-configuration.yaml` sets |

## workspaces.yaml

This machine's workspace directory: the file `ENGINE_WORKSPACE_DIRECTORY` names, else `~/.config/convergence-engine/workspaces.yaml`, never in a repository (`guideline:members-and-grants` § Where Members and Grants Are Read). `engine-config machine set-group-workspace`, given a checkout, adds an entry.

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `workspaces` | List of `{workspace_uuid, path}` | Not set: this machine knows no workspace | Each workspace this machine can reach: its `workspace_uuid` and the absolute path of its checkout. A workspace is found only when its checkout's `workspace.yaml` names the same UUID on its default branch |

## machine.yaml

This machine's kernel settings, beside `workspaces.yaml` and never in a repository, written by `engine-config machine` (`guideline:configuration` § This Machine's Settings).

| Key | Values | Default | Description |
| --- | --- | --- | --- |
| `group_workspace_uuid` | A workspace's version 4 UUID | Not set: a repository that is not a workspace takes the registry's defaults, and a tool that needs the group refuses, naming the command to run | The group workspace this machine acts for, by its `workspace_uuid`, found through `workspaces.yaml`. Engines and the steward find the group they act for through it (`guideline:configuration` § This Machine's Settings). Set it with `engine-config machine set-group-workspace` |
| `host_uuid` | A version 4 UUID | Not set until minted | This machine's identifier, random so it says nothing about the machine or its owner, for records an engine writes that name the host that wrote them. Minted once by `engine-config machine mint-host-uuid`, or by `set-group-workspace` when there is none, and never changed |
