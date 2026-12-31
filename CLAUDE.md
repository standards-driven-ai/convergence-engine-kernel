# convergence-engine-kernel

The shared kernel every convergence engine is built on. Today it holds the document kinds and the document header, the shared terms (discipline, standard module, engine), the guardrails and the review battery contract, procedures and their runs, engine messages, the standard module manifest, selection and loader, the tools (`engine-lint`, `engine-document`, `engine-scaffold`, `engine-review`, `engine-procedure`, `engine-module`, `engine-context-retrieval`, `engine-versions`, `engine-migrate`, `engine-config`, `engine-signal`, `engine-catalog`, `engine-measure`, `engine-stop-guard`, `engine-harness`) and the scaffold that creates engine repositories. No personal data may enter this repository: a document refers to a person as "the individual", and the people a group's engines serve are its members (`registry:terms`).

## First Step in Every Session

1. Work in a git worktree on its own branch: `git worktree add .claude/worktrees/<name> -b <branch>`.
2. Run `task install` there if `.venv/` is missing.
3. Run `task versions -- prepare` once per clone: it turns on git's commit-graph with changed-path filters, which version and history questions need, and is quick once done (`guideline:versioning` § The Index).
4. Read `artifact-types/registry.md` and `guidelines/registry.md`, then only the guidelines the task needs. A Decision (`decisions/registry.md`) says why a standard is shaped as it is; open one only to understand or change that standard. Plans and working papers never live here; a Decision never cites them.

## Working Agreements

- **Plan first.** Agree the plan with the maintainer before editing.
- **Where a change belongs** (`guideline:repository-routing`). Here: the document header, the shared definitions and the `engine-` tools, only what every engine needs unchanged and nobody selects (`registry:terms`, `kernel`). Standards shared between engines go to `convergence-engine-standards`; one discipline's standards and tools to its engine; routing to the steward; a person's or group's own content, overrides to a selected standard module included, to their workspace. Personal data never enters the kernel, an engine or the standards repository.
- **A change another repository owns** is made there, on its own branch and pull request, and never copied here; each pull request links the other. A dependent pull request may pin an unmerged kernel commit only as a draft, linked both ways, with the kernel pull request merged by a merge commit and the pin moved after it (`guideline:repository-routing` § Pinning an Unmerged Kernel Commit). So kernel pull requests are merged with a merge commit.
- **Documents are created by the tools**, never by hand-typed UUIDs: `task document -- new decision|backlog|registry|guardrail|guideline|member|grant|change|assumption|objection|waiver|agent-definition …` (`--help` on each), `task document -- mint-uuid standing|time-ordered`. A document is retitled, and reslugged where safe, only with `task document -- retitle UUID --title … [--slug …] [--dry-run]`, which rewrites every copy of its title. A document is signed only with `task document -- ratify …`, which checks the member's grant as it writes the mark (`guideline:members-and-grants`). The header rules: `artifact-types/registry.md` § The Document Header.
- **Content is a document of a registered kind**, from its template, at its kind's home; never a free-form page such as a `docs/` file (`decision:2026-12-06-content-uses-the-registered-document-kinds`; lint: `CONTENT_OUTSIDE_KINDS`).
- **One home per fact.** Vocabularies live in `registries/`, document templates in `templates/documents/`, the engine repository templates in `templates/engine-repository/`. The Python package reads them from there (an installed kernel carries copies made at build time). Never copy them into code.
- **Changing what engines receive.** A change to `templates/` or `registries/` reaches an engine only when it moves its pinned kernel commit. The engine repository templates end in `.tmpl`; a path part starting `dot-` becomes a dot-file.
- **Tools.** Kernel tools are named `engine-…`; an engine's own tools take the engine's slug. Subcommands for different kinds of work, arguments for how it is done.
- **Supply chain.** Exact pins, `uv.lock` committed, `exclude-newer` at least 14 days back (`pyproject.toml`). Install frozen. Python is 3.14 (`.python-version`), whatever the machine's global pin.
- **uv's cache lives in the repository** (`.uv-cache/`, git-ignored), so git applies this tree's configuration to uv's own clones. Run uv through `task`, or from the repository root.
- **Python checks.** ruff lints and formats; mypy (strict) is the type gate and ty runs beside it (`task check`).
- **Decided work is never deferred.** Never recommend deferring decided work; report each brief item as built, or blocked with the blocker and the smallest step that clears it (`guideline:session-conduct` § Finishing the Work).
- **Commit as you go.** Each commit names its Change in a `Change-UUID` trailer, which the `commit-msg` hook adds (`task document -- select-change …`; `guideline:changes-and-commits`). The pre-commit hook runs lint, the reviewer-file check, ruff, mypy and ty, and reports every failure; `task pre-commit` adds the tests, runs before a pull request, and runs in CI on every pull request.
- **Review battery.** Run the `review-battery` skill once, when the work is ready to merge: committed, and ratified or signed off where that is required (`guideline:review-battery` § When the Battery Runs). After changing a guardrail, `.engine-review.yaml` or `templates/review-agents/`, run `task review -- write-reviewers`, then `task harness -- install` so the harness has the rendered agents.

## Navigation

| Need | Go to |
| --- | --- |
| What a change needs: what governs a document, what cites it, what a change reaches | `task context -- governs\|cited-by\|reach\|gather …` (`guideline:finding-context`) |
| Whether another engine already provides a tool or standard you are about to build | `task catalog -- find …` (`guideline:finding-what-other-engines-provide`) |
| Document kinds, the document header, the engine identity file, a standard module's manifest, selection and lock | `artifact-types/registry.md`; as data, `document-kinds.yaml` |
| Declaring, selecting (at the root or per project), pinning and loading standard modules | `artifact-types/registry.md` § Standard Module Manifest, § Standard Module Selection and Lock |
| Writing, releasing, requiring and citing standard modules; types across engines; principles | `guideline:standard-modules`; `artifact-types/registry.md` § Principle and Tension |
| Shared terms: discipline, standard module, engine, kernel | `registries/terms.md` |
| Vocabularies | `registries/registry.md` |
| Members, grants and signing a document | `guideline:members-and-grants` |
| Commits and their Changes | `guideline:changes-and-commits` |
| Guardrails; how the review battery runs | `guardrails/registry.md`; `guideline:review-battery` |
| How the kernel's work is done: its standards | `guidelines/registry.md` |
| Why the kernel is shaped this way | `decisions/registry.md` |
| The stop guard; which harnesses support which features | `guideline:stop-guard`; `guideline:harness-support` |
| Considering or evaluating anything; which model each role runs on | `guideline:consideration`; `guideline:model-pinning` |
| Open items | `backlog/` |
| Document templates; reviewer templates | `templates/documents/`; `templates/review-agents/` |
| The engine repository templates | `templates/engine-repository/` |
| The tools' code and tests | `src/convergence_engine_kernel/`, `tests/`; lint at scale, `benchmarks/` (`task benchmark`, `task benchmark-history`) |
| Where a change belongs; when and where to push; selecting and overriding standards; raising an issue | `guideline:repository-routing` |
| Tasks | `Taskfile.yml` (`task --list`) |
