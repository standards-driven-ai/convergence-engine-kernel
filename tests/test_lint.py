"""engine-lint: each document check passes a valid document and fails each kind of breach; the repository-wide checks too."""

import datetime
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import Any

import pytest

from convergence_engine_kernel.document_kinds import LocatedDocument, kernel_kinds, parse_kind, referenceable_uuid_versions
from convergence_engine_kernel.documents.create import create_decision
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.lint import text_checks
from convergence_engine_kernel.lint.checks import (
    DocumentReference,
    DocumentSummary,
    Vocabularies,
    check_document,
    check_engine_identity,
    date_part,
)
from convergence_engine_kernel.lint.cli import main as lint_main
from convergence_engine_kernel.lint.config import config_from_mapping, read_config
from convergence_engine_kernel.lint.repository_checks import (
    IndexRegistry,
    check_index_registry,
    check_references,
    check_unique_slugs,
    check_unique_uuids,
    documents_by_uuid,
)
from tests.conftest import check_ids, fixed_uuid, lint

KINDS = kernel_kinds()
DECISION, BACKLOG, REGISTRY, GUARDRAIL = KINDS["decision"], KINDS["backlog_item"], KINDS["registry"], KINDS["guardrail"]
VOCABULARIES = Vocabularies(
    {
        "standings": frozenset({"draft", "active"}),
        "scope-kinds": frozenset({"repository-wide", "standard-module"}),
        "concerns": frozenset({"vocabulary", "privacy"}),
        "backlog-kinds": frozenset({"gap", "idea"}),
        "backlog-item-statuses": frozenset({"open"}),
        "review-passes": frozenset({"checklist", "blind-reading"}),
    }
)
VERSIONS = referenceable_uuid_versions(KINDS)
DECISION_SLUG = "2026-11-25-one-header"
IDENTITY = f'decision_uuid: {fixed_uuid(1, 4)}\ndecision_slug: {DECISION_SLUG}\ntitle: "One header"\ndocument_schema_version: 4\n'
REPOSITORY_WIDE = "scope: {scope_kind: repository-wide}"
HEADER = IDENTITY + REPOSITORY_WIDE + "\ndecided_on: 2026-11-25\nconcerns: [vocabulary]\n"
AUTHORS = "## Authors and Contributors\n\n- **Authors:** `00000000-0000-4000-8000-000000000070`\n"
RATIONALE = "## Rationale\n\nBecause.\n\n**When to revisit:** never.\n\n"
TWO_OPTIONS = "### One\n\n### Two\n\n"
SECTIONS = f"\n## Challenge Statement\n\n## Decision\n\n{RATIONALE}## Options Considered\n\n{TWO_OPTIONS}## Consequences\n\n{AUTHORS}"
MARK = f"ratified: {{member_uuid: {fixed_uuid(70, 4)}, capability: ratify-decision, ratified_on: 2026-11-26, source: https://example.invalid/review/1}}\n"
STATED_MARK = MARK.replace(", source: https://example.invalid/review/1", "")  # a stated approval names no source


def decision_text(front_matter: str = HEADER, body: str | None = None) -> str:
    return f"---\n{front_matter}---\n\n{body if body is not None else '# One header\n' + SECTIONS}"


def check_decision(text: str) -> list[str]:
    located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
    return check_ids(check_document("decisions/x.md", located, text, VOCABULARIES, VERSIONS).findings)


BACKLOG_HEADER = (
    f"backlog_item_uuid: {fixed_uuid(2, 4)}\nbacklog_item_slug: a-check\ntitle: T\ndocument_schema_version: 6\n"
    f"{REPOSITORY_WIDE}\nbacklog_item_status: open\n"
    f"categories: [gap]\ndiscovered_on: 2026-11-25\nwritten_by: {{member_uuid: {fixed_uuid(3, 4)}}}\n"
    "trigger: on-request\nconcerns: [privacy]\n"
    f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(1, 4)}, document_title: One header}}]\n"
)


def check_backlog(front_matter: str) -> list[str]:
    text = f"---\n{front_matter}---\n# T\n\n## What\n\n## Why It Matters\n\n## Context to Resume\n"
    located = LocatedDocument(kind=BACKLOG, expected_slug="a-check")
    return check_ids(check_document("backlog/a-check.md", located, text, VOCABULARIES, VERSIONS).findings)


class TestLocateDocument:
    @pytest.mark.parametrize(
        "path, kind_name, slug",
        [
            ("decisions/registry.md", "registry", "decisions"),
            ("registries/registry.md", "registry", "registries"),
            ("artifact-types/registry.md", "registry", "artifact-types"),
            ("registries/terms.md", "registry", "terms"),
            ("decisions/2026/11/2026-11-25-a.md", "decision", "2026-11-25-a"),
            ("backlog/a-check.md", "backlog_item", "a-check"),
            ("guardrails/privacy.md", "guardrail", "privacy"),
            ("guardrails/registry.md", "registry", "guardrails"),
        ],
    )
    def test_kind_and_slug_follow_the_declared_homes(self, path: str, kind_name: str, slug: str) -> None:
        located = KINDS.locate(PurePosixPath(path))
        assert located is not None and located.kind.name == kind_name and located.expected_slug == slug

    @pytest.mark.parametrize("path", ["backlog/README.md", "decisions/nested/a.md", "decisions/a.txt", "other/a.md"])
    def test_other_files_are_not_documents(self, path: str) -> None:
        assert KINDS.locate(PurePosixPath(path)) is None


