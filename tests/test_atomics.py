"""Identity, front matter and Markdown structure."""

import datetime

import pytest

from convergence_engine_kernel.document_kinds import ENGINE_UUID_VERSION, kernel_kinds
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter, yaml_quoted
from convergence_engine_kernel.identity import MINTER_OF_CLASS, IdentityClass, mint_standing_uuid, mint_time_ordered_uuid, uuid_version
from convergence_engine_kernel.markdown import demote_headings, headings, section_text, table_references, table_values, text_after_title
from tests.conftest import fixed_uuid


class TestIdentity:
    def test_standing_uuids_are_version_4_and_distinct(self) -> None:
        first, second = mint_standing_uuid(), mint_standing_uuid()
        assert uuid_version(first) == 4
        assert first != second

    def test_time_ordered_uuids_are_version_7_and_sort_by_creation(self) -> None:
        first, second = mint_time_ordered_uuid(), mint_time_ordered_uuid()
        assert uuid_version(first) == 7
        assert first < second

    @pytest.mark.parametrize("identity_class, version", [(IdentityClass.STANDING, 4), (IdentityClass.TIME_ORDERED, 7)])
    def test_each_class_mints_its_version(self, identity_class: IdentityClass, version: int) -> None:
        assert uuid_version(MINTER_OF_CLASS[identity_class]()) == version

    @pytest.mark.parametrize("kind_name", ["decision", "backlog_item", "registry"])
    def test_every_kernel_kind_is_a_standing_document(self, kind_name: str) -> None:
        kind = kernel_kinds()[kind_name]
        assert kind.identity_class is IdentityClass.STANDING
        assert kind.uuid_version == 4

    def test_engines_are_standing(self) -> None:
        assert ENGINE_UUID_VERSION == 4

    @pytest.mark.parametrize("value", [None, 7, "", "not-a-uuid", fixed_uuid(0xABCDEF, 7).upper(), "{" + fixed_uuid(5, 7) + "}"])
    def test_non_canonical_values_have_no_version(self, value: object) -> None:
        assert uuid_version(value) is None

    def test_a_uuid_with_a_non_rfc_variant_has_no_version(self) -> None:
        valid = fixed_uuid(5, 7)
        assert uuid_version(valid[:19] + "0" + valid[20:]) is None


class TestFrontMatter:
    def test_splits_front_matter_from_body(self) -> None:
        split = split_front_matter("---\na: 1\n---\n# Title\n")
        assert split.front_matter_text == "a: 1\n"
        assert split.body == "# Title\n"

    @pytest.mark.parametrize("text", ["# No front matter\n", "---\na: 1\nnever closed\n", ""])
    def test_without_a_closed_block_there_is_no_front_matter(self, text: str) -> None:
        assert split_front_matter(text).front_matter_text is None

    def test_parse_keeps_key_order_and_dates(self) -> None:
        parsed = parse_front_matter("b: 1\na: 2026-11-25\n")
        assert list(parsed.fields or {}) == ["b", "a"]
        assert (parsed.fields or {})["a"] == datetime.date(2026, 11, 25)

    @pytest.mark.parametrize("text, error", [("- a list\n", "not a mapping"), ("a: [unclosed\n", "")])
    def test_parse_reports_what_is_wrong(self, text: str, error: str) -> None:
        parsed = parse_front_matter(text)
        assert parsed.fields is None
        assert parsed.error is not None and error in parsed.error

    def test_yaml_quoted_survives_quotes_and_colons(self) -> None:
        title = 'A "quoted": title'
        assert (parse_front_matter(f"title: {yaml_quoted(title)}\n").fields or {})["title"] == title


class TestMarkdown:
    BODY = (
        "# One\n\n```\n# not a heading\n| `decision:fenced` | x |\n```\n\n## Two\n\n"
        "| Decision | Title |\n| --- | --- |\n| `decision:a-b` | A |\n| plain | B |\n"
    )

    def test_headings_skip_fenced_code(self) -> None:
        assert headings(self.BODY, 1) == ["One"]
        assert headings(self.BODY, 2) == ["Two"]

    def test_table_references_read_only_backticked_kind_slugs_outside_fences(self) -> None:
        assert table_references(self.BODY) == [("decision", "a-b")]

    def test_table_values_read_backticked_first_cells(self) -> None:
        assert table_values("| Value | Meaning |\n| --- | --- |\n| `draft` | x |\n| `active` | y |\n| none | z |\n") == ["draft", "active"]


class TestSections:
    BODY = (
        "# Title\n\nQuestion?\n\n## Checklist\n\n- one\n\n```\n## not a heading\n```\n\n"
        "### Detail\n\ntext\n\n## Findings\n\nPer contract.\n"
    )

    def test_section_text_runs_to_the_next_heading_of_its_level(self) -> None:
        assert section_text(self.BODY, "Checklist", 2) == "- one\n\n```\n## not a heading\n```\n\n### Detail\n\ntext"
        assert section_text(self.BODY, "Findings", 2) == "Per contract."

    def test_an_absent_section_is_none(self) -> None:
        assert section_text(self.BODY, "Missing", 2) is None
        assert section_text(self.BODY, "Detail", 2) is None

    def test_text_after_title_drops_the_h1(self) -> None:
        assert text_after_title(self.BODY).startswith("Question?")
        assert text_after_title("no heading\n") == "no heading"

    def test_demote_headings_skips_fences(self) -> None:
        demoted = demote_headings(self.BODY, 1)
        assert "### Checklist" in demoted and "#### Detail" in demoted and "\n## not a heading\n" in demoted
        assert demote_headings("#not a heading", 1) == "#not a heading"
