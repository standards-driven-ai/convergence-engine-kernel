# Convergence engine kernel

The shared kernel every convergence engine is built on: the three layers, the five steps, ratification, documents and the guardrail contract, pinned by each engine at one commit. A convergence engine directs AI agents with ratified standards and guardrails so that independent sessions given the same request reach the same result; each engine covers one discipline in its own repository.

The document kinds and header, the shared terms, members, grants and ratification, the standard module manifest, selection and lock, the review battery, the stop guard and the engine repository scaffold are in place, with the tools below. What is still open is listed in `backlog/`.

## Documentation index

| Need | Go to |
| --- | --- |
| How agent sessions work here | `CLAUDE.md` |
| Document kinds, the document header, the engine identity file | `artifact-types/registry.md` |
| Discipline, standard module, engine and the other shared terms | `registries/terms.md` |
| Vocabularies | `registries/registry.md` |
| The guardrails any engine may select | `guardrails/registry.md` |
| The review battery: guardrails, selection, findings, the run log | `guideline:review-battery` |
| Standards: how the kernel's work is done | `guidelines/registry.md` |
| Decisions: why | `decisions/registry.md` |
| The stop guard: what a session still owes, and installing it | `guideline:stop-guard` |
| Which agent harnesses support which features | `guideline:harness-support` |
| Considering or evaluating anything: the shared procedure `procedure:consideration` and its roles; which model each role runs on | `guideline:consideration`; `guideline:model-pinning` |
| Open items | `backlog/README.md` |
| Document templates | `templates/documents/` |
| The engine repository templates every new engine starts from | `templates/engine-repository/` |
| Which repository a change belongs in, when and where to push it, selecting and overriding standards, raising an issue | `guideline:repository-routing` |
| Declaring a standard module, selecting and pinning standard modules (at the root or per project), how the tools load them | `artifact-types/registry.md` § Standard Module Manifest, § Standard Module Selection and Lock |

## Tools

