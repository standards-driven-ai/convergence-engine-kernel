---
decision_uuid: 7033e3df-7d60-47e5-a2f2-0cd969dfc5fe
decision_slug: 2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names
title: "Principles and tensions stand alone in principles standard modules, and a tension's module requires the principles it names"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [standard-modules, decision-records]
cites_decisions:
  - {record_kind: decision, record_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, record_title: "Principles are records defined once, Decisions name the principles that ground them, and tensions are declared between two"}
---

# Principles and tensions stand alone in principles standard modules, and a tension's module requires the principles it names

## Challenge Statement

`decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` put a principle in a principles standard module, or in an engine's own repository, and `guideline:standard-modules` § Principles adds that a principle is never written in a standard's own standard module. It kept a tension "in the narrowest principles standard module that holds or requires both" of its principles (point 5), but said nothing of a tension written in a standard's own module, and no check enforced either rule: a principle or a tension could sit in any module, among the standards of that module.

A principle or tension held in a standard's module is tied to that module. Others may rest on it, through `principles`, `principles_set_aside` or a tension naming it, and each of them then requires a module they need for nothing else. When that module's publisher drops the record, or the module is retired, what rested on it loses its ground at the next release, though its own text never changed and its own authors were never asked. A tension written beside one standard has the same weakness, and a tension whose module does not require the modules defining its principles can be locked without them, so it names principles the lock does not hold.

## Decision

1. **A principle or a tension stands alone.** It is written in a principles standard module, a standard module that holds only principles, tensions and the Decisions that admit them, or in an engine's or workspace's own repository when only its own conduct rests on it; never in a module that holds any other record. Lint refuses a principle or a tension in a module the repository holds that also holds a record of another kind (`PRINCIPLES_STAND_ALONE`).
2. **A tension's module requires the principles the tension names.** Each principle a tension in a standard module names is defined in that module or in a standard module it requires directly. Lint refuses a tension naming a principle that is defined elsewhere, at the repository's home included (`TENSION_REQUIRES`), where the module is written, as `STATEMENT_CITATION` is checked.
3. How finely principles and tensions are divided between principles standard modules is not settled here: whether each principle or tension is a module of its own, or each is selectable on its own inside a principles module, is open, and both rules above hold under either.

The fields and checks: `artifact-types/registry.md` § Principle and Tension; how to write and require them: `guideline:standard-modules` § Principles.

## Rationale

A principle is a value several standards rest on, and a tension settles two of them; neither belongs to any one standard, so neither should live, or end, with one. Keeping them in modules that hold nothing else means a module is selected for its principles only when its principles are wanted, its publisher changes it only to change principles, and a standard's release cannot take away what other standards rest on. Requiring the defining modules from a tension's module is the same rule the kernel already applies to citations (a part cites only its own module or one it requires directly): it makes the lock bring in every principle a tension names, so a tension never refers to a value the lock lacks, and a principle's retirement is seen by the module that depends on it when its lock moves.

Both rules are checked by lint where the modules are written, because that is where the record and the manifest can be compared before a release, at no model cost, and where a publisher can still fix the module. A selecting repository needs no second check: a lock already refuses a module whose requirements it cannot bring in.

**When to revisit:** if the granularity question (point 3) is ruled in a way that changes what a principles standard module is; if a principles module needs another kind of record beside principles, tensions and Decisions.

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

### Keep the guideline's rule for principles only, unchecked

Leave tensions where their authors put them, and leave the principle rule as guidance.

**Advantages**

- Nothing to build, and no module has to be split.

**Disadvantages**

- The weakness the ruling exists to remove stays: a tension or principle in a standard's module vanishes with it while others still rest on it.
- An unchecked rule is applied differently by each session, which is the variance an engine exists to remove.

## Consequences

- `guideline:standard-modules` § Principles and `artifact-types/registry.md` § Principle and Tension state both rules and name the checks.
- The kernel gains `PRINCIPLES_STAND_ALONE` and `TENSION_REQUIRES`, run over the modules a repository holds. The standards repository's two principles modules hold only principles and one Decision (read 2026-12-28 at its commit `a859ace`, `standard-modules/general/principles/` and `standard-modules/technology/general/design-principles/`), and it holds no tension, so it passes both when it moves its kernel pin.
- The granularity of principles modules is raised with the maintainer as a question; until it is ruled, a principles standard module may hold several principles and tensions.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
