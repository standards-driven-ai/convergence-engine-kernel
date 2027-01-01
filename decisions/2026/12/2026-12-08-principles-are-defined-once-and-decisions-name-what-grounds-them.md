---
decision_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0
decision_slug: 2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them
title: "Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [decision-records, standard-modules]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {document_kind: decision, document_uuid: c20daaaf-f59e-4e03-af0f-afad49ad8acf, document_title: "Standards live in guidelines, and Decisions explain them"}
---

# Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two

## Challenge Statement

Principles were meant to anchor decisions, and nothing in the kernel lets them. The kernel has no principle kind, so every engine and standard writes its principles into its own text, and a Decision cannot say which principles ground it in a form a tool reads. Copies drift: in the software disciplines' standards, 21 principles appear in 104 copies across 48 files, only 2 of 255 pairs of copies are identical, and three copies now contradict their source (the 14-day wait for new releases against a security-patch exception, mutation testing in every commit against a ruling that it runs on request, and macro-services as a rule against macro-services as a recommendation), measured on 2026-12-03. Removing duplicates when standards are combined would catch almost none of them, since they are reworded rather than repeated. Principles also pull against one another: 13 real tensions were found, none declared anywhere a tool could read, and each settled by an exception, a later Decision or a clause inside one statement. A selection that combines standards resting on conflicting principles gives no warning.

## Decision

1. **`principle` is a kernel kind, and a principle is a standard**: UUID, slug, title, `scope`, `standing`, and two sections, Statement (one sentence: what is valued) and Reason. A principle holds no procedure. The kernel defines the kind and holds no principles; each is defined as and with the standards, at `principles/{slug}.md`: in a principles standard module of the standards repository when a selectable standard rests on it, or in an engine's own repository when only that engine's conduct does.
2. **Every standard and Decision names the principles it rests on**, by the kernel's reference object, in `principles` (on a Decision and a guideline; a standard module's own kinds declare the same field with the same limit). A reference field may limit the kinds it names (`reference_kinds`), and `principles` names only principles. A sentence that restates a principle is replaced by the reference.
3. **Where `principles` is required.** `decisions_require_principles` in `.engine-lint.yaml` makes it required, with at least one entry, on every Decision (`DECISION_PRINCIPLES`); it is set in the standards repository and in engines, where principles exist. Elsewhere one notice counts the Decisions without it. It becomes required everywhere once a principles standard module is in the root selection by default.
4. **One principle slug once per lock.** A lock holding two standard modules that define one principle slug is refused when it is written and when it is loaded.
5. **A tension is one document naming both principles** (`tension`, at `tensions/{slug}.md`, `principles` naming exactly two, `TENSION_PAIR`), kept in the narrowest principles standard module that holds or requires both. It states the posture it turns on (`posture_slug`) and which principle leads under each state.
6. **Declarations come from where tensions are settled.** A Decision, an exception or a waiver that sets a principle aside names it in `principles_set_aside`; lint lists, as a notice, each principle it sets aside against each principle it rests on with no tension document naming the two (`TENSION_UNDECLARED`). When a principle is added, its author asks of every existing one: is this the same value in other words? Can following this ever require breaking that? A yes to the second is a tension document.
7. **Posture's home.** A product's posture is recorded once, in the product's own posture document (`products/{product_slug}/posture.yaml` in the workspace that holds the product's documents), from the postures registry of the engine that defines postures; neither a selection, a lock nor any kernel file records it again. A tension's `posture_slug` names a posture of that registry, and the alignment check reads the product's posture from that document. The alignment check (for one lock and the posture of the product it serves, every tension whose two principles are both named by locked standard modules has exactly one side leading, or it warns) is built when the first real tension with a posture is declared (`backlog:principle-alignment-check`).
8. **References keep the kernel's reference object** (kind, UUID and title) for principles as for every kind; whether documents are named by slug as well is decided for all kinds at once (`backlog:document-references-by-slug`).
9. **The uses pursued first** are the three whose queries were measured: everything resting on a principle (the re-check list when it changes), standards and Decisions that name none (the notice in point 3), and documents resting on a principle that has ended (`PRINCIPLE_ENDED`, a notice).

The fields and checks: `artifact-types/registry.md` § Principle and Tension; how to write them: `guideline:writing-documents` § Principles.

## Rationale

