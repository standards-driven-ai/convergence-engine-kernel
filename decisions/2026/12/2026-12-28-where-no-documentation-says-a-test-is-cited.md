---
decision_uuid: 119298f0-1c2f-410b-be9b-b4549e2a3f3c
decision_slug: 2026-12-28-where-no-documentation-says-a-test-is-cited
title: "Where no documentation says how a tool behaves, it is tested and the test is cited"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [sourcing]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: 10937579-5e30-42bf-afdb-15a37b226512, document_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, document_title: "Source documents: a form, a source field, a template per form, and research management"}
---

# Where no documentation says how a tool behaves, it is tested and the test is cited

## Challenge Statement

`guideline:sourcing-and-citation` cites a statement about a tool or vendor to the party that owns it, usually its documentation. Much of what the engines rely on is documented nowhere: an exit code in an edge case, what a harness does when a hook returns early, how a service treats an empty input. Without a rule, a session either leaves such a statement uncited, marks it `TODO(verify)` with no way to settle it, or fills the gap from memory. The kernel has already settled some of these by running the tool and writing what happened beside the statement (`guideline:harness-support` § Notes), but nothing says that this is allowed, what such a citation must carry, or where its result is kept.

## Decision

1. **Where no documentation says how a tool or vendor behaves, the behaviour is tested, and the statement may cite the test.** The rule sits beside the owning-source rule, in `guideline:sourcing-and-citation` § Where No Documentation Says, Test.
2. **The citation carries the date, the tool and its version, the steps and the outcome**, in the form `pattern:citation-form` § A test of the tool gives.
3. **The documentation gap is still noted**, as an absence claim resting on a cited search.
4. **The test is recorded in the document whose statement rests on it.** The kernel has no home for test results: a run log holds one review battery run, a procedure run one procedure's steps, and a consideration's working papers sit in a workspace and are removed once captured. The existing practice, writing the test beside the statement as `guideline:harness-support` § Notes does, is kept, and another document relying on the result cites that document. Once a source kind exists (`backlog:source-documents`), a test result is a source and is cited as one.

## Rationale

A test of the tool itself is the closest evidence there is to the owner's word where the owner says nothing: it shows what the tool did, on a stated version, by steps anyone can repeat. Requiring the date, version, steps and outcome makes the citation checkable and shows how far it reaches; noting the gap keeps a reader from mistaking a tested behaviour for a documented promise, which the owner may change without notice. Recording the result where the statement uses it follows what the kernel already does and invents no store before the source kind gives tests a lasting home.

**When to revisit:** when the source kind is built, to move test results into it; or if tested behaviours are found changing under statements that cite them, which would call for a recheck point on each.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:sourcing-and-citation` gains § Where No Documentation Says, Test, and `pattern:citation-form` a sixth form with its example and conformance question.
- A statement once left as `TODO(verify)` for want of documentation can be settled by a test.
- A test result held in one document is not found by kind; until the source kind exists, a session finds it by the document that relies on it.
- `backlog:source-documents` gains a test-result form, so the source kind, once built, keeps such a result as a source.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
