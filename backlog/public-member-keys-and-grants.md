---
backlog_item_uuid: 5611f608-152d-40f0-8e80-b553d3d6b271
backlog_item_slug: public-member-keys-and-grants
title: "Publish members' public keys and grants in a public repository"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
discovered_by: "the launch round's check of lint in a public clone"
trigger: "the first outside contributor who needs to sign"
concerns: [change-control]
related_records:
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
---

# Publish members' public keys and grants in a public repository

## What

Publish the member records (with their public signing keys) and the grants of those who sign in public repositories in a public repository, so a person outside the group can become a member, and anyone holding a clone can check a mark's grant chain and statement signatures.

## Why It Matters

The official repositories are linked to no workspace, so their marks name no grant and anyone's clone lints clean; entitlement behind those marks rests on signed statements, whose keys sit in member records no outsider can see. That is enough while only members inside the group sign; an outside contributor who must sign has no member record anyone can see and no grant anyone can check.

## Context to Resume

`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` § Decision, Checking a grant, and its ruling on where signing keys are published: members who contribute to public repositories publish their public keys in public repositories; for private repositories, keys may be published somewhere private the members can reach. `guideline:members-and-grants` says how lint and the ratify tool read the workspace. A member's UUID is never derived from a key.

Meanwhile the pre-merge gate reads an official repository's members and root grant from the group workspace the merging machine acts for (`guideline:members-and-grants` § Where Members and Grants Are Read, 5), so a clone outside the group cannot run it; a named public home would replace that source.

## Intended Shape

A public repository holding the public member records and grants, named as the members-and-grants home of the public repositories (or a second, public home beside the private one), with lint and the gate reading it from a clone outside the group.
