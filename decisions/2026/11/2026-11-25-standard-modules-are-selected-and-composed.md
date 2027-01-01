---
decision_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8
decision_slug: 2026-11-25-standard-modules-are-selected-and-composed
title: "Standard modules are selected and composed by each group"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [standard-modules]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [f38b704d565f3293ae23fa44ddc4152f5a9b7e18, da5c65098fce506c99e46bda0730e2cad24755c8, 5b8e906ac93b5e8bdf3c557fe4a9a65ce71f9499]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 976cda7a-d97c-45ae-a20b-3a65d985b01c, document_title: "Release identity: a signed official list of engines and standard modules"}
---

# Standard modules are selected and composed by each group

## Challenge Statement

`registry:terms` defined the unit a group selects as "How one group practises a discipline at a point in time. A discipline may have many; a group selects one." Read literally, a group that likes one standard module's writing standards and another's naming standards for the same discipline must take one whole standard module or write its own from nothing, and someone who wants a few changes to a standard module for their own voice must fork it and keep the fork current by hand. Every engine reads these terms at its pinned kernel commit, so the restriction would reach every engine, and the kernel is the authority on how standards are selected. Several standard modules can already be combined without conflict, through playbooks that give each action one ruling standard module, so the definition forbade something that works.

Groups select and compose standards (this Decision), but nothing says how a group finds them, how conflicting standards can sit side by side, how standards are classified, or how a group with no standards of its own gets started. A workspace may hold several projects on different stacks, whose standards conflict; an engine that loads both would be misled. A steward that installs engines has no expertise in each discipline, so cannot choose standards alone. These directions are to be considered, with where lists live and how they are organized, and then implemented without deferral; this draft holds them until the consideration's Decision is ratified.

## Decision

Standards are selectable and composable, and ideally extensible, reusable and modular.

1. **Selection.** A group selects whichever standard modules it likes that are relevant to the engine's discipline: any number, not one.
2. **Composition.** A group may combine several standard modules for one discipline into a standard module of its own. Its rulings settle any conflict between them. Each action still has exactly one ruling standard module; a composition is compatible with that rule and is one way to satisfy it.
3. **Overrides.** A minor adjustment to a selected standard module is made as an override in the group's own workspace, so the base standard module can update without upkeep on the group's side. Overrides take effect in a precedence order that never lets them loosen a kernel standard or a safeguard (`decision:2026-11-25-a-workspace-override-narrows-the-kernel-and-adjusts-a-standard-module`). Changing the base standard module, or publishing a new one, is optional.

The term is in `registry:terms` (`module`); where each kind of change is made is in `guideline:repository-routing` § Selecting, Combining and Overriding Standards.

**Standards are found singly and in bundles, and selectable standards are pinned per project.**

- **Never unusable.** A download never leaves an engine unusable.
- **Found singly and in bundles.** Each standard is available on its own, and recommended bundles exist too: per tech stack, per engine where it fits. Official lists of bundles set the shape that unofficial and private lists follow, and are quickly searchable.
- **Pinned per project.** Selectable standards are pinned per project, so conflicting standards may be downloaded as long as no two conflicting ones are active in one project. The context tool pulls in only the project's pinned standards. Pins may change over time. An engine does not pin selectable standards itself.
- **Selection help.** When the steward installs engines for a member who has supplied no standards (a curated official or unofficial list, or a hand-picked one), it offers the defaults or help selecting, starting from a recommendation when the interview supports one. The steward may consult engines during initialization, since it has no expertise per discipline; an engine that later needs standards it lacks fetches them where they exist. Default standards for selecting standards exist and may be replaced by private or unofficial ones at any time.
- **Classification.** Standards carry named classification types, each with its own label; the types and the values of each type are predefined registries, with no overlap between kinds within a type. There is no plain category field.
- **Standard module dependencies.** A tool that finds the standard modules a request needs includes their dependencies in the first pass; without one, long chains of standard module dependencies are not allowed to form.

## Rationale

Standards are meant to be taken from wherever they are good and made a group's own, without writing them from nothing and without keeping a fork. A discipline is what stays the same when a group selects different standards (`registry:terms`, `discipline`); nothing in that definition needs the selection to be a single standard module. Composition lets a group reuse the parts of several standard modules it agrees with instead of copying them, which is the reuse the kernel exists for, and a group that wants to share the result can pull standard modules together, rule their conflicts and publish the composition as a new standard module. Playbooks with one ruling standard module per action show that several standard modules can be selected without two of them ruling one action, so composition costs no convergence as long as the one-ruling-standard-module rule holds. Overrides serve the common case: not everyone will change a base standard module or publish a new one, and contributing is a choice, so a small change lives in the one repository the group owns, a base standard module's update reaches it without a merge, and the precedence order keeps an override from switching off a core safeguard. Against this, selecting one standard module avoids conflicts between standard modules only by forcing a group that likes parts of two to write a third, and adjusting only by forking gives a complete standard module at the price of upkeep on every base update. The cost the chosen option keeps, conflicts between combined standards, is one the group rules once per conflict, and a tool to find them is recorded.

