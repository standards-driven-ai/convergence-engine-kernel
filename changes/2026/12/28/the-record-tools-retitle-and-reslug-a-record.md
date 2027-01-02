---
change_uuid: 01a2bea9-1817-72d2-858d-4f6c71e713c2
change_slug: the-record-tools-retitle-and-reslug-a-record
title: "The record tools retitle a record, and reslug it where safe, rewriting every copy of its title"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [repository-structure]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 78efaa85-8987-479e-aa12-c2cd46be20de, effect: added}, {document_uuid: c1ab2c42-70bb-4397-8a40-7a6bcc63a332, effect: retired}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "The Document Header", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The record tools retitle a record, and reslug it where safe, rewriting every copy of its title

## Change

`engine-record retitle RECORD` gives a record a new title (`--title`) and, where safe, a new slug (`--slug`), rewriting every copy of its title the repository holds: its header and H1, the `record_title` of every reference object naming it in Markdown front matter and YAML files, `recorded_by`'s agent definition included, and its row in an index registry; with a reslug, its slug field, its file name (`git mv`) and every `kind:slug` citation in the tracked text files. `--dry-run` lists every file it would change and changes none; `--copies-only` sets the copies to the current title of a record held here, in the pinned kernel or in a standard module in force.

- **Sealed records:** a sealed record on the default branch is never rewritten. The tool keeps it as it is and lists it; lint accepts in a sealed record's reference (`REFERENCE_TITLE`) and in its `recorded_by` (`RECORDED_BY`) any title the cited record has held, read once per record from its file's history (`lint/former_titles.py`). A sealed record that has merged is refused as the record retitled. Until the first release, `--foundation-work` applies the foundation-work allowance to Decisions: a sealed Decision that has merged is retitled in place, and sealed Decisions' copies of a title are rewritten with the rest, and other sealed kinds keep their copies. The same flag reslugs a merged record, a sealed Decision included, rewriting every citation of it the repository holds, sealed Decisions' among them; it refuses where a sealed record it may not edit cites the slug, and notes that other repositories change their own citations. The kernel is before its first release while its version is 0.x.x (`kernel_data.before_first_release`); otherwise the flag is refused.
- **A deleted agent definition** still resolves for `recorded_by` from history, as a deleted record already does for a reference.
- **Safe to reslug:** the record has not reached the default branch; its kind is not a guardrail, a registry or an agent definition, whose slugs are keys; its home names only its file after the slug; the new slug fits its kind, a dated slug keeping its date, and is free. Elsewhere the command refuses and says why.
- `backlog:retitling-and-reslugging-a-record` is retired by deleting its file, done.
- The draft Decision `decision:2026-12-28-a-document-is-retitled-by-the-document-tools-and-reslugged-only-before-it-merges` is added; § The Document Header, rule 6, of `artifact-types/registry.md` states the rule, under `change:a-change-names-its-request-and-recording-engine`, the registry's altering Change in this pull request.

**The allowance in its own Decision.** The Decision keeps its title and states the standing rule only: its points 2 and 3 name `decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance` for the foundation-work exception, in place of the exception's own terms and the 0.x.x signal, and its Rationale and Consequences drop them likewise.

## Rationale

The request asked for a command that retitles and, where safe, reslugs a record, rewriting every copy of its title, and that also covers a cited agent definition, whose retitle or deletion made every record naming it fail. A sealed record's copy cannot be rewritten without breaking its seal, so the copy stays and lint reads it as the title at the time. Rule 6 of § The Document Header is applied as the rule a reference's title is checked by, now with that exception. The maintainer then ruled that sealed Decisions using a retired term are renamed in place under the foundation-work allowance, titles by this command, so it takes `--foundation-work` for that allowed edit, and, at the maintainer's further direction, reslugs a merged record under the same allowance where every citation can be rewritten. No release marker exists in the kernel; its version's 0.x.x major is the signal, since every 0.x.x is a pre-release until the official release.

The backlog item was added in this same unmerged pull request by `change:backlog-records-retitling-and-reslugging-a-record`. Removing both it and that Change was weighed as cleaner, since neither would then reach the default branch; but the commit that added them names that Change in its trailer, and with the Change record gone the range check refuses it (`CHANGE_TRAILER_RESOLVES`: its record is not in the range's tip), and that commit is not this work's to rewrite. So the backlog item is retired the way `backlog/README.md` says a done one is, by deleting its file in the change that resolves it, and the Change that added it stays true.

## Consequences

A retitle is one command, and its dry run shows its reach before anything is written. A sealed Decision renamed under the foundation-work allowance is retitled and reslugged with the same command, and the flag refuses, then goes, at the first release. A reslug after a record merges is refused; a record that must take a new slug then is superseded by a new one. Other repositories refresh their copies of a retitled kernel record with `--copies-only` when they move their pin. The retired backlog item still resolves for any citation of it, from history.
