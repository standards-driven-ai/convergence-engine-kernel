"""A document leaves out every top-level header field that holds nothing; leaving it out states "none"."""

import datetime
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import LocatedDocument, kernel_kinds, referenceable_uuid_versions
from convergence_engine_kernel.documents.create import create_decision
from convergence_engine_kernel.empty_fields import EmptyField, empty_field_names, empty_fields, header_without_empty_fields, holds_nothing
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.lint.checks import Vocabularies, check_document
from convergence_engine_kernel.lint.config import config_from_mapping


def document(*header_lines: str) -> str:
    return "---\n" + "".join(f"{line}\n" for line in header_lines) + "---\n\n# Title\n\nbody: []\n"


class TestHoldsNothing:
    @pytest.mark.parametrize("value", [None, [], {}, "", "   "])
    def test_each_empty_form_holds_nothing(self, value: object) -> None:
        assert holds_nothing(value)

    @pytest.mark.parametrize("value", [False, 0, "x", [None], {"a": None}, 0.0])
    def test_false_zero_and_any_content_are_values(self, value: object) -> None:
        assert not holds_nothing(value)

    def test_names_are_listed_in_order(self) -> None:
        assert empty_field_names({"a": [], "b": 1, "c": None}) == ["a", "c"]


class TestEmptyFields:
    def test_every_empty_form_is_found_with_its_line(self) -> None:
        text = document("item_uuid: u", "a: []", "b: {}", 'c: ""', "d: null", "e: ~", "f:", "g: false", "h: 0", "i: [x]")
        assert empty_fields(text) == [EmptyField(name, line) for name, line in zip("abcdef", range(3, 9), strict=True)]

    def test_a_block_list_or_mapping_with_entries_holds_something(self) -> None:
        text = document("item_uuid: u", "a:", "  - x", "b:", "  key: null", "c: []  # none yet")
        assert [field.name for field in empty_fields(text)] == ["c"]

    def test_a_text_with_no_header_or_an_unparsable_one_has_none(self) -> None:
        assert empty_fields("# Just text\n") == []
        assert empty_fields("---\na: [\n---\n") == []

    def test_the_body_is_never_read(self) -> None:
        assert empty_fields(document("item_uuid: u")) == []


class TestHeaderWithoutEmptyFields:
    def test_each_empty_field_and_its_indented_lines_are_left_out(self) -> None:
        text = document("item_uuid: u", "a: []", "b:", "  # guidance under b", "c: [x]", "d: null  # comment")
        assert header_without_empty_fields(text) == document("item_uuid: u", "c: [x]")

    def test_a_document_with_nothing_empty_is_returned_unchanged(self) -> None:
        text = document("item_uuid: u", "a: [x]", "b: false")
        assert header_without_empty_fields(text) is text

    def test_a_required_field_holding_nothing_is_refused(self) -> None:
        with pytest.raises(MalformedDocument, match="b"):
            header_without_empty_fields(document("item_uuid: u", "a: []", "b: []"), required=("b",))
        assert header_without_empty_fields(document("item_uuid: u", "a: []"), required=("b",)) == document("item_uuid: u")

    def test_it_is_idempotent(self) -> None:
        once = header_without_empty_fields(document("item_uuid: u", "a: []", "b: x"))
        assert header_without_empty_fields(once) == once


BACKLOG_HEADER = (
    "backlog_item_uuid: 00000000-0000-4000-8000-000000000001",
    "backlog_item_slug: an-item",
    'title: "An item"',
    "document_schema_version: 3",
    "scope: {scope_kind: repository-wide}",
    "backlog_item_status: open",
    "categories: [gap]",
    "discovered_on: 2026-12-07",
    "written_by: {not_known_because: predates-field}",
    'trigger: "When it is needed"',
    "concerns: [vocabulary]",
)


def lint_ids(*extra: str, replace: dict[str, str] | None = None) -> list[str]:
    header = [replace.get(line.split(":")[0], line) if replace else line for line in BACKLOG_HEADER]
    text = "---\n" + "".join(f"{line}\n" for line in (*header, *extra)) + "---\n\n# An item\n\n## Context\n\nText.\n"
    kinds = kernel_kinds()
    located = LocatedDocument(kind=kinds["backlog_item"], expected_slug="an-item")
    result = check_document("backlog/an-item.md", located, text, Vocabularies({}), referenceable_uuid_versions(kinds))
    wanted = [finding for finding in result.findings if finding.check_id in ("EMPTY_OPTIONAL_FIELD", "FIELDS_ALLOWED")]
    return [finding.check_id for finding in wanted if finding.check_id != "FIELDS_ALLOWED" or "missing" in finding.message]


class TestEmptyOptionalFieldCheck:
    @pytest.mark.parametrize("value", ["[]", "{}", '""', "null", "~", ""])
    def test_each_empty_form_of_an_optional_field_is_refused(self, value: str) -> None:
        assert lint_ids(f"discovered_by_document: {value}".rstrip()) == ["EMPTY_OPTIONAL_FIELD"]

    def test_an_optional_field_holding_a_value_passes(self) -> None:
        found_by = (
            'discovered_by_document: {document_kind: decision, document_uuid: 00000000-0000-4000-8000-000000000002, document_title: "A"}'
        )
        assert lint_ids(found_by) == []

    def test_a_required_field_holding_nothing_is_reported_as_missing_not_as_empty(self) -> None:
        assert lint_ids(replace={"categories": "categories: []"}) == ["FIELDS_ALLOWED"]

    def test_the_check_is_blocking_by_default(self) -> None:
        assert config_from_mapping({}, kernel_kinds()).severities["EMPTY_OPTIONAL_FIELD"] == "blocking"


class TestWriters:
    def test_a_document_made_with_no_values_for_its_optional_fields_has_no_key_for_them(self, engine_repository: Path) -> None:
        path = create_decision(engine_repository, datetime.date(2026, 12, 19), "a-ruling", "A ruling", ["vocabulary"])
        text = path.read_text(encoding="utf-8")
        assert empty_fields(text) == [] and "cites_" not in text and "revises" not in text