class TestCheckDocument:
    def test_a_valid_decision_has_no_findings(self) -> None:
        assert check_decision(decision_text()) == []

    def test_a_decision_in_the_folders_of_its_month_passes_and_in_another_months_fails(self) -> None:
        def at(path: str) -> list[str]:
            located = KINDS.locate(PurePosixPath(path))
            assert located is not None
            return check_ids(check_document(path, located, decision_text(), VOCABULARIES, VERSIONS).findings)

        assert "MONTH_FOLDER" not in at(f"decisions/2026/11/{DECISION_SLUG}.md")
        assert "MONTH_FOLDER" in at(f"decisions/2026/12/{DECISION_SLUG}.md")
        assert "MONTH_FOLDER" in at(f"decisions/2025/11/{DECISION_SLUG}.md")

    def test_a_decision_with_every_optional_field_has_no_findings(self) -> None:
        optional = (
            MARK + f"cites_backlog_items: [{{document_kind: backlog_item, document_uuid: {fixed_uuid(3, 4)}, document_title: A gap}}]\n"
        )
        assert check_decision(decision_text(HEADER + optional)) == []

    @pytest.mark.parametrize(
        "front_matter, expected",
        [
            (
                f"decision_slug: {DECISION_SLUG}\ndecision_uuid: {fixed_uuid(1, 4)}\ntitle: One header\ndocument_schema_version: 4\n"
                + HEADER[len(IDENTITY) :],
                ["IDENTITY_FIRST"],
            ),
            (
                f"decision_uuid: {fixed_uuid(1, 4)}\ntitle: One header\ndocument_schema_version: 4\ndecision_slug: {DECISION_SLUG}\n"
                + HEADER[len(IDENTITY) :],
                ["IDENTITY_FIRST"],
            ),
            (HEADER.replace(fixed_uuid(1, 4), fixed_uuid(1, 7)), ["UUID_FORM"]),
            (HEADER.replace(DECISION_SLUG, "2026-11-25-other"), ["SLUG_MATCHES_FILE"]),
            (HEADER.replace("concerns: [vocabulary]\n", ""), ["FIELDS_ALLOWED"]),
            (HEADER + "status: active\n", ["FIELDS_ALLOWED"]),
            (HEADER.replace('"One header"', "Another"), ["TITLE_MATCHES_H1"]),
            (HEADER.replace("decided_on: 2026-11-25", "decided_on: 2026-11-24"), ["SLUG_DATE"]),
            (HEADER.replace("decided_on: 2026-11-25", "decided_on: soon"), ["SLUG_DATE", "FIELD_VALUE"]),
            (HEADER.replace(REPOSITORY_WIDE, "scope: bookkeeping"), ["FIELD_VALUE"]),
            (HEADER.replace(REPOSITORY_WIDE, "scope: repository"), ["FIELD_VALUE"]),
            (HEADER.replace(REPOSITORY_WIDE, "scope: {scope_kind: repository}"), ["FIELD_VALUE"]),
            (HEADER.replace("[vocabulary]", "[naming]"), ["FIELD_VALUE"]),
            (HEADER.replace("[vocabulary]", "[]"), ["FIELDS_ALLOWED", "FIELD_VALUE"]),  # a required field holding nothing
            (HEADER.replace("[vocabulary]", "[vocabulary, vocabulary]"), ["FIELD_VALUE"]),
            (HEADER + "related_paths: [docs/a.md]\n", ["FIELDS_ALLOWED"]),
        ],
    )
    def test_each_breach_is_found(self, front_matter: str, expected: list[str]) -> None:
        assert check_decision(decision_text(front_matter)) == expected

    def test_decided_in_is_no_longer_a_field(self) -> None:
        # Where a ruling was made is the ratification mark's source (decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant).
        assert check_decision(decision_text(HEADER + 'decided_in: "https://example.invalid/pull/1"\n')) == ["FIELDS_ALLOWED"]

    def test_an_earlier_slug_form_is_refused(self) -> None:
        slug = "framework-2026-11-25-a"
        located = LocatedDocument(kind=DECISION, expected_slug=slug)
        text = decision_text(HEADER.replace(DECISION_SLUG, slug))
        assert check_ids(check_document("d.md", located, text, VOCABULARIES, VERSIONS).findings) == ["SLUG_MATCHES_FILE"]

    def test_a_decision_slug_with_an_impossible_date_is_found(self) -> None:
        slug = "2026-02-30-a"
        located = LocatedDocument(kind=DECISION, expected_slug=slug)
        text = decision_text(HEADER.replace(DECISION_SLUG, slug))
        assert check_ids(check_document("d.md", located, text, VOCABULARIES, VERSIONS).findings) == ["SLUG_MATCHES_FILE"]

    def test_missing_front_matter_is_found(self) -> None:
        assert check_decision("# One header\n" + SECTIONS) == ["FRONT_MATTER"]

    def test_unparseable_front_matter_is_found(self) -> None:
        assert check_decision(decision_text("decision_uuid: [unclosed\n")) == ["FRONT_MATTER"]

    @pytest.mark.parametrize(
        "guidance",
        [
            "# ratified: {member_uuid: <…>, capability: ratify-decision}\n",
            "# Template guidance, never copied into a document\n# cites_decisions: [<…>]\n",
            '#   - {document_kind: decision, document_uuid: <…>, document_title: "<…>"}\n',
        ],
    )
    def test_template_guidance_left_in_the_front_matter_is_found(self, guidance: str) -> None:
        assert check_decision(decision_text(HEADER + guidance)) == ["TEMPLATE_GUIDANCE"]
        assert check_decision(decision_text(IDENTITY + guidance + HEADER[len(IDENTITY) :])) == ["TEMPLATE_GUIDANCE"]

    def test_template_guidance_is_reported_once_per_document(self) -> None:
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        findings = check_document("d.md", located, decision_text(HEADER + "# one\n# two\n"), VOCABULARIES, VERSIONS).findings
        assert [finding.message for finding in findings] == [
            "front matter keeps 2 comment line(s) from its template, first `# one`: drop them"
        ]

    def test_trailing_comments_and_a_body_comment_are_not_template_guidance(self) -> None:
        trailing = HEADER.replace(REPOSITORY_WIDE, REPOSITORY_WIDE + "  # the document's home")
        assert check_decision(decision_text(trailing)) == []
        assert check_decision(decision_text(body="# One header\n" + SECTIONS + "\n```yaml\n# a code comment\n```\n")) == []

    def test_two_h1s_are_found(self) -> None:
        assert check_decision(decision_text(body="# One header\n# Again\n" + SECTIONS)) == ["TITLE_MATCHES_H1"]

    def test_the_title_check_can_be_skipped(self) -> None:
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        text = decision_text(HEADER.replace('"One header"', "Another"))
        assert check_document("d.md", located, text, VOCABULARIES, VERSIONS, check_title=False).findings == []

    def test_missing_or_reordered_sections_are_found(self) -> None:
        assert check_decision(decision_text(body="# One header\n\n## Decision\n\n## Challenge Statement\n")) == ["SECTIONS"]

    def test_a_rationale_without_when_to_revisit_is_found(self) -> None:
        body = "# One header\n" + SECTIONS.replace("**When to revisit:** never.", "")
        assert check_decision(decision_text(body=body)) == ["SECTIONS"]

    def test_a_valid_backlog_item_has_no_findings(self) -> None:
        assert check_backlog(BACKLOG_HEADER) == []

    def test_an_optional_section_comes_after_the_required_ones(self) -> None:
        located = LocatedDocument(kind=BACKLOG, expected_slug="a-check")
        in_order = f"---\n{BACKLOG_HEADER}---\n# T\n\n## What\n\n## Why It Matters\n\n## Context to Resume\n\n## Intended Shape\n"
        out_of_order = f"---\n{BACKLOG_HEADER}---\n# T\n\n## What\n\n## Intended Shape\n\n## Why It Matters\n\n## Context to Resume\n"
        assert check_document("b.md", located, in_order, VOCABULARIES, VERSIONS).findings == []
        assert check_ids(check_document("b.md", located, out_of_order, VOCABULARIES, VERSIONS).findings) == ["SECTIONS"]

    @pytest.mark.parametrize(
        "change, expected",
        [
            (("trigger: on-request\n", "trigger: on-request\ndiscovered_by: a review\n"), ["FIELDS_ALLOWED"]),
            (("categories: [gap]", "categories: [wish]"), ["FIELD_VALUE"]),
            (("backlog_item_status: open", "backlog_item_status: closed"), ["FIELD_VALUE"]),
            (("cites_decisions: [", "related: ["), ["FIELDS_ALLOWED", "FIELDS_ALLOWED"]),
            (("cites_decisions: [", "related_records: ["), ["FIELDS_ALLOWED", "FIELDS_ALLOWED"]),
            (("cites_decisions: [", "cites_guidelines: ["), ["REFERENCE_OBJECT"]),
            (("backlog_item_slug: a-check", "backlog_item_slug: framework.gap.a-check"), ["SLUG_MATCHES_FILE"]),
        ],
    )
    def test_each_backlog_breach_is_found(self, change: tuple[str, str], expected: list[str]) -> None:
        assert check_backlog(BACKLOG_HEADER.replace(*change)) == expected

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("[privacy, vocabulary]", []),
            ("[privacy, privacy]", ["FIELD_VALUE"]),
            ("[Not A Slug]", ["FIELD_VALUE"]),
            ("[]", ["FIELD_VALUE", "EMPTY_OPTIONAL_FIELD"]),
        ],
    )
    def test_a_slugs_field_lists_distinct_slugs(self, value: str, expected: list[str]) -> None:
        ruling = parse_kind(
            {
                "name": "ruling",
                "cited_as": "ruling",
                "document_schema_version": 1,
                "identity_class": "standing",
                "is_record": False,
                "record_reason": "A living standard that is kept current, not an account written at the time.",
                "shape": "living",
                "homes": ["rulings/{slug}.md"],
                "fields": {
                    "ruling_uuid": {"type": "uuid", "required": True},
                    "ruling_slug": {"type": "slug", "required": True},
                    "title": {"type": "text", "required": True},
                    "topic_slugs": {"type": "slugs"},
                },
                "sections": [],
                "signed_by": None,
            }
        )
        text = (
            f"---\nruling_uuid: {fixed_uuid(8, 4)}\nruling_slug: r\ntitle: R\ndocument_schema_version: 1\ntopic_slugs: {value}\n---\n# R\n"
        )
        assert check_ids(check_document("rulings/r.md", LocatedDocument(ruling, "r"), text, VOCABULARIES, VERSIONS).findings) == expected

    def test_a_backlog_item_may_name_the_document_that_found_it(self) -> None:
        found_by = f"discovered_by_document: {{document_kind: decision, document_uuid: {fixed_uuid(1, 4)}, document_title: One header}}\n"
        assert check_backlog(BACKLOG_HEADER.replace("trigger: on-request\n", f"trigger: on-request\n{found_by}")) == []

    def test_a_backlog_item_must_name_what_made_it_or_why_that_is_not_known(self) -> None:
        assert check_backlog(BACKLOG_HEADER.replace(f"written_by: {{member_uuid: {fixed_uuid(3, 4)}}}\n", "")) == ["FIELDS_ALLOWED"]
        not_known = BACKLOG_HEADER.replace(f"{{member_uuid: {fixed_uuid(3, 4)}}}", "{not_known_because: predates-field}")
        assert check_backlog(not_known) == []

    def test_a_standing_must_be_registered(self) -> None:
        def registry(standing: str) -> list[str]:
            text = f"---\nregistry_uuid: {fixed_uuid(3, 4)}\nregistry_slug: terms\ntitle: T\ndocument_schema_version: 2\nstanding: {standing}\n---\n# T\n"  # noqa: E501
            located = LocatedDocument(kind=REGISTRY, expected_slug="terms")
            return check_ids(check_document("r.md", located, text, VOCABULARIES, VERSIONS).findings)

        assert registry("active") == []
        assert registry("live") == ["FIELD_VALUE"]

    @staticmethod
    def guardrail(front_matter_extra: str = "review_pass: checklist\n", body: str = "# T\n\n## Checklist\n\n## Findings\n") -> list[str]:
        text = f"---\nguardrail_uuid: {fixed_uuid(6, 4)}\nguardrail_slug: privacy\ntitle: T\ndocument_schema_version: 3\nstanding: active\n{front_matter_extra}---\n{body}"  # noqa: E501
        located = LocatedDocument(kind=GUARDRAIL, expected_slug="privacy")
        return check_ids(check_document("guardrails/privacy.md", located, text, VOCABULARIES, VERSIONS).findings)

    def test_a_valid_guardrail_has_no_findings(self) -> None:
        assert self.guardrail() == []
        assert self.guardrail("review_pass: blind-reading\nunsigned_changes_only: true\n") == []

    @pytest.mark.parametrize("path", ["/etc/passwd", "../outside.md"])
    def test_a_path_field_holds_only_repository_paths(self, path: str) -> None:
        assert self.guardrail(f"review_pass: checklist\nmechanism: [{path}]\n") == ["FIELD_VALUE"]

    def test_a_guardrail_review_pass_must_be_registered(self) -> None:
        assert self.guardrail("review_pass: glance\n") == ["FIELD_VALUE"]

    def test_unsigned_changes_only_is_true_or_left_out(self) -> None:
        assert self.guardrail("review_pass: checklist\nunsigned_changes_only: false\n") == ["FIELD_VALUE"]

    def test_a_guardrail_needs_a_review_pass_and_its_sections(self) -> None:
        assert self.guardrail("") == ["FIELDS_ALLOWED"]
        assert self.guardrail(body="# T\n\n## Findings\n\n## Checklist\n") == ["SECTIONS"]


