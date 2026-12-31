---
registry_uuid: 63b6ec39-8c01-49d3-9ae1-ed0d6c559f5d
registry_slug: slot-cardinalities
title: "Slot Cardinalities"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
---

# Slot Cardinalities

How many standard modules in force may fill one slot, at a repository's root or in one of its projects. Each row of a slot registry (`registries/slots.md`, in a standard module or in the selecting repository) names one of these in its Takes column (`artifact-types/registry.md` § Slots; why: `decision:2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel`).

| Value | Meaning |
| --- | --- |
| `one` | One standard module fills the slot |
| `one-per-variant` | At most one general standard module (no value of its domains' sub-classifications, such as an ecosystem), and at most one for each value; a standard module with several values counts for each |
| `many` | Any number of standard modules fill the slot together |
