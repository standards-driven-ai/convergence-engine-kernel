---
change_uuid: 01a2bff8-2030-738b-9d72-6957c4473621
change_slug: principles-and-tensions-stand-alone
title: "Principles and tensions stand alone, and a tension's module requires the principles it names"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [standard-modules]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 95e347b3-c817-430a-8a9a-51bbfd0c1970, effect: altered}, {document_uuid: 7033e3df-7d60-47e5-a2f2-0cd969dfc5fe, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Principles and tensions stand alone, and a tension's module requires the principles it names

## Change

`guideline:standard-modules` § Principles states that a tension stands alone as a principle does, in a principles standard module or in an engine's own repository, never beside a standard; that a principles standard module holds only principles, tensions and the Decisions that admit them; and that a tension's standard module defines, or requires directly, every principle the tension names. Lint gains two checks over the standard modules a repository holds: `PRINCIPLES_STAND_ALONE` refuses, at the module's manifest, a module that holds a principle or a tension and any record of another kind; `TENSION_REQUIRES` refuses a tension naming a principle defined at the repository's home or in a standard module its own does not require directly. The draft Decision `decision:2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names` is added, and named with `backs_section: "Principles"` in the guideline's `governed_by`. Tests cover each check both ways, unit and through lint.

**One principle or tension to a module.** § Principles also states that a principles standard module holds one principle or one tension, beside the Decisions that admit it, and `PRINCIPLES_STAND_ALONE` refuses a module holding two. The Decision's point 3, which left the granularity open, now settles it, with the option of several to a module weighed and set aside.

**Fetching many modules from one source.** `engine-module add`, `lock` and `sync` list a source's tags and branches once per run (one `git ls-remote`, where each tag pin and each newest-release lookup asked once before), fetch every commit a step needs from a source in one `git fetch`, and then every pinned standard module's files at those commits in one more; `add` no longer fetches each new module's files on its own. Measured on a source of ten modules before the change: adding them at one commit took ten `ls-remote` calls and eleven fetches, and locking modules released at ten commits on a cold cache ten `ls-remote` calls and eleven fetches; after it, each takes one `ls-remote` and two fetches, and so at forty modules. Walking `requires` adds one fetch per level. The reader's protocol takes several commits to `fetch` and a mapping of commit to directories to `prefetch`; the catalog's remote reader passes its one commit. Tests count the network calls through git: six modules at two commits, twelve modules, a warm lock, a cold lock and sync, two sources, a requirement level, a commit pin, and a commit the source lacks. The Decision gains point 4 and its Consequences say so.

## Rationale

The maintainer ruled that a tension stands alone and requires the principles it names, extending the guideline's rule that keeps principles out of a standard's own module: a principle or tension held inside another module is tied to it, and vanishes when that module drops it while others still rely on it. The rule is stated in the guideline that says how standard modules are written, and the Decision records why, as `guideline:writing-documents` § Decisions asks. Both rules compare records with a manifest, so they are lint checks where the module is written, like `STATEMENT_CITATION`, at no model cost.

The maintainer then ruled that each principle or tension is a standard module of its own, and that the tools must fetch many modules cheaply, one fetch per source repository at a commit rather than one per module. The rule joins § Principles and the existing check, since it narrows what a principles module may hold; the batching was measured before it was built, and the tests assert the counts so a later change cannot quietly return to a fetch per module.

## Consequences

A publisher keeps principles and tensions in modules of their own, and a tension's module lists the modules defining its principles under `requires`. The standards repository's two principles modules hold only principles and one Decision, and it holds no tension, but they hold twelve and thirteen principles: each principle becomes a module of its own before the standards repository moves its kernel pin, and the selections naming the two modules name the new ones. Locking many modules from one source costs a constant number of network calls.
