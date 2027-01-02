---
backlog_item_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0
backlog_item_slug: source-documents
title: "Source documents: a form, a source field, a template per form, and research management"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-04
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Urgent: the foundation pull requests merge; build in parallel with the software engines' buildouts, aiming for before launch"
concerns: [sourcing, privacy]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 4eabb7f9-2091-41db-b47e-a6e84e061b04, document_title: "Citing a document in another repository, and checking that it resolves"}
---

# Source documents: a form, a source field, a template per form, and research management

## What

`source` as a document kind every engine and workspace can rely on, built before launch:

1. **`source_form`**: one value saying what a source is, as stored, from a starter list of eight (`conversation-record`, `working-document`, `outbound-text`, `surface-capture`, `research-report`, `statement`, `compilation`, `received-document`), each with what it is and is not, tie-breaks, and invented examples. A source that fits no form signals a form to consider adding, not a gap to leave. A ninth form, for a **test result**, is added with them: the result of a test cited under `guideline:sourcing-and-citation` § Where No Documentation Says, Test, holding the date, the tool and its version, the steps and the outcome, so a test result is kept as a source and cited as one.
2. **A template per form**, with the variation each form allows, so a source's information is not missing needlessly and agents work with sources reliably.
3. **A required `obtained_from` field on every source document**: where the information came from. A URL, or a section of a page, with the time it was read; a physical item; a member's statement with its time; and so on.
4. **Subjects**: what a source is about is said by the documents that cite it, since a source names no document it bears on (`decision:2027-01-02-a-source-names-no-document-it-bears-on`), plus optional topics from a list each workspace owns. No shared topic list.
5. **Pulled by the context tool**: `engine-context-retrieval` finds sources by form, topic and the documents that cite them.
6. **Fading, with a standing**: sources drop out of usual context requests unless relevant, and each carries a status or framing that says how far it may be relied on, so a discarded thought never resurfaces as guidance.
7. **Research management**: the process by which research is recorded, reused, updated over time and overturned.

## Why It Matters

- **Templates** keep a source's information from going missing needlessly and let agents work with sources reliably; they let the context tool pull sources as needed, which is part of why this work started.
- **The `obtained_from` field** is valuable for later overturning, by newer research, market data or a member's developed view. Sources also let research be reused rather than redone, and updated over time.
- **Fading and standing:** sources are information as met at a point in time. They may be drawn from but do not lead the work; standards drive the work. Discarded rambling thoughts must not rise as ghosts in later context.
- **Timing:** do not wait until after launch. Push the foundation through to the point the software engines are being built, then build this in parallel, aiming for before launch.

## Context to Resume

### Built on 2027-01-01

Built under `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources`: the kernel kind `source` with its form, `source` field, subjects by link, one template, `engine-document new source` and `SOURCE_UNEDITED`, and `cited_sources` limited to sources (`artifact-types/registry.md` § Source). The subjects by link were removed on 2027-01-02 (`decision:2027-01-02-a-source-names-no-document-it-bears-on`).

Of what stayed open then, standing and fading, the privacy gate, a template per form and the ninth form (named `test-result`) were built on 2027-01-02; what is still open is listed below.

### Built on 2027-01-02, and what stays open

Built as the kind's second part, each under a Decision drafted for the maintainer's approval:

- **A template per form over one base, and the ninth form** (`decision:2027-01-02-each-source-form-has-a-template-over-a-common-base-and-a-test-result-is-a-form`): a template part per form, appended to the base's front matter, and `test-result` with `tested_on`, `system_under_test`, `system_under_test_version` and `test_steps`.
- **Standing and fading** (`decision:2027-01-02-a-sources-standing-is-computed-from-later-records-and-a-source-not-current-fades`): `current`, `superseded` (a later source names it in `supersedes`) and `discarded` (a record in force names it in `retires`), computed, never stored (`registry:source-standings`); the context tool leaves a source that is not current out of its usual answers unless asked (`--with-faded-sources`).
- **The privacy gate** (`decision:2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-a-model-run-check-reads-a-workspace-source-only-where-its-model-is-cleared`): a required `repository` marking on each source (`registry:repository-classes`), refused for a workspace outside one (`KIND_REPOSITORY`); no model-run check reads a workspace source, which lint and the forbidden strings check; the privacy rule below written into `artifact-types/registry.md` § Source; and the disclosure gate no longer takes a workspace's lint configuration for framework content.
- **A record cites facts, and a source only where it is about it** (`decision:2027-01-02-a-record-cites-the-facts-it-draws-on-and-a-source-only-where-no-fact-would-serve`): a Decision, Change or backlog item relying on what a source says cites a fact drawn from it, and lint refuses a source in an open reference field other than `retires`.

Open, each waiting on a ruling or on work named here:

