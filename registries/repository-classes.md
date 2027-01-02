---
registry_uuid: 48a10d6d-80c9-4fac-b6a2-7ab2dc65862a
registry_slug: repository-classes
title: "Repository Classes"
document_schema_version: 2
standing: active
---

# Repository Classes

The classes of repository a document may be held in: a kind's declared `repository`, and the marking a source carries in its own `repository` field, which says where that source may be held (`decision:2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-a-model-run-check-reads-a-workspace-source-only-where-its-model-is-cleared`).

| Value | Meaning |
| --- | --- |
| `engine` | Any repository: the kernel, the standards repository, an engine, the steward or a workspace. Holds no personal data. |
| `workspace` | Only a workspace, a person's or group's own repository, whose `.engine-lint.yaml` names its `workspace_identity_file`. |
| `group` | Only a workspace, held for a group; as `workspace` wherever a document may sit. |
