---
registry_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef
registry_slug: artifact-types
title: "Record Kinds and the Record Header"
record_schema_version: 1
standing: active
---

# Record Kinds and the Record Header

The record kinds the kernel defines, the header every record carries, the engine and workspace identity files, and a standard module's manifest, selections and locks. The record kinds are data, in `record-kinds.yaml`: `engine-lint` checks that file against the header rules, reads the Markdown kinds as records, and checks each YAML kind's files against its declared fields. This page explains them for people. Every engine uses them at the kernel commit it pins; A selected standard module's kinds and an engine's own, declared in its own `record-kinds.yaml`, are read after the kernel's, in that order, by every tool that reads records (`guideline:record-kind-standard` § Reading Declarations). Why the header has this shape: `decision:2026-11-25-record-header-and-identity-fields`. `engine-record` creates the Markdown kinds; the others are written as their row's Template column says.

## Kinds

Every kind of file that holds context for agents is a record kind with a template and defined metadata, so `engine-context-retrieval` can find it (`decision:2026-12-05-the-context-tool-is-built-in-the-kernel-and-every-context-file-has-metadata`). Each Markdown kind names its template in its declaration (`template`), and a kind a standard module or an engine declares meets `guideline:record-kind-standard`.

| Kind | Identity fields | Cited in prose as | Home | Template |
| --- | --- | --- | --- | --- |
| `decision` | `decision_uuid` (v4), `decision_slug` | `decision:{slug}` | `decisions/{YYYY}/{MM}/{YYYY-MM-DD}-{words}.md`, the year and month of its date, listed in `decisions/registry.md` | `templates/records/decision.template.md` |
| `change` | `change_uuid` (v7), `change_slug` | `change:{slug}` | `changes/{YYYY}/{MM}/{DD}/{words}.md`, the UTC day its UUID was minted | `templates/records/change.template.md` |
| `assumption` | `assumption_uuid` (v4), `assumption_slug` | `assumption:{slug}` | `assumptions/{YYYY}/{MM}/{YYYY-MM-DD}-{words}.md`, beside the Change that relies on it | `templates/records/assumption.template.md` |
| `objection` | `objection_uuid` (v4), `objection_slug` | `objection:{slug}` | `objections/{YYYY}/{MM}/{YYYY-MM-DD}-{words}.md`, beside the record it objects to | `templates/records/objection.template.md` |
| `waiver` | `waiver_uuid` (v4), `waiver_slug` | `waiver:{slug}` | `waivers/{YYYY}/{MM}/{YYYY-MM-DD}-{words}.md`, beside the file it covers | `templates/records/waiver.template.md` |
| `backlog_item` | `backlog_item_uuid` (v4), `backlog_item_slug` | `backlog:{slug}` | `backlog/{words}.md` | `templates/records/backlog.template.md` |
| `registry` | `registry_uuid` (v4), `registry_slug` | `registry:{slug}` | `registries/{slug}.md`, listed in `registries/registry.md`; or `{tree}/registry.md`, whose slug is the tree's name | `templates/records/registry.template.md` |
| `guardrail` | `guardrail_uuid` (v4), `guardrail_slug` | `guardrail:{slug}` | `guardrails/{slug}.md`, listed in `guardrails/registry.md` | `templates/records/guardrail.template.md` |
| `guideline` | `guideline_uuid` (v4), `guideline_slug` | `guideline:{slug}` | `guidelines/{slug}.md`, listed in `guidelines/registry.md` | `templates/records/guideline.template.md` |
| `pattern` | `pattern_uuid` (v4), `pattern_slug` | `pattern:{slug}` | `patterns/{pattern_type}/{slug}.md`, listed in `patterns/registry.md` | `templates/records/pattern.template.md` |
| `checklist` | `checklist_uuid` (v4), `checklist_slug` | `checklist:{slug}` | `checklists/{slug}.md`, listed in `checklists/registry.md` where one exists | `templates/records/checklist.template.md` |
| `consideration` | `consideration_uuid` (v4), `consideration_slug` | `consideration:{slug}` | `working-papers/{slug}/consideration.md`, in a workspace, inside the folder it describes | `templates/records/consideration.template.md` |
| `fact` | `fact_uuid` (v4), `fact_slug` | `fact:{slug}` | `facts/{slug}.md`, listed in `facts/registry.md` where one exists | `templates/records/fact.template.md` |
| `member` | `member_uuid` (v4), `member_slug` | `member:{slug}` | `members/{slug}.md`, in the workspace that holds members and grants | `templates/records/member.template.md` |
| `grant` | `grant_uuid` (v4), `grant_slug` | `grant:{slug}` | `grants/{YYYY-MM-DD}-{words}.md`, beside the members | `templates/records/grant.template.md` |
| `principle` | `principle_uuid` (v4), `principle_slug` | `principle:{slug}` | `principles/{slug}.md`, listed in `principles/registry.md` where one exists | `templates/records/principle.template.md` |
| `tension` | `tension_uuid` (v4), `tension_slug` | `tension:{slug}` | `tensions/{slug}.md` | `templates/records/tension.template.md` |
| `engine` | `engine_uuid` (v4), `engine_slug`, `engine_name` | `engine:{slug}` | `engine.yaml` at an engine's root | Written by `engine-scaffold` |
| `workspace` | `workspace_uuid` (v4), `workspace_slug`, `workspace_name` | By its UUID, in a reference object's `workspace_uuid` | `workspace.yaml` at a workspace's root | Written by hand, with a UUID from `engine-record mint-uuid standing` |
| `run_log` | `run_log_uuid` (v7) | Not cited by name; a reference object names it | `guard-log/{YYYY-MM-DD}-{HHMM}-{branch-slug}-{run-log-uuid}.yaml` | Written by `engine-review new-run-log` |
| `procedure` | `procedure_uuid` (v4), `procedure_slug` | By its slug, in `extends_procedure_slug` and a run's `procedure_slug` | `procedures/{slug}.yaml` | Written by hand; checked by `engine-lint` |
| `procedure_run` | `procedure_run_uuid` (v7) | Not cited by name | `procedure-runs/{YYYY-MM-DD}-{HHMM}-{procedure-slug}-{procedure-run-uuid}.yaml` | Written by `engine-procedure start` and `record` |

## The Record Header

The YAML front matter of every Markdown record.

