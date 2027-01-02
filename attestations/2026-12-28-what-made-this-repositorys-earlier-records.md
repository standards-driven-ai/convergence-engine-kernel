---
attestation_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa
attestation_slug: 2026-12-28-what-made-this-repositorys-earlier-records
title: "What made this repository's earlier records"
document_schema_version: 2
scope: {scope_kind: repository-wide}
attested_on: 2026-12-28
attested_by_member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc
states_written_by:
  - applies_to: [1bb37259-c1cf-4103-aa27-93796b09cea0, 708df53b-36c5-486a-bbaf-9c69d9425f5a, 6ec580ef-ddfe-4f10-88c3-e94d44153424, 2ea074a1-ef47-49e0-942d-975fc14d1f0a, 2f7497cf-f811-40a1-b35b-f0835a648256, 5acf0442-39eb-4ae0-8991-115702c2e140, 62d97dc8-313b-4c57-b0cc-53a01ca8cdce, 01a27cea-d8a5-712c-be6b-6ecb900291ef, 01a28108-3d74-71c3-8552-275a5f237837, 01a27cea-dbe7-7324-a5d6-ce704d957424, 01a27cea-d51e-7049-a4e2-bff71a935a29, 01a27d04-dd36-7544-8e2c-112fdf509997, 01a27cea-df39-76bc-9803-6bef22720e4b, 01a28289-107b-7606-a6b8-207b7a3565d5, 01a28d92-7088-7473-a8c5-06df41136a42, 01a29fdd-ed58-76f4-a13e-7a5dc21eecde, 01a29fdd-eba0-7304-aa0c-dcc7eb95da8a, 01a29fda-20a0-7461-a9c6-e6ee2721cd9b, 01a29fd5-390f-72b1-9d5e-171071ad5ece, 01a29fd7-ded6-708b-b28a-b10b181166c0, 01a29fe4-02f3-75e5-b97e-f4a9edefcbf5, 01a2a5a6-61eb-751f-82b3-736ef516715c, 01a2a58e-00af-750f-865a-0b072aea39e3, 01a2bddb-a275-7774-bb9b-9664bedaa983, 01a2bde3-523d-7678-823c-7df84467cb0b, 01a2bde1-bc8d-7592-a971-a120f40e544b, 01a2bde2-573b-77d4-9061-70a7903184f5, 01a2bde0-5bd1-73d9-a055-af0b3b793f6e, fd6fd6e8-37e9-4e98-b0b4-3f56d5c776b4, a0818489-b55c-40a4-be86-0aaa6850f30c, 49d256bb-15e3-4a5c-ba33-6bfdf1036aad, ace97afa-f45d-4e4f-8c89-4727904e8ff4, e1c0856a-946a-47f6-97b6-6dd0bdfa9e86, 5a3a0977-0d88-47f7-8126-b851099fafd3, 3eb332d9-8e05-4f7b-9f22-c7d43cb8f89e, 73c02da3-da8d-4cbb-8513-975e6456ea71, 422fb37a-a525-4ea3-9ba7-d8a62878c20e, 40ed9b92-cf0c-4b23-b16f-4f2f21dd8495, 75c0095b-e7b9-4e98-8397-afa7eaf0a74d, 8f6c7b76-bd18-43d4-8b21-9ae167dddac1, 1c7b19e2-ec67-480c-913c-8996a464f41e, a2e12579-cb6c-4d1e-878a-6ea61e3b6202, 85cce464-8db3-4c9c-a5b6-147997b1f498, 9d2e8263-1993-4cea-ad44-225e851236ba]
    written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
  - applies_to: remaining
    written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
---

# What made this repository's earlier records

## Statement

- **Covers:** every Assumption, Change, objection and backlog item this repository held when `engine-migrate` first ran the step `recorded-by-is-required` over it, except one already naming a member or one whose `recorded_by` the harness wrote. Each cites this attestation in `recorded_by.attested_in`.
- **The records the main session made:** every record this attestation covers and its first group does not list. Claude Opus 5.5 led every session that worked on them, in Claude Code, as the main session, so each names `agent-definition:engine-lead` on `claude-opus-5-5`. Those sessions ran at effort `medium`; the main session of the request that built the `recorded_by` field ran at `high`, and made none of the records listed here, so none takes `high`.
- **The records delegates made:** the records the first group lists, each made by a subagent started with a one-off brief, so each names `agent-definition:engine-delegate` on `claude-opus-5-5`: 28 made during that request, and 16 backlog items made on 2026-12-09, before it, by subagents of a session's main session. The main session briefed its subagents at effort `medium`, and the session that built the change reported `medium` in its own effort variable, so each says `effort: medium`; the subagents of 2026-12-09 ran under a main session at `medium`, and each of their transcripts shows `claude-opus-5-5` answering.
- **How each record's maker was found:** from the session's own transcripts, for each record of the request, the command that created it (`engine-record new`) and the path it printed, in the main session's transcript or a subagent's.
- **What is not known:** nothing this attestation covers; a record it did not cover would say `not_known_because`.
