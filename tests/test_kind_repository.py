"""A kind declared for workspaces has documents only in a workspace: anywhere else its document is refused, wherever it
sits, and the refusal cannot be configured away (decision:2026-11-26-document-kinds-are-extended-by-declaration)."""

from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.exception_checks import UNWAIVABLE_CHECK_IDS
from tests.conftest import check_ids, lint

A_MEMBER = "---\nmember_uuid: 00000000-0000-4000-8000-000000000001\n---\n\n# Someone\n"


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class TestKindRepository:
    def test_a_workspace_kinds_document_in_an_engine_is_refused(self, engine_repository: Path) -> None:
        write(engine_repository, "members/someone.md", A_MEMBER)
        found = [finding for finding in lint(engine_repository) if finding.check_id == "KIND_REPOSITORY"]
        assert [finding.path for finding in found] == ["members/someone.md"]
        assert "member" in found[0].message and "workspace" in found[0].message

    def test_a_workspace_kinds_document_inside_a_module_is_refused(self, engine_repository: Path) -> None:
        write(engine_repository, "modules/people/module.yaml", "module_slug: people\n")
        write(engine_repository, "modules/people/grants/someone.md", A_MEMBER)
        assert "KIND_REPOSITORY" in check_ids(lint(engine_repository))

    def test_an_engine_kinds_document_is_not_refused(self, engine_repository: Path) -> None:
        assert "KIND_REPOSITORY" not in check_ids(lint(engine_repository))

    def test_a_workspace_holds_its_own_kinds(self, engine_repository: Path) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(config.read_text(encoding="utf-8") + "workspace_identity_file: workspace.yaml\n", encoding="utf-8")
        write(engine_repository, "members/someone.md", A_MEMBER)
        assert "KIND_REPOSITORY" not in check_ids(lint(engine_repository))

    @pytest.mark.parametrize("severity", ["warning", "notice", "off"])
    def test_the_check_cannot_be_lowered(self, engine_repository: Path, severity: str) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(
            config.read_text(encoding="utf-8").replace("\nchecks:\n", f'\nchecks:\n  KIND_REPOSITORY: "{severity}"\n', 1), encoding="utf-8"
        )
        with pytest.raises(MalformedDocument, match="KIND_REPOSITORY fails closed"):
            read_config(engine_repository, kernel_kinds())

    def test_it_may_be_stated_as_blocking(self, engine_repository: Path) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(
            config.read_text(encoding="utf-8").replace("\nchecks:\n", "\nchecks:\n  KIND_REPOSITORY: blocking\n", 1), encoding="utf-8"
        )
        assert read_config(engine_repository, kernel_kinds()).severities["KIND_REPOSITORY"] == "blocking"

    def test_no_waiver_covers_it(self) -> None:
        assert "KIND_REPOSITORY" in UNWAIVABLE_CHECK_IDS