1. **The header starts `{kind}_uuid`, `{kind}_slug`, `title`, in that order** (`IDENTITY_FIRST`). The UUID is lowercase and canonical, and its version follows the kind's identity class: **standing** (version 4) for every record that stands as itself, which is every kernel kind but the run log; **time-ordered** (version 7) only for records sorted or searched by time, such as the run log. Only the kernel's tooling mints one (`engine-record new …`, `engine-record mint-uuid standing|time-ordered`, `engine-scaffold create`); nobody types or invents one. A kind declared by an engine or a standard module may also be **slug-only**, for a record embedded in another and identified by its slug alone, or a **singleton**, with neither slug nor UUID, for a record a repository holds one of.
2. **The slug equals the file's name** and is unique in the repository (`SLUG_UNIQUE`). Slugs are not renamed once released (`decision:2026-11-26-decision-slugs-are-a-date-and-words`).
3. **`title` equals the record's single H1** (`TITLE_MATCHES_H1`), checked only for records the change touches (`--since`, default `HEAD`; `--all-titles` checks every record).
4. **A field is named for what its value is** (`decision_slug`, `member_uuid`, never a bare `id`) and keeps that name wherever it travels: files, the index, tools and any later store. **Every field is on its kind's allow-list, with its declared type** (`FIELDS_ALLOWED`, `FIELD_VALUE`). A field keeps one type in every kind (`FIELD_COLLISION`); a date field ends in `_on` and a time field in `_at`, and nothing else does (`DATE_FIELD_SUFFIX`). A `structure` field (a nested mapping or list) names where its shape is defined (`defined_in`, a path optionally followed by ` § ` and a heading) and the check that enforces it (`checked_by`), and lint confirms both resolve (`EXTENSION_DECLARATION`). Every date and time is in UTC (`guideline:writing-records` § Every Record; `TIME_IN_UTC`).
5. **A field named for one kind** (ending `_slug`, `_slugs`, `_uuid` or `_uuids`) holds the bare value, never `kind:value` (`BARE_VALUE`).
6. **A field that may cite several kinds holds reference objects** `{record_kind, record_uuid, record_title}`, with at most one of `section` (a heading of the cited record) or `part` (free text naming a part no heading names), and `workspace_uuid` when the record is in another workspace. Without `workspace_uuid`, the UUID must be found in this repository, the pinned kernel, or the repository's history as a record retired by deleting its file, such as a resolved backlog item, read at its last version (`REFERENCE_RESOLVES`); the kind and title must match that record (`REFERENCE_OBJECT`, `REFERENCE_TITLE`), and a section must be one of its headings (`SECTION_RESOLVES`). A citation names the version it read in `version`: `v{n}`, or `v{base}+{tag}` while the Change that makes it is unmerged (`guideline:versioning` § Citations); `read_at_commit` is retired. On a standard, a Decision's entry may name in `backs_section` the heading of the standard's own part it backs (§ Computed Standing). Prose cites a record in its own repository as `kind:slug`, and a record in another repository by a reference object carrying its UUID.
7. **Status fields are named for their vocabulary**, on living records only: a registry's `standing` (`registry:standings`), a backlog item's `backlog_item_status` (`registry:backlog-item-statuses`). A sealed record stores none; its standing is computed (§ Computed Standing). A living record and a standard module's manifest never store `draft` (`STORED_STANDING`): an `active` standard is draft, by computation, while none of the Decisions it names is ratified (`decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it`).
8. **`scope`** is `repository` for a record at the repository's own home, and the standard module's slug for a record inside a standard module, which sits at its kind's home relative to the standard module's directory (§ Standard Module Manifest). `repository` is reserved and is never a standard module slug.
9. **A record carries only the fields it uses, and no comment lines.** Each template lists its optional fields as `#` guidance lines in the front matter; `engine-record` drops them when it makes the record, and lint flags any front-matter line starting `#` (`TEMPLATE_GUIDANCE`; `decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave`).
10. **An actor field names a member**: the `ratified` mark, or a field ending `_by_member_uuid`. An agent is never a member; where an agent acted, the field ends `_by_agent_name`.
11. **Each relationship is a field of its own.** A record names each relationship it states with another record in a header field named for that relationship (an endpoint specification's `serves_screens`, `realizes_acceptance_criteria`, `reads_item_schemas`, `writes_item_schemas`): a `reference` or `references` field holding the reference objects of rule 6, which lint also checks against the field's `reference_kinds`. The record that states the relationship holds it, and between sealed records the later one (`decision:2026-11-26-later-records-relate-to-earlier-ones`); the other end reads it with `engine-context-retrieval cited-by`. No generic field holds a relationship. A relationship field is named by `pattern:relationship-field-names` (`RELATIONSHIP_FIELD_NAME`); a plain citation goes in `cites_{plural of the cited kind}`, declared by the kind for each kind its records cite. Each kind's template states the reference fields the kind declares (`KIND_TEMPLATE`). Declaring such a field: `guideline:record-kind-standard` § What Every Kind Meets, 7; following one: `trace --follow` (`guideline:finding-context`). Why: `decision:2026-12-09-each-relationship-is-a-typed-header-field`.

Claude Code's own files (`CLAUDE.md`, `CLAUDE.local.md`, anything under `.claude/`) keep Claude Code's formats. None of these rules applies to them, and `engine-lint` never reads them as records.

## Decision

One ruling, with the options weighed and why the chosen one won. Sealed once merged to the default branch with its mark: never edited after that, except to correct a plain error; a later Decision changes it. Before that merge it is not sealed, and editing it and marking it again replaces its one mark (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`). Until the first release, a Decision may also be edited in place to bring its structure and names up to date with the foundation work, and evidence kept long term may be edited where names change; each such edit says so in its commit message (`decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence`).

- **Fields:** `record-kinds.yaml`, kind `decision`. `decided_on` equals the slug's date (`SLUG_DATE`).
- **Slug:** `{YYYY-MM-DD}-{words}` (`decision:2026-11-26-decision-slugs-are-a-date-and-words`).
- **Home:** `decisions/{YYYY}/{MM}/{slug}.md` in its scope's `decisions/` folder, the year and month of `decided_on` (`MONTH_FOLDER`; `guideline:writing-records` § Decisions). `engine-migrate` moves Decisions written before into these folders.
- **`ratified`:** the mark that brings it into force, `{member_uuid, capability: ratify-decision, grant, covered_as, ratified_on, source}` (`RATIFICATION_MARK`), written and checked by `engine-record ratify` (`guideline:members-and-grants` § Ratifying a Record). `grant` is a reference object to the grant the member signed under, with `workspace_uuid` when it is held in another workspace, and `covered_as` (`{engine_uuid, package_uuid, concerns, result_kind, module_slug}`, each present only when it applies) the record's facts it was checked against (`GRANT_CHAIN`); `grant` is null, and `covered_as` absent, on a mark dated before `grants_required_from_on` (`GRANT_MISSING` after it). `source` says where the member signed and must resolve (a URL, a repository path or a cited record; `REF_RESOLVES`): the host review. When the member ratified by stating it to an agent, the mark holds, in place of `source`, `stated_at` (its time in UTC, on `ratified_on`); signing later proves it. No mark keeps the member's words (`quote` is refused) or names a session's ID or address (`RATIFICATION_MARK`). Every approval, a permission in a configuration included, uses this one mark. A mark naming a role is refused, and an agent reviewer is recorded as `reviewed_by_agent_name`, never as a mark.
- **Relationships** (`decision:2026-11-26-later-records-relate-to-earlier-ones`), written on the later record as reference objects: `supersedes`, `revises` (naming the part with `section` or `part`), `extends`, `retires`, `carries_forward`. A record that supersedes another lists every in-force reviser and extender of it, in `supersedes` (absorbed or dropped) or in `carries_forward` (kept in force against the new record) (`SUPERSESSION_ACCOUNTED`). A target sits in the same repository or the pinned kernel (`RELATION_TARGET`), was decided no later than the record relating to it, and is not already ended (`RELATION_ORDER`, `RELATION_ENDED`); relationships form no cycle (`RELATION_ACYCLIC`), and a record has at most one successor (`ONE_SUCCESSOR`).
- **Sections:** as declared, in order; Rationale holds a `**When to revisit:**` line, and Authors and Contributors an `**Authors:**` line naming members by `member_uuid`. What each section holds, and how a member's reasoning is written into the options and the Rationale: `guideline:writing-records` § Decisions.
- **Form:** `decision_form` (`registry:decision-forms`) is `weighed`, the default when left out, or `directive`. A weighed Decision's Options Considered names at least two options under `###` headings; a directive's holds only the line `No alternative was weighed: this Decision records a directive.` (`DECISION_FORM`).
- **Principles:** `principles` names, by reference objects limited to the `principle` kind, the principles that ground it; `principles_set_aside` names those it sets aside (§ Principle and Tension).
- **Decisions are ratified; standards are not.** A standard is governed by the Decisions that back it.

## Change

One change to one thing, with why it was made and the standards that derive it. Sealed. Its sign-off brings it into force.

- **Fields:** `record-kinds.yaml`, kind `change`. `change_uuid` is time-ordered (version 7), so the Change's time is read from it.
  - `covers_records` lists each record its commits touch, `{record_uuid, effect}` with `effect` from `registry:change-effects`; the version index reads it and counts `altered` (`guideline:versioning`; `CHANGE_COVERS`, `CHANGE_RECORDS_IN_COMMITS`). An index registry (`index_registries`) is never listed: its rows follow the records it lists.
  - `changed_paths` lists every path its commits change, its own record included, and `branch_commits` those commits as full hashes, **only where squash merging is allowed** (`squash_merge_allowed`); both are forbidden elsewhere, where git gives the paths from the commits that name it (`CHANGE_PATHS_POLICY`; `guideline:changes-and-commits` § Squash Merging). Either way the paths decide what sign-off it needs.
  - `requested_in` names what asked for it: a value of `registry:change-origins`, or a reference object to a record at least as readable as the Change. `request_uuid` carries the steward's request UUID and nothing else, only with `requested_in: member-request` (`CHANGE_REQUEST_LINK`).
  - `conforms_to` lists the standards it applied, each a reference object at its version; a Decision only with `no_standard_reason`, one line saying why no standard will carry its rule (`CHANGE_CONFORMS_TO`; `guideline:changes-and-commits` § What a Change Names). A Decision the Change creates is in `covers_records` as `added`.
  - `recorded_by_engine_uuid` names the engine that recorded it, left out on a person's own Change; a grant's `within.recorded_by_engine_uuids` matches it (`guideline:members-and-grants`).
- **Commits:** each commit names its one Change in a `Change-UUID` trailer, and the Change is read from its commits (`guideline:changes-and-commits`).
- **Home:** `changes/{YYYY}/{MM}/{DD}/{slug}.md`, the folders of the UTC day its UUID was minted, so no folder holds more than one day of Changes (`DATED_FOLDER`; why: `decision:2026-11-26-the-kernel-record-kinds-and-their-fields` § Decision, Dated folders). The slug is words alone. Created with `task record -- new change --slug … --title … --concern … [--covers-record UUID=EFFECT] [--requested-in …]`, which mints the UUID, places the file and selects the Change for the worktree's commits.
- **Sign-off, one of two, never both** (`CHANGE_SIGN_OFF`):
  - **`ratified`**, the member's signature: the mark every signed record carries (§ Decision), under `ratify-change`, written by `engine-record ratify`, which checks the member's grant. It says who signed (`member_uuid`), on which day in UTC (`ratified_on`), and where (`source`: the pull request), or, for an approval stated to an agent, `stated_at` in place of `source`. Required when any changed path requires sign-off (`change_signer`, resolved for each path by its deepest directory that sets it; a signature is needed only for the paths whose own setting requires one; `guideline:configuration` § Configuration Cascades by Directory).
  - **`guardrail_passed`**, in place of a signature where no changed path requires one: `{guardrails, passed_at, source}`, the slugs of the guardrails for unsigned Changes that passed it, the run log's `ran_at` in UTC (`…Z`), and that run log, added in the same request (checked by `engine-review gate`).
  - A Change carrying neither is a draft, reported by `CHANGE_UNSIGNED` (a warning) with the sign-off it needs.
- **Sections:** as declared: Change, Rationale, Governing Standards (each standard that derives it and how it was applied), Consequences.
- **Who may sign** is decided by grants: only a member holding `ratify-change` for the Change's concerns (`guideline:members-and-grants`).
- **`relies_on_assumptions`** lists each Assumption the change relies on, and **`resolves_objections`** each objection it resolves (§ Assumption, Objection and Waiver).

## Assumption, Objection and Waiver

The records of exceptions to settled work, each sealed and signed under its own capability; how to write and use them is `guideline:assumptions-objections-and-waivers`.

- **Assumption** (`accept-assumption`): a gap filled without the person who owns the answer. Exactly one of `assumed_by_agent_name` and `assumed_by_member_uuid` (`FIELDS_ALLOWED`); `gap_kind` from `registry:gap-kinds`; until accepted, `permitted_by` names what lets it stand (`ASSUMPTION_GATE`). Sections: Gap, Assumption, Alternatives, Why Reversible and Contained. Why: `decision:2026-12-08-an-assumption-records-a-gap-filled-without-its-owner`.
- **Objection** (`raise-objection`): a second look at a Change or a Decision in force (`objects_to`), `urgent` when it is. Open until a later Change or Decision lists it in `resolves_objections`. Sections: Objection, Requested Outcome. Why: `decision:2026-12-08-an-objection-asks-for-a-second-look-and-blocks-nothing-else`.
- **Waiver** (`waive-check`): lets the findings of one check (`waives_check`, a lint check ID or `guardrail:{slug}`) at one path (`applies_to_path`) pass, or one finding (`finding_fingerprint`), while the file matches `content_sha256`; optional `expires_on`. A signed waiver reports what it covers as `WAIVED` notices; a changed file lapses it (`WAIVER_LAPSED`); its check and file must exist (`WAIVER_TARGET`). Sections: Finding, Reason. Why: `decision:2026-12-08-a-waiver-lets-one-finding-pass`.

## Principle and Tension

Why: `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them`; how to write them: `guideline:writing-records` § Principles.

- **A principle is a standard**, defined as and with the standards: the kernel defines the kind; every principle is a record in a standard module, or in an engine's own repository when only that engine's conduct rests on it, never in the kernel. Like every standard, it is not ratified itself.
- **A principle** (living) says what is valued: `principle_uuid`, `principle_slug`, `title`, `scope`, `standing`, optional `cites_decisions` (the Decision that admitted it); sections Statement (one sentence) and Reason. A principle a selectable standard rests on lives in a principles standard module; two standard modules defining one principle slug are refused when a lock is written or loaded.
- **A tension** (living) names exactly two different principles in `principles` (`TENSION_PAIR`), with `scope`, `standing`, an optional `posture_slug` and `cites_decisions`; sections Tension and Which Leads.
- **Referencing.** A Decision and a guideline carry `principles`; a standard module's own kinds declare the same field with `reference_kinds: [principle]` (a reference field may limit the kinds it names, `REFERENCE_OBJECT`). Where `.engine-lint.yaml` sets `decisions_require_principles`, every Decision names at least one (`DECISION_PRINCIPLES`); elsewhere one notice counts those that do not.
- **Notices.** A record that names principles under `principles_set_aside` with no tension record naming each pair of outweighed and leading principle (`TENSION_UNDECLARED`), and a record resting on a principle that is retired or superseded (`PRINCIPLE_ENDED`), are reported as notices, which never fail.

## Computed Standing

A sealed record's standing is computed, never stored: **draft** (no mark, or not yet on the default branch), **retired**, **superseded**, **expired** (only when a query passes today's date), **active**, the first that matches deciding (`decision:2026-11-26-status-fields-are-named-per-vocabulary`; `src/convergence_engine_kernel/standings.py`). In force means marked and on the default branch; lint on a branch treats the branch's marks as they will be once merged. Ending a successor never revives the record it replaced. Standing is recomputed in full on each index refresh; `expired` is computed only at query time, never in lint.

A living standard stores where it stands once in force, and is in force once a Decision backing it is ratified. It is in force part by part: a Decision's header entry may name in `backs_section` the heading of the part it backs, and that part is in force once one of its own Decisions is ratified; a part naming none takes the standard's standing (`decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it`).

## Backlog Item

An idea, improvement, gap or debt, kept so it can be resumed without re-deriving its context.

- **Fields:** `record-kinds.yaml`, kind `backlog_item`. `trigger` says what makes it worth doing, or `on-request`. It cites at least one record, in the `cites_` field of the record's kind (`cites_decisions`, `cites_backlog_items`, `cites_guidelines`, `cites_patterns`, `cites_guardrails`, `cites_registries`; `required_any_of`, `FIELDS_ALLOWED`); `engine-record new backlog --cites <UUID>` writes each in its field, its kind and title copied.
- **Slug:** words only, with no scope or category, unique in the repository.
- **Sections:** as declared; Intended Shape when known.
- **Retired** by deleting the file in the change that resolves it; the pull request names what resolved it. Citations and reference objects written before still resolve, against the item as last committed (`REF_RESOLVES`, `REFERENCE_RESOLVES`).

## Registry

A closed vocabulary (`registries/{slug}.md`) or an index of a tree (`{tree}/registry.md`).

- **Fields:** `record-kinds.yaml`, kind `registry`. `governed_by` names, as reference objects, the Decision and guideline that govern this registry alone; what governs every registry is the kind's `governed_by` in `record-kinds.yaml` and is never repeated here (`guideline:finding-context` § Rules).
- **Body:** one sentence on what it holds, then a table whose first column holds each value in backticks. A vocabulary is a standard, so its sentence cites the Decision that backs it (`STANDARD_BACKED`). An index lists each record as `kind:slug`; `engine-lint` checks that it lists exactly the records in its directory (`REGISTRY_SYNC`).
- **A table that only gains rows is merged by union**: its path is listed with `merge=union` in `.gitattributes` (the kernel's and every scaffolded engine's list `decisions/registry.md`), so two pull requests that each add a row never conflict. Union keeps both sides of an edit and brings a deleted row back, so `engine-lint` checks every such table after the merge: no first-column value twice, and rows in order of the date their slug begins with, else of the whole first cell (`TABLE_ORDER`). `engine-record sort-tables` re-sorts them and drops rows listed twice word for word. A table whose rows are edited or deleted often is never merged by union. Git applies the attribute in a local merge; where a host reports a conflict between two requests that each added a row, merge the default branch into the request locally and union resolves it (`decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages`).

## Guardrail

One narrow question the review battery answers about a change, with the checklist that decides it (`guideline:review-battery` § What Qualifies as a Guardrail). The kernel's are selectable by every engine; an engine adds its own under slugs the kernel does not use, and a slug defined by both is refused.

- **Fields:** `record-kinds.yaml`, kind `guardrail`. `governed_by` names what governs this guardrail alone; `enforces` the standards (guidelines, registries, Decisions) whose rules its checklist checks; `mechanism` the repository paths that carry it out beyond the checklist (a hybrid guardrail's code, a blind reader's template), each checked to exist (`REF_RESOLVES`). `unsigned_changes_only` makes it gate only Changes nobody signs, and run beside signed ones only during a signing trial, never blocking (`decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned`).
- **Sections:** the question, as the first paragraph; then the declared sections, in order. A `blind-reading` guardrail adds Reader Instructions, which its readers receive.
- Which repository runs a guardrail, and on which of its paths, is that repository's `.engine-review.yaml`, never the record (`guideline:review-battery` § Selecting Guardrails).

## Guideline

A standard: how a kind of work is done and how to decide within it, complete enough to follow without opening a Decision (`decision:2026-12-06-standards-live-in-guidelines-and-decisions-explain-them`). Binding statements are written in it as such, each naming the lint check or guardrail that enforces it when one does.

- **Fields:** `record-kinds.yaml`, kind `guideline`. `governed_by` names only Decisions (`STANDARD_GOVERNED_BY_KIND`): those that govern and explain this guideline alone, none its kind's `governed_by` names (`guideline:finding-context` § Rules, 5); it cites guidelines in `cites_guidelines` and declares no `cites_decisions`, so a Decision named in its header is in `governed_by` (`FIELDS_ALLOWED`); at least one Decision is named in the header or the text (`STANDARD_BACKED`).
- **Body:** the work it governs, as the first paragraph; then sections named for what they hold. A choice the conditions settle without weighing takes the decision-table form (`guideline:writing-records` § Decision Tables). A Decision may explain a guideline, but never holds a standard the guideline lacks.

## Pattern

A standard that states one shape to apply: the fields of a message or a file and what each holds, a format, a schema, how a name is formed, a function's signature. A guideline guides how work is done and how to choose; a pattern is applied as stated, and a guideline that needs a shape cites the pattern (`guideline:writing-records` § Guidelines and Patterns; why: `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`).

- **Fields:** `record-kinds.yaml`, kind `pattern`: `scope`, `standing`, `pattern_type` (a value of `registry:pattern-types`, which standard modules and engines extend: `guideline:record-kind-standard` § Pattern Types), and optionally `governed_by` and `cites_guidelines`, as for a guideline (§ Guideline) and `principles`; the code that reads or writes the shape is named in its prose.
- **Home:** `patterns/{pattern_type}/{slug}.md`; a pattern sits in the directory its type names (`HOME_FIELD`). Created with `task record -- new pattern --slug … --title … --pattern-type …`.
- **Sections:** Applies To (what the shape is of, who writes and reads it), Shape (complete; a shape with several parts gives each a `###` heading), Example (one conforming instance), and optionally Conformance Question: one closed question, quoted, that a check asks of an instance.

## Checklist

A standard that holds closed questions asked together of one subject (an input received, a piece of work before it is handed on, a release) at one named point, with the fixed outcome when one is answered no. A change in review is not its subject: the battery's checks of a change are guardrails. When to create one rather than a guardrail, a pattern or a guideline: `guideline:writing-records` § Choosing a Record's Kind; why: `decision:2026-12-09-record-kinds-are-chosen-by-a-stated-test`.

- **Fields:** `record-kinds.yaml`, kind `checklist`: `scope`, `standing`, and optionally `enforces` (the standards its items check the subject against), `cites_decisions` (the Decisions that back it; `STANDARD_BACKED`) and `principles`.
- **Home:** `checklists/{slug}.md`, listed in `checklists/registry.md` where that index exists. Created with `task record -- new checklist --slug … --title …`.
- **Sections:** Applies To (the subject, the point it is asked at, who asks it), Items (numbered closed questions in the order asked, each naming the standard it is decided against, a pattern's Conformance Question asked rather than restated), When an Item Fails (whether asking stops at the first failure, what is returned or recorded and to whom, what may proceed meanwhile). Where its runs must be tracked, a `procedure` step applies it.

## Fact

One stable fact, or a few that change together, that an agent concluded from sources and wrote to be used without opening them. A source is what a tool saved as received and is never edited; a fact cites its sources and is kept current, and a fact that changes is a new fact that replaces the old. Any repository may hold facts. Why: `decision:2026-12-08-a-fact-is-concluded-from-sources-and-kept-apart-from-them`.

- **Fields:** `record-kinds.yaml`, kind `fact`: `scope`, `standing`, `concluded_on`, `cited_sources` (required: the records it was concluded from), and a recheck point, `recheck_on` (the day after which it is due), `recheck_when` (the event that would change it), or both; optionally `supersedes` and `cites_decisions`. Whether a fact is due is computed when it is read, never stored.
- **Home:** `facts/{slug}.md`. Created with `task record -- new fact --slug … --title … --source <uuid> --recheck-on …|--recheck-when …`.
- **Sections:** Fact (the fact, usable on its own), Basis (how it follows from its sources, outside facts cited per `guideline:sourcing-and-citation`).

## Run Log

One review-battery run (`guideline:review-battery` § Run Log): a YAML file, not Markdown, since it holds data and no prose. An event: time-ordered and never cited by name, so it has no slug and no title, and its file name is its time, branch and UUID (§ Procedure and Procedure Run). Never edited once committed (`RUN_LOG`).

- **Fields:** `record-kinds.yaml`, kind `run_log`; the shape of `lint`, `guardrails`, `catches` and `cost`: `guideline:review-battery` § Run Log. `ran_at`'s UTC date and minute, then `run_log_uuid`, name the file, so runs in the same minute never collide.

## Procedure and Procedure Run

Ordered steps a session carries out, and one run of them (`decision:2026-12-02-a-procedure-declares-steps-and-a-run-records-them`). YAML files, holding data and no prose. A procedure is a run-tracked use of a `repeatable-procedure` pattern, whose steps are the pattern's steps and whose `governed_by` names the pattern; or an ad hoc procedure with no pattern, still written to this form, whose `governed_by` names where its steps' meanings are stated. An extending procedure's `governed_by` names what states its own steps' meanings. When to write a procedure rather than only the pattern: `guideline:writing-records` § Choosing a Record's Kind, rule 3.

- **Fields:** `record-kinds.yaml`, kinds `procedure` and `procedure_run`; the rules below are what lint checks (`PROCEDURE`, `PROCEDURE_RUN`).
- **A procedure** is `procedures/{slug}.yaml`: `procedure_uuid`, `procedure_slug`, `title`; optionally `extends_procedure_slug`, `governed_by` (reference objects naming what governs this procedure alone), `step_states`, `skip_reasons` and `steps`. `steps` lists the steps in order, each `{step_slug, after}`; `after` names the steps beside it that must be closed first. A step's slug is unique in the whole procedure. `step_states` maps each state the procedure names to an outcome, `done` or `skipped` (`registry:procedure-step-outcomes`); `pending` is every procedure's own state and is never declared. `skip_reasons` maps each reason a step may be skipped for to its meaning; a session's context, budget or wish to stop is never one.
- **Structures.** A step may hold one of three structures, each holding steps that may hold structures in turn: `branches` maps two or more branch slugs to their steps (`[]` for none), and only the branch taken is owed; `repeat: {steps, until, at_most}` holds `until` (a one-line condition), `at_most` (a whole number) or both, and ends when the run records that `until` held after a closed repetition or when `at_most` repetitions are closed; `for_each: {items, steps}`, where `items` says in one line what the list holds, and a recorded list of none closes the step. A step inside a structure is named by its path: the structure's step, the branch, repetition (from 1) or item, then its own slug (`route/approved/publish`, `review/2/read`, `publish-each/site/post`). A structure's step is closed by its steps, never by a state of its own; it may be skipped whole before it begins.
- **Extending.** `extends_procedure_slug` names the one procedure extended; its steps, states and reasons are inherited and the extender's are added after them. An inherited name is never redeclared. Procedures resolve against the kernel's, then each selected standard module's (`provides.procedures`), then each standard module's the repository holds, then the repository's own `procedures/`, and a slug is declared once among them (`guideline:engine-extensions` § Procedures From a Package).
- **Every step can be closed.** A resolved procedure has at least one step, a state whose outcome is `done`, a state whose outcome is `skipped`, and a skip reason; each `after` list names steps beside it without a cycle; and every repeat can end.
- **A run** is an event: `procedure-runs/{YYYY-MM-DD}-{HHMM}-{procedure-slug}-{procedure-run-uuid}.yaml`, named by its start in UTC, then its time-ordered UUID, so runs started in the same minute never share a name. It has no slug and no title: `procedure_run_uuid`, `procedure_slug`, `started_at` (in UTC), `started_in_session_id`, and `recorded_steps`, which maps each recorded step to `{state}`, plus `reason` when the state's outcome is `skipped`; a step holding a structure maps to `{branch, recorded_steps}`, `{repetitions: [recorded steps, …], until_held: true}` (`until_held` only once it holds) or `{items: {item: recorded steps}, appended_items: [{item_slug, appended_at, appended_in_session_id}, …]}` (`appended_items` only once an item is appended, naming each item added to the list after it was first recorded, when, and by which session). A step not recorded is pending. A step is recorded `done`, or a structure begun, only once every step it waits on is closed. No two runs share a UUID.
- **What a session owes** is the open steps of the runs it started (`started_in_session_id`), each after the steps it waits on: a pending step; a branch not yet chosen; a list of items not yet recorded; the next repetition of a repeat that has not ended (or the record that its `until` holds); and, inside each branch taken, the last repetition and every item, appended ones included, their own open steps. A session that appended items to a run another session started also owes those items' open steps. A run whose procedure no longer resolves is still owed, and named with the reason. A run file that cannot be read or does not hold a run is owed by every session, named with what is wrong and how to repair it.
- **`engine-procedure`** writes runs: `start PROCEDURE --session-id ID`; `record RUN STEP STATE [--reason R]` (recording inside the repetition after the last begins it); `choose RUN STEP BRANCH`; `items RUN STEP [ITEM …]`; `append RUN STEP ITEM … --session-id ID`; `until RUN STEP`; `open --session-id ID`, exiting 1 when anything is owed or any run file cannot be read. A branch or a list of items may be recorded again only while nothing is recorded inside it. Items may be appended to a recorded list at any time, even after every earlier item is closed: the items already listed, and what is recorded for them, stay as they are, and the step is open again until each appended item's steps are closed. Each command refuses a change that adds a problem lint would report, locks `procedure-runs/` while it reads, changes and rewrites the run, and writes the run whole in one step. A message telling a session to run a kernel tool names it as `uv run --frozen engine-…`, since the tools are not on the shell's PATH.

## Member

A person the group's engines serve (`guideline:members-and-grants` § Members). Living: edited in place when the member leaves.

- **Fields:** `record-kinds.yaml`, kind `member`. `member_status` (`registry:member-statuses`); `left_on` exactly when the status is `left` (`MEMBER_STATUS`); `signing_keys`, the member's public SSH keys that sign statements (`MEMBER_KEYS`; `guideline:members-and-grants` § Signed Statements).
- **Slug:** a handle, never a name, an account or an address. The title is the member's role.
- **Sections:** as declared.

## Grant

Capabilities given to one member, in statements (`guideline:members-and-grants` § Grants). Sealed: ended only by a later grant that supersedes or retires it, by its `expires_on`, or by its holder leaving.

- **Fields:** `record-kinds.yaml`, kind `grant`. `statements` is a list of `{effect, capabilities, within, conditions}`, its shape checked by `GRANT_STATEMENTS`; `basis` (`registry:grant-bases`); `starts_on` equals the slug's date (`SLUG_DATE`).
- **Slug:** `{YYYY-MM-DD}-{words}`, dated by `starts_on`, never naming the member.
- **`ratified`:** signed under `grant-capability`; a root's mark names no grant, and every other grant's names the signer's own (`GRANT_CHAIN`, `GRANT_ROOT`).
- **Sections:** as declared.

## Content Uses the Record Kinds

Every piece of content is a record of a registered kind, written from that kind's template, at its kind's home: a Decision, a backlog item, a registry (a vocabulary, an index, or a definition of kinds such as this one), a guardrail, a guideline, a pattern, a checklist, a principle, a procedure, or a kind an engine or a standard module declares. Nobody creates a free-form content file of a type no kind registers, such as a `docs/` page; content that fits no kind waits for a kind to be declared (`decision:2026-12-06-content-uses-the-registered-record-kinds`).

- **What is not content:** a navigation `README.md`, a template (`*.template.md`), Claude Code's own files, anything under a directory whose name starts with a dot, and the files of a standard module, which its own manifest governs.
- **Checked:** in the governed directories, a Markdown file at no kind's home is `UNRECOGNIZED_RECORD`; anywhere else, a Markdown file that is none of the above and no record is `CONTENT_OUTSIDE_KINDS`. `content_exempt_paths` in `.engine-lint.yaml` lists files and directories whose Markdown is not content (test fixtures) or is waiting for its kind, each with its reason.
- **Files a record owns:** only in a workspace, a file a record lists in its `owned_files` field, inside the record's folder, is part of that record and is not content; a listed file outside the folder is `OWNED_FILE_IN_FOLDER` (`decision:2026-12-09-a-record-owns-the-files-it-lists-in-a-workspace`).
- **Where a kind's records may sit:** a kind declared with `repository: workspace` or `group` has records only in a workspace, a repository whose `.engine-lint.yaml` names its `workspace_identity_file`. Anywhere else a file at that kind's home, in or out of the governed directories and inside a standard module too, is `KIND_REPOSITORY`, which fails closed: `.engine-lint.yaml` cannot set it below blocking.

## Consideration

One pass of research on a question, held in a workspace's working-paper folder (`working-papers/{slug}/`, the folder's name its slug, a later pass ending `-2`, `-3`). Its record sits in that folder and every file there inherits it, so `engine-context-retrieval` reads the folder's papers as one consideration without front matter on any of them. Working papers never live in the kernel or an engine; the kernel declares the kind.

- **Fields:** `record-kinds.yaml`, the kind declared `folder_record: true`; tools find it by that flag, never by its name, so a rename changes only its declaration and its template's file name. `standing` from `registry:standings`; `concerns`; `earlier_pass`, the pass this one follows, from which the pass number is counted and never stored; `prior_work`, earlier work in another consideration or a record that this pass starts from.
- **Section:** Question, the question this pass answers. The findings live in the folder's files.
- **Created** by `engine-record new consideration --slug … --title … --concern …` (`--earlier-pass`, `--prior-work`, each a UUID). A folder with no record is still read as a consideration, its passes inferred from folder names; the tool's answer says which.

## Text in Any File

Every scanned file is checked for secrets (`SECRET_SHAPE`), the terms the maintainer has ruled out (`FORBIDDEN_TERM`) and, in an engine that overrides a kernel term, the overridden phrase (`TERM_OVERRIDE`, a warning; the override itself is `TERM_OVERRIDABLE`; `guideline:engine-extensions` § Overriding a Term). In Markdown outside `prose_citation_exempt_dirs`, every relative link resolves (`LINK_RESOLVES`) and every backticked `kind:slug` of a declared kind names a record, a retired record, or an entry of `pending_citations` (`REF_RESOLVES`); no date stands right after it or after a reference object (`DATE_BESIDE_REFERENCE`). Inside a record, a citation names its record's current name: a renamed record's former name, found by the UUID its deleted file held, is reported with the current one (`REF_FORMER_NAME`), and a sentence that states a relation to another record (supersedes, revises, extends, retires, enforces, implements, is governed by or builds on it, the citation within a few words after the word) has a typed field naming that record, unless the kind's declared `governed_by` names it (`RELATION_IN_PROSE`, a warning) (`guideline:finding-context` § Rules). A record is cited in prose by `kind:slug`, never by its bare slug: a backticked word equal to a record's slug is flagged (`BARE_SLUG`) unless it is also a vocabulary value, a field name, a record kind's name, a key of the repository's `.engine-lint.yaml`, `.engine-review.yaml` or `context-recipes.yaml`, or an installed command's name (`decision:2026-12-07-a-bare-slug-in-prose-is-flagged-unless-it-is-an-ordinary-word`). Lint reads history in bulk: one `git log --no-renames --diff-filter=D` per run lists every deleted file, which resolves retired `kind:slug` citations by path; only when a reference object names a UUID not present does one `git cat-file --batch` read those files' last texts, and only texts naming such a UUID are parsed (`benchmarks/history_at_scale.py`). A shallow clone resolves only what its history holds.

## Citing Sources

A citation is dated only where nothing else says which state of its source was read (`decision:2026-12-03-a-citation-is-dated-only-where-its-source-may-change`).

- **A record:** its reference alone, never a date beside it; the record carries its own (`DATE_BESIDE_REFERENCE`).
- **A ruling:** the record that holds it, a Decision or a ruling, never a conversation's date. A ruling reaches a repository as a record.
- **An internal document that changes:** its version, or its commit where it has none; one day can hold several versions.
- **An external source that may change:** the date it was read, the only marker of the state read. One that cannot change in what is cited (a release by its version, a fixed commit) needs no date.

## Engine Identity

`engine.yaml`, at an engine repository's root. Written once by `engine-scaffold`.

| Field | Holds |
| --- | --- |
| `engine_uuid` | Version 4, minted at generation; never changes. A fork mints a new one |
| `engine_slug` | The handle, cited as `engine:{slug}`; the repository is `{slug}-convergence-engine` |
| `engine_name` | The readable name |
| `engine_purpose` | The discipline in one sentence |
| `engine_version` | `MAJOR.MINOR.PATCH`, quoted |
| `produced_result_kinds` | The result kinds the engine rules. Empty until it rules one, so a steward routes nothing to it. Two engines of one published list that produce the same result kind overlap: `engine-catalog generate` refuses the list, and a steward runs the same check when it installs an engine (`guideline:finding-what-other-engines-provide` § Overlap) |
| `standards_slots` | Optional, after the fields above. The jobs a standard does for the engine, each `{slot_slug, required, default_module}`, the last two optional: `required: true` when the engine cannot work where nothing fills the slot; `default_module`, when the engine has a default for the slot, pins it exactly: `{module_slug, module_uuid, source_slug, url, rev}`, `rev` its release tag or a full commit |
| `standards_default_bundle` | Optional, last. A bundle of the engine's defaults, tested together: `{bundle_slug, bundle_uuid, source_slug, url, rev}`. The engine never loads its defaults for itself (§ Standard Module Selection and Lock, Engine Defaults) |

Which capability signs each kind is stated once, in its declaration's `signed_by`; the engine identity file names no roles.

A name or a UUID is a claim, not proof. Proof of an official engine comes from a signed official list at release (`backlog:release-identity`).

## Workspace Identity

`workspace.yaml`, at a workspace's root, names the workspace a reference object's `workspace_uuid` points to (`guideline:members-and-grants` § Where Members and Grants Are Read). Checked where `.engine-lint.yaml` names it in `workspace_identity_file` (`WORKSPACE_IDENTITY`).

| Field | Holds |
| --- | --- |
| `workspace_uuid` | Version 4, minted by `engine-record mint-uuid standing`; never changes |
| `workspace_slug` | The workspace's handle |
| `workspace_name` | The readable name |

## Standard Module Manifest

`module.yaml`, in a standard module's own directory. Why standard modules are declared, pinned and loaded this way: `decision:2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel`; how to write, release, require and cite them: `guideline:standard-modules`. Checked in the repository that holds the standard module by `MODULE_MANIFEST`, with the standard module's record-kinds declaration checked against the kernel's kinds (`EXTENSION_DECLARATION`, `FIELD_COLLISION`, `DATE_FIELD_SUFFIX`) and read so that its records are linted there; by `MODULE_REQUIRES` (no ring among the standard modules held), `MODULE_DEPTH` (each standard module's depth and closure size, a notice), `STATEMENT_CITATION` (§ Statements), `FACET_REGISTRY` and `FACET_MANIFEST` (§ Facets and Conditional Parts) and, where `module_placement_root` is set, `MODULE_CLASSIFICATION`.