class TestRatificationMark:
    def test_a_mark_with_a_grant_has_no_findings(self) -> None:
        grant = f"{{document_kind: grant, document_uuid: {fixed_uuid(71, 4)}, document_title: The maintainer's grant}}"
        covered = "covered_as: {concerns: [vocabulary]}"
        granted = MARK.replace("ratify-decision,", f"ratify-decision, grant: {grant}, {covered},")
        assert check_decision(decision_text(HEADER + granted)) == []

    @pytest.mark.parametrize(
        "covered",
        [
            "",
            ", covered_as: {}",
            ", covered_as: {concerns: vocabulary}",
            ", covered_as: {concerns: [], engine_uuid: not-a-uuid}",
            ", covered_as: {concerns: [], standard_module_uuid: 1}",
            ", covered_as: {concerns: [], package_uuid: " + fixed_uuid(72, 4) + "}",
            ", covered_as: {concerns: [], result_kind: ''}",
            ", covered_as: {concerns: [], scope: repository}",
        ],
    )
    def test_a_mark_with_a_grant_records_what_it_was_covered_as(self, covered: str) -> None:
        grant = f"{{document_kind: grant, document_uuid: {fixed_uuid(71, 4)}, document_title: G}}"
        granted = MARK.replace("ratify-decision,", f"ratify-decision, grant: {grant}{covered},")
        assert check_decision(decision_text(HEADER + granted)) == ["RATIFICATION_MARK"]

    def test_a_mark_without_a_grant_records_no_coverage(self) -> None:
        assert check_decision(decision_text(HEADER + MARK.replace("ratify-decision,", "ratify-decision, covered_as: {concerns: []},"))) == [
            "RATIFICATION_MARK"
        ]

    def test_a_role_mark_is_refused(self) -> None:
        role_mark = "ratified: {by_role: standards-maintainer, date: 2026-11-25, source: pull request 1}\n"
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        result = check_document("d.md", located, decision_text(HEADER + role_mark), VOCABULARIES, VERSIONS)
        assert check_ids(result.findings) == ["RATIFICATION_MARK"]
        assert result.summary is not None and not result.summary.ratified

    @pytest.mark.parametrize("source", ['"docs/plans/a.md"', "decision:2026-11-20-earlier", '"`decision:2026-11-20-earlier`"'])
    def test_a_source_may_name_a_path_or_a_document(self, source: str) -> None:
        assert check_decision(decision_text(HEADER + MARK.replace("https://example.invalid/review/1", source))) == []

    def test_a_stated_approval_keeps_no_quote_and_names_the_migration(self) -> None:
        stated = STATED_MARK.replace("}\n", ', stated_at: 2026-11-26T10:00:00Z, quote: "Ratified."}\n')
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        findings = check_document("d.md", located, decision_text(HEADER + stated), VOCABULARIES, VERSIONS).findings
        assert check_ids(findings) == ["RATIFICATION_MARK"]
        assert "quote is no longer recorded" in findings[0].message and "engine-migrate" in findings[0].message

    def test_a_stated_approval_records_its_time(self) -> None:
        stated = STATED_MARK.replace("}\n", ", stated_at: 2026-11-26T23:30:00Z}\n")
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        result = check_document("d.md", located, decision_text(HEADER + stated), VOCABULARIES, VERSIONS)
        assert result.findings == [] and result.summary is not None and result.summary.ratified
        assert result.summary.sources == ()

    @pytest.mark.parametrize("stated_at", ["2026-11-26T06:00:00-12:00", "2026-11-26T10:00:00+05:30", "2026-11-26T10:00:00-00:01"])
    def test_a_stated_time_with_another_offset_is_not_in_utc(self, stated_at: str) -> None:
        stated = STATED_MARK.replace("}\n", f", stated_at: {stated_at}}}\n")
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        findings = check_document("d.md", located, decision_text(HEADER + stated), VOCABULARIES, VERSIONS).findings
        assert [(finding.check_id, finding.message) for finding in findings] == [
            ("TIME_IN_UTC", "ratified.stated_at is a time in UTC, written with Z (2026-12-04T11:36:00Z)")
        ]

    @pytest.mark.parametrize("stated_at", ["2026-11-26T10:00:00Z", "2026-11-26T10:00:00+00:00", '"2026-11-26T10:00:00Z"'])
    def test_a_stated_time_in_utc_is_accepted_however_written(self, stated_at: str) -> None:
        stated = STATED_MARK.replace("}\n", f", stated_at: {stated_at}}}\n")
        assert check_decision(decision_text(HEADER + stated)) == []

    def test_a_stated_time_falls_on_ratified_on_in_utc(self) -> None:
        stated = STATED_MARK.replace("}\n", ", stated_at: 2026-11-26T19:30:00-12:00}\n")
        assert sorted(check_decision(decision_text(HEADER + stated))) == ["RATIFICATION_MARK", "TIME_IN_UTC"]

    @pytest.mark.parametrize(
        "statement",
        [
            "",
            ', quote: "Ratified."',
            ", stated_at: 2026-11-26T10:00:00",
            ", stated_at: 2026-11-26",
            ", stated_at: 2026-11-27T01:00:00Z",
            ", stated_at: ''",
            ', stated_at: 2026-11-26T10:00:00Z, context: "more"',
        ],
    )
    def test_each_statement_breach_is_found(self, statement: str) -> None:
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        text = decision_text(HEADER + STATED_MARK.replace("}\n", statement + "}\n"))
        assert check_ids(check_document("d.md", located, text, VOCABULARIES, VERSIONS).findings) == ["RATIFICATION_MARK"]

    @pytest.mark.parametrize(
        "change",
        [
            ("ratify-decision, ", "ratify-decision, grant: null, "),
            (fixed_uuid(70, 4), fixed_uuid(70, 7)),
            ("ratify-decision", "Ratify Decision"),
            ("ratify-decision", "ratify-ruling"),
            (
                "ratify-decision,",
                f"ratify-decision, grant: {{document_kind: member, document_uuid: {fixed_uuid(71, 4)}, document_title: X}},",
            ),
            ("ratified_on: 2026-11-26", "ratified_on: soon"),
            ("source: https://example.invalid/review/1", "source: ''"),
            ("source: https://example.invalid/review/1", "source: in session"),
            (", source: https://example.invalid/review/1", ""),
            ("source: https://example.invalid/review/1", "source: https://host.invalid/code/session_01JAAAAAAAAAAAAAAAAAAAAAAA"),
            ("source: https://example.invalid/review/1", "source: https://host.invalid/sessions/42"),
            ("source: https://example.invalid/review/1", "source: https://host.invalid/review?session_id=42"),
            (
                "source: https://example.invalid/review/1",
                "source: https://example.invalid/review/1, stated_at: 2026-11-26T10:00:00Z",
            ),
        ],
    )
    def test_each_breach_is_found(self, change: tuple[str, str]) -> None:
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        result = check_document("d.md", located, decision_text(HEADER + MARK.replace(*change)), VOCABULARIES, VERSIONS)
        assert check_ids(result.findings) == ["RATIFICATION_MARK"]
        assert result.summary is not None and not result.summary.ratified


