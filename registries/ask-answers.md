---
registry_uuid: 889f43c0-3c60-4c06-82db-ada67e2b344b
registry_slug: ask-answers
title: "Ask Answers"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: d32bf388-83f1-419a-b777-612071c43cf5, document_title: "A live Assumption is locked, and overturning it is asked"}
  - {document_kind: decision, document_uuid: 7934639c-7232-4ade-870b-862920e29611, document_title: "An ask and its answer are kept as a record holding the agent's own text"}
---

# Ask Answers

The choices an ask about a gap or an overturn offers its owner, one of which the owner's answer names in the ask's `answered` mark (`artifact-types/registry.md` § Ask). What each answer accepts and what follows from it: `guideline:assumptions-objections-and-waivers` § Assumptions; why: `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`.

| Value | Meaning |
| --- | --- |
| `go-ahead` | Go ahead as recommended. Accepts the replacement; a later change to it before merge is asked again |
| `keep-it` | Keep it as it is. Accepts what is there now; the overturn is not proposed again without a fact the ask did not hold |
| `something-else` | Use another value the owner gives. Accepts that value |
| `within-range` | Anything within a range the owner states. Accepts any value inside it, stated in the replacement's own text; a revision inside it is told, outside it is asked |
| `select-standard` | Hand the choice to a standard that covers the case. The Decision that adopts the standard ends what it settles |
| `someone-else` | Someone else should answer. The ask goes to the member the owner names |
| `no-view` | I have no view, go with your recommendation. The work proceeds and nothing is accepted |
| `do-not-ask-again` | Don't ask me about this one again. As `no-view`, and lasting for that gap and whatever later replaces its fill until the owner takes it back; each overturn under it is told |
