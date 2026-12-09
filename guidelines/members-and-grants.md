---
guideline_uuid: 88e96158-457b-49cf-9154-030eb3237b34
guideline_slug: members-and-grants
title: "Members, Grants and Ratification"
record_schema_version: 1
standing: active
related_records:
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
---

# Members, Grants and Ratification

How a member is recorded, how a grant gives a member a capability, and how a record is signed under one. Read it before creating a member or a grant, before ratifying any record, and when a grant check reports a finding. The fields of each kind: `artifact-types/registry.md` § Member and § Grant. Why it works this way: `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`, `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` and `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`.

## Members

1. **A member is a person the group's engines serve**, recorded once as a member record (`members/{slug}.md`, created with `task record -- new member --slug … --title …`). Its slug is a handle and its title a role: never a name, an account or an address. An agent is never a member and is never granted anything.
2. **The group's members live in the workspace that holds its members and grants**; an individual's own member record lives in their own workspace, and their authority over their own content never descends from a group grant.
3. **A member who leaves stays recorded.** `member_status` becomes `left` and `left_on` names the day (`MEMBER_STATUS`). From that day no grant they hold, and no grant beneath one of theirs, entitles a mark; marks made before it stand.

## Grants

1. **A grant gives one member capabilities, listed in full** (`registry:capabilities`), in one or more statements. `role_slug` may name the role it was issued from (`registry:roles`), but the statements are the proof, so a later change to a role never changes what a past grant proved. Create one with `task record -- new grant --slug … --title … --member-uuid … (--role … | --capability …)`; its slug starts with the day it starts and never names the member.
2. **A statement** is `{effect, capabilities, within, conditions}` (`GRANT_STATEMENTS`). `effect` is `allow` or `deny` (`registry:grant-effects`). `within` narrows where it holds; a record is covered only when it matches every key present, and a key left out or empty holds everywhere in the grant's domain:
   - `engine_uuids`: the record is in one of these engines;
   - `package_uuids`: the record's `scope` is one of these packages, so a repository-scoped record is not covered;
   - `scopes`: the record's scope is of one of these kinds (`registry:grant-scopes`), so `[repository]` covers an engine's own records and none of its packages';
   - `concerns`: every concern the record lists is here, and a record that lists none is not covered;
   - `result_kinds`: for `ratify-result`, the result's kind is one of these.
3. **A wildcard is a whole value.** `["*"]`, alone, stands for any value of `engine_uuids`, `concerns` or `result_kinds`, and still needs the record to have one; it is never allowed on capabilities, packages or scopes, and never inside a word.
4. **Deny first, then allow, else refuse.** A deny statement naming the capability and covering the record refuses it, whatever any allow statement says. Otherwise an allow statement naming it and covering the record entitles the mark. Anything else is refused, and an error while checking refuses too.
5. **Conditions are recorded and not yet evaluated.** Each is `{attribute, operator, values}`. Until the kernel evaluates them, an allow statement carrying conditions covers nothing, and a deny statement carrying them denies as if it had none.
6. **A grant holds from its signing and its `starts_on`, whichever is later,** until the first of: its `expires_on`, the effective day of a signed grant that supersedes or retires it, or its holder leaving. A grant that only ends another has `retires` and `statements: []`. Expiry is optional; a domain that requires it sets `grant_expiry_required` (`GRANT_EXPIRY`).
7. **Permissions are always grants per member.** No setting gives a member a capability. Setup offers default roles, so a small group that does not want to manage grants still gives its members basic permissions; choosing a role writes the grants. The group's posture, chosen once at initialization (`set_at_initialization.posture`, `permissive` or `restrictive`), sets which defaults setup writes, among them who holds the steward's `prioritize-requests`, `mark-urgent` and `lift-stall`: every member under `permissive`, the group's ratifier under `restrictive` (the defaults table: `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` § Decision).

## Roots and Delegation

1. **Every chain ends at a root**: a grant with `basis: bootstrap` (`registry:grant-bases`), grounded in control of the repository that holds it, signed by its own holder with a null grant in its mark. One root is in force per domain (`GRANT_ROOT`); its holder may replace it with a later root that supersedes it.
2. **Every other grant has `basis: granted`** and is signed under the signer's own grant, which must allow `grant-capability`. Nobody signs a grant to themselves.
3. **A member gives only what they hold.** Each allow statement of the grant given must be contained, capability by capability, in an allow statement of the signer's grant without conditions, and the signer must hold `grant-capability` there too; no deny statement of the signer's may overlap it.
4. **Every link holds twice:** on the day it signed the next grant, and on the day the chain is relied on. The chain never loops, and every holder is a member (`GRANT_CHAIN`).

## Ratifying a Record