class TestReferences:
    REFERENCE = f"{{document_kind: decision, document_uuid: {fixed_uuid(5, 4)}, document_title: An earlier ruling}}"

    def test_reference_objects_have_no_findings(self) -> None:
        references = (
            f"cites_decisions:\n  - {self.REFERENCE}\n"
            f'  - {{document_kind: decision, document_uuid: {fixed_uuid(7, 4)}, document_title: "Another: ruling", '
            "section: Consequences}\n"
            f"  - {{document_kind: decision, document_uuid: {fixed_uuid(8, 4)}, document_title: X, part: the pins stay unchanged}}\n"
            f"cites_backlog_items:\n"
            f"  - {{document_kind: backlog_item, document_uuid: {fixed_uuid(9, 4)}, document_title: Y, "
            f"workspace_uuid: {fixed_uuid(10, 4)}}}\n"
        )
        assert check_decision(decision_text(HEADER + references)) == []

    @pytest.mark.parametrize(
        "cites_decisions",
        [
            f"cites_decisions: {REFERENCE}",
            "cites_decisions: [decision:2026-11-25-a]",
            "cites_decisions: [{document_kind: decision, document_title: T}]",
            f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(5, 4)}}}]",
            f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(5, 4)}, document_title: T, note: x}}]",
            f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(5, 4)}, document_title: ''}}]",
            f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(5, 4)}, document_title: T, section: ''}}]",
            f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(5, 4)}, document_title: T, section: A, part: B}}]",
            f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(5, 4)}, document_title: T, workspace_uuid: x}}]",
            f"cites_decisions: [{{document_kind: ruling, document_uuid: {fixed_uuid(5, 4)}, document_title: T}}]",
            f"cites_decisions: [{{document_kind: backlog, document_uuid: {fixed_uuid(5, 4)}, document_title: T}}]",
            f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(5, 7)}, document_title: T}}]",
            f"cites_decisions: [{{document_kind: decision, document_uuid: {fixed_uuid(0xABCDEF, 4).upper()}, document_title: T}}]",
        ],
    )
    def test_each_malformed_reference_is_found(self, cites_decisions: str) -> None:
        assert check_decision(decision_text(HEADER + cites_decisions + "\n")) == ["REFERENCE_OBJECT"]

    def test_a_backlog_item_is_cited_with_no_version(self) -> None:
        cited = f"cites_backlog_items:\n  - {{document_kind: backlog_item, document_uuid: {fixed_uuid(9, 4)}, document_title: Y"
        assert check_decision(decision_text(HEADER + cited + ", version: v1}\n")) == ["REFERENCE_OBJECT"]
        assert check_decision(decision_text(HEADER + cited + "}\n")) == []

    def test_an_empty_reference_list_is_malformed_and_left_out(self) -> None:
        assert check_decision(decision_text(HEADER + "cites_decisions: []\n")) == ["REFERENCE_OBJECT", "EMPTY_OPTIONAL_FIELD"]

    def test_a_revision_names_the_part_it_changes(self) -> None:
        assert check_decision(decision_text(HEADER + f"revises: [{self.REFERENCE}]\n")) == ["REFERENCE_OBJECT"]
        revision = self.REFERENCE.replace("}", ", section: Decision}")
        assert check_decision(decision_text(HEADER + f"revises: [{revision}]\n")) == []

    def test_each_bad_entry_is_reported_by_position(self) -> None:
        located = LocatedDocument(kind=DECISION, expected_slug=DECISION_SLUG)
        text = decision_text(HEADER + f"cites_decisions:\n  - {self.REFERENCE}\n  - {{document_kind: decision}}\n")
        findings = check_document("d.md", located, text, VOCABULARIES, VERSIONS).findings
        assert [finding.message.split(":")[0] for finding in findings] == ["cites_decisions entry 2"]

    def test_a_kind_without_reference_fields_refuses_them(self) -> None:
        text = (
            f"---\nregistry_uuid: {fixed_uuid(3, 4)}\nregistry_slug: terms\ntitle: T\ndocument_schema_version: 2\nstanding: active\n"
            f"cites_decisions: [{self.REFERENCE}]\n---\n# T\n"
        )
        located = LocatedDocument(kind=REGISTRY, expected_slug="terms")
        assert check_ids(check_document("r.md", located, text, VOCABULARIES, VERSIONS).findings) == ["FIELDS_ALLOWED"]

    def test_a_field_named_for_one_kind_holds_the_bare_value(self) -> None:
        prefixed = HEADER.replace(f"decision_slug: {DECISION_SLUG}", f"decision_slug: decision:{DECISION_SLUG}")
        assert check_decision(decision_text(prefixed)) == ["SLUG_MATCHES_FILE", "BARE_VALUE"]

    def test_the_summary_keeps_each_relationship(self) -> None:
        revision = self.REFERENCE.replace("}", ", section: Decision}")
        text = decision_text(HEADER + f"supersedes: [{self.REFERENCE}]\nrevises: [{revision}]\n")
        summary = check_document("d.md", LocatedDocument(DECISION, DECISION_SLUG), text, VOCABULARIES, VERSIONS).summary
        assert summary is not None
        assert summary.relationships.supersedes == (fixed_uuid(5, 4),) and summary.relationships.revises == (fixed_uuid(5, 4),)
        assert summary.decided_on == datetime.date(2026, 11, 25) and "Rationale" in summary.headings


