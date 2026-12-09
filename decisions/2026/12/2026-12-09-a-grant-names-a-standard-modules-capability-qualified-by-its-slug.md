---
decision_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052
decision_slug: 2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug
title: "A grant names a standard module's signing capability bare where the module is selected, and qualified by its slug anywhere"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [decision-records, standards-packages]
extends:
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
related_records:
  - {record_kind: decision, record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, record_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {record_kind: guideline, record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, record_title: "Members, Grants and Ratification"}
---

# A grant names a standard module's signing capability bare where the module is selected, and qualified by its slug anywhere

## Challenge Statement

A standard module that declares a sealed kind names the capability that signs it in the kind's `signed_by`, such as the use-case module's `confirm-use-case`. `registry:capabilities` holds only the kernel's capabilities, and a grant's statements were checked against that registry alone, so no grant could give a module's capability and no record of a module's kind could be signed under a grant. The members and grants of a group usually live in one workspace that selects no standard module, while the records they sign sit in the workspaces that select one. A grant held there must name a capability its own repository does not know, and the check must still fail closed.

## Decision

- A capability a selected standard module's kind is signed by (`signed_by`) is a known capability wherever that module is selected: a grant there may name it bare, and lint and `engine-record` accept it as they accept the kernel's.
- Anywhere, a grant may name a standard module's capability qualified by the module's slug, `{module_slug}/{capability}` (`use-case/confirm-use-case`). Where the grant is written only its shape is checked; where it is relied on, it entitles only a mark on a kind that the selected module of that slug declares with that `signed_by`. A module not selected there, a capability that module does not sign with, or a kind of another module is covered by nothing.
- A deny statement refuses under either name, in a mark and in delegation. A member gives a capability only under the name they hold it by.
- `engine-record ratify`, `engine-record sign-statement` and `engine-review gate` read the kinds in force where each record sits (the root's, or its project's), the selected standard modules' included, as lint reads them.
- `selected-modules.yaml` and `selected-modules.lock`, at the root or in a project, now decide which marks need a statement, so a change to them is signed by the root, like the other files that decide how records are checked.
- The rules are `guideline:members-and-grants` § Grants and `guideline:standard-modules` § Signing a Standard Module's Kinds.

## Rationale

A module's kind already registers its capability by naming it in `signed_by`, so where the module is selected nothing more is needed than to read that declaration. The gap is the workspace that holds the grants and selects nothing: it cannot know what a module declares, and making it select every module whose records its members sign would tie the group's authority records to every member workspace's selections. Qualifying the name by the module's slug lets the grant say exactly which module's capability it gives without the holding workspace loading that module, and defers the only check that needs the module, whether it declares that capability, to the place where the mark is made and the module is loaded. That keeps the check closed: a name that resolves to nothing entitles nothing, and a mistyped module slug fails at the first ratify rather than widening anything. The slug, not the UUID, is used because a selection already refuses two modules of one slug, and a grant is read and signed by people.

**When to revisit:** if two selected modules ever need to share a slug; if grants must be checked against a module's declaration where they are written; if an engine's own kinds or capabilities (the steward's `prioritize-requests`, an engine's `ratify-ruling`) need to be granted, since the known capabilities are the kernel's and the selected modules' `signed_by` alone and an engine's are not yet read; if a module's kind is signed under a name the kernel or another module also uses, which widens bare grants (below); or if a mark must prove which module's kind it signed after the record moves, since `covered_as` records no module slug and the kind is read from the record's place.

## Options Considered

### Bare where selected, qualified by the module's slug anywhere (chosen)

A selected module's `signed_by` joins the known capabilities; any grant may also name `{module_slug}/{capability}`, checked when relied on.

**Advantages**

- The group workspace grants a module's capability without selecting the module.
- Fails closed: a qualified name resolves only against a module loaded where the mark is made.
- A qualified grant gives one module's capability and never another module's of the same name.

**Disadvantages**

- A misspelt qualified name is accepted where it is written and found only when relied on.
- Two names for one capability. A deny under either name refuses, in a mark and in delegation; an allow is given only under the name it is held by.
- A bare name covers every kind signed under it where it is known: selecting a module whose kind is signed under a name a grant already lists widens that grant. A grant meant for one module's kind names it qualified.

### The group workspace selects every module whose capabilities it grants

**Advantages**

- One name per capability, checked where the grant is written.

**Disadvantages**

- The workspace that holds authority depends on every member workspace's selections and their releases, and must lock and sync modules it never uses.

### The kernel lists every module's capability in `registry:capabilities`

**Advantages**

- One registry, checked everywhere.

**Disadvantages**

- A module's release would need a kernel release; the kernel would carry a vocabulary owned by the standards repository.

### Qualified with a colon, `{module_slug}:{capability}`

**Advantages**

- Reads like the `kind:slug` citations people already write.

**Disadvantages**

- It is a `kind:slug` citation wherever the module's kind is in force: a result-kind module shares its slug with its kind's citation name (`use-case`), so lint reads the use-case module's capability, written that way in backticks in prose, as a citation of a use case named `confirm-use-case` that does not exist, and a reader cannot tell a capability from a record.

### Qualified by the module's UUID

**Advantages**

- Exact even if two publishers used one slug.

**Disadvantages**

- Unreadable in a grant a person signs; a selection already refuses two modules of one slug.

## Consequences

- A group can grant `use-case/confirm-use-case` in its members-and-grants workspace, and a member can confirm a use case in a workspace that selects the use-case module.
- A mark on a module's kind now needs a signed statement before merge, like every other mark, and `engine-record sign-statement` and `engine-review gate` need the selected modules synced, as lint already does.
- A change to a selection or its lock needs the root's signed statement.
- The capabilities an engine declares for its own kinds are still not known to `engine-record` and lint's grant checks; that gap predates this Decision and stays open (when to revisit, above).
- A root grant that is to delegate a module's capability lists it, so the root's holder supersedes the root to add it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
