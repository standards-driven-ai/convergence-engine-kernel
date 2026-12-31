---
registry_uuid: b4c2b164-26a9-4cbf-b5aa-51960573a275
registry_slug: backlog-item-statuses
title: "Backlog Item Statuses"
document_schema_version: 2
standing: active
---

# Backlog Item Statuses

Where a backlog item stands, stored in its `backlog_item_status` (`decision:2026-11-26-status-fields-are-named-per-vocabulary`). An item is open while its file exists and is retired by deleting the file, so `open` is the only value; a second value needs a ruling.

| Value | Meaning |
| --- | --- |
| `open` | Recorded and not yet resolved |