1. **Ratify the way the member chose** (`set_at_initialization.ratification`, read with `task config -- get set_at_initialization.ratification --member-uuid …`): with `read-the-record`, show the member the record and ratify only once they approve it after reading it; with `state-to-an-agent`, a ruling the member states counts, recorded in the mark by its time (`guideline:configuration` § Group Configuration).
2. **Sign with the tool:** `task record -- ratify PATH --member-uuid … --source … --grant-uuid …`, or, for an approval stated to an agent, `--stated-at` in place of `--source`. The tool checks the grant and its chain and writes the mark in the same call; on any problem it writes nothing. A mark that names a grant is never written by hand.
3. **The mark** is `{member_uuid, capability, ratified_on, source}`, with `grant` and `covered_as` added in a workspace when the member signs under a grant, and `stated_at` in place of `source` for a stated approval (`artifact-types/registry.md` § Decision). A mark never records a session's ID or address, nor the member's words: it holds the time and the member, and signing later proves it (`RATIFICATION_MARK`). What was approved is the record's own text, so a record ratified by a stated approval states its scope plainly in that text. `capability` is the one the kind's declaration names in `signed_by`, which is registered (`RATIFICATION_MARK`, `EXTENSION_DECLARATION`). `covered_as` holds the facts the grant was checked against (the record's engine, its package, its concerns, and its kind for a result), so moving the record later never invalidates the mark; lint checks it against the record whenever the record is changed (`GRANT_CHAIN`).
4. **One mark per record.** Until the record is merged to the default branch with a mark, it is not sealed: edit it and ratify it again, and the tool replaces the earlier mark; the final mark holds. Once merged with a mark it is sealed, the tool refuses a new mark, and a later record changes it (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`).
5. **A mark without a grant** leaves `grant` out; it is never null (`engine-migrate` drops one). In an official repository (the kernel, an engine, the standards) every mark is of this kind. In a workspace it is accepted on a day before the workspace's `grants_required_from_on`; on or after it, it is reported (`GRANT_MISSING`, a warning). A root's mark always names no grant.
6. **A record in a package** cannot be covered until package scopes resolve to their UUIDs, so signing it under a grant is refused.
7. **After ratifying a Decision,** in the same change, set the standards it backs from `draft` to `active` and carry out what its Consequences say happens once it is signed; lint warns on a standard still draft once every Decision it names is ratified (`DRAFT_AFTER_RATIFICATION`).

## Signed Statements

1. **A mark counts only when a statement its member signed covers it**, new in the same request: every record whose mark is new, changed or removed, and every record whose content changes under a mark. The member the mark names signs; so does the member it named before, when that differs or the mark is removed. A changed member record is signed by that member; a new member record, one whose every key is replaced, and the files that decide how records are read and checked (`.engine-review.yaml` and `.engine-lint.yaml` wherever they sit, `record-kinds.yaml`, `.gitattributes`) by the root. A member record is retired, never removed.
2. **Make one with the tool** once the request's records are final: `task record -- sign-statement --member-uuid … --key … --base …`. It writes `statements/{YYYY-MM-DD}-{HHMM}-{statement_uuid}.yaml`, listing each covered record's path, the SHA-256 of its bytes at the merge base and on disk (null where absent) and the statement that last covered it, and signs it with `ssh-keygen -Y sign` beside it (`.sig`). Change a covered record afterwards and the statement no longer matches: sign again.
3. **Keys:** a member's record lists their public SSH keys under `signing_keys`, a backup among them (`MEMBER_KEYS`). Make the key for this purpose alone, register it on no host account, and keep it where an agent cannot use it without the member (a security key that needs a touch, or an agent that asks each time). A key counts only once the record listing it has merged: add or retire one by changing your record and signing the statement with a key already listed. If every key is lost, the root signs the record that re-founds them. A member who contributes to public repositories publishes these public keys in a public repository; for private repositories they may be published somewhere private the members can reach. A member's UUID is minted, never derived from a key.
4. **The gate runs before each merge,** from the merging tool's own copy: `engine-review gate` refuses a statement that was changed, moved or removed after merging, one whose UUID was used before, one not signed over its exact bytes by a key its member's record listed before the request, one whose digests do not match, one that does not name the last merged statement covering each record, one covering what needed no statement from that member, any requirement left uncovered, a symbolic link or submodule, and a Change's `guardrail_passed` that does not name a run log, added in the same request, showing each named guardrail run, gating, at `passed_at`. Why: `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`.

## Where Members and Grants Are Read

1. **Official repositories are linked to no workspace.** The kernel, the engines and the standards repository name no workspace's UUID, path or name in their configuration, marks, documents or comments, and their marks name no grant: grants are checked in workspaces. Lint there runs with no workspace configured and says nothing about grants.
2. **A workspace whose members and grants live in another workspace** names it in `.engine-lint.yaml` (`members_and_grants_workspace_uuid`), and each mark names its grant with that `workspace_uuid`.
3. **Lint and the tool read that workspace's default branch**, found through this machine's workspace directory: the file `ENGINE_WORKSPACE_DIRECTORY` names, else `~/.config/convergence-engine/workspaces.yaml`, holding `workspaces: [{workspace_uuid, path}]`. The workspace must hold `workspace.yaml` naming the same `workspace_uuid` (`WORKSPACE_IDENTITY`). A workspace that is absent or does not match is reported, never guessed at (`GRANT_UNRESOLVED`, a notice in lint, "grants not checkable here", so a clone outside the group passes; a refusal in the tool). A contributor's pull request needs no mark of its own: the member's mark is written when the Change is signed.
4. **A grant is relied on only once it is merged** on that workspace's default branch, so a change that adds a grant and a mark under it merges the workspace side first.
