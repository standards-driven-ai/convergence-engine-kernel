---
decision_uuid: 99cc99cc-3e2c-457a-9858-ac3c3facb11a
decision_slug: 2026-12-06-every-configuration-key-carries-a-description
title: "Every configuration key carries a description in its registry"
record_schema_version: 1
scope: repository
decided_on: 2026-12-06
concerns: [documentation, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: guideline, record_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, record_title: "Configuration"}
---

# Every configuration key carries a description in its registry

## Challenge Statement

The kernel's configuration files accept about thirty keys between them. What each holds was explained in comments in the files and in a table in the review battery's standard, and the lint configuration's keys were explained nowhere but in comments. A key's name is often read the wrong way by someone who did not make it: a key named `change_sign_off` read naturally as "the sign-off for a Change is off", which suggests a true or false value, when it took `person` or `none` (it is now `change_signer`, named for what it holds). Members will set these keys in a graphical interface and ask agents what they mean; neither works without a description held in one place for every key.

## Decision

Every key a configuration file accepts carries a description in its registry: the kernel's in `registry:configuration-keys`, beside the values it takes and its default. How a key is described, and the check that enforces it, are in `guideline:configuration`.

## Rationale

A setting is only as usable as its explanation. The person who made a key can read its name correctly because they remember why it exists; anyone else reads the words, and words like "sign off" or "permitted by" invite a reading the maker never meant. A description written once, beside the key's values and default, answers the question wherever it is asked: a tooltip in a future interface, an agent asked what a setting does, a member reading the file. Keeping descriptions in a registry, rather than in comments in each configuration file, gives each description one home that every repository's tools can read at the kernel commit it pins, and lets lint check that no key is left undescribed. Comments remain useful for the choices a file makes, but they are per copy and drift between copies; a guideline table describes only the keys one standard is about, and leaves the rest without a home.

**When to revisit:** when a settings interface needs more than a description per key (grouping, examples, which keys are advanced).

## Options Considered

### A description for every key, in a registry (chosen)

Every key accepted by a configuration file has a row in a registry: its values, its default and a description written for someone without context.

**Advantages**

- One home for each key's meaning, which a settings interface, an agent and a person all read.
- A key whose name could mislead is explained where anyone setting it will look.
- Lint can check that every key in use is described, so a new key cannot ship without one.
- Engines read the kernel's registry at the commit they pin, and describe their own keys the same way.

**Disadvantages**

- Each new key needs a registry row in the same change, a small cost on every configuration change.
- The registry and the code that reads the keys must agree; a test checks that they do.

### Comments in each configuration file

**Advantages**

- The explanation sits where the key is set.

**Disadvantages**

- Each copy of a file carries its own comments, which drift; an engine's copy and the kernel's differ over time.
- No tool can read a comment as a description, so an interface or a check cannot use it.
- A key left out of a file is explained nowhere.

### Descriptions in each standard's own table

**Advantages**

- The keys sit beside the standard that uses them, as the review battery's did.

**Disadvantages**

- Keys that no standard discusses, such as most of the lint configuration's, have no home.
- Descriptions are scattered over several documents, so a settings interface has to know where each lives.

## Consequences

- `registry:configuration-keys` describes every key of the `lint` and `review` sections (`.engine-configuration/engine-managed/lint.yaml`, `.engine-configuration/engine-managed/review.yaml` and `.engine-configuration/local/review.yaml`); the review battery's standard points to it rather than keeping its own table.
- `engine-lint` gains `CONFIGURATION_DESCRIBED`, and the kernel's tests check its readers against the registry.
- The group's configuration describes each of its options the same way, in `registry:configuration-keys`, under each option's section (`records`, `models`, `measurement`, `initialization`), whose rows also carry each option's values and default, which its reader takes from there (`decision:2026-12-08-the-groups-configuration-is-one-file-read-in-a-fixed-order`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
