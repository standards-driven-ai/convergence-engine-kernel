"""In a workspace, lint reads the files a document lists in `owned_files`, inside the document's folder, as part of that document;
in an official repository the list grants nothing (artifact-types/registry.md § Content Uses the Document Kinds)."""

from pathlib import Path

import pytest

from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.owned_file_checks import check_owned_files_in_folder, owned_file_paths
from tests.conftest import fixed_uuid
from tests.test_engine_kinds import declare, findings, govern, posture_kind

DESIGN_UUID = fixed_uuid(801, 4)
FOLDER = "designs/loans-system"
DOCUMENT = f"{FOLDER}/design.md"
CONTENT_CHECKS = ("UNRECOGNIZED_DOCUMENT", "CONTENT_OUTSIDE_KINDS", "OWNED_FILE_IN_FOLDER", "REF_RESOLVES")


def design_kind() -> dict[str, object]:
    return posture_kind(
        name="design",
        cited_as="design",
        shape="sealed",
        is_record=True,
        record_reason="A design is sealed once agreed, an account of what was decided then.",
        homes=["designs/{slug}/design.md"],
        fields={
            "design_uuid": {"type": "uuid", "required": True},
            "design_slug": {"type": "slug", "required": True},
            "title": {"type": "text", "required": True},
            "owned_files": {"type": "paths"},
        },
        sections=["Design"],
        template="templates/design.template.md",
        governed_by=["decision:2026-12-09-designs-are-a-kind", "guideline:designs"],
    )


def write(root: Path, relative: str, text: str = "# Companion\n") -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


def write_design(root: Path, owned: list[str]) -> None:
    listed = "owned_files:\n" + "".join(f"  - {path}\n" for path in owned) if owned else ""
    write(
        root,
        DOCUMENT,
        f'---\ndesign_uuid: {DESIGN_UUID}\ndesign_slug: loans-system\ntitle: "Loans System"\ndocument_schema_version: 1\n'
        f"{listed}---\n\n# Loans System\n\n## Design\n\nOne service.\n",
    )


def make_workspace(root: Path) -> None:
    config = root / ".engine-lint.yaml"
    config.write_text(config.read_text(encoding="utf-8") + "workspace_identity_file: workspace.yaml\n", encoding="utf-8")


def content_findings(root: Path) -> list[tuple[str, str]]:
    return sorted((finding.check_id, finding.path) for finding in findings(root) if finding.check_id in CONTENT_CHECKS)


@pytest.fixture
def repository(engine_repository: Path) -> Path:
    declare(engine_repository, design_kind())
    govern(engine_repository, "designs")
    return engine_repository


class TestInAWorkspace:
    def test_a_listed_file_in_the_folder_is_the_documents(self, repository: Path) -> None:
        make_workspace(repository)
        write(repository, f"{FOLDER}/test-specifications/unit-loans.md")
        write(repository, f"{FOLDER}/contracts/loans.v1.openapi.yaml", "openapi: 3.1.0\n")
        write_design(repository, [f"{FOLDER}/test-specifications/unit-loans.md", f"{FOLDER}/contracts/loans.v1.openapi.yaml"])
        assert content_findings(repository) == []

    def test_a_document_outside_the_governed_directories_is_not_read_so_owns_nothing(self, repository: Path) -> None:
        make_workspace(repository)
        ungoverned = repository / ".engine-lint.yaml"
        ungoverned.write_text(ungoverned.read_text(encoding="utf-8").replace("  - designs\n", "", 1), encoding="utf-8")
        write(repository, f"{FOLDER}/test-specifications/unit-loans.md")
        write_design(repository, [f"{FOLDER}/test-specifications/unit-loans.md"])
        assert ("CONTENT_OUTSIDE_KINDS", f"{FOLDER}/test-specifications/unit-loans.md") in content_findings(repository)

    def test_a_file_in_the_folder_that_is_not_listed_is_still_flagged(self, repository: Path) -> None:
        make_workspace(repository)
        write(repository, f"{FOLDER}/test-specifications/unit-loans.md")
        write(repository, f"{FOLDER}/events/events.md")
        write_design(repository, [f"{FOLDER}/test-specifications/unit-loans.md"])
        assert content_findings(repository) == [("UNRECOGNIZED_DOCUMENT", f"{FOLDER}/events/events.md")]

    def test_a_document_that_lists_nothing_owns_nothing(self, repository: Path) -> None:
        make_workspace(repository)
        write(repository, f"{FOLDER}/test-specifications/unit-loans.md")
        write_design(repository, [])
        assert content_findings(repository) == [("UNRECOGNIZED_DOCUMENT", f"{FOLDER}/test-specifications/unit-loans.md")]

    def test_a_listed_file_that_does_not_exist_is_a_finding(self, repository: Path) -> None:
        make_workspace(repository)
        write_design(repository, [f"{FOLDER}/test-specifications/missing.md"])
        found = [finding for finding in findings(repository) if finding.check_id == "REF_RESOLVES"]
        assert [(finding.path, "owned_files" in finding.message and "missing.md" in finding.message) for finding in found] == [
            (DOCUMENT, True)
        ]

    def test_a_listed_file_outside_the_documents_folder_is_a_finding_and_stays_flagged(self, repository: Path) -> None:
        make_workspace(repository)
        write(repository, "designs/stray.md")
        write(repository, "docs/loans.md")
        write_design(repository, ["designs/stray.md", "docs/loans.md"])
        assert content_findings(repository) == [
            ("CONTENT_OUTSIDE_KINDS", "docs/loans.md"),
            ("OWNED_FILE_IN_FOLDER", DOCUMENT),
            ("OWNED_FILE_IN_FOLDER", DOCUMENT),
            ("UNRECOGNIZED_DOCUMENT", "designs/stray.md"),
        ]

    def test_a_file_in_a_sibling_folder_sharing_the_prefix_is_not_in_the_folder(self, repository: Path) -> None:
        make_workspace(repository)
        write(repository, f"{FOLDER}-old/notes.md")
        write_design(repository, [f"{FOLDER}-old/notes.md"])
        assert content_findings(repository) == [
            ("OWNED_FILE_IN_FOLDER", DOCUMENT),
            ("UNRECOGNIZED_DOCUMENT", f"{FOLDER}-old/notes.md"),
        ]


