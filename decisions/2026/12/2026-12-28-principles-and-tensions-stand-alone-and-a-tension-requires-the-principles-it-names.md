---
decision_uuid: 7033e3df-7d60-47e5-a2f2-0cd969dfc5fe
decision_slug: 2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names
title: "Principles and tensions stand alone in principles standard modules, and a tension's module requires the principles it names"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [standard-modules, decision-records]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, document_title: "Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two"}
---

# Principles and tensions stand alone in principles standard modules, and a tension's module requires the principles it names

## Challenge Statement

`decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` put a principle in a principles standard module, or in an engine's own repository, and `guideline:standard-modules` § Principles adds that a principle is never written in a standard's own standard module. It kept a tension "in the narrowest principles standard module that holds or requires both" of its principles (point 5), but said nothing of a tension written in a standard's own module, and no check enforced either rule: a principle or a tension could sit in any module, among the standards of that module.

A principle or tension held in a standard's module is tied to that module. Others may rest on it, through `principles`, `principles_set_aside` or a tension naming it, and each of them then requires a module they need for nothing else. When that module's publisher drops the document, or the module is retired, what rested on it loses its ground at the next release, though its own text never changed and its own authors were never asked. A tension written beside one standard has the same weakness, and a tension whose module does not require the modules defining its principles can be locked without them, so it names principles the lock does not hold.

## Decision

1. **A principle or a tension stands alone.** It is written in a principles standard module, a standard module that holds only principles, tensions and the Decisions that admit them, or in an engine's or workspace's own repository when only its own conduct rests on it; never in a module that holds any other document. Lint refuses a principle or a tension in a module the repository holds that also holds a document of another kind (`PRINCIPLES_STAND_ALONE`).
2. **A tension's module requires the principles the tension names.** Each principle a tension in a standard module names is defined in that module or in a standard module it requires directly. Lint refuses a tension naming a principle that is defined elsewhere, at the repository's home included (`TENSION_REQUIRES`), where the module is written, as `STATEMENT_CITATION` is checked.
3. **One principle or one tension to a principles standard module**, beside the Decisions that admit it. Lint refuses a module the repository holds that holds two (`PRINCIPLES_STAND_ALONE`).
4. **Many modules from one source cost no more to fetch than one.** `engine-module add`, `lock` and `sync` list a source's tags once per run, fetch every commit a step needs from it together, and its standard modules' files in one more fetch; walking `requires` adds one fetch for each level.

The fields and checks: `artifact-types/registry.md` § Principle and Tension; how to write and require them: `guideline:standard-modules` § Principles.

## Rationale

A principle is a value several standards rest on, and a tension settles two of them; neither belongs to any one standard, so neither should live, or end, with one. Keeping them in modules that hold nothing else means a module is selected for its principles only when its principles are wanted, its publisher changes it only to change principles, and a standard's release cannot take away what other standards rest on. Requiring the defining modules from a tension's module is the same rule the kernel already applies to citations (a part cites only its own module or one it requires directly): it makes the lock bring in every principle a tension names, so a tension never refers to a value the lock lacks, and a principle's retirement is seen by the module that depends on it when its lock moves.

One principle or tension to a module makes each one what a repository selects, requires and releases: a standard requires exactly the principles it rests on, a tension's module requires exactly the two it names, and a principle is retired or superseded without releasing its neighbours. That multiplies the modules one source serves, so the tools are built to ask each source the same number of times however many of its modules are wanted; otherwise the finer division would be paid for in network round trips on every lock.

The rules are checked by lint where the modules are written, because that is where the document and the manifest can be compared before a release, at no model cost, and where a publisher can still fix the module. A selecting repository needs no second check: a lock already refuses a module whose requirements it cannot bring in.

**When to revisit:** if a principles module needs another kind of document beside principles, tensions and Decisions; if selecting principles one module at a time proves too laborious for those who select them, which a bundle of principles modules would answer without changing this rule.

## Options Considered

### Principles and tensions stand alone, and a tension's module requires what it names (chosen)

Both kinds live only in modules holding nothing else, or in a repository's own home for its own conduct, and a tension's module requires the modules defining its principles; both checked by lint where modules are written.

**Advantages**

- What rests on a principle or tension is never held hostage to an unrelated standard's release or retirement.
- A lock that holds a tension holds both its principles, so a tension never names a value the lock lacks.
- Both rules are mechanical and checked by lint at no model cost, before a release.

**Disadvantages**

- A publisher who writes one standard and its principle must publish two modules and keep a requirement between them.
- A tension between principles of two modules needs its module to require both, so the requirement graph among principles modules grows.

### Several principles and tensions in one principles module

A principles module holds a family of principles, each selectable on its own inside it, or all taken together.

**Advantages**

- Fewer modules, manifests and release tags to keep.

**Disadvantages**

- Selecting one principle either brings its neighbours or needs a second selection mechanism inside a module, which the kernel does not have.
- Retiring or changing one principle releases the whole family, and every standard requiring it sees a new version.

### Keep the guideline's rule for principles only, unchecked

Leave tensions where their authors put them, and leave the principle rule as guidance.

**Advantages**

- Nothing to build, and no module has to be split.

**Disadvantages**

- The weakness the ruling exists to remove stays: a tension or principle in a standard's module vanishes with it while others still rest on it.
- An unchecked rule is applied differently by each session, which is the variance an engine exists to remove.

## Consequences

- `guideline:standard-modules` § Principles and `artifact-types/registry.md` § Principle and Tension state both rules and name the checks.
- The kernel gains `PRINCIPLES_STAND_ALONE` and `TENSION_REQUIRES`, run over the modules a repository holds; `PRINCIPLES_STAND_ALONE` also refuses a module holding two principles or tensions.
- The standards repository's two principles modules hold only principles and one Decision, and it holds no tension (read 2026-12-29 at its commit `345522b`: `standard-modules/general/principles/` holds twelve principles, `standard-modules/technology/general/design-principles/` thirteen). They meet the first rule but not point 3, so each principle there becomes a module of its own before the standards repository moves its kernel pin, and every selection naming the two modules names the new ones.
- `engine-module` asks a source once for its tags and fetches commits and files in batches (`src/convergence_engine_kernel/modules/git_source.py`), and the kernel's tests count the fetches: adding six modules released at two commits of one source lists its tags once and fetches twice, as adding one does.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
