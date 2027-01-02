---
decision_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6
decision_slug: 2026-11-25-engines-are-generated-from-one-scaffold
title: "Engines are generated from one scaffold that pins the kernel"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [da5c65098fce506c99e46bda0730e2cad24755c8, 5903f34815353606e49736009b6df79f1515201b]}
---

# Engines are generated from one scaffold that pins the kernel

## Challenge Statement

Every engine is brought online now, in parallel, and used as needed, with the steward online beside them so that no decision is lost. Six engines and the steward need the same day-one shape. Six hand copies would be six things to keep the same, and copying an existing engine in an older format would turn one migration into seven. Each engine must also work without a steward, since an engine may be used on its own.

## Decision

`engine-scaffold create` writes a new engine repository from the kernel's engine repository templates (`templates/engine-repository/`) and document templates (`templates/documents/`):

- `README.md` as a navigation hub, `CLAUDE.md`, and `engine.yaml` with a minted `engine_uuid` and an empty `produced_result_kinds`;
- `decisions/registry.md`, `registries/registry.md` and `backlog/README.md`; copies of the kernel's document templates, at `templates/documents/` as in the kernel;
- `.engine-lint.yaml`, a `Taskfile.yml`, a pre-commit hook in `.githooks/`, `.gitignore`;
- `pyproject.toml` pinning the kernel at one full commit hash, with `exclude-newer` 14 days before the generation date, and the `uv.lock` it resolves.

Decisions are ratified, not standards: each standard is governed by the Decisions that back it, and an engine works under standards whose Decisions are ratified. The engine templates state this (`templates/engine-repository/CLAUDE.md.tmpl`). An engine holds only its discipline's content. It runs the kernel's tools (`engine-lint`, `engine-document`) from its pinned commit and needs nothing else to work.

## Rationale

Bringing every engine online at once makes their shared shape the cost to control, so the shape has one source. One generator keeps every engine on one header and one set of checks, and an engine is changed by moving its kernel pin rather than by editing seven copies. A pin records exactly which kernel an engine's work ran under, and moving it is one deliberate, reviewed step rather than something parallel agents each do. Pinning by commit through `uv.lock` gives an exact, reviewable dependency with no package index and no vendored copy, and the 14-day `exclude-newer` margin keeps a dependency release out of every new engine until it has been public for two weeks, long enough for a compromised release to be found and withdrawn. The pre-commit hook is a plain git hook so that no unpinned tool is installed to run it. Because an engine must work without a steward, everything it needs is in its own repository or at its pinned kernel commit. Day-one pieces are kept where an existing engine's history proves they are needed (registries, templates, lint, a Taskfile, a navigation README, an agent guide), and left out where they are not yet (guardrails, standard modules, a review battery, CI). Against the alternatives: copying an existing engine starts from something that works but carries its old header and its discipline into every engine, and vendoring the kernel avoids a fetch at the price of seven copies of its code. Ratification attaches to Decisions because a standard states what its Decisions ruled: ratifying those Decisions is what makes the standard binding, so signing each standards file, or holding an engine back until a standard module is signed, would add a second approval of the same ruling and delay work for nothing.

**When to revisit:** at the first kernel change an existing engine needs (`backlog:kernel-pin-update`), or when an engine needs a file every engine would need too.

## Options Considered

### A generator in the kernel, pinning the kernel by commit (chosen)

**Advantages**

- One source for every engine's day-one shape, tested once, so every engine starts alike.
- Each engine's tools come from an exact, locked commit, and the pin records which kernel every change ran under.
- A kernel change reaches an engine through one reviewed pin move, never through parallel edits to copies.
- An engine works alone: its tools, templates and checks are in its own repository or at its pin, so no steward is needed.
- The 14-day `exclude-newer` margin keeps a dependency version published in the last two weeks out of every generated engine.

**Disadvantages**

- Fetching the pinned kernel needs access to its repository.
- Templates are copied into each engine for reading and can lag the kernel until the pin moves.

### Copy an existing engine's repository and strip it

**Advantages**

- Starts from a working engine.

**Disadvantages**

- Carries the old header and that engine's discipline-specific content into every engine; a migration for each.
- Each copy drifts from the others, with no single source to correct them from.

### Vendor the kernel's code into each engine

**Advantages**

- No fetch at install.

**Disadvantages**

- Seven copies of the kernel's code to keep the same; a fix reaches each only by hand.
- A vendored kernel is not on the day-one list.

### Ratify standards files, or wait for a signed standard module

Each standards file carries its own ratification, or an engine works under Decisions and backlog items only until a first standard module is signed.

**Advantages**

- Each standards file carries a signature of its own.

**Disadvantages**

- A standard states what its Decisions ruled, so signing it again is a second approval of the same ruling.
- Holding an engine to Decisions and backlog items until a package is signed delays its work with no gain in what is ratified.

## Consequences

- The six new engines and the steward start from this generator.
- `engine-lint` blocks every commit that breaks the header, an index or the engine identity.
- An engine works under its standards as soon as the Decisions behind them are ratified; no standards file or package carries a ratification of its own.
- Not on day one, each recorded: the fail-closed privacy check, the repository-visibility check, citation checks across repositories, and the kernel pin update (`backlog/`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