- **Workspace topics**, which need a vocabulary a workspace holds and the kernel reads.
- **Binary items** (a PDF, an image) have no Markdown body; a source of one needs a file the document owns beside it.
- **Marking an omission.** A source whose received text fails a check is fixed before it reaches the default branch, which may mean leaving part of it out (`decision:2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-in-full-before` § Decision, 2). Nothing yet says how a source shows what it leaves out, so a reader would take its text as all that was received. Candidate: a visible placeholder naming the check that required the omission.
- **The fetching command** (§ A fetched source is saved by the tool that fetched it) is not built: `--content-file` takes what another tool saved.
- **The order of two sources** is not checked (`backlog:two-sources-are-ordered-by-their-time-ordered-uuids`).
- **A standard module's template parts** are not checked as the kernel's are (`backlog:a-standard-modules-template-parts-are-checked`).
- **Clearing a model for a workspace's private information**: no model is cleared, so no model-run check reads a workspace source (`backlog:a-workspace-owner-clears-models-for-its-private-information`).
- **`SOURCE_UNEDITED` without a default branch** checks nothing (`backlog:source-unedited-checks-nothing-without-a-default-branch`).
- **A reviewer's own file-reading tools** are kept from a workspace source by its instructions; its shell allows only `engine-context-retrieval --for-model-run-check`, which refuses one. A harness that can keep a tool from a path would remove the instruction.
- **Research management** (What, 7): how research is recorded, reused, updated over time and overturned, generalized from the first engine built (what must come over is listed under § A fetched source is saved by the tool that fetched it).

### Where It Came From

Found during: Planning, 2026-12-04.

- **Where it came from.** A joint proposal on classifying sources (researcher and critic, 2026-12-02), which describes private sources and so is never copied into an engine or kernel repository. Its recommendations were agreed on 2026-12-04 with these changes: the `source` field above is added; building before launch replaces the proposal's position that nothing needs building before launch; flat fields rather than a `classifications` map are acceptable; private information stays private. Examples of one-off sources that should have no form were also requested; none is recorded yet.
- **The privacy rule the proposal set, agreed:** a session may read a source to check or to learn; nothing derived from a source leaves its workspace except through a cleared document or, where the engine defines none, a result ratified by a member who can speak for that workspace; a program's sign-off never counts; whatever a session that read a source hands on is workspace content until then. No model-run guardrail reads a source's content. It is sealed in the kernel with the kind.
- **What the kernel must settle with the kind** (from the proposal): `source` is a kind homed in a workspace, and the kernel checks no workspace today and reads vocabularies only from itself; the disclosure gate (`review/hybrid/disclosure.py`) treats any repository with a lint configuration as framework content, which must change before any workspace gets one; today's source headers break the kernel's field rules (`received` is a date not ending in `_on`; `status` is not named for its vocabulary); the query handler says what it could not see, keeps one index per workspace (with a test), and hands onward answers without titles.
- **Naming.** `source` is also the field name, on a document of kind `source`; the first engine built already uses a `source:` field on rulings and decisions for where a call was made, with the same meaning. Check the kernel's one-type-per-field rule before fixing the name.
- **Standing values** (for fading) are open; candidates include current, superseded by a later reading, and discarded. The first engine built already separates a knowledge entry's statuses (`outdated`, `inaccurate`, `obsolete`) from its change kinds; reuse rather than invent where the meaning matches.

### A fetched source is saved by the tool that fetched it (2026-12-08)

