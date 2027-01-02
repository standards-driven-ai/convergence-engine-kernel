"""A record cites the facts it draws on, and names a source only where it is about the source: a field naming any kind
takes a source only to end it (`retires`); a field declared to name sources is not open
(decision:2027-01-02-a-record-cites-the-facts-it-draws-on-and-a-source-only-where-no-fact-would-serve)."""

import datetime
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import LocatedDocument, kernel_kinds, referenceable_uuid_versions
from convergence_engine_kernel.documents.create import create_fact, create_source
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.lint.checks import Vocabularies, check_document
from tests.conftest import lint

SOURCE_UUID = "01a2d000-0000-7000-8000-000000000001"
FACT_UUID = "00000000-0000-4000-8000-000000000002"
DECISION_UUID = "00000000-0000-4000-8000-000000000003"
DAY = datetime.date(2027, 1, 2)
TARGETS = {"source": SOURCE_UUID, "fact": FACT_UUID, "decision": DECISION_UUID}
# Each kind's open reference fields (naming any kind) that say a record relies on or was found through what they name.
RELYING_FIELDS = [
    ("decision", "revises"),
    ("decision", "extends"),
    ("decision", "carries_forward"),
    ("change", "conforms_to"),
    ("backlog_item", "discovered_by_document"),
]


def reference_messages(kind_name: str, field_name: str, target_kind: str) -> list[str]:
    """The REFERENCE_OBJECT findings on a record of the kind whose field names one document of the target kind."""
    kind = kernel_kinds()[kind_name]
    declared = next(field for field in kind.fields if field.name == field_name)
    section = ", section: Decision" if field_name == "revises" else ""
    entry = f'{{document_kind: {target_kind}, document_uuid: {TARGETS[target_kind]}, document_title: "T"{section}}}'
    value = f" {entry}\n" if declared.field_type == "reference" else f"\n  - {entry}\n"
    text = f"---\n{kind_name}_uuid: 00000000-0000-4000-8000-000000000009\n{field_name}:{value}---\n\n# A record\n"
    located = LocatedDocument(kind=kind, expected_slug="a-record")
    result = check_document("a-record.md", located, text, Vocabularies({}), referenceable_uuid_versions(kernel_kinds()))
    return [finding.message for finding in result.findings if finding.check_id == "REFERENCE_OBJECT"]


class TestAnOpenFieldNamesNoSource:
    @pytest.mark.parametrize(("kind_name", "field_name"), RELYING_FIELDS)
    def test_a_source_in_a_field_relying_on_it_is_refused(self, kind_name: str, field_name: str) -> None:
        messages = reference_messages(kind_name, field_name, "source")
        assert len(messages) == 1
        assert f"{field_name} names no source; a record cites a fact drawn from one" in messages[0]

    @pytest.mark.parametrize(("kind_name", "field_name"), RELYING_FIELDS)
    @pytest.mark.parametrize("target_kind", ["fact", "decision"])
    def test_a_fact_or_another_record_in_the_same_field_passes(self, kind_name: str, field_name: str, target_kind: str) -> None:
        assert reference_messages(kind_name, field_name, target_kind) == []

    @pytest.mark.parametrize("kind_name", ["decision", "grant"])
    def test_a_record_retiring_a_source_is_about_it_and_passes(self, kind_name: str) -> None:
        assert reference_messages(kind_name, "retires", "source") == []


class TestAFieldDeclaredToNameSources:
    def test_a_fact_cites_a_source(self) -> None:
        assert reference_messages("fact", "cited_sources", "source") == []

    def test_a_source_supersedes_a_source(self) -> None:
        assert reference_messages("source", "supersedes", "source") == []

    def test_a_fact_citing_a_fact_is_refused_by_its_declared_kinds(self) -> None:
        assert reference_messages("fact", "cited_sources", "fact") == [
            "cited_sources entry 1: cited_sources names only documents of kind source"
        ]


class TestNoFieldOfARecordCitesASource:
    @pytest.mark.parametrize("kind_name", ["decision", "change", "backlog_item"])
    def test_no_field_declares_sources(self, kind_name: str) -> None:
        assert not [field.name for field in kernel_kinds()[kind_name].fields if "source" in field.reference_kinds]


VENDOR_PAGE = "https://vendor.example/docs/limits, read 2027-01-02T08:00:00Z"


def front_matter_value(path: Path, key: str) -> str:
    return next(line.split(": ", 1)[1] for line in path.read_text(encoding="utf-8").splitlines() if line.startswith(f"{key}: "))


class TestAVendorClaimIsBackedThroughItsSource:
    def test_a_fact_citing_a_saved_vendor_page_reaches_its_url_and_reading_time(self, engine_repository: Path) -> None:
        page = create_source(
            engine_repository,
            "vendor-limits",
            "Vendor Limits",
            "surface-capture",
            VENDOR_PAGE,
            "The limit is 30.\n",
            mint=lambda: SOURCE_UUID,
        )
        fact = create_fact(
            engine_repository, "vendor-limit", "The vendor's limit is 30", DAY, [SOURCE_UUID], recheck_when="the page changes"
        )
        assert f"document_uuid: {SOURCE_UUID}" in fact.read_text(encoding="utf-8")
        assert front_matter_value(page, "obtained_from") == f'"{VENDOR_PAGE}"'
        assert not [
            finding
            for finding in lint(engine_repository)
            if finding.path in {"facts/vendor-limit.md", page.relative_to(engine_repository).as_posix()}
        ]

    def test_a_fact_citing_no_saved_source_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument):
            create_fact(engine_repository, "vendor-limit", "The vendor's limit is 30", DAY, [SOURCE_UUID], recheck_when="the page changes")
