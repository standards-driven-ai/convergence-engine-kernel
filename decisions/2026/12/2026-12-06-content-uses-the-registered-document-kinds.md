---
decision_uuid: b57eace6-1658-4e20-b0eb-e26d6fd141ac
decision_slug: 2026-12-06-content-uses-the-registered-document-kinds
title: "Content uses the registered document kinds and their templates"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-06
concerns: [repository-structure, documentation]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
---

# Content uses the registered document kinds and their templates

## Challenge Statement

The kernel registers its document kinds in `document-kinds.yaml` and gives each a template and a home, but no standard said that content must take one of them. Sessions kept writing free-form pages under `docs/`, each a type no kind registers, with no template, no header and no checks. Such a page can read as a standard, yet nothing marks it as one or lets a tool find it as one. The same correction had been made before, for planning documents under `docs/plans`, and the pattern recurred. Lint flagged a Markdown file at no kind's home only inside the directories its configuration governs, so a new directory escaped it.

## Decision

- **Every piece of content is a document of a registered kind**, written from that kind's template at its kind's home: a kernel kind, or a kind an engine or a standard module declares. A content file of a type no kind registers, such as a `docs/` page, is never created. Content that fits no kind waits for a kind to be declared, by a Decision.
- **Not content:** a navigation `README.md`, a template, Claude Code's own files, anything under a directory whose name starts with a dot, and a standard module's files, which its manifest governs.
- **Checked by lint everywhere:** a Markdown file at no kind's home is `UNRECOGNIZED_DOCUMENT` in a governed directory and `CONTENT_OUTSIDE_KINDS` anywhere else, with named exemptions in `content_exempt_paths`, each with its reason.

The rule and its check: `artifact-types/registry.md` § Content Uses the Document Kinds.

## Rationale

There is no "docs" kind, and the goal of the engines is convergence: two sessions given the same work should produce the same thing and find what the other wrote. Free-form context does not serve that. Information that other sessions and agents will need belongs in a standardized, templated kind, in a home where it is expected to be found; a page whose shape each session invents is found by luck and read differently each time.

A kind gives content a header lint can check, a template that makes two sessions write it alike, a home a reader and a tool can find, and a place in the citation and supersession rules. A free-form page has none of these, so it drifts and its facts cannot be cited by identity. The rule alone had already been stated and broken more than once, which is what a check is for: a mistake that recurs earns one. Checking every Markdown file outside the governed directories, rather than only listed directories, is what catches a new `docs/`; the exclusions are the files that are not content, so a finding is always something to move or exempt with a reason. The check reads Markdown only, since code, configuration and data files have their own formats and owners.

**When to revisit:** when content needs a form no kind can take and a kind cannot reasonably be declared for it; when a repository's exemptions grow past a handful.

## Options Considered

### A rule in the kinds' registry, checked by lint everywhere (chosen)

**Advantages**

- Every new free-form file is caught at commit, wherever it is written, so the recurring mistake stops at the first attempt rather than at a member's review.
- Content lands in a kind with a template and a home, so sessions write it alike and find it where they expect it, which is what convergence needs.
- The exceptions are named and each carries its reason.

**Disadvantages**

- A repository with existing free-form files lists them until they are moved.
- Content that fits no kind cannot be written until a Decision declares one, which slows the first piece of a new form.

### A rule with no check

**Advantages**

- Nothing to build.

**Disadvantages**

- A rule made only in practice is broken again; without a check it depends on each session remembering it.

### Govern every directory

Listing every directory in `governed_dirs` so `UNRECOGNIZED_DOCUMENT` applies everywhere.

**Advantages**

- One check.

**Disadvantages**

- A directory added later is ungoverned until someone lists it, which is how `docs/` escaped.

## Consequences

- An engine or workspace that moves its kernel pin may find free-form files; it moves them or exempts them with a reason.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
