---
registry_uuid: 2f3fdcdd-0415-4113-bd7e-88a15a2f4c68
registry_slug: run-passes
title: "Run Passes"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 420d3dda-0e38-4ab4-bdc7-b9c533adcbfc, record_title: "Every review run records what it reviewed, its size and its full cost"}
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
---

# Run Passes

Whether a review-battery run reviewed the change for the first time or reviewed the fixes to an earlier run's findings: a run log's `run_pass` (`guideline:review-battery` § Run Log; why: `decision:2026-12-16-every-review-run-records-its-scope-size-and-full-cost`).

| Value | Meaning |
| --- | --- |
| `first` | The first run over the change, or a whole run that reviewed everything again; its diff starts at the merge base |
| `rerun-after-fixes` | A re-run over what the fixes to an earlier run's findings changed; its diff starts at that run's `reviewed_head`, and `rerun_of_run_log_uuid` names that run |
