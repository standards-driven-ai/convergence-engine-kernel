---
change_uuid: $change_uuid
change_slug: $change_slug
title: $title_yaml
document_schema_version: 2
scope: $scope
concerns: $concerns_yaml
written_by: $written_by
$change_link_lines
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# covers_documents: [{document_uuid: <…>, effect: altered}]   each document its commits add, alter, correct, supersede or retire, with that effect, a value of `registry:change-effects`; the version index counts `altered` (CHANGE_COVERS, CHANGE_DOCUMENTS_IN_COMMITS)
# changed_paths: [src/some_file.py, changes/YYYY/MM/DD/<slug>.md]   only where squash merging is allowed (squash_merge_allowed in .engine-lint.yaml): every path its commits change, written by `task document -- write-changed-paths --base …` before it merges; forbidden elsewhere, where git gives the paths (CHANGE_PATHS_POLICY)
# branch_commits: [<full commit hash>, …]   beside changed_paths, written by the same command: the commits naming it, oldest first, the commit recording the list left out
# assumption_paths: {<Assumption UUID>: [src/some_file.py, …]}   beside changed_paths, written by the same command: for each Assumption its commits name in a Relies-On-Assumption-UUID trailer, the paths those commits change, Change and Assumption records left out, since a squash keeps no trailer
# requested_in: member-request   what asked for it: a value of registry:change-origins, or a reference object to a document at least as readable as this one, such as a backlog item ({document_kind: backlog_item, document_uuid: <…>, document_title: "<…>"}) (CHANGE_REQUEST_LINK)
# request_uuid: <…>   the UUID of the steward's request record, and nothing else; only with requested_in: member-request (CHANGE_REQUEST_LINK)
# Sign-off, one of the two once the Change is ready to merge; without either, a draft (CHANGE_UNSIGNED). Which one: `engine-review scope` names the requirement its changed paths resolve to (change_signer, cascading by directory, each path by its own setting).
# ratified: {member_uuid: <the signer's member_uuid>, capability: ratify-change, ratified_on: YYYY-MM-DD, stated_at: "YYYY-MM-DDTHH:MM:SSZ"}   (when the member gave the approval; never a session or where it was signed) the member's signature, written by `task document -- ratify changes/$change_slug.md …`, which checks the grant; required where the paths require sign-off
# guardrail_passed: {guardrails: [hidden-choice], passed_at: YYYY-MM-DDTHH:MM:SSZ, source: guard-log/<the run log added with this Change>.yaml}   in place of a signature, only where no changed path requires one: the guardrails for unsigned Changes passed it, at the run log's ran_at, in UTC
# relies_on_assumptions: [{document_kind: assumption, document_uuid: <…>, document_title: "<…>"}]   each Assumption the change relies on, recorded beside it (`task document -- new assumption`)
# resolves_objections: [{document_kind: objection, document_uuid: <…>, document_title: "<…>"}]   each objection this change resolves, upheld or dismissed, with why in its Rationale
# conforms_to: [{document_kind: guideline, document_uuid: <…>, document_title: "<…>"}]   the standards it applied, each at its version (guideline:changes-and-commits § What a Change Names); a Decision only with no_standard_reason: "<why no standard will carry its rule>" (CHANGE_CONFORMS_TO)
---

# $title

## Change

{The one change that was made, to one thing, stated declaratively.}

## Rationale

{Why it was made: the request it serves and the reasoning that connects the request to this change; and, where it is not obvious, how each standard in `conforms_to` was applied.}

## Consequences

{What changes for readers, tools and later work; what it costs; what it makes possible or harder.}
