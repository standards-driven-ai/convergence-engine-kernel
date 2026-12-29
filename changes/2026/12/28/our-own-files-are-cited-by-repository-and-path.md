---
change_uuid: 01a2bde2-573b-77d4-9061-70a7903184f5
change_slug: our-own-files-are-cited-by-repository-and-path
title: "A file of the kernel, an engine or the standards repository is cited by repository and path, and an undocumented behaviour by a test of the tool"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing]
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
covers_records: [{record_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, effect: altered}, {record_uuid: 6ef58f89-2e4c-42b6-9b8d-21fe91e359e8, effect: altered}, {record_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b, effect: added}, {record_uuid: 119298f0-1c2f-410b-be9b-b4549e2a3f3c, effect: added}, {record_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records", section: "Decisions", version: v1+237837}
---

# A file of the kernel, an engine or the standards repository is cited by repository and path, and an undocumented behaviour by a test of the tool

## Change

`pattern:citation-form` gains a fifth form: a file of the kernel, an engine or the standards repository that the citing repository cannot cite as a record is cited by the repository's name and the file's path in it, never by its web URL, and its conformance question asks for it. `guideline:sourcing-and-citation` § Citation Form names the form and states that it holds consistently everywhere. Both parts are backed by the draft Decision `decision:2026-12-28-our-own-files-are-cited-by-repository-and-path`, added here and named with `backs_section` in each standard's `governed_by`.

In the pattern, the Decision is named for § Shape, § Example and § Conformance Question, each part the form changed (`CHANGED_PART_BACKED`).

**A test of the tool.** Carried here, since this Change alters both standards in this pull request. `guideline:sourcing-and-citation` gains § Where No Documentation Says, Test, beside § The Owning Source: where no documentation says how a tool or vendor behaves, the behaviour is tested and the test may be cited; the documentation gap is still noted; and the test is recorded in the record whose statement rests on it, as `guideline:harness-support` § Notes already does, since the kernel keeps no store of test results. `pattern:citation-form` gains a sixth form, a test of the tool (the date, the tool and its version, the steps and the outcome, beside the gap), with an example and a clause of its conformance question. Both are backed by the draft Decision `decision:2026-12-28-where-no-documentation-says-a-test-is-cited`, added here and named with `backs_section` for each part it changed.

The engine repository templates (`README.md.tmpl`, `CLAUDE.md.tmpl`) name the kernel's files by repository and path, at the pinned commit, and the scaffold's `kernel_web_url` placeholder is removed, so a template still using it is refused. Lint gains `OWN_FILE_BY_PATH`, which refuses a link to a file, tree or raw view of the kernel, an engine or the standards repository in any scanned file outside `prose_citation_exempt_dirs`; the pattern's § Shape names it, and the Decision's Consequences say where it runs. Tests cover the check both ways (records and other scanned files refused; a repository's own address, another organization's file and a path citation passed), the generated engine holding no such link, and the retired placeholder refused.

**A test-result form.** `backlog:source-records` lists a test-result form beside its starter forms, for the result of a test cited under § Where No Documentation Says, Test, and the draft Decision's Consequences say so. The backlog item is covered here, since other open Changes of this pull request claim it.

## Rationale

The maintainer ruled, for this request, that the Standards-Driven AI repositories' own files are cited by repository file path, never by web URL. The citation pattern is where every citation's shape is given, so the form goes there and the guideline points to it. The Decision is a directive, and its standing rule is a line in the standards for its subject, as `guideline:writing-records` § Decisions, 10, requires. The maintainer ruled, in the same request, that where no documentation says how a tool or vendor behaves, the engines test it and may cite the test, and later that the source records backlog item gain a form for a test's result; the citation pattern gives its form for the same reason. The maintainer then ruled that the engine repository templates follow the form too and that a check enforces it, so the templates were changed first and the check added with them: no engine meets the check before its templates conform.

## Consequences

The kernel's own records and documents hold no web link to a file of these repositories (searched for `github.com/standards-driven-ai/{repository}/blob|tree|raw` on 2026-12-28); the one such link, in `README.md` and the engine README template, names the organization's community repository, which is none of them. The templates' links to the kernel's files are replaced here, so a newly created engine starts clean; an existing engine meets the check when it moves its kernel pin, and corrects any such link it holds of its own then.
