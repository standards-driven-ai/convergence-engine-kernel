---
backlog_item_uuid: dae75111-31d5-4625-bec8-e56a97470e75
backlog_item_slug: context-tool-and-uncommitted-drafts
title: "The context tool sees uncommitted drafts where a session keeps them"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "An engine session drafting records, reported through the steward"
trigger: "The reporting engine's case is reproduced, or on-request"
concerns: [documentation, efficiency]
related_records:
  - {record_kind: guideline, record_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, record_title: "Finding Context"}
  - {record_kind: backlog_item, record_uuid: 75c0095b-e7b9-4e98-8397-afa7eaf0a74d, record_title: "The context tool resolves a kernel path cited from an engine"}
---

# The context tool sees uncommitted drafts where a session keeps them

## What

A session observation: an engine session reported, as relayed in the steward's request 01a27cc1-6a21-72aa-b14b-cdf3a0253245 (secondhand, TODO(verify): not reproduced, see Context to Resume), that `engine-context-retrieval` cannot see its uncommitted drafts, so `cited-by`, `governs` and `gather` answer as if the drafts did not exist and the session falls back to searching by hand.

## Why It Matters

The known gap meanwhile: what a draft cites, and what cites it, is missing from the answers a session relies on before writing, so a session working on several linked drafts at once must search for them itself.

## Context to Resume

- Checked 2026-12-15 in a kernel worktree: an untracked new record in the repository's own working tree is indexed and found by both `cited-by` and `find`, since the index reads tracked and untracked, not-ignored files (`git ls-files --cached --others --exclude-standard` in `context_retrieval/git_state.py`). So the reported case is something else, not yet reproduced. Likely candidates: drafts kept in a git-ignored directory (`.claude/`, a scratch folder; on 2026-12-15 a review agent asking `engine-context-retrieval read` for a description file under the git-ignored `.claude/guard-reports/` was told it found nothing); drafts in another worktree or another repository than the one asked; or citations into the kernel or another repository, which the tool reads as pinned (`backlog:context-retrieval-resolves-kernel-paths`).
- Which engine session made the report was not recorded with the request; ask the steward, which holds request 01a27cc1-6a21-72aa-b14b-cdf3a0253245, before designing.
- First step: obtain or reproduce the exact command, the repository, and where the drafts were.

## Intended Shape

The reported case is reproduced as a failing test. Then, by case: drafts in an ignored directory are read when the session names that directory (`--include-drafts PATH`), reported apart from committed records; drafts in another worktree are reached by naming its root; or the tool says plainly, in its coverage note, which places it did not read. The coverage note never claims completeness over files it did not index.