def summary(path: str, number: int, **changes: Any) -> DocumentSummary:
    values: dict[str, Any] = {
        "kind_name": "decision",
        "cited_as": "decision",
        "slug": path,
        "document_uuid": fixed_uuid(number, 4),
        "title": path,
    }
    values.update(changes)
    return DocumentSummary(path=path, **values)


def reference(number: int, title: str, kind: str = "decision", **changes: Any) -> DocumentReference:
    return DocumentReference(
        field=f"cites_{kind}s", document_kind=kind, document_uuid=fixed_uuid(number, 4), document_title=title, **changes
    )


class TestAcrossDocuments:
    def test_a_shared_uuid_is_found_once(self) -> None:
        findings = check_unique_uuids([summary("a", 1), summary("b", 1), summary("c", 2)], [])
        assert check_ids(findings) == ["UUID_UNIQUE"]

    def test_a_uuid_the_pinned_kernel_holds_is_found(self) -> None:
        assert check_ids(check_unique_uuids([summary("a", 1)], [summary("kernel", 1)])) == ["UUID_UNIQUE"]
        assert check_unique_uuids([summary("a", 1)], [summary("kernel", 2)]) == []

    def test_a_slug_names_one_document_of_its_kind(self) -> None:
        documents = [summary("a", 1, slug="same"), summary("b", 2, slug="same"), summary("c", 3, cited_as="backlog", slug="same")]
        assert [finding.message.split(" ")[0] for finding in check_unique_slugs(documents)] == ["decision:same"]
        assert check_unique_slugs([summary("a", 1), summary("b", 2)]) == []

    def test_references_resolve_name_the_kind_and_title_and_any_section(self) -> None:
        cited = summary("cited", 1, title="Cited", headings=frozenset({"Decision"}))
        citing = summary(
            "citing",
            2,
            references=(
                reference(1, "Cited"),
                reference(1, "Cited", section="Decision"),
                reference(1, "Cited", kind="backlog_item"),
                reference(1, "Former title"),
                reference(1, "Cited", section="Missing"),
                reference(9, "Nowhere"),
                reference(8, "In another workspace", workspace_uuid=fixed_uuid(50, 4)),
            ),
        )
        findings = check_references([citing], documents_by_uuid([cited, citing], []))
        assert check_ids(findings) == ["REFERENCE_OBJECT", "REFERENCE_TITLE", "SECTION_RESOLVES", "REFERENCE_RESOLVES"]

    def test_a_reference_resolves_in_the_pinned_kernel(self) -> None:
        citing = summary("citing", 2, references=(reference(1, "Kernel ruling"),))
        assert check_references([citing], documents_by_uuid([citing], [summary("kernel", 1, title="Kernel ruling")])) == []

    def test_an_index_lists_exactly_its_documents(self) -> None:
        index = IndexRegistry("decisions/registry.md", [("decision", "a"), ("decision", "a"), ("decision", "gone"), ("backlog", "b")])
        messages = [finding.message for finding in check_index_registry(index, "decision", "decision", {"a", "new"})]
        assert messages == ["listed more than once: a", "not listed: decision:new", "listed but absent: decision:gone"]

    def test_a_complete_index_has_no_findings(self) -> None:
        assert check_index_registry(IndexRegistry("r.md", [("decision", "a")]), "decision", "decision", {"a"}) == []


