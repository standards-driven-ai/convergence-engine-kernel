---
decision_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052
decision_slug: 2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug
title: "A grant names a standard module's capability qualified by its slug"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-09
concerns: [decision-records, standard-modules]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T15:30:15Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
extends:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
cites_decisions:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
---

# A grant names a standard module's capability qualified by its slug

## Challenge Statement

A standard module that declares a sealed kind names the capability that signs it in the kind's `signed_by`, such as the use-case module's `confirm-use-case`. `registry:capabilities` holds only the kernel's capabilities, and a grant's statements were checked against that registry alone, so no grant could give a module's capability and no document of a module's kind could be signed under a grant. The members and grants of a group usually live in one workspace that selects no standard module, while the documents they sign sit in the workspaces that select one. A grant held there must name a capability its own repository does not know, and the check must still fail closed.

## Decision

- A capability a selected standard module's kind is signed by (`signed_by`) is a known capability wherever that module is selected: a grant there may name it bare, and lint and `engine-document` accept it as they accept the kernel's.
- The qualified name is that module's capability, not a narrowing of a broader one: `within` still says where a grant holds.
- A mark on a standard module's kind records the module's slug in `covered_as.module_slug`, beside the other facts the grant is checked against, so a qualified grant is checked against what the document was when it was signed, and moving it later changes nothing.
- Anywhere, a grant may name a standard module's capability qualified by the module's slug, `{module_slug}/{capability}` (`use-case/confirm-use-case`). Where the grant is written only its shape is checked; where it is relied on, it entitles only a mark on a kind that the selected module of that slug declares with that `signed_by`. A module not selected there, a capability that module does not sign with, or a kind of another module is covered by nothing.
- A deny statement refuses under either name, in a mark and in delegation. A member gives a capability only under the name they hold it by.
- `engine-document ratify`, `engine-document sign-statement` and `engine-review gate` read the kinds in force where each document sits (the root's, or its project's), the selected standard modules' included, as lint reads them.
- `selected-modules.yaml` and `selected-modules.lock`, at the root or in a project, now decide which marks need a statement, so a change to them is signed by the root, like the other files that decide how documents are checked.
- The rules are `guideline:members-and-grants` § Grants, § Roots and Delegation, § Ratifying a Record and § Signed Statements, `guideline:standard-modules` § Signing a Standard Module's Kinds, and `artifact-types/registry.md` § Decision (`covered_as`) and § Standard Module Selection and Lock (what the tools load).

## Rationale

A module's kind already registers its capability by naming it in `signed_by`, so where the module is selected nothing more is needed than to read that declaration. The gap is the workspace that holds the grants and selects nothing: it cannot know what a module declares, and making it select every module whose documents its members sign would tie the group's authority documents to every member workspace's selections. Qualifying the name by the module's slug lets the grant say exactly which module's capability it gives without the holding workspace loading that module, and defers the only check that needs the module, whether it declares that capability, to the place where the mark is made and the module is loaded. That keeps the check closed: a name that resolves to nothing entitles nothing, and a mistyped module slug fails at the first ratify rather than widening anything. The slug, not the UUID, is used because a selection already refuses two modules of one slug, and a grant is read and signed by people. The module's slug is recorded in the mark's `covered_as` because a grant is checked against facts the mark keeps, never against where the document sits today (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`). The selection and its lock are signed by the root because, once the gate reads the selected modules' kinds, they decide which marks need a statement: a request dropping a module would otherwise drop the statements its marks need, unsigned.