The perspective is that a group should be able to hold whatever standards it may need while each piece of work sees only the standards that govern it. Pinning per project does both. One workspace can hold three platforms on three stacks, each with its own pinned standards, and conflicting standards can be downloaded side by side without confusing an engine, because only one project's pins are active in its work. Loading only those pins through the context tool keeps an agent's context to what governs its project. The pins belong to the project, not the engine, since the same engine serves projects on different stacks; and they may change as a project's needs do. Pinning to the project's technical design is a similar idea and may yet prove better; the direction stays open to a superior option.

Finding standards follows the same balance between a quick start and open choice. Each standard on its own keeps selection open to any combination; recommended bundles, such as defaults per tech stack, let a group start without choosing item by item. Official lists set the form that unofficial and private lists follow, so every list can be searched quickly the same way.

Selection help exists because the steward cannot judge standards in a discipline it does not know. It can offer defaults or a recommendation drawn from the interview, asking more where needed, and consult the engines that do know, such as a design engine that settles a project's stack; an engine that later meets a stack its standards do not cover fetches what it needs. Defaults guide the selection itself, and anyone may replace them. Whatever is downloaded, an engine is never left unusable.

Classification serves conflict detection: knowing which standards address the same thing helps tell whether they conflict, though it will not settle every case. A standard may span several categories, so a single category field cannot describe it; named classification types, each with its own predefined values, can, and keeping the values within a type from overlapping keeps each label meaningful.

Standard module dependencies are bounded for cost. If each standard module's dependencies had to be looked up only after the standard module was found, a long chain would take one lookup after another; a tool that returns dependencies in the first pass avoids that, and without one the chains are kept short.

**When to revisit:** if groups' compositions conflict often enough that ruling them by hand stalls work (`backlog:conflicts-among-combined-standards`), or if overrides grow large enough that they are standard modules in all but name; when the consideration on where lists live and how they are organized reports; if a better option than project pinning is found.

## Options Considered

### Select any relevant standard modules, compose them, override in the workspace (chosen)

**Advantages**

- A group reuses what it likes from several standard modules without copying, which is the reuse the kernel exists for.
- A composition can be shared: standard modules pulled together, their conflicts ruled, and the result published as a new standard module.
- A small change for one group, such as a voice adjustment to a writing standard module, needs no fork and no upkeep when the base updates.
- Changing a base standard module or publishing a new one stays a choice; a group that never contributes still gets the standards it needs.
- Matches what already works: playbooks select several standard modules with one ruling standard module per action.
- Composition costs no convergence while each action keeps one ruling standard module.

**Disadvantages**

- Combined standards can conflict, and the group must rule each conflict; finding them is not yet tooled (`backlog:conflicts-among-combined-standards`).
- A group's practice is spread over its selected standard modules and its own overrides, so reading it takes both.

### A group selects one standard module per discipline

The definition before this Decision.

**Advantages**

- No conflicts between standard modules to rule.

**Disadvantages**

- A group that likes parts of two standard modules must write a third from nothing.
- A group that likes most of one standard module must adopt all of it or fork it.
- Forbids combining standard modules through playbooks, which already works.

### Adjustments only by forking the standard module

**Advantages**

- Every adjustment is a complete, publishable standard module.

**Disadvantages**

- The fork must be kept current by hand each time the base updates.
- Turns every small adjustment into a standard module to maintain, when not everyone will maintain or publish one.

### Pin per project, lists of single standards and bundles (directed)

Each project pins its selectable standards; standards are available singly and in recommended bundles from searchable lists.

**Advantages**

- Conflicting standards coexist in one workspace, active in different projects.
- Context stays to what governs the project, since the context tool loads only its pins.
- One engine serves projects on different stacks without confusion.
- Bundles give a quick start; single standards keep selection open; official lists give unofficial and private lists a form to follow.

**Disadvantages**

- A workspace with many projects holds many pin sets.
- The lists' home and organization are still to be settled.

### Pin per repository

One pin set for the whole repository, engine or workspace, at its root.

**Advantages**

- One pin set per repository, simple to read and update.

**Disadvantages**

- A workspace holding projects on different stacks cannot keep their standards apart, so engines meet conflicting standards in one context.

### The engine pins its selectable standards

Each engine fixes the selectable standards it works with.

**Advantages**

- An engine always knows exactly which standards it applies.

**Disadvantages**

- The same engine serves projects with different stacks and needs, so one engine-wide choice fits none of them well.

### A plain category field

Each standard carries one category.

**Advantages**

- One field, simple to fill.

**Disadvantages**

- A standard may span categories, and one field cannot say which kind of classification a value belongs to.

## Consequences

- `registry:terms` says a group selects any relevant standard modules and may combine them; `guideline:repository-routing` says where a selection, a composition and an override are made.
- A group that combines standards must rule their conflicts; until a tool finds them, the session finds them and brings each to the group (`backlog:conflicts-among-combined-standards`).
- Unratified: these are directions for a consideration. The kernel's standard modules work builds the pinning and loading.
- A workspace pins at its root and may allow variation within it, per project.
- `backlog:cross-engine-standards-dependencies` covers standards in one engine that require standards in another.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