class TestEngineIdentity:
    def identity(self, **changes: Any) -> dict[str, Any]:
        identity: dict[str, Any] = {
            "engine_uuid": fixed_uuid(9, 4),
            "engine_slug": "bookkeeping",
            "engine_name": "Bookkeeping",
            "engine_purpose": "Words for readers.",
            "engine_version": "0.1.0",
            "produced_result_kinds": [],
        }
        identity.update(changes)
        return identity

    def test_a_valid_identity_has_no_findings(self) -> None:
        assert check_engine_identity("engine.yaml", self.identity()) == []

    @pytest.mark.parametrize(
        "changes",
        [
            {"engine_uuid": fixed_uuid(9, 7)},
            {"engine_slug": "Bookkeeping Engine"},
            {"engine_name": ""},
            {"engine_version": 1},
            {"produced_result_kinds": None},
            {"ratifier_roles": ["standards-maintainer"]},
            {"engine_id": "x"},
        ],
    )
    def test_each_breach_is_found(self, changes: dict[str, Any]) -> None:
        assert check_engine_identity("engine.yaml", self.identity(**changes)) != []

    def test_a_non_mapping_is_found(self) -> None:
        assert len(check_engine_identity("engine.yaml", ["x"])) == 1


class TestConfig:
    def test_defaults_every_check_to_blocking(self) -> None:
        config = config_from_mapping({"checks": {"SECTIONS": "warning"}}, KINDS)
        assert config.severities["SECTIONS"] == "warning"
        assert config.severities["UUID_FORM"] == "blocking"
        assert config.forbidden_term_exempt_files == (".engine-lint.yaml",)
        assert config.pending_citations == frozenset()

    def test_pending_citations_are_read_as_kind_and_slug(self) -> None:
        config = config_from_mapping({"pending_citations": ["registry:capabilities"]}, KINDS)
        assert config.pending_citations == frozenset({("registry", "capabilities")})

    @pytest.mark.parametrize(
        "raw",
        [
            ["not", "a", "mapping"],
            {"unknown_key": 1},
            {"checks": {"NOT_A_CHECK": "blocking"}},
            {"checks": {"SECTIONS": "loud"}},
            {"index_registries": {"decisions/registry.md": "decision"}},
            {"forbidden_terms": [{"term": "x"}]},
            {"governed_dirs": "decisions"},
            {"engine_identity_file": ""},
            {"pending_citations": ["capabilities"]},
            {"prose_citation_exempt_dirs": "docs"},
        ],
    )
    def test_malformed_configuration_is_refused(self, raw: Any) -> None:
        with pytest.raises(MalformedDocument):
            config_from_mapping(raw, KINDS)

    def test_a_missing_configuration_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(MalformedDocument):
            read_config(tmp_path, KINDS)


class TestContentOutsideKinds:
    def ids(self, root: Path) -> list[tuple[str, str]]:
        return [(finding.check_id, finding.path) for finding in lint(root) if finding.check_id == "CONTENT_OUTSIDE_KINDS"]

    def write(self, root: Path, relative: str) -> None:
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text("# A page\n", encoding="utf-8")

    def test_a_free_form_page_is_flagged_wherever_it_is(self, engine_repository: Path) -> None:
        self.write(engine_repository, "docs/guide.md")
        self.write(engine_repository, "notes.md")
        assert self.ids(engine_repository) == [("CONTENT_OUTSIDE_KINDS", "docs/guide.md"), ("CONTENT_OUTSIDE_KINDS", "notes.md")]

    @pytest.mark.parametrize(
        "relative",
        ["docs/README.md", "templates/documents/note.template.md", ".github/pull_request_template.md", "CLAUDE.md", "data/notes.txt"],
    )
    def test_what_is_not_content(self, engine_repository: Path, relative: str) -> None:
        self.write(engine_repository, relative)
        assert self.ids(engine_repository) == []

    def test_a_module_s_files_are_its_own(self, engine_repository: Path) -> None:
        self.write(engine_repository, "modules/layers/standard.md")
        (engine_repository / "modules/layers/module.yaml").write_text("module_slug: layers\n", encoding="utf-8")
        assert self.ids(engine_repository) == []

    def test_an_exempt_path(self, engine_repository: Path) -> None:
        self.write(engine_repository, "docs/guide.md")
        self.write(engine_repository, "fixtures/case/description.md")
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(config.read_text() + 'content_exempt_paths: ["docs/guide.md", "fixtures"]\n', encoding="utf-8")
        assert self.ids(engine_repository) == []

    def test_an_exempt_directory_is_not_a_prefix_match(self, engine_repository: Path) -> None:
        self.write(engine_repository, "fixtures-old/case.md")
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(config.read_text() + 'content_exempt_paths: ["fixtures"]\n', encoding="utf-8")
        assert self.ids(engine_repository) == [("CONTENT_OUTSIDE_KINDS", "fixtures-old/case.md")]


