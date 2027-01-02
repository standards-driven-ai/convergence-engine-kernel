---
decision_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b
decision_slug: 2026-12-28-our-own-files-are-cited-by-repository-and-path
title: "A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [sourcing]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z", corrected_in: [bced71adb972646ab714b5a409f2d737f8f7386b, bbf50ad55cd84eaa40e236babc38054845981a68]}
---

# A file of the kernel, an engine or the standards repository is cited by repository and path, never by web URL

## Challenge Statement

`pattern:citation-form` gives four forms of citation: a web source, a surface no link reaches, a document, and a member's statement. A file of the Standards-Driven AI repositories (the kernel, an engine, the standards repository) that the citing repository cannot name as a document fits none of them, so it was cited either way: sometimes by the repository's name and the file's path, sometimes by a link to the file on the code host. In the kernel, `guideline:versioning` § Citations already cites implementation code by repository, path and commit, and the engine repository templates link the kernel's files on the host. Two forms for one kind of source make citations harder to follow and to check, and a web link names one host's view of a file rather than the file, so it breaks when the repository moves or its host changes and says nothing a path does not.

## Decision

1. **A file of the kernel, an engine or the standards repository is cited by the repository's name and the file's path in it**, never by its web URL, consistently in every governed document and other file of these repositories. What says which state of it was read follows `artifact-types/registry.md` § Citing Sources.
2. **A document the citing repository can resolve is still cited by its reference** (the document form); the new form is for every other file of these repositories.
3. **A cited file is read through the tooling and local files.** An agent opens it in a checkout of its repository; an engine opens a kernel file in the kernel it has installed, which carries the kernel's files at the pinned commit, through the context tool for a document or at its path in the installed package otherwise. No agent is barred from a code host, and none is directed to one: guidance points to the tooling and the local files, and reading one file from its host, where no checkout is needed, is acceptable. The tooling that fetches engines and standard modules takes any remote source once it is configured.
4. **The code host is a setting.** The host whose links to these files lint refuses is read from `code_host` in `.engine-lint.yaml`, GitHub when unset. Any git host may be named. On a host other than `github.com`, where the kernel's link forms are untested, lint explains what is untested and stops until a member acknowledges it (`code_host_untested_acknowledged`), giving the friction-disclosure notice.
5. **A claim about how one of these repositories behaves is cited like any other source**, by the repository, the commit read, and the file or the function that carries the behaviour, even from a sibling repository of the same group, such as the kernel cited from a workspace. It is not a fact about the outside world under `guideline:sourcing-and-citation` § What Needs a Citation, so the owning-source rule for a vendor's claims does not apply to it, and it is cited all the same. The rule covers the kernel, the engines and the standards repository, since official repositories never cite or point to a workspace; a workspace citing another workspace, or one of these repositories, uses the same form.
6. The form is `pattern:citation-form` § Shape, A file of the kernel, an engine or the standards repository, and `guideline:sourcing-and-citation` § Citation Form points to it.

## Rationale

The repositories are one body of work read from a checkout, by agents and by people, so a repository name and a path is what a reader can open, search and check with the same tools as everything else, whichever host serves it. A web link adds nothing a path does not say and ties the citation to one host. Reading a cited file through the tooling and local files follows from the same reasoning: the installed kernel and the checkout hold exactly the state that governs the work, where a web page shows whatever the default branch holds today, needs a network, and spends tokens on a page's chrome. That makes the local copy the better route, not the host a forbidden one, so one file read from its host where no checkout is needed costs little and is allowed. A claim about another of these repositories is checkable in exactly this way, so it is cited in this form; calling it external would send a writer looking for an owner's documentation where the code itself is the owner's word, and leaving it uncited would let a sibling's behaviour be asserted from memory. The host is a setting because the citation form is host-agnostic and only the check needs to know which links to refuse, so the citation names no host and a move to another host changes a setting, not the rule; any host may be named, since a self-hosted code host may serve these repositories under another hostname, and the acknowledgement makes a member weigh, once, the forms the kernel has not tested there. Stating it as a form of the citation pattern puts it where every citation's shape is already given, so a reviewer applying the pattern applies it too.

**When to revisit:** a reader who cannot reach a checkout, such as a public page meant to be read on the host, which would need a stated exception for that document.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `pattern:citation-form` gains a fifth form, and its conformance question asks for it.
- The engine repository templates name the kernel's files by repository and path, and the scaffold no longer offers a placeholder for the kernel's web address, so a template that still used one is refused when an engine is created.
- The engine repository templates say how to read a cited kernel file locally: `task context -- read KIND:SLUG` for a document, through a `context` task the engine's `Taskfile.yml` gains, and the installed package's `kernel_data/` directory for any other file. The installed kernel carries `artifact-types/` too, the one directory of kernel files the templates cite that it did not carry. No kernel template, guideline, agent definition or skill tells an agent to read a kernel or standards file from the web (searched 2026-12-29).
- Lint refuses a link to a file, tree or raw view of one of these repositories, on the code host, in every scanned file outside `prose_citation_exempt_dirs` (`OWN_FILE_BY_PATH`): documents, templates, configuration and code alike, so a template is checked in the kernel before any engine renders it, and an engine's own files are checked in the engine. The repository's own address stays lawful, since a dependency is fetched from it. The check reads the code host from `code_host` (`registry:configuration-keys` § .engine-lint.yaml): on `github.com`, GitHub's file views (under `blob/`, as GitHub's "Getting permanent links to files" shows, https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files, read 2026-12-29, and its tree and raw views); on any other host, the same views under that host and raw files at `/raw/` or on `raw.{host}`, as GitHub Enterprise Server serves them ("Enabling subdomain isolation", GitHub Enterprise Server 3.14, https://docs.github.com/en/enterprise-server@3.14/admin/configuring-settings/hardening-security-for-your-enterprise/enabling-subdomain-isolation, read 2026-12-31), once a member has acknowledged that they are untested there.
- Existing web links to these repositories' files are corrected as the files that hold them are next changed.
- `engine-module` takes a source at any `https://`, `ssh://`, `user@host:path` or `file:///` git URL, and `engine-catalog` reads an engine or a standards repository at any https or ssh git URL or local directory, so a remote source other than the official repositories needs only to be configured.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