- **A standard module is wherever its `module.yaml` is**, at any depth; tools find standard modules by walking, so standard modules may be grouped in directories and regrouped with `git mv`. The directory is named for the standard module's slug, and a slug names one standard module in its repository. A standard module never sits inside another.
- **Nothing outside a standard module names it by path**, only by its UUID and slug. `module_uuid` is minted once with `engine-record mint-uuid standing` and never changes.
- **A standard module is never deleted.** Ending one sets its `standing` to `superseded` (naming its `successor_module`) or `retired`, so whoever selected it is told why, not "not found".
- **A record inside a standard module** (a Decision on why the standard is shaped so, a registry it owns) sits at its kind's home relative to the standard module's directory and carries the standard module's slug as its `scope` (§ The Record Header, 8). Other files in the standard module are its content and are not read as records.
- **No version in any file.** A standard module is released at the tag `{module_slug}-{MAJOR.MINOR.PATCH}`, and tools read its version from the tag.

| Field | Holds |
| --- | --- |
| `module_uuid` | Version 4, minted once by `engine-record mint-uuid standing`; never changes |
| `module_slug` | Words joined by hyphens; the directory's name; names one standard module in its repository |
| `module_name`, `module_purpose` | One line each |
| `standing` | From `registry:standings`; a standard module is never deleted, only `superseded` or `retired` |
| `successor_module` | `{module_uuid, module_slug}`; present exactly when `standing` is `superseded` |
| `module_publisher` | Reserved: null or the publisher's slug |
| `defines_result_kind`, `supply_by_person_allowed` | For a standard module that defines a result kind: its slug, and whether a person may supply one |
| `fills_slots` | Optional. The slots (jobs) the standard does, by slug, each defined in a slot registry in force (§ Slots) |
| `classifications` | Optional. `domain`: the lines of work whose practice it governs, a set, none when it holds in every line of work; and, keyed by the name the publisher's domain registry gives it, each of those domains' sub-classification values (`ecosystem: [python]`). Values are registered and placement checked where the standard module is written (`MODULE_CLASSIFICATION`) |
| `provides_types` | Optional. Type values it defines, each `{type_slug, acting_engine_slugs}`: the engines that must act on it (§ Types Across Engines) |
| `fulfils_types` | Optional. Type values it says how to build, each `{type_slug, engine_slug}` and, where fulfilments differ by sub-value, `variant_slug`, one of its own sub-values |
| `requires` | Standard modules whose statements or records it cites, or whose facet registry defines a facet instance it names, each `{module_uuid, module_slug}`, never a version |
| `asserts_facet_instances` | Optional. Facet instance slugs that selecting the standard module puts in force (§ Facets and Conditional Parts) |
| `requires_facet_instances` | Optional. Facet instance slugs that must be in force wherever it is, else the lock refuses |
| `conditional_parts` | Optional. The facet instances it has conditional parts for, each `{facet_instance_slug}` with, optionally, `cites_modules` (standard modules its parts cite, `{module_uuid, module_slug}`, required in force with the facet instance) |
| `retired_statements` | Optional. The words of statement identifiers it has retired, never reused (§ Statements) |
| `provides` | Paths inside the standard module: `record_kinds` (its declaration), `templates`, `guardrails`, `procedures` (each a `{procedure_slug}.yaml`); `check_providers`, each `{provider_slug, provider_api_version, python_path, entry_point, check_ids}`; and `closed_question_providers`, each `{provider_slug, provider_api_version, python_path, plan_entry_point, conclude_entry_point, check_ids}`. A check ID is declared by one provider |

