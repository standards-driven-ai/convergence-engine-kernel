---
change_uuid: 01a2bde2-573b-77d4-9061-70a7903184f5
change_slug: our-own-files-are-cited-by-repository-and-path
title: "A file of the kernel, an engine or the standards repository is cited by repository and path"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing]
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
covers_records: [{record_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, effect: altered}, {record_uuid: 6ef58f89-2e4c-42b6-9b8d-21fe91e359e8, effect: altered}, {record_uuid: d32b3205-a443-4366-b405-7bbf4df8ff8b, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records", section: "Decisions", version: v1+237837}
---

# A file of the kernel, an engine or the standards repository is cited by repository and path

## Change

`pattern:citation-form` gains a fifth form: a file of the kernel, an engine or the standards repository that the citing repository cannot cite as a record is cited by the repository's name and the file's path in it, never by its web URL, and its conformance question asks for it. `guideline:sourcing-and-citation` § Citation Form names the form and states that it holds consistently everywhere. Both parts are backed by the draft Decision `decision:2026-12-28-our-own-files-are-cited-by-repository-and-path`, added here and named with `backs_section` in each standard's `governed_by`.

In the pattern, the Decision is named for § Shape, § Example and § Conformance Question, each part the form changed (`CHANGED_PART_BACKED`).

## Rationale

The maintainer ruled, for this request, that the Standards-Driven AI repositories' own files are cited by repository file path, never by web URL. The citation pattern is where every citation's shape is given, so the form goes there and the guideline points to it. The Decision is a directive, and its standing rule is a line in the standards for its subject, as `guideline:writing-records` § Decisions, 10, requires. No lint check is added: a check would fail every engine at its next pin move, since the engine repository templates render web links to the kernel's files into each engine's `CLAUDE.md` and `README.md`.

## Consequences

The kernel's own records and documents hold no web link to a file of these repositories (searched for `github.com/standards-driven-ai/{repository}/blob|tree|raw` on 2026-12-28); the one such link, in `README.md` and the engine README template, names the organization's community repository, which is none of them. The templates' links to the kernel's files stay until a ruling on them, and a check can follow it.