When a source is stored, the bytes a tool fetched are saved directly by that tool, never re-written by an agent at the cost of output tokens. Its time and the URL it came from go in the source document's `obtained_from` field. The first consumer is the use-case standard module's `USE_CASE_SOURCE_SUPPORTS` (the standards repository's `modules/result-kind/use-case/definition.md` § Closed-question), which reads a URL source only from a stored capture whose `obtained_from` holds that URL, and reports a source it cannot read as a finding.

What exists (searched 2026-12-08, the kernel and the first engine built): no tool in either fetches a source and stores it. The only HTTP either makes is to the closed-question service (`review/hybrid/typesafe.py` here; `tooling/src/engine_review/typesafe.py` there). That engine stores sources "exactly as received" under `sources/{date}-{slug}/` with a `source.md` descriptor (its `artifact-types/workspace.md` § Source), but storing them is a session's work, not a tool's. The agent harness's web fetch saves a binary response's raw bytes to a local file, but returns a text page only as a model's summary, so it cannot store a page as received. A kernel command that fetches a URL and writes the response as received, with a descriptor holding the URL and the time, is the gap.


The first engine built holds the only research process; no kernel, steward, software engine or standards-repository home exists yet (checked 2026-12-04; the kernel has only the `sourcing` concern and `backlog:cross-repository-citations`). The group workspace already uses that engine's knowledge type by reference. What must come over, from that engine's repository:

- `guidelines/sourcing-and-citation.md`: two kinds of information (external and personal), what needs a citation, the owning source, citation form, unknowns marked never filled, classifying what is written, absence claims needing a cited search, dating time-sensitive facts.
- `rules/external-facts-cite-the-owning-source.md`; `principles/cite-the-owning-source.md`; `principles/materials-are-outputs-never-sources.md`.
- `guidelines/knowledge-and-efficiency.md` § Learn Once: The Knowledge Store, § Recording Change, § Keep Research Information, Not Raw Data: verify once and keep a knowledge entry with a recheck point; a changed fact is recorded in the entry, a new reading supersedes the old, which keeps its text and a status saying why.
- The knowledge and market-signal artifact types and templates; `registries/knowledge-statuses.md` and `registries/knowledge-change-kinds.md`; the `KNOWLEDGE_LINEAGE` lint check.
- The source type itself (`artifact-types/workspace.md` § Source: stored as received, never edited, an input of varying reliability and never authority), and the import report with its guardrails (`import-completeness`, `conflict-fidelity`) and `external-claims`.

Each comes over generalized: "the professional" becomes the member, and parts specific to that engine's discipline stay in it.

### Audit: files lacking metadata for the context tool (2026-12-04)

The context tool indexes Markdown and a few manifests; from front matter it reads identity (`{kind}_uuid` and `{kind}_slug`, which also give the kind), status, `concerns`, and reference fields. Read across the kernel, the steward, the three software engines, the standards repository and the group workspace, as each stood on 2026-12-04. Tracked files only; source code, lockfiles and images left out. Counts are files.

**No metadata at all** (the index sees only path, first heading and text):

| Kind of file | Count | Example |
| --- | --- | --- |
| Planning and working papers | kernel 143 Markdown plus 24 JSON and text; steward 1; workspace about 220 Markdown plus about 200 JSON, TSV, text and YAML results | `working-papers/{topic}/brief.md` (workspace) |
| Explanatory documents | kernel 2 | `guideline:review-battery` |
| A standard module's definition and manifests | standards 1 definition, 2 YAML manifests | `modules/result-kind/use-case/definition.md`, `modules/result-kind/use-case/module.yaml` |
| Agent and repository guides | `CLAUDE.md` and `README.md` in every repository (12), plus each `backlog/README.md` and `procedures/README.md` | `CLAUDE.md` |
| Generated review agents (name and model only) | 14 each in the kernel, Software Design, Software Implementation | `.claude/agents/guard-decision-retrospective.md` |
| Source content files (by design: stored as received; the descriptor beside each holds the metadata) | workspace 4 | `sources/{date}-{slug}/content.md` |

**Identity but missing status, subject or relations:**

| Kind of file | Count | Has | Lacks | Example |
| --- | --- | --- | --- | --- |
| Decisions in the older shape | steward 24, Software Design 15, Software Implementation 8, Software Product 3 | identity, title; some `ratified` | date, `concerns`, relations, explicit standing | `decisions/2026-11-27-data-contracts-and-validation.md` (Software Design) |
| Decisions in the kernel's shape | kernel 19, standards 7 | identity, `concerns`, mostly relations | an explicit standing: only those with `ratified` show they are in force | `decisions/2026/11/2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit.md` (kernel) |
| Backlog items in the older shape | steward 8, Software Design 12, Software Implementation 6, Software Product 7 | `backlog_uuid`, `backlog_slug`, `discovery_date`, `trigger` | status, `concerns`, relations; the kind is not named `backlog_item` | a steward backlog item (steward) |
| Engine standards | Software Implementation 17 | identity, `standing`, `module` | `concerns`; `sources` are free text, not references | `standards/core/guidelines/testing.md` |
| Guardrails | kernel 13 | identity, `standing` | `concerns`, relations | `guardrails/decision-retrospective.md` |
| Registries | kernel 11; 1 to 2 in each engine and the standards repository | identity, `standing` | `concerns` | `registries/backlog-item-statuses.md` |
| Use cases | standards 3 (examples and template) | identity, `written_on` | standing, subject, relations | `modules/result-kind/use-case/examples/conforming/renew-a-library-loan.md` |
| Run logs | kernel 2 | identity, branch | the work's domain or engine | `guard-log/{time}-{branch}-{uuid}.yaml` |
| Source descriptors | workspace 4 | identity, `status`, received date | form, `source`, subjects, relations | `sources/{date}-{slug}/source.md` |
| Knowledge entries, published pointers, rulings | workspace 2, 2, 1 | identity, `status` | `concerns`, relations (rulings have `source`) | `knowledge/{slug}.md` |
| Workspace registries | workspace 2 (knowledge, rulings) | none | identity | `knowledge/registry.md` |

**Headline:** the largest gap by count is working and planning papers: over 360 Markdown files plus their results with no metadata at all, which the context tool can find only by text. Among documents, every engine's and the steward's decisions and backlog items (83) are in the older shape, with no status, subject or relations; and no Decision in these repositories carries an explicit standing. Complete today: the kernel's and standards repository's backlog items, and the group workspace's.

## Intended Shape

`source` declared in the kernel with `source_form`, the required `obtained_from` field and a workspace topic list, and a standing; one template per form; the privacy rule sealed; `engine-context-retrieval` pulling sources by form, topic and the documents that cite them and leaving them out of usual context unless relevant; the research process above generalized into the kernel or a shared standard; the group workspace's sources relabelled. The audit's gaps each go to the item or migration that owns that kind of file.
