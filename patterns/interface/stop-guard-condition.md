---
pattern_uuid: 23d5acbf-c9cb-46fc-aea8-ed46e30443b4
pattern_slug: stop-guard-condition
title: "A Stop-Guard Condition"
record_schema_version: 2
scope: repository
standing: active
pattern_type: interface
related_paths: [src/convergence_engine_kernel/stop_guard/obligations.py]
---

# A Stop-Guard Condition

## Applies To

A condition an engine adds to the kernel's stop guard: a callable that names the work a session still owes, which `engine-stop-guard` asks after the kernel's own conditions. What a condition may report and how the guard treats a failing one: `guideline:stop-guard` § Conditions. Why: `decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work`.

## Shape

### The Declaration

`.engine-configuration/engine-managed/stop-guard.yaml`, at the repository root, holds `conditions` (`stop-guard.conditions`): a list, asked in order, each `{condition_slug, callable}`, the callable as `module.path:function`, importable in the repository's environment.

### The Callable

It takes the repository root (`Path`) and the session's ID (`str`) and returns a list of `Obligation` (`convergence_engine_kernel.stop_guard.obligations`), each with:

| Field | Holds |
| --- | --- |
| `obligation_key` | A key that stays the same while the same work is owed |
| `summary` | What is owed, for the session |
| `next_action` | What closes it |
| `actionable` | `False` while it waits on another item, which the summary names |
| `owed_by_every_session` | Optional; `True` when no one session owns it, so a release notice names it first |

## Example

```yaml
# The conditions this repository adds to the kernel's, asked in this order after them.
conditions:
  - condition_slug: open-reviews
    callable: my_engine.stop_conditions:open_reviews
```

```python
from pathlib import Path

from convergence_engine_kernel.stop_guard.obligations import Obligation


def open_reviews(root: Path, session_id: str) -> list[Obligation]:
    return [
        Obligation(
            obligation_key="reviews/2026-12-02.yaml",  # stays the same while the same work is owed
            summary="the review started this session has no verdict",
            next_action="record the verdict in reviews/2026-12-02.yaml",
            actionable=True,  # False while it waits on another item, which the summary names
            # owed_by_every_session=True when no one session owns it; a release notice then names it first, with next_action
        )
    ]
```
