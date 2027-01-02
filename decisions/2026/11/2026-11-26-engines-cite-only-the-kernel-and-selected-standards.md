---
decision_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738
decision_slug: 2026-11-26-engines-cite-only-the-kernel-and-selected-standards
title: "Engines cite only the kernel and the standards they select, and state their own boundaries"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [repository-structure, sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 4eabb7f9-2091-41db-b47e-a6e84e061b04, document_title: "Citing a document in another repository, and checking that it resolves"}
cites_decisions:
  - {document_kind: decision, document_uuid: 265e38b6-4662-48c6-94b9-e971e5246be7, document_title: "Engines beyond those installed are found through one generated catalog per list"}
---

# Engines cite only the kernel and the standards they select, and state their own boundaries

## Challenge Statement

When an existing engine moves onto the kernel, its Decisions on kinds the kernel now owns are superseded by a Decision of its own, and links from its living standards must point somewhere that lint can resolve. A relationship that may only target the same repository cannot say that. There is no expected case for one engine citing another: nobody should have to pull an engine only because it holds a Decision relevant to theirs, and Decisions several engines share need a shared home that does not require a kernel release, with all the testing a kernel update brings, each time a common case arises. Two kinds of reference cross engines by design: a result that cites another engine's result (a technical design citing a use case), and the steward's routing data. Engines also need to divide work without overlapping, which they cannot check if no engine may read another.

## Decision

- A relationship or governance field may target a document in the same repository, or a document of the pinned kernel or a pinned standard module, by UUID. Lint resolves those from installed data.
- No engine cites another engine's standards or Decisions. Shared Decisions live in the standards repository, which engines select.
- Two kinds of reference are outside that ban: a result reference (one result citing another by its result kind and UUID), and the steward's routing data.
- Each engine states its own boundaries, in its own documents and in its manifest's `bounds` field. Overlap is caught by tools:
  - before a release, a check over the engines in the same published list fails if two engines' boundaries overlap;
  - a steward runs the same check when it installs an engine.
- Boundary Decisions stay with each engine, never in the standards layer.
- Engines never communicate with each other directly; a steward coordinates work across engines. An engine used without a steward works, with fewer capabilities than through one.

## Rationale

Every reference an engine makes must be checkable from what is installed beside it, and no engine should have to read, pull or update for another. The pinned kernel and pinned standard modules are installed beside the engine, so a reference into them resolves as reliably as a local one and changes only when the pin moves. Another engine is not installed, so a reference into it could not be checked, would make one engine's change a reason to update another, and would make someone pull an engine only to read one Decision. Shared Decisions therefore go to the standards repository, which engines select and pull as they need, rather than the kernel, whose every change means a release and its testing. Results and routing are data about work, not standards an engine follows, so they need to name other engines' outputs and are exempt. Boundaries follow the same logic: each engine states its own, and tools comparing the stated boundaries catch overlap, before release across a published list and again at install, without any engine reading another. Putting boundary Decisions in the standards layer instead would make every engine watch that layer for new boundaries, rather than pulling standards only as needed. Coordination only through the steward keeps each engine's surface to its own discipline; an engine used alone still works, at the cost of what only cross-engine coordination provides.

**When to revisit:** when a common case needs a shared Decision that neither the kernel nor a standard module fits; when `bounds` and the definition of overlap are designed.

## Options Considered

### References to the pinned kernel and standard modules; boundaries stated per engine and checked by tools (chosen)

**Advantages**

- Every reference lint follows is resolvable from installed data.
- No engine depends on another engine's repository, and nobody pulls an engine only to read one of its Decisions.
- Shared Decisions have a home in the standards repository that needs no kernel release.
- Overlap between engines is caught twice, before a release and at install, without any engine reading another.

**Disadvantages**

- Overlap detection needs a checkable boundary field in the manifest, not yet designed.
- A Decision that two engines both need must be moved to the standards repository before either can cite it.

### Same-repository references only

**Advantages**

- The simplest check.

**Disadvantages**

- An engine could not supersede its own Decision in favour of the kernel's while saying so in a field.

### Engines cite one another's Decisions directly

**Advantages**

- A Decision is cited where it already is, with no move to a shared home.

**Disadvantages**

- The cited engine is not installed, so lint cannot resolve the reference.
- A reader must pull another engine only to read one Decision, and that engine's changes become a reason to update the citing one.

### Boundary Decisions in the standards layer

**Advantages**

- One place to read how engines divide work.

**Disadvantages**

- Every engine would have to watch the standards layer for new boundary Decisions, instead of pulling standards only as it needs them.

## Consequences

- `RELATION_TARGET` accepts local, pinned-kernel and pinned-module targets and refuses any other.
- The manifest gains `bounds`, which states an engine's boundaries checkably (owned document kinds, result kinds produced, action kinds), and the overlap check is built over it, before release and at install. It is named `bounds`, not `boundaries`, because the document kinds an engine owns are a limit on what it holds, not a dividing line between engines like the result and action kinds.
- A case that seems to need one engine to cite another is raised at once with the maintainer, since none is expected.
- Prose citations across repositories still need a form (`backlog:cross-repository-citations`); the published list the overlap check reads is the discovery catalog (`guideline:finding-what-other-engines-provide`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