class TestInAnOfficialRepository:
    def test_owned_files_grant_nothing(self, repository: Path) -> None:
        write(repository, f"{FOLDER}/test-specifications/unit-loans.md")
        write_design(repository, [f"{FOLDER}/test-specifications/unit-loans.md"])
        assert content_findings(repository) == [("UNRECOGNIZED_DOCUMENT", f"{FOLDER}/test-specifications/unit-loans.md")]

    def test_a_listed_file_outside_the_folder_is_reported_only_as_content(self, repository: Path) -> None:
        write(repository, "docs/loans.md")
        write_design(repository, ["docs/loans.md"])
        assert content_findings(repository) == [("CONTENT_OUTSIDE_KINDS", "docs/loans.md")]

    def test_a_listed_file_that_does_not_exist_is_still_a_finding(self, repository: Path) -> None:
        write_design(repository, [f"{FOLDER}/missing.md"])
        assert content_findings(repository) == [("REF_RESOLVES", DOCUMENT)]


def summary(path: str, owned: list[str], field_name: str = "owned_files") -> DocumentSummary:
    return DocumentSummary(
        path=path,
        kind_name="design",
        cited_as="design",
        slug="loans-system",
        document_uuid=DESIGN_UUID,
        stated_paths=tuple((field_name, owned_path) for owned_path in owned),
    )


class TestOwnedFilePaths:
    def test_only_listed_files_inside_the_folder(self) -> None:
        documents = [summary(DOCUMENT, [f"{FOLDER}/a.md", f"{FOLDER}/deep/b.yaml", "elsewhere/c.md", DOCUMENT])]
        assert owned_file_paths(documents) == frozenset({f"{FOLDER}/a.md", f"{FOLDER}/deep/b.yaml"})

    def test_another_paths_field_owns_nothing(self) -> None:
        assert owned_file_paths([summary(DOCUMENT, [f"{FOLDER}/a.md"], field_name="mechanism")]) == frozenset()

    def test_the_folder_is_the_owning_documents(self) -> None:
        documents = [summary(DOCUMENT, [f"{FOLDER}/a.md"]), summary("designs/other/design.md", [f"{FOLDER}/b.md"])]
        assert owned_file_paths(documents) == frozenset({f"{FOLDER}/a.md"})
        assert [finding.path for finding in check_owned_files_in_folder(documents)] == ["designs/other/design.md"]

    def test_the_document_itself_is_not_an_owned_file(self) -> None:
        assert [finding.check_id for finding in check_owned_files_in_folder([summary(DOCUMENT, [DOCUMENT])])] == ["OWNED_FILE_IN_FOLDER"]