**Check providers.** Provider API version 1 is a function the manifest names: `entry_point` (`package.module:function`), imported from `python_path` (a directory in the standard module), called as `check_records(root, module_root, record_paths)` with the repository being linted, the standard module's files and the repository's records of the kinds the standard module declares. It returns `(check_id, path, message)` for each finding, under the check IDs its manifest declares, never the kernel's or another provider's. It runs in the kernel's environment, so it imports only the standard library, the kernel's dependencies and what is under its `python_path`. One rule holds for every provider (`decision:2026-11-26-record-kinds-are-extended-by-declaration`): it is code in a standard module, never an installed distribution. It runs only where the repository lists it under `extensions:` in `.engine-lint.yaml`, which also sets its checks' severities. A selected standard module's provider runs from the cache, bound to the locked commit and digest; a standard module the repository holds (an engine's own checks) runs from the commit being linted. A provider that fails to load, raises, or reports outside this contract stops lint, naming it.

**Closed-question providers.** A standard module's checks that ask one yes-or-no question per item (`decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates`). Closed-question provider API version 1 is two functions the manifest names, imported from `python_path` as a check provider's is and under the same one rule. `plan(root, module_root, record_paths)` returns `{checks, items, findings}`: each check `{check_id, question, yes, no, review_agent_instructions}`, its question, what each answer covers, and what a review agent does to answer it (its review-agent form, so the check always runs, with or without the service); each item `{check_id, path, at, item, state}`, one question about one item, asked against `state`; and `(check_id, path, message)` for each finding settled without a question. `conclude(root, module_root, decided)` receives the settled answers, each `{check_id, path, at, answer, passage}` with `answer` `yes` or `no` and `passage` the passage that decided it (the review agent's quotation, or the item the service judged), and returns findings, each quoting its passage. `engine-review closed-questions` runs them (`guideline:review-battery` § Standard Module Closed-Question Guardrails); a provider outside this contract stops the run, naming it (`src/convergence_engine_kernel/modules/closed_question_providers.py`).

## Statements

Every statement of a shared standard starts, at the start of its Markdown line or list item, with its permanent identifier `` `{module_slug}#{words}` ``; any other identifier in backticks in a standard module's Markdown is a citation. Where standard modules are written, a standard module defines each statement once, retires none it still defines, and cites only itself or a standard module it requires directly, with each cited statement of a standard module held there defined and not retired (`STATEMENT_CITATION`). When a lock is written, every citation must resolve inside the lock and not be retired.

## Slots

A slot is a job a standard does (`function-decomposition`, `test-coverage`). A standard module names the slots it fills (`fills_slots`) and, when it is for particular values of a domain's sub-classification (ecosystems), those values (`classifications`), judged by its core alone: a conditional part never classifies.

- **A slot registry** is a registry at `registries/slots.md`, in a standard module in force or in the selecting repository. Each row: the slot in backticks, what it takes in backticks (`registry:slot-cardinalities`: `one`, `one-per-variant`, `many`), a definition, and a test of membership. A slot defined in two registries in force takes the same cardinality in both, or the tools stop.
- **The rules,** checked at the root and in each project by `engine-module` when it locks and by the tools when they load: every slot filled is defined in a registry in force; a slot that takes `one` has one filler; a slot that takes `one-per-variant` has at most one general filler and one for each sub-value, a standard module with several counting for each; a slot that takes `many` has any number; and every slot an engine working there requires (`engines`, `required_slots`) is defined and filled.
- A standard module that fills a slot usually requires the standard module that holds its slot registry, so selecting it brings the definition with it.

## Types Across Engines

Why: `decision:2026-12-08-types-cross-between-engines-standards-through-the-lock`. Checked at the root and in each project when the lock is written and loaded, and by `engine-module types --uses` when a design changes: a type value has one provider in force; for every provided value and every engine working there (`engines`) among its `acting_engine_slugs`, exactly one standard module in force fulfils it for that engine, one per `variant_slug` where fulfilments name one; a design uses only provided values. A fulfilment of a value nothing in force provides is a notice.

## Facets and Conditional Parts

Why: `decision:2026-12-09-facets-make-standard-modules-composable`; how to write them: `guideline:standard-modules` § Facets. A **facet type** is an axis of the work (`payload-format`, `datastore`, `paging-style`) and a **facet instance** is a value of it that is selected (`payload-format-json`, `datastore-dynamodb`); both are facets (`registry:terms`). Several instances of one type may be in force at once: nothing makes them exclusive. In force means the instance occurs at the root or in the project; a conditional statement binds only the items that pass its instance's membership test.

- **A facet registry** is a registry at `registries/facets.md`, in a standard module or in the selecting repository, as slots are. Each facet type is a level-2 heading `` ## `{facet_type_slug}` ``, its definition in the paragraph below, then a table of its facet instances, `| Facet instance | Definition | Membership test |`, each instance's slug `{facet_type_slug}-{value}` in backticks (`FACET_REGISTRY` where it is written). Slugs are never renamed or reused. A standard module whose registry defines facets asserts no facet instance. A facet type and a facet instance are each defined once among everything in force.
- **A standard module names facet instances** in `asserts_facet_instances`, `requires_facet_instances` and `conditional_parts`; each is defined in its own facet registry or in that of a standard module it requires directly (`FACET_MANIFEST`).
- **A conditional part** is text of one record of its standard module, applied only while its facet instance is in force: `conditional-parts/{facet_instance_slug}/{record path}`, where the record path is the extended record's path in the standard module. It is never a record: no front matter, and it starts with a level-2 heading naming its condition. It adds statements and replaces none. The tree and `conditional_parts` agree both ways, and every part extends a record that exists (`FACET_MANIFEST`).
- **Citations.** A core cites only core statements. A conditional part cites core statements, statements of conditional parts for its facet instance, and statements of the standard modules its entry names in `cites_modules` (`STATEMENT_CITATION`). When the lock is written, a core citing a statement defined only in a conditional part is refused whatever is in force, and so is a citation from applied text to text not applied.
- **Rules where two or more facet instances meet** have no mechanism of their own (`backlog:facets-deferrals`); how to write a shared rule: `guideline:standard-modules` § Facets.
- **Reading.** The cache keeps every standard module whole. The loader and `engine-context-retrieval read` hand a session each record's core with its applied conditional parts appended, each under a line naming its facet instance; the context index of a standard module leaves `conditional-parts/` out, so no part is ever found on its own (`src/convergence_engine_kernel/modules/facets.py`).
- **A repository's own records** take conditional parts the same way, in a `conditional-parts/{facet_instance_slug}/{record path}` tree at the root or a project's root, applied by the facet instances of the lock in force there (`FACET_MANIFEST`).

## Bundles

A bundle is a published selection: `bundle.yaml`, in a directory named for its slug, at any depth in its publisher's repository, found by walking as a standard module is. Checked by `BUNDLE_MANIFEST` where it is published.

| Field | Holds |
| --- | --- |
| `bundle_uuid` | Version 4, minted once by `engine-record mint-uuid standing`; never changes |
| `bundle_slug` | Words joined by hyphens; the directory's name |
| `bundle_name`, `bundle_purpose` | One line each |
| `standing` | From `registry:standings`; a bundle is never deleted, only `superseded` (naming `successor_bundle`, `{bundle_uuid, bundle_slug}`) or `retired` |
| `sources`, `modules` | As in a selection; at least one standard module. A bundle never names another bundle |
| `facet_instances` | Optional. As in a selection: the facet instances selected with its standard modules, each `{facet_instance_slug}`. A named stack (aws-serverless) is a bundle with its facet instances |

A selection names a bundle at a tag or a full commit, and its standard modules join the selection's, each locked with `from_bundle`. A standard module the selection selects itself (the same UUID or slug) keeps the selection's pin; a member in the selection's `without` is left out; two bundles that pin one standard module differently stop the lock until the selection selects that standard module itself. A bundle's source is matched to the selection's by URL, and a source slug names one URL. A bundle carries no version: its tag and commit pin it.

## Standard Module Selection and Lock

What a repository selects, what each pin resolved to, and where the files are kept.

- **`selected-modules.yaml` at the root**, written by `engine-module add` or a person, is in force everywhere in the repository: `sources`, each `{source_slug, url}` with an `https://`, `ssh://`, `user@host:path` or `file:///` URL; `modules`, each `{module_slug, module_uuid, source_slug, rev}`, where `rev` is the standard module's own release tag `{module_slug}-{MAJOR.MINOR.PATCH}` or a full commit, never a branch or another tag. Optionally: `bundles`, each `{bundle_slug, bundle_uuid, source_slug, rev}` (§ Bundles); `facet_instances`, each `{facet_instance_slug}` (§ Facets and Conditional Parts); `without`, standard modules `{module_uuid, module_slug}` left out; and `engines`, each `{engine_slug, engine_uuid, required_slots}`, the engines that work here and the slots each requires (written by `engine-module defaults`).
- **A project** is a directory below the root with a `selected-modules.yaml` of its own, in the same shape. Its standard modules and bundles may name the root's sources; a source slug names one URL in both. What is in force in the project: the root's standard modules, less those its `without` names and those one of its own standard modules replaces (the same UUID, the same slug, or a slot they share that takes one standard module, or one per sub-value where they share one), then its own. The engines working there are the root's and its own. The facet instances in force there are the root's selected ones, its own, and those asserted by the standard modules in force there; a project cannot drop a root facet instance. A project never sits inside another. `engine-module add --project DIR` makes a directory a project.
- **`selected-modules.lock`**, beside each selection, written only by `engine-module lock` and committed: `selection_sha256`, the digest of the selection files it was written from (the root's, then the project's); `bundles`, each bundle in force there with its selection's values, the source's `url`, the `commit` its pin resolved to, its `path` at that commit and the `content_sha256` of its `bundle.yaml`; `facet_instances`, each facet instance in force there with `facet_type_slug`, `defined_by` (the module UUID whose registry defines it, null for the selecting repository's own), `selected` (a selection lists it), `from_bundle` (the bundle that listed it, when no selection did: the project's bundles first, then the root's, each in the order its selection lists them) and `asserted_by` (the module UUIDs that assert it); and every standard module in force there, each with its selection's values and the source's `url`, the `commit` the pin resolved to, the standard module's `path` at that commit (valid only with it), its git `tree`, the `content_sha256` of its files, `from_bundle`, the UUID of the bundle it came from, and `required_by`, the UUID of the standard module whose `requires` brought it in (both null when selected directly). A project's lock lists the root standard modules and bundles in force there too, so a tool given it needs nothing else.
- **No file here counts its shape.** A manifest, bundle, selection or lock carries no format number: a key the reader does not know is refused, naming `uv run --frozen engine-migrate`, which brings a file in an older shape up to date (`guideline:shapes-and-migrations`). Migrating a selection changes its digest, so `engine-module lock` runs after it.
- **A lock is closed.** `engine-module lock` and `add` walk `requires` from what is selected there, level by level, fetching each level in one pass: a required standard module nothing selects is taken from its requirer's source at the release the previous lock took (unless `--update` names it), else at its newest release tag. A standard module the selection leaves out (`without`) is never brought back. The closed lock is then checked in one pass: requirements met, no ring, every cited statement resolved in applied text and not retired, no principle slug twice, the slot rules, the type rule and the facet rules (§ Facets and Conditional Parts). Facets never bring a standard module in, so the closure needs no second pass for them. Nothing reads `requires` at use time.
- **When a lock is out of date.** Exactly when one of the selection files it was written from changes: for the root's lock, the root's `selected-modules.yaml`; for a project's, the root's and the project's. Any other change, at the root or anywhere else, and a merge that leaves those files as they were, leave every lock in force. A merge that changes a selection file stops the tools until `engine-module lock` is run, so two changes that each locked cleanly are never combined unchecked.
- **`.engine-modules/`**, at the root and git-ignored: one partial clone per source and each locked standard module's files, at `modules/{module_uuid}/{commit}/`. A pin's commit is fetched with its directory entries only (`--depth=1 --filter=blob:none`), the standard module is found from directory names, and the selected standard modules' files follow in one batch; a server that cannot filter sends the commit whole.
- **Engine defaults.** `engine-module defaults ENGINE_YAML [--project DIR]` adds the engine's `standards_default_bundle`, leaving out (`without`) each member whose slots are all filled there already; then its `default_module` for each slot still unfilled; then records the engine and its required slots under `engines`. A slot already filled keeps the standard module selected for it. A required slot left unfilled stops the command and writes nothing. Once added, a default is an ordinary pin, replaced by editing the selection.

| Command | Does |
| --- | --- |
| `engine-module add MODULE … --source S [--rev R] [--url U] [--project DIR]` | Selects standard modules at the root or in a project, each `slug` or `slug@rev` (a bare slug takes `--rev`, else its newest release), filling in each UUID from its manifest, then closes and locks once |
| `engine-module defaults ENGINE_YAML [--project DIR]` | Adds the engine's defaults for the slots nothing in force fills, then locks |
| `engine-module lock [--update SLUG]` | Resolves and closes every pin at the root and in every project, checks each closed lock, writes each lock and the cache, and prints the rules' notices and, for each standard module whose pin moved, the statements that changed, appeared or went. `--update` accepts that the named standard module's or bundle's tag now names another commit, or moves a required standard module to its newest release |
| `engine-module types [--project DIR] [--uses TYPE …]` | Shows each type value in force, its provider and its fulfilments; fails naming each used value nothing provides |
| `engine-module sync` | Puts every locked standard module in the cache exactly as locked, fetching only what is missing |
| `engine-module list [--project DIR]` | Shows each standard module in force, whether it is cached, and what it fills, provides and requires; then each facet instance in force, its facet type, and what put it there |
| `engine-module which PATH` | Prints the lock in force for a path: its project's, else the root's |

Commit each selection with its lock; an engine's `task lint` runs `engine-module sync` first.

**What fails loudly.** Resolution never guesses. Each of these stops `add`, `defaults` or `lock` with a message naming what to do, and leaves selections, locks and the cache as they were: a `rev` that is a branch or not a tag at the source; a slug with no directory (naming the new slug when the UUID is found under another one); a slug in two places, or naming a standard module with another UUID; a `rev` that is neither a full commit nor the standard module's own release tag; a malformed manifest, or one whose slug is not its directory's name; a superseded standard module (naming its successor) or a retired one; a provided file missing; a link or anything but plain files in the standard module; a tag that names another commit than when locked (naming `--update`); a requirement nothing in force meets, nothing selects and no release tag offers; a ring of requirements; a cited statement that does not resolve in the lock or is retired; a principle slug defined by two standard modules; a type rule broken; a slot rule broken at the root or in one project (§ Slots); a bundle not found by its slug, carrying another UUID, superseded or retired; two bundles that pin one standard module differently, unless the selection selects it itself; a facet instance selected or named that no facet registry in force defines, or a facet type or facet instance two define; a facet instance a standard module requires that is not in force; a standard module a conditional part in force cites that is not in force; a `without` that leaves nothing out; and an engine default that does not fill its slot. A standard module that only moved directories is found again by slug.

**What the tools load.** `engine-lint` and `engine-review` read only the cache, never the network, and only what the lock lists. They stop (exit code 2) when a lock does not match its selections (by entries or by `selection_sha256`), a locked standard module is missing from the cache or differs from the lock's digest, or what is in force breaks a rule above; `engine-module sync` repairs the cache, `engine-module lock` the rest. From each standard module in force they read its record kinds after the kernel's (a kind name, citation prefix or field type claimed twice stops lint; writing the lock already refuses a kind name or citation prefix that two standard modules, or a standard module and the kernel, declare, naming both), a field's vocabulary from its `registries/{slug}.md` when the kernel has none, its records as targets of references and relationships, and its guardrails beside the kernel's and the repository's. `engine-lint` lints the root, outside its projects, with the root's lock, and each project as a tree of its own with the project's lock and, if the project has one, its own `.engine-lint.yaml`; a project's records may cite the root's. `engine-record ratify` and `sign-statement`, and `engine-review gate`, read the kinds in force where each record sits the same way, and stop as lint does.
