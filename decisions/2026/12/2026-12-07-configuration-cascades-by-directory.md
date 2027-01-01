---
decision_uuid: 35b870ed-c707-4535-a884-868858a11cd1
decision_slug: 2026-12-07-configuration-cascades-by-directory
title: "Configuration cascades by directory, the deepest file deciding"
record_schema_version: 1
scope: repository
decided_on: 2026-12-07
concerns: [change-control, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: 6c5a68c0-c7a3-44f6-9652-26ce39427a7d, record_title: "A guardrail may run only where nobody signs each Change"}
  - {record_kind: decision, record_uuid: 99cc99cc-3e2c-457a-9858-ac3c3facb11a, record_title: "Every configuration key carries a description in its registry"}
---

# Configuration cascades by directory, the deepest file deciding

## Challenge Statement

A repository's configuration speaks for every path in it. Groups organise a workspace, or an engine, into projects and sections that need different handling: a section of policies whose every Change a member must read, beside notes and logs that may merge on a guardrail's pass. Whether Changes are signed is the first such setting (`decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned`), and with one value per repository a group can only sign everything or nothing. Each group decides for its own workspace how it manages its work, so a workspace needs global settings that a project or section opts into or out of where it lives, and a Change that touches several sections needs one answer.

## Decision

- **A configuration file in a subdirectory applies to that subdirectory and everything beneath it**, unless a deeper subdirectory has its own, which applies to its own subtree. The file at the repository root applies everywhere else.
- **Only keys that cascade may be set below the root**, each declared by the tool that reads it and described under its file's subdirectory heading in `registry:configuration-keys`. Today those are `change_signer` in `.engine-review.yaml` (now `review.change_signer`, in a folder's `.engine-configuration/group-managed/review.yaml`) and `other.decision_citation` in the group's `group-configuration.yaml` (now `records.decision_citation`, in a folder's `.engine-configuration/group-managed/records.yaml`).
- **For each path the deepest file that sets a key decides**, its value replacing the one above whole.
- **Each file takes its own setting; no setting overrides another across directories.** A strict top level does not override a subdirectory that allows unsigned Changes. A Change needs a member's signature only for the files whose own resolved setting requires one; its files in a subdirectory that allows unsigned Changes need none.
- **A setting that governs a change is read as committed at the change's merge base**, never from the change itself.
- **One generic resolver** serves every cascading key; a setting's own rule for combining values across paths sits with that setting.

The rules in full are in `guideline:configuration` § Layers, 4; the keys in `registry:configuration-keys`.

## Rationale

The setting belongs where the work it governs lives. A project or section that wants Changes signed, or not, says so in its own directory, so the people who own that part change one file they already own, and a reader opening the directory sees what applies to it. Cascading only the keys declared for it keeps the rule to settings that are meaningful per subtree; the branch a repository merges into, its guardrail selection or its models are one answer per repository, and refusing them below the root fails loudly instead of being ignored.

Replacing a value whole, rather than merging mappings, keeps every path's answer readable from one file. Reading from the merge base follows the review battery's own precedent for `base` and the disclosure settings: a change cannot vouch for itself, so a change that adds `change_signer: none` to a signing subtree still needs its signature.

A subdirectory's setting is its owners' choice for their own files, and it should hold whatever else a Change touches. Combining a Change's paths by the strictest value would let a strict top level, or any signing path merged beside them, override a subdirectory that chose to allow unsigned Changes, so the subdirectory's choice would hold only for Changes that touch nothing else. Taking each file's own setting keeps every owner's choice in force for exactly the files it governs: the files that require a signature get one, and the files whose owners chose otherwise are reviewed by the guardrails for unsigned Changes. No path's requirement is weakened either, because a signing path still needs its signature whatever it is merged beside.

**When to revisit:** when a second key needs to cascade and a Change needs one value for all its paths; when file-name patterns refine sign-off (`backlog:sign-off-by-file-pattern`).

## Options Considered

### A file per directory, cascading declared keys; each file its own setting (chosen)

A subdirectory's file sets the declared keys for its subtree; the deepest wins per path; a Change needs a signature only for the files whose own setting requires one.

**Advantages**

- Each project or section sets its own handling where it lives, in a file its owners already control, without editing a file shared by the whole repository.
- A workspace keeps one global setting that sections opt into or out of, in either direction: a signing subtree under an unsigned root, or an unsigned subtree under a signing root.
- A reader resolves any path's setting by walking from the path to the root, with no patterns to match against each other.
- One resolver serves every future cascading key, tested once.
- No path's setting overrides another's: a section that requires signing is never merged around, and a section that allows unsigned Changes keeps that choice whatever its files are merged beside.
- Reading from the merge base means no change loosens its own requirement.

**Disadvantages**

- Settings are spread over several files; finding every override needs a search for the file name.
- A Change across subtrees carries a member's signature for some of its files and the guardrails' review for the rest.
- A rule that a change makes takes effect only from the next change.

### One root file with path patterns

The root file maps globs to values, for example `change_signer: {default: person, paths: {"notes/**": none}}`.

**Advantages**

- Every setting is visible in one file.
- Patterns can select by file type as well as by directory.

**Disadvantages**

- A section's owners edit a file shared by the whole repository to change their own handling, so the setting does not live with the work it governs.
- Overlapping patterns need a precedence rule of their own, and a reader must match every pattern to know what applies.
- Concurrent changes to different sections contend for one file.

### Every key cascades

Any key may be set in any subdirectory.

**Advantages**

- One uniform rule, nothing to declare.

**Disadvantages**

- Keys with one answer per repository (the base branch, the guardrail selection, the models) would differ by path, and a single change could be reviewed under several at once.
- A misplaced key silently changes behaviour for a subtree instead of being refused.

### For a Change across subtrees: the deepest directory holding all its paths decides

The settings of the nearest common directory govern the whole Change.

**Advantages**

- One file decides each Change, easy to state.

**Disadvantages**

- A Change touching a signing subtree and the root resolves to the root, so a signing section's file merges unsigned beside an unrelated edit: the opt-in is defeated by the very Changes most likely to hide a choice.

### For a Change across subtrees: the strictest requirement among its paths

A Change needs a member's signature for all of it if any of its paths requires one.

**Advantages**

- One sign-off for the whole Change, read whole by one member.

**Disadvantages**

- A strict top level, or any signing path in the same Change, overrides a subdirectory that allows unsigned Changes, so that subdirectory's owners' choice holds only for Changes touching nothing else.
- A Change mostly in an unsigned subtree needs a signature for all of it, or must be split.

### For a Change across subtrees: refuse it until split

A Change may not span subtrees with different requirements.

**Advantages**

- No combination rule is needed.

**Disadvantages**

- A coherent change that crosses a boundary must be split artificially, which taking each file's own setting leaves as an option rather than forcing.

## Consequences

- `src/convergence_engine_kernel/configuration_cascade.py` resolves any cascading key; `review/sign_off.py` resolves `change_signer` for a Change's paths, its old paths included, from the merge base, and `engine-review scope` and the review context name the requirement and the file that set it.
- `registry:configuration-keys` gains the heading `.engine-review.yaml in a subdirectory` (now `cascades: true` among the facts of `review.change_signer`); lint checks every such file against it (`CONFIGURATION_DESCRIBED`), and the reader refuses any other key.
- The group's configuration cascades through the same resolver, under `group-configuration.yaml in a subdirectory` (now `cascades: true` among the facts of `records.decision_citation`); where its cascade sits among the group's and a member's own settings is ruled in `decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