The aim is that every ruling and standard can be traced to the values it serves, and that a value is stated once so it cannot drift. The measurements decided the form. Size was never the cost of repetition (inlining every principle would add 3.3% to one engine's text); drift is, and only one document per principle stops it. Because copies are reworded, removing duplicates at apply time cannot stand in for that, and stays a fallback only for copies a program made.

A kernel kind, rather than a kind each principles standard module declares, follows from who reads principles: Decisions in every repository name them, lint checks those names, and two standard modules that each declared the kind could not be selected together. A field on the Decision kind, limited to principles, lets lint check every reference without a second field type. Requiring it everywhere today would force every repository to select a principles standard module and would touch every existing Decision; requiring it where principles exist, and counting elsewhere, gets the anchoring where it is meaningful now and lets it spread with the default selection.

A tension declared on one principle failed in both directions when tried: a check that read one side's declaration warned where the other side would truly lead and stayed silent where both would. One document naming both sides has no such gap, and placing it in the narrowest standard module that holds or requires both keeps its references inside what that standard module requires. Since every real tension found was settled by an exception or a later Decision, those are where declarations will come from, so `principles_set_aside` puts the declaration where the work already happens and the notice shows what is still undeclared. The alignment check itself is specified and cannot run until posture has a home and states exist; the software texts have none, so building it now would check nothing.

Keeping the reference object for principles avoids two ways of naming one document; a slug carries meaning for readers, but changing references for one kind alone would split the convention, so it is decided once for every kind.

**When to revisit:** the first real tension declared with a posture (build the alignment check, reading the product's posture document); a principles standard module entering the root selection by default (make `principles` required everywhere); the reference-object question settled for all kinds; a principle that needs more than one sentence to state.

## Options Considered

### One principle document, referenced by standards and Decisions; tensions as documents naming two (chosen)

**Advantages**

- A value is written once, so copies cannot drift or contradict their source, as three already do.
- Lint can check every reference and list, cheaply, what rests on a principle, what names none, and what rests on one that has ended; the three queries took 1.3 ms, 56 ms and 0.7 s at 20,000 standard modules and 100,000 Decisions.
- A session can be handed each cited principle once instead of many reworded copies.
- Tensions become declarations a tool can read, from the place they are already settled.

**Disadvantages**

- Every standard and Decision must name its principles, and someone must keep the references current; that cost was not measured.
- A standard that cites a principle must require the standard module holding it.
- The alignment check waits on a real tension declared with a posture; it reads the posture from the product's posture document, which is its one home.

### Principles inside each standard's standard module, duplicates removed when standards are combined

**Advantages**

- No new kind and nothing to require; each standard reads whole on its own.

**Disadvantages**

- Removing duplicates finds only identical copies, and 2 of 255 pairs were identical; the rest would reach a session as several wordings of one value.
- Drift continues unseen, and a principle cannot be retired or changed in one place.

### A principle kind declared by a principles standard module rather than the kernel

**Advantages**

- The kernel stays smaller, and the kind's shape could change on the standards repository's cycle.

**Disadvantages**

- A Decision field in every repository would name a kind the kernel does not know, so lint could not check it without the standard module selected.
- Two standard modules declaring the kind cannot be selected together.

### `principles` required on every Decision now, possibly empty

**Advantages**

- One rule everywhere, with nothing configured.

**Disadvantages**

- Every repository would need a principles standard module selected, and every existing Decision would change at once.
- An empty list satisfies the rule without anchoring anything.

### A tension declared on each principle

**Advantages**

- No extra kind; a principle carries its own conflicts.

**Disadvantages**

- A tension declared on one side only made the check fail in both directions when tried.
- The two sides can disagree about which leads, and nothing reconciles them.

## Consequences

- New kinds `principle` and `tension`; new fields `principles` (Decision, guideline) and `principles_set_aside` (Decision); `reference_kinds` in the declaration format; templates and `engine-document new principle|tension`.
- New lint checks: `DECISION_PRINCIPLES`, `TENSION_PAIR`, and, as notices that never fail, `TENSION_UNDECLARED` and `PRINCIPLE_ENDED`; a new severity, `notice`. The kernel's own Decisions name no principles yet, so its lint shows one notice counting them.
- The engine repository template governs `principles/` and `tensions/`.
- The standards repository writes its principles standard modules and harvests the software principles into one document each, reconciling the three contradicting copies.
- Not built: the alignment check, which reads each product's posture document (`backlog:principle-alignment-check`); the query of everything resting on a principle, which belongs to the context tool's database (`backlog:principle-queries-in-the-context-tool`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
