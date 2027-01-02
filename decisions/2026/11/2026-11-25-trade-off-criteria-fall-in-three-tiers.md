---
decision_uuid: 446435f8-0437-4134-a537-ff2619464daf
decision_slug: 2026-11-25-trade-off-criteria-fall-in-three-tiers
title: "Trade-off criteria fall in three tiers: Fixed Guarantees, Firm Qualities, Flexible Refinements"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [standard-modules, documentation]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [f38b704d565f3293ae23fa44ddc4152f5a9b7e18, da5c65098fce506c99e46bda0730e2cad24755c8]}
cites_decisions:
  - {document_kind: decision, document_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, document_title: "Standard modules are selected and composed by each group"}
---

# Trade-off criteria fall in three tiers: Fixed Guarantees, Firm Qualities, Flexible Refinements

## Challenge Statement

When two criteria in a standard or guideline pull against each other, a session needs to know which yields. Without a ranking, two sessions weigh the same trade-off differently, and the difference shows up only after their results disagree. Every standard that weighs criteria faces this, and each one written without a shared ranking states its order its own way, or not at all.

## Decision

The criteria a standard or guideline weighs fall in three tiers:

- **Fixed Guarantees**: never violated; every guarantee is codified as a pattern or convention.
- **Firm Qualities**: upheld unless a documented decision says otherwise; applied in priority order.
- **Flexible Refinements**: first to yield; deviations logged; never overrule a quality.

A kernel template carries the tiers to every standard that weighs criteria (`backlog:trade-off-criteria-template`).

## Rationale

A ranking settles a trade-off only if every session reads it the same way, so each tier is defined by how rigid it is and by what makes its rigidity checkable. A guarantee never bends, and because each is codified as a pattern or convention, a check can find a violation rather than a reviewer having to notice it. A quality bends only through a documented decision, so every exception has a record and a reason, and the qualities are ranked, so two qualities in conflict have one answer. A refinement bends first, but each deviation is logged, so a refinement that keeps yielding becomes visible, and it never overrules a quality, so the tiers never invert. Leaving trade-offs to each standard's prose costs nothing to write, but it is exactly the condition under which sessions diverge.

The names carry the same structure. The adjective carries the rigidity (fixed, firm, flexible: least to most yielding) and the noun the kind of value (a guarantee, a quality, a refinement), so a name read alone says both how far the criterion bends and what it is worth; the shared initial makes the three read as one set. A name may carry layered meaning like this where its role calls for it.

A template, rather than a paragraph in each standard, puts the tiers in the same place in every standard that weighs criteria, so a session finds them where it expects them. Until the template exists, a backlog item holds the naming and its explanation so the work is not re-derived.

**When to revisit:** when a criterion fits none of the tiers, or the template shows a fourth is needed.

## Options Considered

### Three tiers by rigidity (chosen)

Every criterion a standard weighs is placed in one of three tiers, each with a fixed rule for when it yields; the qualities are ranked among themselves.

**Advantages**

- Every trade-off has a stated order of yielding, so two sessions facing the same conflict reach the same answer.
- Guarantees are codified as patterns or conventions, so a violation can be checked rather than argued.
- An exception to a quality needs a documented decision, so every exception is reviewable and carries its reason.
- Deviations from refinements are logged, so a refinement that keeps yielding is seen and can be promoted or dropped.
- A refinement never overrules a quality, so the order between tiers cannot invert under pressure.
- The names say each tier's rigidity and value at a glance, and read as one set.
- A template gives every standard the same structure, found in the same place.

**Disadvantages**

- Each criterion must be placed in a tier, and each quality ranked, before the standard is complete.
- Codifying every guarantee as a pattern or convention, and logging every deviation from a refinement, is work each standard carries.
- Until the template exists, standards state their tiers their own way.

### Leave trade-offs to each standard's prose

Each standard explains its own priorities in its own words.

**Advantages**

- No template to fill, and nothing to rank before a standard is written.

**Disadvantages**

- Sessions weigh the same trade-off differently, so results diverge.
- Nothing separates a criterion that may never bend from one that bends first, so an exception cannot be judged as allowed or not.
- Exceptions leave no record, so a criterion that is routinely set aside goes unnoticed.

## Consequences

- `backlog:trade-off-criteria-template` builds the template; its home within `templates/` is open.
- Every standard that weighs criteria places them in the three tiers once the template exists.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
