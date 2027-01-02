---
registry_uuid: e0d340cb-7e0e-4c18-820e-cd3e8d7fb3ad
registry_slug: decisions
title: "Decision Registry"
document_schema_version: 2
standing: active
---

# Decision Registry

The kernel's Decisions: rulings on what every engine shares. Each engine keeps its own Decisions in its own repository. Create one with `task document -- new decision --slug … --title …`.

| Decision | Title |
| --- | --- |
| `decision:2026-11-23-only-decisions-must-be-ratified-and-standards-decisions-always-need-a-sign-off` | Only Decisions must be ratified; a Decision that alters the standards layer always needs a sign-off, which may be delegated |
| `decision:2026-11-23-engines-sign-their-evidence-and-the-steward-verifies-it` | Engines produce and sign their evidence; the steward records and verifies it |
| `decision:2026-11-23-a-standard-is-a-ratified-item-in-the-standards-layer` | A standard is an item of the standards layer, governed by ratified Decisions |
| `decision:2026-11-24-documents-state-their-pins-and-pin-updates-are-a-separate-process` | Documents state the pins they used; pin updates are a separate process; the kernel provider tests |
| `decision:2026-11-24-spend-is-chosen-by-the-group-and-fast-mode-passes-only-reversible-assumptions` | Spend is chosen by the group, fast mode passes only reversible contained assumptions, and a stalled step pauses |
| `decision:2026-11-24-a-change-records-one-change-to-one-thing` | A Change records one change to one thing, split by what it concerns |
| `decision:2026-11-24-a-group-is-described-as-internal-and-external-members-and-responsibilities` | A group is described by internal and external parties, members, responsibilities and relationships; agents are named by their engine |
| `decision:2026-11-24-most-configuration-options-are-advanced` | Most configuration options are advanced: findable, not presented |
| `decision:2026-11-25-document-header-and-identity-fields` | Every document carries its own kind's identity fields |
| `decision:2026-11-25-discipline-module-and-engine` | Discipline, standard module and engine |
| `decision:2026-11-25-engines-are-generated-from-one-scaffold` | Engines are generated from one scaffold that pins the kernel |
| `decision:2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit` | A dependent pull request may pin an unmerged kernel commit |
| `decision:2026-11-25-standard-modules-are-selected-and-composed` | Standard modules are selected and composed by each group |
| `decision:2026-11-25-a-workspace-override-narrows-the-kernel-and-adjusts-a-standard-module` | A workspace override may only narrow the kernel and a safeguard, and may adjust a standard module either way |
| `decision:2026-11-25-the-kernel-is-pinned-by-commit-until-open-sourced` | Engines pin the kernel by commit until it is open-sourced, then by semantic version |
| `decision:2026-11-25-engines-beyond-the-installed-are-found-through-one-catalog-per-list` | Engines beyond those installed are found through one generated catalog per list |
| `decision:2026-11-25-trade-off-criteria-fall-in-three-tiers` | Trade-off criteria fall in three tiers: Fixed Guarantees, Firm Qualities, Flexible Refinements |
| `decision:2026-11-25-kernel-tooling-is-os-agnostic-where-easy-and-keeps-no-unused-command` | Kernel tooling stays OS-agnostic where easy, Mac first, and keeps no command without a use |
| `decision:2026-11-25-untrusted-input-is-read-in-quarantine-before-any-response` | Untrusted input is read in quarantine, in traceable batches, and a separate flag can halt the response |
| `decision:2026-11-25-usage-costs-are-measured-by-a-tool-that-separates-fresh-from-cached-tokens` | Usage costs are measured by a fast tool, never by agents reading transcripts, and fresh tokens are kept apart from cached ones |
| `decision:2026-11-25-a-ruling-becomes-a-decision-in-its-owning-repository-and-merges-with-its-change` | A ruling becomes a Decision in the repository that owns it, carries the options weighed, and merges with its change |
| `decision:2026-11-25-a-change-goes-to-the-repository-that-owns-it` | A change goes to the repository that owns it, pushed to that repository, and a repository not held locally is pulled to draft it |
| `decision:2026-11-26-decision-slugs-are-a-date-and-words` | A Decision's slug is its date and words, and it is filed by scope, year and month |
| `decision:2026-11-26-status-fields-are-named-per-vocabulary` | Living documents store a status named for its vocabulary; a sealed record's standing is computed |
| `decision:2026-11-26-later-documents-relate-to-earlier-ones` | Later documents supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender |
| `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` | Ratification is one mark, backed by a member's grant of a capability |
| `decision:2026-11-26-the-kernel-document-kinds-and-their-fields` | The kernel's document kinds and their fields |
| `decision:2026-11-26-document-kinds-are-extended-by-declaration` | Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks |
| `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` | Engines cite only the kernel and the standards they select, and state their own boundaries |
| `decision:2026-11-26-a-document-may-reference-another-workspace` | A document may reference a document in another workspace |
| `decision:2026-11-26-measurement-is-an-advanced-opt-in` | Measurement that costs tokens or time is an advanced opt-in |
| `decision:2026-11-26-private-details-are-used-for-their-purpose-and-never-stored-or-published` | Private details in supplied material are used for their purpose in session, never stored or published, and kept from the closed-question service |
| `decision:2026-11-27-the-review-battery-is-a-kernel-tool` | The review battery is a kernel tool, and each repository selects its guardrails |
| `decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates` | Hybrid guardrails ask closed questions, behind two gates on what may be sent |
| `decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned` | A guardrail may run only where nobody signs each Change |
| `decision:2026-11-27-the-blind-readers-run-on-haiku-and-sonnet` | The two blind readers run on two different pinned models, and may run headless |
| `decision:2026-11-27-drafts-warn-at-merge-and-no-migration-edits-sealed-records` | A draft at merge is a warning; the document migration runs once, before release, with no exception to edit sealed records |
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
| `decision:2026-12-03-a-decision-carries-the-reasons-its-ratifier-gave` | A Decision carries its reasons in its options and Rationale, and documents hold only what serves them |
| `decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages` | Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release |
| `decision:2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory` | Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory |
| `decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing` | A source records its form, where its information came from, and a standing that lets it fade |
| `decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence` | Until release, foundation work may edit Decisions and kept evidence to match changed structure and names |
| `decision:2026-12-05-templates-and-registries-sit-under-the-standards-directory` | Templates and registries are standards, and sit under the standards directory |
| `decision:2026-12-05-the-context-tool-is-built-in-the-kernel-and-every-context-file-has-metadata` | The context tool is built in the kernel now, and every kind of file holding context has a template with metadata |
| `decision:2026-12-05-agents-and-skills-are-defined-once-and-rendered-per-harness` | Agents and skills are defined once and rendered for each harness |
| `decision:2026-12-06-content-uses-the-registered-document-kinds` | Content uses the registered document kinds and their templates |
| `decision:2026-12-06-standards-live-in-guidelines-and-decisions-explain-them` | Standards live in guidelines, and Decisions explain them |
| `decision:2026-12-06-the-context-tool-answers-document-questions-whole` | The context tool answers questions about a document whole, and the review battery uses it |
| `decision:2026-12-06-an-engine-frames-its-messages-and-checks-them-before-sending` | An engine frames its messages to the steward to a standard, and checks them before sending |
| `decision:2026-12-06-the-consideration-process-is-a-kernel-procedure-and-models-are-pinned-by-discipline-and-grade` | The consideration process is a kernel procedure, and models are pinned by discipline and capability grade |
| `decision:2026-12-06-every-configuration-key-carries-a-description` | Every configuration key carries a description in its registry |
| `decision:2026-12-07-a-bare-slug-in-prose-is-flagged-unless-it-is-an-ordinary-word` | A bare slug in prose is flagged, unless the word is also a value, a key or a tool |
| `decision:2026-12-07-guardrails-cost-is-measured-by-phase-from-the-session-transcript` | What guardrails cost is measured by phase, from the session's own transcript, and reported per domain across runs |
| `decision:2026-12-07-an-engines-own-guardrails-live-in-its-guardrails-package` | An engine's own guardrails live in its guardrails package, imported from its files and run beside the kernel's |
| `decision:2026-12-07-configuration-cascades-by-directory` | Configuration cascades by directory, the deepest file deciding |
| `decision:2026-12-08-the-kernel-keeps-a-local-version-index` | The kernel keeps a local version index, and every clone turns on git's changed-path filters |
| `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations` | A file's shape changes only by new key names, readers are strict, and the kernel migrates |
| `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` | Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two |
| `decision:2026-12-08-types-cross-between-engines-standards-through-the-lock` | Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency |
| `decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order` | The group's configuration is one file in its workspace, read by one reader in a fixed order |
| `decision:2026-12-08-a-fact-is-concluded-from-sources-and-kept-apart-from-them` | A fact is concluded from sources, kept apart from them, and rechecked |
| `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice` | A pattern states a shape to apply, and a guideline guides how to choose |
| `decision:2026-12-08-statements-about-the-outside-world-are-cited-to-their-owner` | Statements about the outside world are cited to the party that owns them, and a guardrail checks it |
| `decision:2026-12-08-an-assumption-records-a-gap-filled-without-its-owner` | An Assumption records a gap filled without its owner, and its standing is computed |
| `decision:2026-12-08-an-objection-asks-for-a-second-look-and-blocks-nothing-else` | An objection asks for a second look at a Change or a Decision, and blocks nothing else |
| `decision:2026-12-08-a-waiver-lets-one-finding-pass` | A waiver lets one lint or guardrail finding pass, signed, with an optional expiry |
| `decision:2026-12-08-clearance-and-personal-data-are-kernel-kinds-held-only-in-workspaces` | Clearance and personal data are kernel kinds, held only in workspaces |
| `decision:2026-12-09-document-kinds-are-chosen-by-a-stated-test` | A document's kind is chosen by a stated test, and a checklist is a kind of its own |
| `decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed` | A re-run of the review battery after fixes reviews only what the fixes changed |
| `decision:2026-12-09-citation-forms-are-a-data-shape-pattern` | The citation forms are a data-shape pattern, which the sourcing guideline cites |
| `decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug` | A grant names a standard module's capability qualified by its slug |
| `decision:2026-12-09-each-relationship-is-a-typed-header-field` | Each relationship a document states is a typed header field of its own |
| `decision:2026-12-09-the-kernel-finds-the-group-workspace-from-a-machine-setting` | The kernel finds the group workspace from a machine setting, and group files are never written into engine repositories |
| `decision:2026-12-09-queue-files-are-named-by-their-own-uuid-so-merges-never-conflict` | Each message-queue file is named by a UUID minted for it and written once, so merges never conflict |
| `decision:2026-12-09-facets-make-standard-modules-composable` | Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force |
| `decision:2026-12-09-a-document-owns-the-files-it-lists-in-a-workspace` | In a workspace, a document owns the files it lists in owned_files |
| `decision:2026-12-15-each-commit-names-its-one-change-by-trailer` | Each commit names its one Change by trailer, chosen by a fixed rule |
| `decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on` | A squash commit carries a trailer for each Change, and Changes store their paths only where squash merging is on |
| `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-wrote-it` | A Change names the documents it covers, what asked for it and the engine that wrote it, and its sign-off is read from the tree that merged it |
| `decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers` | One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them |
| `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-document-since-it-was-cited` | The context tool shows what changed in a living document since it was cited |
| `decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind` | A document cites another in a field named for the cited kind, and no field holds a relationship generically |
| `decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it` | A living standard takes its standing from the Decisions that back it |
| `decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change` | A citation names a merged version by its number, and a pending one by the end of its Change's UUID |
| `decision:2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them` | An experiment's subjects receive only what the experiment gives them |
| `decision:2026-12-19-a-document-leaves-out-fields-that-hold-nothing` | A document leaves out fields that hold nothing |
| `decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once` | The context tool follows files to the Changes that made them, and answers many subjects in one normalized call |
| `decision:2026-12-22-a-waiver-names-what-it-waives-and-its-hashes-and-paths-are-typed` | A waiver names what it waives by reference or check ID, and its hashes, commits and paths are typed |
| `decision:2026-12-22-agent-definitions-are-living-documents` | Agent definitions are living documents, and a reviewer cites its guardrail at a version |
| `decision:2026-12-22-a-document-names-what-made-it` | A document names what made it: an agent definition at a version and the model, or a member |
| `decision:2026-12-23-a-documents-scope-names-the-part-of-the-repository-it-governs-or-is-about` | A document's scope names the part of the repository it governs or is about |
| `decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement` | A member named as the one who acted counts only under that member's signed statement |
| `decision:2026-12-28-an-assumptions-overturn-is-kept-as-a-mark` | An Assumption's overturn is kept as a mark naming the member, the agreement, its time and the Change that applies it |
| `decision:2026-12-28-only-an-omitted-narrowing-key-holds-everywhere` | Only a narrowing key left out holds everywhere; an empty one is refused |
| `decision:2026-12-28-an-agent-asks-when-a-gap-may-be-the-standards-or-the-tools` | An agent asks when it cannot tell whether a gap is the standard's or the tool's |
| `decision:2026-12-28-our-own-files-are-cited-by-repository-and-path` | A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL |
| `decision:2026-12-28-a-key-may-change-type-under-its-name-before-release` | Before release, a key may change type under its name in one kernel-wide migration |
| `decision:2026-12-28-a-change-shows-the-sections-it-altered-and-a-new-decision-names-them` | A Change shows the sections it altered, and a Decision a pull request adds names each part it changes |
| `decision:2026-12-28-questions-belong-to-the-session-and-interfaces-bridge-sessions` | Questions belong to the session that raised them; the steward, or an engine worked with directly, brings them to the right member, and interfaces bridge sessions to a common view |
| `decision:2026-12-28-a-document-is-retitled-by-the-document-tools-and-reslugged-only-before-it-merges` | A document is retitled by the document tools, which rewrite every copy of its title, and reslugged only before it merges; a sealed record keeps the title it was written with |
| `decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model` | A document names its harness, its effort, a delegate and a known model, or why what made it is not known |
| `decision:2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut` | A passage a Decision loses nothing without is cut, and token-efficiency checks every changed Decision for one |
| `decision:2026-12-28-where-no-documentation-says-a-test-is-cited` | Where no documentation says how a tool behaves, it is tested and the test is cited |
| `decision:2026-12-28-one-term-standard-module-and-the-standards-package-is-retired` | One term, standard module: the standards package is retired |
| `decision:2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names` | Principles and tensions stand alone in principles standard modules, and a tension's module requires the principles it names |
| `decision:2026-12-28-engine-migrate-raises-a-repositorys-own-documents-with-their-kind` | engine-migrate raises the documents of a repository's own kinds to their kind's version |
| `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked` | A live Assumption is locked, and overturning it is asked |
| `decision:2026-12-28-an-ask-and-its-answer-are-kept-with-the-agents-own-text` | An ask and its answer are kept as a record holding the agent's own text |
| `decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text` | A migration that changes a document makes a version of it, and the tools show what a Change did to a document and a part's last ratified text |
| `decision:2026-12-29-every-document-of-an-indexed-kind-is-listed` | Every document of an indexed kind is listed: its index is created where missing, and a standard module's documents sit in a section of their own |
| `decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap` | An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is |
| `decision:2026-12-31-a-reason-no-reader-can-check-is-cited-tested-or-labelled-as-a-claim` | A reason no reader can check is cited or tested, or labelled as the claim of the member who holds it |
| `decision:2026-12-31-a-documents-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land` | A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint |
| `decision:2026-12-31-a-default-that-adds-friction-says-how-to-change-it-and-the-risk` | A default that adds friction says, when it is first met, that settings can change it and what turning it off risks |
| `decision:2026-12-31-commits-are-dated-in-utc-unless-a-group-names-its-zone` | Commits are dated in UTC unless a group names its zone, and the commit hook refuses a date in another |
| `decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance` | Until a repository's first release tag, the document tools carry out the foundation-work allowance |
| `decision:2026-12-31-a-workspace-selects-a-published-bundle-by-slug-with-the-module-tool` | A workspace selects a bundle the standards repository publishes by slug, with the module tool |
| `decision:2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time` | Every governed file is a document, and a record is an account written at the time |
| `decision:2026-12-31-a-migrating-commit-may-reshape-other-open-changes-records-as-the-migration-writes-them` | A migrating commit may reshape other open Changes' records as the migration writes them |
| `decision:2026-12-31-a-check-is-any-test-of-a-result-by-another-and-a-merge-proposal-names-checks-by-kind` | A check is any test of a result by another, of four kinds, and a merge proposal names its checks by kind |
| `decision:2026-12-31-an-agent-never-recommends-deferring-decided-work-and-reports-each-item-built-or-blocked` | An agent never recommends deferring decided work, and reports each item of its brief as built or blocked |
| `decision:2026-12-31-a-release-tag-is-the-released-slug-and-its-version` | A release tag is the slug of what is released and its version, annotated and never moved |
| `decision:2027-01-01-a-correction-keeps-a-decisions-mark-and-the-mark-names-the-correcting-commit` | A correction keeps a Decision's mark, and the mark names the correcting commit |
| `decision:2027-01-01-merge-commits-count-toward-no-change` | Merge commits count toward no Change |
| `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources` | The kernel declares the source kind, never edited once saved, and a fact cites only sources |
| `decision:2027-01-02-a-correction-keeps-a-changes-signature-and-the-signature-names-the-correcting-commit` | A correction keeps a Change's signature, and the signature names the correcting commit |
| `decision:2027-01-02-a-merge-resolves-conflicts-mechanically-and-a-change-of-meaning-is-its-own-commit` | A merge resolves conflicts mechanically, and a change of meaning is its own commit under a Change |
| `decision:2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-in-full-before` | A source is sealed once it reaches the default branch, and is checked in full before |
| `decision:2027-01-02-each-source-form-has-a-template-over-a-common-base-and-a-test-result-is-a-form` | Each source form has a template over a common base, and a test result is a form |
| `decision:2027-01-02-a-sources-standing-is-computed-from-later-records-and-a-source-not-current-fades` | A source's standing is computed from later records, and a source that is not current fades from usual answers |
| `decision:2027-01-02-each-of-the-document-tools-flags-is-named-for-the-field-it-fills` | Each of the document tool's flags is named for the field it fills |
| `decision:2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-a-model-run-check-reads-a-workspace-source-only-where-its-model-is-cleared` | A source is marked for where it may be held, and a model-run check reads a workspace source only where its model is cleared |
| `decision:2027-01-02-a-source-names-no-document-it-bears-on` | A source names no document it bears on, since links point one way |
| `decision:2027-01-02-a-record-cites-the-facts-it-draws-on-and-a-source-only-where-no-fact-would-serve` | A record cites the facts it draws on, and a source only where no fact would serve |