class TestRepository:
    def test_a_generated_engine_lints_clean(self, engine_repository: Path) -> None:
        assert lint(engine_repository) == []

    def test_the_kernel_lints_clean(self) -> None:
        # Kernel marks from grants_required_from_on without a grant are reported until the group's root grant is merged
        # in its workspace (decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant § Consequences).
        # A branch's own Changes are drafts until the maintainer signs them, which happens on the branch before it merges;
        # a citation of a version one of them makes is pending until it merges and `number-citations` writes its number.
        # An attestation is pending, as a Change is, until its member signs it.
        kernel_root = Path(__file__).resolve().parents[1]
        transient = {"GRANT_MISSING", "CHANGE_UNSIGNED", "CITATION_PENDING", "ATTESTATION_UNSIGNED"}
        assert [finding for finding in lint(kernel_root) if finding.check_id not in transient] == []

    def test_our_own_files_are_cited_by_path_never_by_web_url(self, engine_repository: Path) -> None:
        """OWN_FILE_BY_PATH (decision:2026-12-28-our-own-files-are-cited-by-repository-and-path), over documents and every
        other scanned file, the engine repository templates included where they are scanned."""
        host = "https://github.com/standards-driven-ai/"
        cited = engine_repository / "guidelines" / "own-file.md"
        cited.write_text(f"See {host}convergence-engine-kernel/blob/main/registries/terms.md.\n")
        template = engine_repository / "notes.toml"
        template.write_text(
            f'source = "https://raw.githubusercontent.com/{host.removeprefix("https://github.com/")}software-design-convergence-engine/main/x"\n'
        )
        tree = engine_repository / "pyproject-extra.yaml"
        tree.write_text(f"standards: {host}convergence-engine-standards/tree/main/standard-modules\n")
        found = [(finding.check_id, finding.path) for finding in lint(engine_repository) if finding.check_id == "OWN_FILE_BY_PATH"]
        assert found == [
            ("OWN_FILE_BY_PATH", "guidelines/own-file.md:1"),
            ("OWN_FILE_BY_PATH", "notes.toml:1"),
            ("OWN_FILE_BY_PATH", "pyproject-extra.yaml:1"),
        ]

    def test_a_repository_url_another_host_or_a_path_is_not_a_web_citation_of_our_own_file(self, engine_repository: Path) -> None:
        host = "https://github.com/standards-driven-ai/"
        (engine_repository / "notes.toml").write_text(
            f'kernel = "git+{host}convergence-engine-kernel"\n'
            f'guide = "{host}.github/blob/main/CONTRIBUTING.md"\n'
            'other = "https://github.com/astral-sh/uv/blob/main/README.md"\n'
            'cited = "`convergence-engine-kernel` `registries/terms.md`"\n'
        )
        assert [finding for finding in lint(engine_repository) if finding.check_id == "OWN_FILE_BY_PATH"] == []

    def test_the_code_host_is_read_from_the_lint_configuration(self, engine_repository: Path) -> None:
        """`code_host` names the host whose file links OWN_FILE_BY_PATH refuses; GitHub when unset, and set to it the same."""
        cited = engine_repository / "guidelines" / "own-file.md"
        host = "https://github.com/standards-driven-ai/"
        cited.write_text(f"See {host}convergence-engine-kernel/blob/main/registries/terms.md.\n")
        unset = [finding.path for finding in lint(engine_repository) if finding.check_id == "OWN_FILE_BY_PATH"]
        configuration = engine_repository / ".engine-lint.yaml"
        configuration.write_text(configuration.read_text() + "code_host: github.com\n")
        assert unset == [finding.path for finding in lint(engine_repository) if finding.check_id == "OWN_FILE_BY_PATH"]
        assert unset == ["guidelines/own-file.md:1"]

    def test_an_untested_code_host_stops_lint_explaining_what_is_untested(self, engine_repository: Path) -> None:
        configuration = engine_repository / ".engine-lint.yaml"
        configuration.write_text(configuration.read_text() + "code_host: git.example.invalid\n")
        with pytest.raises(MalformedDocument) as refused:
            lint(engine_repository)
        message = str(refused.value)
        assert "untested" in message and "https://git.example.invalid/standards-driven-ai/{repository}/blob|tree|raw/" in message
        assert "set `code_host_untested_acknowledged: git.example.invalid` in .engine-lint.yaml" in message
        assert "This is a default: `code_host_untested_acknowledged` in `.engine-lint.yaml` changes it." in message

    def test_an_acknowledged_code_host_is_linted_with_its_views(self, engine_repository: Path) -> None:
        configuration = engine_repository / ".engine-lint.yaml"
        configuration.write_text(
            configuration.read_text() + "code_host: git.example.invalid\ncode_host_untested_acknowledged: git.example.invalid\n"
        )
        cited = engine_repository / "guidelines" / "own-file.md"
        cited.write_text("See https://git.example.invalid/standards-driven-ai/convergence-engine-kernel/blob/main/registries/terms.md.\n")
        assert [finding.path for finding in lint(engine_repository) if finding.check_id == "OWN_FILE_BY_PATH"] == [
            "guidelines/own-file.md:1"
        ]

    @pytest.mark.parametrize(
        ("settings", "expected"),
        [
            ("code_host: Git.Example\n", "code_host is a lowercase host name"),
            ("code_host: localhost\n", "code_host is a lowercase host name"),
            ("code_host: git.example.invalid\ncode_host_untested_acknowledged: other.example.invalid\n", "untested"),
            ("code_host_untested_acknowledged: git.example.invalid\n", "which code_host does not"),
        ],
    )
    def test_a_malformed_or_unmatched_code_host_is_refused(self, engine_repository: Path, settings: str, expected: str) -> None:
        configuration = engine_repository / ".engine-lint.yaml"
        configuration.write_text(configuration.read_text() + settings)
        with pytest.raises(MalformedDocument, match=expected):
            lint(engine_repository)

    @pytest.mark.parametrize(
        ("link", "refused"),
        [
            ("https://git.example.invalid/standards-driven-ai/convergence-engine-kernel/blob/main/x.md", True),
            ("https://git.example.invalid/standards-driven-ai/software-design-convergence-engine/tree/main/guidelines", True),
            ("https://git.example.invalid/raw/standards-driven-ai/convergence-engine-kernel/main/x.md", True),
            ("https://raw.git.example.invalid/standards-driven-ai/convergence-engine-kernel/main/x.md", True),
            ("https://git.example.invalid/standards-driven-ai/convergence-engine-kernel", False),
            ("https://git.example.invalid/someone-else/convergence-engine-kernel/blob/main/x.md", False),
            ("https://github.com/standards-driven-ai/" + "convergence-engine-kernel/blob/main/x.md", False),
        ],
    )
    def test_another_host_is_read_with_github_enterprise_servers_forms(self, link: str, refused: bool) -> None:
        found = text_checks.check_own_files_cited_by_path("a.md", f"{link}\n", "git.example.invalid")
        assert bool(found) is refused

    def test_the_check_follows_the_host_it_is_given(self) -> None:
        """Another host's views are refused once it is the code host, and GitHub's are then not this check's concern."""
        github = "https://github.com/standards-driven-ai/" + "convergence-engine-kernel/blob/main/x.md"
        other = "https://git.example.invalid/standards-driven-ai/convergence-engine-kernel/blob/main/x.md"
        text = f"{github}\n{other}\n"
        assert [finding.path for finding in text_checks.check_own_files_cited_by_path("a.md", text)] == ["a.md:1"]
        assert [finding.path for finding in text_checks.check_own_files_cited_by_path("a.md", text, "git.example.invalid")] == ["a.md:2"]

    def test_a_marks_source_must_resolve(self, engine_repository: Path, document_minter: Callable[[], str]) -> None:
        path = create_decision(engine_repository, datetime.date(2026, 11, 25), "r", "R", ["vocabulary"], document_minter)
        unresolved = MARK.replace("https://example.invalid/review/1", "decision:2026-11-20-missing")
        path.write_text(path.read_text().replace("concerns: [vocabulary]\n", "concerns: [vocabulary]\n" + unresolved))
        assert check_ids(lint(engine_repository)) == ["REF_RESOLVES"]
        path.write_text(path.read_text().replace("decision:2026-11-20-missing", "docs/missing.md"))
        assert check_ids(lint(engine_repository)) == ["REF_RESOLVES"]

    def test_findings_from_several_files_are_combined_and_sorted(self, engine_repository: Path) -> None:
        (engine_repository / "decisions/2026/11").mkdir(parents=True)
        (engine_repository / "decisions/2026/11/2026-11-25-stray.md").write_text(decision_text())
        (engine_repository / "decisions" / "2026-11-25-left-outside.md").write_text(decision_text())
        (engine_repository / "decisions" / "nested").mkdir()
        (engine_repository / "decisions" / "nested" / "x.md").write_text("x")
        (engine_repository / "engine.yaml").unlink()
        findings = lint(engine_repository)
        assert sorted({finding.check_id for finding in findings}) == [
            "ENGINE_IDENTITY",
            "MONTH_FOLDER",
            "REGISTRY_SYNC",
            "SLUG_MATCHES_FILE",
            "UNRECOGNIZED_DOCUMENT",
        ]
        assert findings == sorted(findings, key=lambda finding: (finding.path, finding.check_id, finding.message))

    def test_an_engine_may_reference_a_kernel_document_by_uuid(self, engine_repository: Path) -> None:
        kernel_root = Path(__file__).resolve().parents[1]
        cited = kernel_root / "decisions/2026/11/2026-11-25-discipline-module-and-engine.md"
        cited_uuid = cited.read_text().splitlines()[1].split(": ")[1]
        own = HEADER.replace(fixed_uuid(1, 4), fixed_uuid(77, 4))
        reference_line = f"cites_decisions: [{{document_kind: decision, document_uuid: {cited_uuid}, document_title: TITLE}}]\n"
        registry = engine_repository / "decisions" / "registry.md"
        registry.write_text(registry.read_text() + f"| `decision:{DECISION_SLUG}` | One header |\n")
        path = engine_repository / "decisions/2026/11" / f"{DECISION_SLUG}.md"
        path.parent.mkdir(parents=True)
        path.write_text(decision_text(own + reference_line.replace("TITLE", '"Discipline, standard module and engine"')))
        assert lint(engine_repository) == []
        path.write_text(decision_text(own + reference_line.replace("TITLE", "Discipline")))
        assert check_ids(lint(engine_repository)) == ["REFERENCE_TITLE"]

    def test_claude_code_files_are_never_held_to_document_rules(self, engine_repository: Path) -> None:
        for relative in ("decisions/CLAUDE.md", "backlog/CLAUDE.local.md", "registries/.claude/agents/reviewer.md"):
            path = engine_repository / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("---\nname: reviewer\ndescription: a Claude Code file\n---\n\nNo document header.\n")
        assert lint(engine_repository) == []

    def test_a_check_set_to_off_reports_nothing(self, engine_repository: Path) -> None:
        (engine_repository / "engine.yaml").unlink()
        config_path = engine_repository / ".engine-lint.yaml"
        config_path.write_text(config_path.read_text().replace("checks:\n", 'checks:\n  ENGINE_IDENTITY: "off"\n'))
        assert lint(engine_repository) == []

    def test_cli_exit_codes(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert lint_main([str(engine_repository)]) == 0
        config_path = engine_repository / ".engine-lint.yaml"
        config_path.write_text(config_path.read_text().replace("checks:\n", "checks:\n  ENGINE_IDENTITY: warning\n"))
        (engine_repository / "engine.yaml").unlink()
        assert lint_main([str(engine_repository)]) == 0
        assert lint_main([str(engine_repository), "--strict"]) == 1
        config_path.unlink()
        assert lint_main([str(engine_repository)]) == 2
        assert "WARN ENGINE_IDENTITY" in capsys.readouterr().out


class TestTheDatePartOfATime:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (datetime.date(2026, 12, 8), datetime.date(2026, 12, 8)),
            ("2026-12-08T23:30:00Z", datetime.date(2026, 12, 8)),
            (datetime.datetime(2026, 12, 8, 23, 30, tzinfo=datetime.timezone(datetime.timedelta(hours=-5))), datetime.date(2026, 12, 9)),
            ("2026-12-08T23:30:00", None),
            ("soon", None),
            (7, None),
        ],
    )
    def test_a_slug_date_reads_the_utc_date_of_a_moment(self, value: object, expected: datetime.date | None) -> None:
        assert date_part(value) == expected