| Tool | Does |
| --- | --- |
| `engine-lint [ROOT] [--since REV] [--all-titles]` | Checks a repository's documents, index registries, engine identity and forbidden terms; titles only in documents changed since `REV` (default `HEAD`) |
| `engine-lint commits --base REF [--head REV] [--default-branch]`, `engine-lint commits --pre-push` | Checks the commits in a range against their Changes: trailers, merges, squashes, declared documents and sign-off |
| `engine-lint commit-timezone` | Refuses, from the pre-commit hook, a commit whose author or committer date is not in the zone commits here are dated in |
| `engine-document new decision\|backlog\|registry\|guardrail …` | Creates a document from its template with a minted UUID and lists it in its index; `engine-document new {cited-as} --slug … --title … --field name=value` does the same for any kind a selected standard module or the repository declares |
| `engine-document mint-uuid standing\|time-ordered` | Prints one UUID (version 4 for a standing identity, version 7 for a time-ordered record) |
| `engine-document add-change-trailer\|add-missing-change-trailers\|select-change\|write-changed-paths …` | Names each commit's Change in its `Change-UUID` trailer, repairs unpushed commits without one, selects this worktree's Change, and stores a Change's paths and commits where squash merging is allowed (`guideline:changes-and-commits`) |
| `engine-document sort-tables` | Re-sorts every table merged by union, the repair `TABLE_ORDER` names |
| `engine-review scope\|write-context [--base REV] [--head REV]` | Lists the guardrails a change selects; writes the review context every reviewer reads first |
| `engine-review report-costs [--phases …]\|cost-trends REPOSITORY… [--graph FILE]` | What a battery run cost, split into the first pass, the guardrails and the rework when asked; across runs, what guardrails and rework add to the first pass per domain, with a small graph |
| `engine-review write-reviewers [--check]` | Writes the selected guardrails' harness-neutral agent definitions and the review-battery skill from the guardrail documents; `--check` fails when they differ |
| `engine-review closed-questions --provider SLUG [--session-id ID] FILE…` | Runs a standard module's closed-question guardrails on documents: the service where permitted, each check's review agent otherwise; what neither answers is owed, never passed (`guideline:review-battery` § Standard Module Closed-Question Guardrails) |
| `engine-procedure start\|record\|choose\|items\|until\|open …` | Starts a procedure run; records a step's state, the branch a step takes, the items it runs for, and that a repeat's until holds; and lists what the runs a session started still owe (`--session-id`) and every run file that cannot be read |
| `engine-module add\|defaults\|lock\|sync\|list\|which\|types …` | Selects standard modules by slug at their release tag or a commit, at the root or per project; adds an engine's defaults for slots nothing fills; locks what each pin resolved to, closed over what the standard modules require and checked in one pass; fetches only the locked standard modules into the cache; lists what is in force; names the lock in force for a path; checks the type values a design uses (`artifact-types/registry.md` § Standard Module Selection and Lock; `guideline:standard-modules`) |
| `engine-context-retrieval governs|cited-by|reach|trace|since-cited|gather|topic|find|show|read|recipes …` | What a piece of work needs, from one call, for one subject or many with each item once: what governs a file, what cites a document, what a change reaches, which Changes made a file and what each did (`gather artifact`, `gather change`), what changed in a living document since it was cited or between versions, and search by topic or text (`guideline:finding-context`) |
| `engine-config get|list|setup` | Reads the group's configuration, each setting with where it was set; sets up its first tier (`guideline:configuration`) |
| `engine-versions prepare\|refresh\|number\|list\|stale\|cite\|number-citations\|at-date\|agreement\|check-changes …` | Works a document's versions out from history through a local index: its number and versions, a result's out-of-date citations, the version to cite, the default branch at a date, and whether Changes and their commits agree (`guideline:versioning`) |
| `engine-migrate [ROOT] [--check]` | Brings machine-read files to the shapes the pinned kernel reads (`guideline:shapes-and-migrations`) |
| `engine-signal send\|answer\|inbox\|ack\|defer\|wait …` | An engine's messages to and from its steward: sends a message of a kind with its fixed fields after the framing check (`guideline:engine-messages`), lists unread mail, acknowledges or defers it, and waits for mail |
| `engine-catalog generate\|fetch\|refresh\|find\|read-engine\|list …` | Builds one catalog of what the engines on a list provide (identity, result kinds, guidelines, installed commands); fetches catalogs into this machine's cache; finds a tool or standard among them; reads one engine directly when its entry is stale |
| `engine-measure [--member-uuid ID] record intake\|request\|question\|blind-readers …` / `report [--since DATE]` | Records an observed measure in the main checkout's ignored log; reports the seven measures of intake, review and standards use; each only when the member turned its switch on (`registry:measures`) |
| `engine-stop-guard check\|decide --session-id ID`; `hook claude-code[-subagent-start\|-subagent-stop]` | Lists what a session still owes; decides whether it may stop; runs as a harness's stop and subagent hooks (`guideline:stop-guard`) |
| `engine-harness install [--harness claude-code\|opencode]` | Installs what a harness needs in this repository, its agents and skills rendered from `.agent-definitions/` included, and what a newer kernel adds (`guideline:stop-guard` § Installing; `guideline:harness-support` § Agent and Skill Definitions) |
| `engine-harness models [--harness claude-code\|opencode] [--discipline D]` | Prints each capability grade's models in a harness, the grade that is standard, and any fallback (`guideline:model-pinning`) |
| `engine-scaffold create …` | Writes a new engine repository: README, CLAUDE.md, `engine.yaml`, registries, document templates, lint configuration, Taskfile, pre-commit hook, the stop guard's Claude Code and OpenCode adapters, `.gitignore`, `pyproject.toml` and `uv.lock` |

## Getting started

1. Install git, [uv](https://docs.astral.sh/uv/) and [Task](https://taskfile.dev/).
2. Run `task install`, then `task test` and `task lint`.
3. Create an engine: create its empty repository, then `task create-engine -- --into <path> --engine-slug <slug> --engine-name "<Name>" --engine-purpose "<one sentence>." --kernel-rev <full commit hash of a pushed kernel commit>`.

## Contribution

Contribution guidelines are in progress; the organization's guide is [`CONTRIBUTING.md`](https://github.com/standards-driven-ai/.github/blob/main/CONTRIBUTING.md). Contributions are licensed under this repository's licence, as GitHub's Terms of Service provide (inbound=outbound); no Developer Certificate of Origin sign-off is required. Issues are welcome.

## License

Apache License 2.0: [`LICENSE`](LICENSE). `REUSE.toml` declares it for every file.
