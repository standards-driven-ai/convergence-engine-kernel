"""A kind declared for workspaces has records only in a workspace: anywhere else its record is refused, wherever it
sits, and the refusal cannot be configured away (decision:2026-11-26-record-kinds-are-extended-by-declaration)."""

from pathlib import Path

import pytest

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.exception_checks import UNWAIVABLE_CHECK_IDS
from convergence_engine_kernel.record_kinds import kernel_kinds
from tests.conftest import check_ids, lint
from tests.test_engine_kinds import declare, posture_kind

A_MEMBER = "---\nmember_uuid: 00000000-0000-4000-8000-000000000001\n---\n\n# Someone\n"


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class TestKindRepository:
    def test_a_workspace_kinds_record_in_an_engine_is_refused(self, engine_repository: Path) -> None:
        write(engine_repository, "members/someone.md", A_MEMBER)
        found = [finding for finding in lint(engine_repository) if finding.check_id == "KIND_REPOSITORY"]
        assert [finding.path for finding in found] == ["members/someone.md"]
        assert "member" in found[0].message and "workspace" in found[0].message

    def test_a_workspace_kinds_record_inside_a_module_is_refused(self, engine_repository: Path) -> None:
        write(engine_repository, "modules/people/module.yaml", "module_slug: people\n")
        write(engine_repository, "modules/people/grants/someone.md", A_MEMBER)
        assert "KIND_REPOSITORY" in check_ids(lint(engine_repository))

    def test_an_engine_kinds_record_is_not_refused(self, engine_repository: Path) -> None:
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
        with pytest.raises(MalformedRecord, match="KIND_REPOSITORY fails closed"):
            read_config(engine_repository, kernel_kinds())

    def test_it_may_be_stated_as_blocking(self, engine_repository: Path) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(
            config.read_text(encoding="utf-8").replace("\nchecks:\n", "\nchecks:\n  KIND_REPOSITORY: blocking\n", 1), encoding="utf-8"
        )
        assert read_config(engine_repository, kernel_kinds()).severities["KIND_REPOSITORY"] == "blocking"

    def test_no_waiver_covers_it(self) -> None:
        assert "KIND_REPOSITORY" in UNWAIVABLE_CHECK_IDS


class TestADeclaredKindHeldInWorkspaces:
    """A kind held in workspaces is declared by the kernel, a workspace, or a standard module a workspace selects; any
    other repository's own declaration of one is refused, since no workspace reads it
    (decision:2026-12-14-kinds-for-workspaces-come-from-what-the-workspace-selects)."""

    @pytest.mark.parametrize("held_in", ["workspace", "group"])
    def test_an_engines_own_declaration_of_one_is_refused(self, engine_repository: Path, held_in: str) -> None:
        declare(engine_repository, posture_kind(repository=held_in))
        found = [finding for finding in lint(engine_repository) if finding.check_id == "KIND_REPOSITORY"]
        assert [finding.path for finding in found] == ["record-kinds.yaml"]
        assert "posture" in found[0].message and "standard module" in found[0].message

    def test_an_engines_own_kind_is_not_refused(self, engine_repository: Path) -> None:
        declare(engine_repository, posture_kind())
        assert "KIND_REPOSITORY" not in check_ids(lint(engine_repository))

    def test_a_workspace_may_declare_one(self, engine_repository: Path) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(config.read_text(encoding="utf-8") + "workspace_identity_file: workspace.yaml\n", encoding="utf-8")
        declare(engine_repository, posture_kind(repository="workspace"))
        assert "KIND_REPOSITORY" not in check_ids(lint(engine_repository))
