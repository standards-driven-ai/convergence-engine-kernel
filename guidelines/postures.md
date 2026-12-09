---
guideline_uuid: 4ab47e58-52bc-4660-b924-a93f9607bde3
guideline_slug: postures
title: "Postures"
record_schema_version: 2
standing: active
backed_by_decisions:
  - {record_kind: decision, record_uuid: 33621a65-1e50-4cb4-aa01-01ae28733608, record_title: "Guardrails are rule-based, closed-question or model-run, never the drafter's own; posture replaces stance"}
---

# Postures

What a posture states, where an engine's postures are registered, and how a workspace overrides a shipped posture or adds its own. Every engine may ship postures, whatever its discipline; what a posture applies to (a product, a project, a group, a request) and how one is selected are the engine's own standards. Read this before defining or overriding a posture, and before an engine first ships one.

## The Shape of a Posture

1. **A posture is one entry in its engine's `registries/postures.md`: a row in the registry's table, and a section headed by its value.** The row gives the value, the name and the goal; the section gives every field below, in this order, each filled. A field that would hold several points is a list.
2. **The fields:**
   - **Value:** the slug a selection names; lowercase words joined by hyphens, never reused for another meaning.
   - **Name:** what people call it.
   - **Goal:** what work done under it is for, in one sentence. Name a posture for its goal, never for a quality such as fast or robust, so the name stays true as the trade-offs it allows change.
   - **Rationale:** why that goal is served by the approach below.
   - **What it does:** the choices it makes by default wherever the engine's standards offer one.
   - **What it does not do:** what it never allows, even where it would serve the goal.
   - **Advantages** and **Disadvantages:** what work gains and gives up under it.
   - **Excels in** and **Suboptimal for:** the situations it suits, and those another posture would serve better.
3. **The template**, copied for each new entry:

   ```markdown
   | `{value}` | {Name} | {Goal} |

   ## `{value}`

   - **Name:** {Name}
   - **Goal:** {Goal}
   - **Rationale:** {why the goal is served by this approach}
   - **What it does:**
     - {a default choice}
   - **What it does not do:**
     - {what it never allows}
   - **Advantages:**
     - {what the work gains}
   - **Disadvantages:**
     - {what the work gives up}
   - **Excels in:**
     - {a situation it suits}
   - **Suboptimal for:**
     - {a situation another posture serves better}
   - **Overrides:** {in a workspace only: the shipped value this entry replaces; left out for a posture the workspace adds}
   ```

## Overriding and Adding Postures

1. **A workspace defines postures in its own `registries/postures.md`**, in the shape above. Its opening sentence cites the workspace Decision that backs its entries, as every vocabulary does.
2. **An entry whose value is a shipped posture's overrides it** for everything in that workspace. It carries `Overrides`, restates every field, and replaces the shipped entry whole: no field of the shipped entry survives beside it. A later change to the shipped entry does not reach it; whoever updates the engine reads the shipped change and decides whether the override follows.
3. **An entry with a new value adds a posture** for that workspace only. It never reuses a shipped value with another meaning.
4. **No workspace posture loosens a rule an engine's standards hold in every posture.** What it does not do may be stricter than the shipped entry's, never laxer than what every posture forbids.
5. **The postures in force** are the workspace's entries, then each shipped entry the workspace does not override.

## How Engines Read a Posture

1. **A posture sets defaults within an engine's standards.** It never loosens a rule those standards hold in every posture; each engine's standards say which of their choices vary by posture.
2. **With no posture selected, nothing assumes one:** a choice that depends on the posture is put to the member who owns it as a question.

A lint check of a postures registry against this shape is open work (`backlog:posture-per-product`).