**When to revisit:** if two selected modules ever need to share a slug, or groups take modules of one slug from different publishers; if grants must be checked against a module's declaration where they are written; if an engine's own kinds or capabilities (such as an engine's `prioritize-requests` or `ratify-ruling`) need to be granted, since the known capabilities are the kernel's and the selected modules' `signed_by` alone and an engine's are not yet read; or if a module's kind is signed under a name the kernel or another module also uses, which widens bare grants (below). The open gaps: `backlog:declared-capabilities-reach-the-grant-checks`.

## Options Considered

### Bare where selected, qualified by the module's slug anywhere (chosen)

A selected module's `signed_by` joins the known capabilities; any grant may also name `{module_slug}/{capability}`, checked when relied on.

**Advantages**

- The group workspace grants a module's capability without selecting the module.
- Fails closed: a qualified name resolves only against a module loaded where the mark is made.
- A qualified grant gives one module's capability and never another module's of the same name.

**Disadvantages**

- A misspelt qualified name is accepted where it is written and found only when relied on.
- A selection refuses two modules of one slug, but only within itself: a qualified grant held in the group's workspace reaches whichever module of that slug a member workspace selects, another publisher's included.
- Two names for one capability. A deny under either name refuses, in a mark and in delegation; an allow is given only under the name it is held by.
- A bare name covers every kind signed under it where it is known: selecting a module whose kind is signed under a name a grant already lists widens that grant. A grant meant for one module's kind names it qualified.

### A module's result kind is signed under `ratify-result`, narrowed by `result_kinds`

The kernel already has `ratify-result`, and a statement narrows it to named result kinds (`within.result_kinds`, recorded in `covered_as.result_kind`).

**Advantages**

- Nothing new: no second name for a capability and no widening of bare grants.

**Disadvantages**

- The capability a kind is signed by is its declaration's to name (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`), and the use-case module names `confirm-use-case`; the kernel would have to refuse or override that.
- `ratify-result` ratifies an engine's result, while a use case may be supplied by a person; and it reaches only result kinds, so a module's other sealed kinds would still have no capability a group could grant.
- A module that does choose `ratify-result` is not prevented: this Decision covers a module whose kind names its own capability.

### A `within` key for module slugs, with the capability bare

A statement would list `confirm-use-case` and narrow it with `within.module_slugs`.

**Advantages**

- Narrowing stays in `within`, beside the other named fields.

**Disadvantages**

- The workspace that holds the grant still does not know the bare name, so it would have to accept every unknown name where the grant is written; the qualified name accepts only the module-and-capability shape.
- A grant could name `confirm-use-case` with no module key and reach every module's capability of that name.

### Each module registers its capabilities as an extension of `registry:capabilities`

Like `registry:pattern-types`, a module's `registries/capabilities.md` would add values, and a value declared twice would be refused.

**Advantages**

- A name the kernel or another module uses would be refused, closing the widening of bare grants.

**Disadvantages**

- The capability would be stated twice in a module, in its registry and in its kind's `signed_by`; and the workspace that holds the grant, selecting no module, still could not know it, so the qualified name is needed anyway. Refusing a name two modules declare is kept open (`backlog:declared-capabilities-reach-the-grant-checks`).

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

- It is a `kind:slug` citation wherever the module's kind is in force: a result-kind module shares its slug with its kind's citation name (`use-case`), so lint reads the use-case module's capability, written that way in backticks in prose, as a citation of a use case named `confirm-use-case` that does not exist, and a reader cannot tell a capability from a document.

### Qualified with `#`, `{module_slug}#{capability}`

**Advantages**

- The form a standard module's statement identifiers already take (`guideline:standard-modules` § Statements and Citations).

**Disadvantages**

- A statement identifier names one of the module's statements, a document's content; a capability is a permission, and reading `use-case#confirm-use-case` as a statement of the use-case module would mislead. `#` also starts a comment in YAML wherever it follows a space.

### Qualified by the module's UUID

**Advantages**

- Exact even if two publishers used one slug.

**Disadvantages**

- Unreadable in a grant a person signs; a selection already refuses two modules of one slug.

## Consequences

- Every change to a selection or its lock, a module's new release included, needs the root's signed statement, at the root and in every project.
- A group can grant `use-case/confirm-use-case` in its members-and-grants workspace, and a member can confirm a use case in a workspace that selects the use-case module.
- A mark on a module's kind now needs a signed statement before merge, like every other mark, and `engine-document sign-statement` and `engine-review gate` need the selected modules synced, as lint already does.
- The capabilities an engine declares for its own kinds are still not known to `engine-document` and lint's grant checks; that gap predates this Decision and stays open (`backlog:declared-capabilities-reach-the-grant-checks`).
- A root grant that is to delegate a module's capability lists it, so the root's holder supersedes the root to add it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
