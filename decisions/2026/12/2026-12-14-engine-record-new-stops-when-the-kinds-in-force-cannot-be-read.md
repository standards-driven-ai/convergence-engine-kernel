---
decision_uuid: 83c5326e-4b75-4841-bd48-75bc876c4f38
decision_slug: 2026-12-14-engine-record-new-stops-when-the-kinds-in-force-cannot-be-read
title: "A record is never created against a partial set of kinds"
record_schema_version: 1
scope: repository
decided_on: 2026-12-14
concerns: [repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks", part: "Decision, a repository's own declaration that breaks a rule is left out and every tool reads the kinds that remain: engine-record new stops instead"}
related_records:
  - {record_kind: decision, record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, record_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {record_kind: decision, record_uuid: 8d75e3b4-9921-42a1-8d5c-b081fba6f804, record_title: "A kind held in workspaces comes from what the workspace selects"}
---

# A record is never created against a partial set of kinds

## Challenge Statement

`engine-record new` caught a selected standard module that could not be loaded, printed a warning to stderr and went on with the kernel's kinds alone, and it silently left out a repository's own declaration that lint refuses. A kind missing from the set then surfaced only as "invalid choice", with the real reason scrolled past or never shown. `guideline:record-kind-standard` § Reading Declarations, rule 2, already said a selected standard module's failing declaration stops the tool; `engine-record` did not follow it. For a refused own declaration, `decision:2026-11-26-record-kinds-are-extended-by-declaration` § Decision ruled that it is left out and every tool reads the kinds that remain, which suits lint but leaves a tool that writes a record working from a set it cannot tell is partial.

## Decision

- **`engine-record new` stops when the kinds in force cannot be read in full:** a selected standard module that cannot be loaded, or the repository's own declaration that lint refuses (it does not parse, breaks a header rule, or collides with a kind already in force). It exits 2 and names the problem; it never creates a record against a partial set of kinds, of any kind, the kernel's included.
- **Every other tool keeps the existing rule:** lint reports a refused own declaration as a blocking finding and reads the kinds that remain, as do the context tool and the review battery's lint.

The rule: `guideline:record-kind-standard` § Reading Declarations, rule 2.

## Rationale

A tool that reads records and a tool that writes one need different things from a set of kinds that cannot be read in full. Lint and the context tool serve a reader fixing the problem, who is better served by findings on every remaining record than by nothing; that is why the earlier ruling left a refused own declaration out rather than stopping every tool, and the reason still holds for them. A tool that creates a record has no use for a partial set: the record it writes may be of a kind that is missing or about to change, and a missing kind there looks like a typing mistake rather than a broken declaration. Stopping only the writing tool, and naming the problem, turns that silent misdirection into an error at the one moment it costs something, while lint, which already fails on the same declaration, keeps reporting everything else.

Stopping even for a kernel kind keeps the rule simple and the state visible: a repository whose own declaration is broken is fixed before records are added to it, as lint already requires, and nothing is written against a set that differs from what lint will read once the declaration is fixed.

**When to revisit:** when a repository needs to create records while its own declaration is knowingly broken, for example during a migration that a declaration fix must follow.

## Options Considered

### `engine-record new` stops, naming the problem (chosen)

The tool exits 2 with a message naming the module that cannot be loaded or the declaration's problems, and writes nothing; lint and every reading tool keep reading the kinds that remain.

**Advantages**

- No record is ever written against a set of kinds that is not the one in force once the declaration is fixed.
- The real reason is shown at the moment it matters, instead of an "invalid choice" for a kind that silently went missing.
- Follows the rule already written for a selected standard module (§ Reading Declarations, rule 2), so the two failures behave alike in the one tool that writes.
- Leaves lint's behaviour, and the reasons the earlier ruling gave for it, unchanged.

**Disadvantages**

- A repository with a broken own declaration can create no record at all, a kernel kind included, until the declaration is fixed.
- A repository whose selection has not been synced must run `engine-module sync` before creating any record.

### Warn and go on with the kinds that remain (the behaviour before this ruling)

The tool prints a warning and offers only the kinds it could read.

**Advantages**

- Records of the kinds that remain can still be created while the declaration is fixed.

**Disadvantages**

- The warning scrolls past or is never shown; the visible failure is "invalid choice" for the missing kind, which looks like a typing mistake.
- A record may be created against a set of kinds that differs from the one in force once the declaration is fixed.
- Contradicts the rule already written for a selected standard module's failing declaration.

### Leave it to lint alone

`engine-record new` says nothing and creates what it can; lint, which already reports the refused declaration as blocking, is relied on to surface it.

**Advantages**

- One tool owns the report; `engine-record` needs no checks of its own.

**Disadvantages**

- Lint runs after the record is written, at the next commit, so the misdirection has already happened.
- A session that only creates records, without linting first, never learns why its kind is missing.

### Every tool stops on any declaration that breaks a rule

Lint, the context tool and the battery stop too.

**Advantages**

- One behaviour for every declaration and every tool.

**Disadvantages**

- One mistake in a repository's own file stops lint from reporting anything else, the context tool from answering and the battery from running; the earlier ruling rejected this option for that reason (`decision:2026-11-26-record-kinds-are-extended-by-declaration` § Options Considered).

## Consequences

- `engine-record new` exits 2 and writes nothing when a selected standard module cannot be loaded or the repository's own declaration is refused; tests cover each refusal (`tests/test_engine_kinds.py`).
- A repository whose selection has not been synced can no longer create records of any kind with `engine-record new` until it runs `engine-module sync`, as lint already required.
- `decision:2026-11-26-record-kinds-are-extended-by-declaration`'s rule that every tool reads the kinds that remain now holds for every tool but `engine-record new`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
