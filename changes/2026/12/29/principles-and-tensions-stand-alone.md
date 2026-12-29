---
change_uuid: 01a2bff8-2030-738b-9d72-6957c4473621
change_slug: principles-and-tensions-stand-alone
title: "Principles and tensions stand alone, and a tension's module requires the principles it names"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [standard-modules]
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_records: [{record_uuid: 95e347b3-c817-430a-8a9a-51bbfd0c1970, effect: altered}, {record_uuid: 7033e3df-7d60-47e5-a2f2-0cd969dfc5fe, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records", section: "Decisions", version: v1+237837}
---

# Principles and tensions stand alone, and a tension's module requires the principles it names

## Change

`guideline:standard-modules` § Principles states that a tension stands alone as a principle does, in a principles standard module or in an engine's own repository, never beside a standard; that a principles standard module holds only principles, tensions and the Decisions that admit them; and that a tension's standard module defines, or requires directly, every principle the tension names. Lint gains two checks over the standard modules a repository holds: `PRINCIPLES_STAND_ALONE` refuses, at the module's manifest, a module that holds a principle or a tension and any record of another kind; `TENSION_REQUIRES` refuses a tension naming a principle defined at the repository's home or in a standard module its own does not require directly. The draft Decision `decision:2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names` is added, and named with `backs_section: "Principles"` in the guideline's `governed_by`. Tests cover each check both ways, unit and through lint.

## Rationale

The maintainer ruled that a tension stands alone and requires the principles it names, extending the guideline's rule that keeps principles out of a standard's own module: a principle or tension held inside another module is tied to it, and vanishes when that module drops it while others still rely on it. The rule is stated in the guideline that says how standard modules are written, and the Decision records why, as `guideline:writing-records` § Decisions asks. Both rules compare records with a manifest, so they are lint checks where the module is written, like `STATEMENT_CITATION`, at no model cost.

## Consequences

A publisher keeps principles and tensions in modules of their own, and a tension's module lists the modules defining its principles under `requires`. The standards repository passes both checks today: its two principles modules hold only principles and one Decision, and it holds no tension. How finely principles modules are divided (one record per module, or each selectable inside one) is left open for the maintainer.
