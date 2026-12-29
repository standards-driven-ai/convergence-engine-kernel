---
decision_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b
decision_slug: 2026-12-28-our-own-files-are-cited-by-repository-and-path
title: "A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [sourcing]
decision_form: directive
---

# A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL

## Challenge Statement

`pattern:citation-form` gives four forms of citation: a web source, a surface no link reaches, a record, and a member's statement. A file of the Standards-Driven AI repositories (the kernel, an engine, the standards repository) that the citing repository cannot name as a record fits none of them, so it was cited either way: sometimes by the repository's name and the file's path, sometimes by a link to the file on the code host. In the kernel, `guideline:versioning` § Citations already cites implementation code by repository, path and commit, and the engine repository templates link the kernel's files on the host. Two forms for one kind of source make citations harder to follow and to check, and a web link names one host's view of a file rather than the file, so it breaks when the repository moves or its host changes and says nothing a path does not.

## Decision

1. **A file of the kernel, an engine or the standards repository is cited by the repository's name and the file's path in it**, never by its web URL, consistently in every record and document of these repositories. What says which state of it was read follows `artifact-types/registry.md` § Citing Sources.
2. **A record the citing repository can resolve is still cited by its reference** (the record form); the new form is for every other file of these repositories.
3. The form is `pattern:citation-form` § Shape, A file of the kernel, an engine or the standards repository, and `guideline:sourcing-and-citation` § Citation Form points to it.

## Rationale

The repositories are one body of work read from a checkout, by agents and by people, so a repository name and a path is what a reader can open, search and check with the same tools as everything else, whichever host serves it. A web link adds nothing a path does not say and ties the citation to one host. Stating it as a form of the citation pattern puts it where every citation's shape is already given, so a reviewer applying the pattern applies it too.

**When to revisit:** a reader who cannot reach a checkout, such as a public page meant to be read on the host, which would need a stated exception for that document.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `pattern:citation-form` gains a fifth form, and its conformance question asks for it.
- The engine repository templates name the kernel's files by repository and path, and the scaffold no longer offers a placeholder for the kernel's web address, so a template that still used one is refused when an engine is created.
- Lint refuses a link to a file, tree or raw view of one of these repositories, on the code host, in every scanned file outside `prose_citation_exempt_dirs` (`OWN_FILE_BY_PATH`): records, templates, configuration and code alike, so a template is checked in the kernel before any engine renders it, and an engine's own files are checked in the engine. The repository's own address stays lawful, since a dependency is fetched from it. The check knows the code host the repositories are served from today; a move to another host changes its pattern.
- Existing web links to these repositories' files are corrected as the files that hold them are next changed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
