---
fact_uuid: $fact_uuid
fact_slug: $fact_slug
title: $title_yaml
document_schema_version: 4
scope: $scope
standing: active
concluded_on: $concluded_on
cited_sources:
$source_lines
$recheck_lines
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# recheck_on: <YYYY-MM-DD>   the day after which the fact is due to be rechecked; give it, recheck_when, or both
# recheck_when: "<the event that would change the fact, such as a new release of what it describes>"
# supersedes: [{document_kind: fact, document_uuid: <…>, document_title: "<…>"}]   the fact this one replaces when the fact changed
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   the Decisions that rely on it
---

# $title

## Fact

{The fact itself, stated so that it can be used without opening its sources: what holds, of what, and as of when. One fact, or a few that change together; a fact that changes on its own cycle is a document of its own.}

## Basis

{How the fact was concluded from the sources in `cited_sources`: which part of each source says what, and any reasoning that joins them. A statement about the outside world names its owning source and the date it was read (`guideline:sourcing-and-citation`). What the sources do not settle is said here, never filled in.}
