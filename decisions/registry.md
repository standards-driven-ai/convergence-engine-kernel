---
registry_uuid: e0d340cb-7e0e-4c18-820e-cd3e8d7fb3ad
registry_slug: decisions
title: "Decision Registry"
record_schema_version: 1
standing: active
---

# Decision Registry

The kernel's Decisions: rulings on what every engine shares. Each engine keeps its own Decisions in its own repository. Create one with `task record -- new decision --slug … --title …`.

| Decision | Title |
| --- | --- |
| `decision:2026-11-23-only-decisions-must-be-ratified-and-standards-decisions-always-need-a-sign-off` | Only Decisions must be ratified; a Decision that alters the standards layer always needs a sign-off, which may be delegated |
| `decision:2026-11-23-engines-sign-their-evidence-and-the-steward-verifies-it` | Engines produce and sign their evidence; the steward records and verifies it |
| `decision:2026-11-23-a-standard-is-a-ratified-item-in-the-standards-layer` | A standard is an item of the standards layer, governed by ratified Decisions |
| `decision:2026-11-24-records-state-their-pins-and-pin-updates-are-a-separate-process` | Records state the pins they used; pin updates are a separate process; the kernel provider tests |
| `decision:2026-11-24-spend-is-chosen-by-the-group-and-fast-mode-passes-only-reversible-assumptions` | Spend is chosen by the group, fast mode passes only reversible contained assumptions, and a stalled step pauses |
| `decision:2026-11-24-a-change-records-one-change-to-one-thing` | A Change records one change to one thing, split by what it concerns |
| `decision:2026-11-24-a-group-is-described-as-internal-and-external-members-and-responsibilities` | A group is described by internal and external parties, members, responsibilities and relationships; agents are named by their engine |
| `decision:2026-11-24-most-configuration-options-are-advanced` | Most configuration options are advanced: findable, not presented |
| `decision:2026-11-25-record-header-and-identity-fields` | Every record carries its own kind's identity fields |
| `decision:2026-11-25-discipline-module-and-engine` | Discipline, standard module and engine |
| `decision:2026-11-25-engines-are-generated-from-one-scaffold` | Engines are generated from one scaffold that pins the kernel |
| `decision:2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit` | A dependent pull request may pin an unmerged kernel commit |
| `decision:2026-11-25-standards-packages-are-selected-and-composed` | Standards packages are selected and composed by each group |
| `decision:2026-11-25-a-workspace-override-narrows-the-kernel-and-adjusts-a-package` | A workspace override may only narrow the kernel and a safeguard, and may adjust a package either way |
| `decision:2026-11-25-the-kernel-is-pinned-by-commit-until-open-sourced` | Engines pin the kernel by commit until it is open-sourced, then by semantic version |
| `decision:2026-11-25-engines-beyond-the-installed-are-found-through-one-catalog-per-list` | Engines beyond those installed are found through one generated catalog per list |
| `decision:2026-11-25-trade-off-criteria-fall-in-three-tiers` | Trade-off criteria fall in three tiers: Fixed Guarantees, Firm Qualities, Flexible Refinements |
| `decision:2026-11-25-kernel-tooling-is-os-agnostic-where-easy-and-keeps-no-unused-command` | Kernel tooling stays OS-agnostic where easy, Mac first, and keeps no command without a use |
| `decision:2026-11-25-untrusted-input-is-read-in-quarantine-before-any-response` | Untrusted input is read in quarantine, in traceable batches, and a separate flag can halt the response |
| `decision:2026-11-25-usage-costs-are-measured-by-a-tool-that-separates-fresh-from-cached-tokens` | Usage costs are measured by a fast tool, never by agents reading transcripts, and fresh tokens are kept apart from cached ones |
| `decision:2026-11-25-a-ruling-becomes-a-decision-in-its-owning-repository-and-merges-with-its-change` | A ruling becomes a Decision in the repository that owns it, carries the options weighed, and merges with its change |
| `decision:2026-11-25-a-change-goes-to-the-repository-that-owns-it` | A change goes to the repository that owns it, pushed to that repository, and a repository not held locally is pulled to draft it |
| `decision:2026-11-26-decision-slugs-are-a-date-and-words` | A Decision's slug is its date and words, and it is filed by scope, year and month |
| `decision:2026-11-26-status-fields-are-named-per-vocabulary` | Living records store a status named for its vocabulary; a sealed record's standing is computed |
| `decision:2026-11-26-later-records-relate-to-earlier-ones` | Later records supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender |
| `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` | Ratification is one mark, backed by a member's grant of a capability |
| `decision:2026-11-26-the-kernel-record-kinds-and-their-fields` | The kernel's record kinds and their fields |
| `decision:2026-11-26-record-kinds-are-extended-by-declaration` | Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks |
| `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` | Engines cite only the kernel and the standards they select, and state their own boundaries |
| `decision:2026-11-26-a-record-may-reference-another-workspace` | A record may reference a record in another workspace |
| `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Measurement that costs tokens or time is an advanced opt-in |
| `decision:2026-11-26-private-details-are-used-for-their-purpose-and-never-stored-or-published` | Private details in supplied material are used for their purpose in session, never stored or published, and kept from the closed-question service |
| `decision:2026-11-27-the-review-battery-is-a-kernel-tool` | The review battery is a kernel tool, and each repository selects its guardrails |
| `decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates` | Hybrid guardrails ask closed questions, behind two gates on what may be sent |
| `decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned` | A guardrail may run only where nobody signs each Change |
| `decision:2026-11-27-the-blind-readers-run-on-haiku-and-sonnet` | The two blind readers run on two different pinned models, and may run headless |
| `decision:2026-11-27-drafts-warn-at-merge-and-no-migration-edits-sealed-records` | A draft at merge is a warning; the record migration runs once, before release, with no exception to edit sealed records |
| `decision:2026-11-27-a-document-addresses-its-reader-by-what-it-is-for` | A README speaks to a general reader impersonally, guidance addresses the reader as you, and engines are named only when needed |
| `decision:2026-11-27-a-chain-of-engines-may-cycle-only-optionally` | A chain of engines may cycle only optionally; a chain that must cycle is refused |
| `decision:2026-11-27-every-engine-acts-on-confirmed-intent` | Every engine acts on confirmed intent, which may be settled before the engine is called |
| `decision:2026-11-27-a-release-starts-fresh-and-goes-through-a-dedicated-release-repository` | A release starts from a fresh commit and goes through a dedicated release repository |
| `decision:2026-11-29-every-repository-is-licensed-apache-2-0-declared-once-in-reuse-toml` | Every repository is licensed Apache-2.0, declared once in REUSE.toml |
| `decision:2026-12-02-a-procedure-declares-steps-and-a-run-records-them` | A procedure declares its steps, and a run records each one |
| `decision:2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel` | Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache |
| `decision:2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance` | Guardrails are rule-based, closed-question or model-run, never the drafter's own; posture replaces stance |
| `decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work` | A stop guard blocks a session that still owes work |
| `decision:2026-12-03-a-citation-is-dated-only-where-its-source-may-change` | A citation carries a date only when its source is outside the repository and may change |
| `decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave` | A Decision carries its reasons in its options and Rationale, and records hold only what serves them |
| `decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages` | Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release |
| `decision:2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory` | Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory |
| `decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing` | A source records its form, where its information came from, and a standing that lets it fade |
| `decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence` | Until release, foundation work may edit Decisions and kept evidence to match changed structure and names |
| `decision:2026-12-05-templates-and-registries-sit-under-the-standards-directory` | Templates and registries are standards, and sit under the standards directory |
| `decision:2026-12-05-the-context-tool-is-built-in-the-kernel-and-every-context-file-has-metadata` | The context tool is built in the kernel now, and every kind of file holding context has a template with metadata |
| `decision:2026-12-05-agents-and-skills-are-defined-once-and-rendered-per-harness` | Agents and skills are defined once and rendered for each harness |
| `decision:2026-12-06-content-uses-the-registered-record-kinds` | Content uses the registered record kinds and their templates |
| `decision:2026-12-06-standards-live-in-guidelines-and-decisions-explain-them` | Standards live in guidelines, and Decisions explain them |
| `decision:2026-12-06-the-context-tool-answers-record-questions-whole` | The context tool answers questions about a record whole, and the review battery uses it |
| `decision:2026-12-06-an-engine-frames-its-messages-and-checks-them-before-sending` | An engine frames its messages to the steward to a standard, and checks them before sending |
| `decision:2026-12-06-the-consideration-process-is-a-kernel-procedure-and-models-are-pinned-by-discipline-and-grade` | The consideration process is a kernel procedure, and models are pinned by discipline and capability grade |
| `decision:2026-12-06-every-configuration-key-carries-a-description` | Every configuration key carries a description in its registry |
| `decision:2026-12-07-a-bare-slug-in-prose-is-flagged-unless-it-is-an-ordinary-word` | A bare slug in prose is flagged, unless the word is also a value, a key or a tool |
| `decision:2026-12-07-guardrails-cost-is-measured-by-phase-from-the-session-transcript` | What guardrails cost is measured by phase, from the session's own transcript, and reported per domain across runs |
| `decision:2026-12-07-an-engines-own-guardrails-live-in-its-guardrails-package` | An engine's own guardrails live in its guardrails package, imported from its files and run beside the kernel's |
| `decision:2026-12-07-configuration-cascades-by-directory` | Configuration cascades by directory, the deepest file deciding |
| `decision:2026-12-08-the-kernel-keeps-a-local-version-index` | The kernel keeps a local version index, and every clone turns on git's changed-path filters |
| `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations` | A file's shape changes only by new key names, readers are strict, and the kernel migrates |
| `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` | Principles are records defined once, Decisions name the principles that ground them, and tensions are declared between two |
| `decision:2026-12-08-types-cross-between-engines-standards-through-the-lock` | Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency |
| `decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order` | The group's configuration is one file in its workspace, read by one reader in a fixed order |
| `decision:2026-12-08-a-fact-is-concluded-from-sources-and-kept-apart-from-them` | A fact is concluded from sources, kept apart from them, and rechecked |
| `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice` | A pattern states a shape to apply, and a guideline guides how to choose |
| `decision:2026-12-08-statements-about-the-outside-world-are-cited-to-their-owner` | Statements about the outside world are cited to the party that owns them, and a guardrail checks it |
| `decision:2026-12-08-an-assumption-records-a-gap-filled-without-its-owner` | An Assumption records a gap filled without its owner, and its standing is computed |
| `decision:2026-12-08-an-objection-asks-for-a-second-look-and-blocks-nothing-else` | An objection asks for a second look at a Change or a Decision, and blocks nothing else |
| `decision:2026-12-08-a-waiver-lets-one-finding-pass` | A waiver lets one lint or guardrail finding pass, signed, with an optional expiry |
| `decision:2026-12-08-clearance-and-personal-data-are-kernel-kinds-held-only-in-workspaces` | Clearance and personal data are kernel kinds, held only in workspaces |
| `decision:2026-12-09-record-kinds-are-chosen-by-a-stated-test` | A record's kind is chosen by a stated test, and a checklist is a kind of its own |
| `decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed` | A re-run of the review battery after fixes reviews only what the fixes changed |
| `decision:2026-12-09-citation-forms-are-a-data-shape-pattern` | The citation forms are a data-shape pattern, which the sourcing guideline cites |
| `decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug` | A grant names a standard module's capability qualified by its slug |
| `decision:2026-12-09-each-relationship-is-a-typed-header-field` | Each relationship a record states is a typed header field of its own |
| `decision:2026-12-09-the-kernel-finds-the-group-workspace-from-a-machine-setting` | The kernel finds the group workspace from a machine setting, and group files are never written into engine repositories |
| `decision:2026-12-09-queue-files-are-named-by-their-own-uuid-so-merges-never-conflict` | Each message-queue file is named by a UUID minted for it and written once, so merges never conflict |
| `decision:2026-12-09-facets-make-standard-modules-composable` | Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force |
| `decision:2026-12-09-a-record-owns-the-files-it-lists-in-a-workspace` | In a workspace, a record owns the files it lists in owned_files |
| `decision:2026-12-15-the-review-battery-is-never-cut-short-and-waits-at-its-third-run` | The review battery is never skipped or cut short to save budget, runs at most three times, waits only when its third run still finds a violation, and reviews a backlog-only change with lint and two guardrails |
| `decision:2026-12-15-a-grants-qualified-capability-is-checked-where-written-when-its-module-is-selected` | A grant's qualified capability is checked where it is written when its module is selected there, and warned of otherwise |
| `decision:2026-12-15-copied-record-templates-take-the-pinned-kernels-guidance` | Copied record templates take the pinned kernel's guidance on every migration, outside the frozen steps |
| `decision:2026-12-15-an-agent-that-merges-a-pull-request-deletes-its-branch-in-the-same-step` | An agent that merges a pull request deletes its branch in the same step, in every engine |
| `decision:2026-12-15-every-new-name-gets-a-naming-pass-before-it-is-committed` | Every new name gets a naming pass before it is committed |
| `decision:2026-12-15-never-merge-covers-the-default-branch-only` | Never merge covers the default branch only |
| `decision:2026-12-15-a-members-observations-are-sources-in-a-workspace-and-restated-in-general-terms-elsewhere` | A member's observations are sources in a workspace, and are restated in general terms elsewhere |
| `decision:2026-12-15-a-fired-trigger-makes-a-backlog-item-ready` | A trigger that has fired makes a backlog item ready, and is not kept as a trigger |
| `decision:2026-12-15-a-vendor-fact-is-cited-to-the-vendor-wherever-it-is-used` | A vendor fact is cited to the vendor wherever it is used |
| `decision:2026-12-16-no-record-cites-a-pull-request` | No record cites a pull request, and a record not yet merged is cited by identity alone |
| `decision:2026-12-16-the-hooks-refuse-a-forbidden-string-a-commit-or-push-adds` | The pre-commit and pre-push hooks refuse a forbidden string a commit or a push adds |
| `decision:2026-12-16-a-kernel-pin-move-refreshes-only-what-the-engine-left-unchanged-and-stops-at-anything-unclear` | A kernel pin move refreshes only the scaffold files the engine left unchanged, and stops at anything without a clear path |
| `decision:2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them` | An experiment's subjects receive only what the experiment gives them |
| `decision:2027-01-02-a-pull-request-description-carries-no-open-question` | A pull request's description carries no open question; each goes to the ratifier in the session's report |
| `decision:2027-01-02-a-session-never-bypasses-a-repositorys-hooks` | A session never bypasses a repository's hooks |
| `decision:2027-01-02-a-ratification-mark-records-the-member-and-when-they-stated-it-never-a-pull-request` | A ratification mark records the member and when they stated the approval in session, never a pull request |
| `decision:2027-01-02-no-record-carries-an-inline-draft-mark` | No record carries an inline draft mark: what a Change adds is draft until its mark is in |
| `decision:2027-01-02-no-record-commit-message-or-pull-request-description-quotes-a-member` | No record, commit message or pull request description quotes a member |
