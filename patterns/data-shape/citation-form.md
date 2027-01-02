---
pattern_uuid: 6ef58f89-2e4c-42b6-9b8d-21fe91e359e8
pattern_slug: citation-form
title: "A Citation"
document_schema_version: 5
scope: {scope_kind: repository-wide}
standing: active
pattern_type: data-shape
governed_by:
  - {document_kind: decision, document_uuid: 4ac6888f-d731-4a04-8257-bd4b02e59fcd, document_title: "The citation forms are a data-shape pattern, which the sourcing guideline cites"}
  - {document_kind: decision, document_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b, document_title: "A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL", backs_section: "Shape"}
  - {document_kind: decision, document_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b, document_title: "A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL", backs_section: "Example"}
  - {document_kind: decision, document_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b, document_title: "A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL", backs_section: "Conformance Question"}
  - {document_kind: decision, document_uuid: 119298f0-1c2f-410b-be9b-b4549e2a3f3c, document_title: "Where no documentation says how a tool behaves, it is tested and the test is cited", backs_section: "Shape"}
  - {document_kind: decision, document_uuid: 119298f0-1c2f-410b-be9b-b4549e2a3f3c, document_title: "Where no documentation says how a tool behaves, it is tested and the test is cited", backs_section: "Example"}
  - {document_kind: decision, document_uuid: 119298f0-1c2f-410b-be9b-b4549e2a3f3c, document_title: "Where no documentation says how a tool behaves, it is tested and the test is cited", backs_section: "Conformance Question"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, document_title: "Sourcing and Citation"}
---

# A Citation

## Applies To

The citation a statement carries for its source, wherever `guideline:sourcing-and-citation` requires one; that guideline also says whose source counts. How a citation is dated: `artifact-types/registry.md` § Citing Sources. Why this shape is a pattern: `decision:2026-12-09-citation-forms-are-a-data-shape-pattern`.

## Shape

A citation takes one of six forms, chosen by what its source is. A date alone ("the Tuesday conversation") is never a citation.

### A web source

Its title, the organization that owns it, the URL, and the date read where the source may change (`artifact-types/registry.md` § Citing Sources).

### A surface no link reaches

A setting or an account screen: the surface, the element and the date read, attested by whoever read it.

### A document

Its reference alone.

### A file of the kernel, an engine or the standards repository

A file of the Standards-Driven AI repositories that the citing repository cannot cite as a document: the repository's name and the file's path in it, each in backticks, with what says which state of it was read as `artifact-types/registry.md` § Citing Sources gives. Never its web URL (`decision:2026-12-28-our-own-files-are-cited-by-repository-and-path`): lint refuses a link to a file, tree or raw view of one of these repositories, on the code host `.engine-lint.yaml` names (`code_host`, GitHub when unset), in any scanned file, documents and templates alike (`OWN_FILE_BY_PATH`). A claim about how one of these repositories behaves gives the commit read and names the function, where one carries the behaviour, beside the path. Official repositories never cite or point to a workspace. A workspace citing another workspace, or one of these repositories, uses the same form: the repository, the commit read, and the file or function. A reader opens the file through the tooling or a local checkout; a kernel file from an engine through the kernel the engine has installed, which carries its files at the pinned commit (the engine's `CLAUDE.md` says where). Reading one file from its code host is acceptable where no checkout is needed.

### A member's statement

The record that holds it. A statement held only in a conversation is recorded before it is cited.

### A test of the tool

For a behaviour no documentation states (`guideline:sourcing-and-citation` § Where No Documentation Says, Test): the date it ran, the tool and its version, the steps, enough to repeat them, and the outcome observed; beside it, the documentation searched that says nothing on the point, cited in its own form with the date read.

## Example

```markdown
The example service allows 30 seconds per request (Service Quotas, Example Organization, https://example.org/docs/quotas, read 2026-12-09).
The example service's request timeout is raised to 60 seconds (Example Organization console, Service Quotas, "Request timeout", read 2026-12-09, attested by `<member_uuid>`).
Citations are dated only where the source may change (`decision:2026-12-03-a-citation-is-dated-only-where-its-source-may-change`).
The citation forms are a data-shape pattern (`decision:2026-12-09-citation-forms-are-a-data-shape-pattern`, which holds the member's stated approval).
The use-case standard module is declared by its manifest (`convergence-engine-standards`, `standard-modules/result-kind/use-case/module.yaml`).
The example tool exits 0 when given no paths (tested 2026-12-09 with example-tool 4.2.1: ran `example-tool check` with no arguments in an empty repository; it printed nothing and exited 0; its documentation does not say, Check command, Example Organization, https://example.org/docs/check, read 2026-12-09).
```

## Conformance Question

> Does this citation give every part its form above requires for its kind of source, is it more than a date alone, does it cite a file of the kernel, an engine or the standards repository by repository and path rather than by web URL, and does a test of the tool give its date, tool and version, steps and outcome beside the documentation gap?
