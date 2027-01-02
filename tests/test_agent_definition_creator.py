"""engine-document new agent-definition: a definition written from its template at its home, with its conduct checked."""

from collections.abc import Callable
from pathlib import Path

import pytest

from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import AgentConduct, agent_definition_home, create_agent_definition
from convergence_engine_kernel.errors import DocumentExists, InvalidArgument
from convergence_engine_kernel.harness.known_models import known_models
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.kernel_data import kernel_data_root
from tests.conftest import check_ids, lint

KNOWN = frozenset({"claude-opus-5-5"})
NO_CONDUCT = AgentConduct()


def make(root: Path, conduct: AgentConduct = NO_CONDUCT, slug: str = "schema-reader", mint: Callable[[], str] | None = None) -> Path:
    return create_agent_definition(root, slug, "Schema Reader", "Reads schemas.", conduct, KNOWN, mint)


class TestHome:
    def test_a_repository_keeps_its_own_in_agent_definitions(self, engine_repository: Path) -> None:
        assert agent_definition_home(engine_repository, "a").relative_to(engine_repository).as_posix() == ".agent-definitions/agents/a.md"

    def test_the_kernel_ships_its_own(self) -> None:
        home = agent_definition_home(kernel_data_root(), "a")
        assert home.relative_to(kernel_data_root()).as_posix() == ".kernel-agent-definitions/agents/a.md"


class TestCreate:
    def test_it_writes_a_clean_definition_from_the_template(self, engine_repository: Path, document_minter: Callable[[], str]) -> None:
        path = make(engine_repository, AgentConduct(model="claude-opus-5-5"), mint=document_minter)
        text = path.read_text()
        assert 'agent_definition_slug: schema-reader\ntitle: "Schema Reader"\n' in text
        assert 'description: "Reads schemas."\nmodel: claude-opus-5-5\n---\n\n# Schema Reader\n' in text
        assert "#" not in text.split("---")[1]
        assert "AGENT_DEFINITION" not in check_ids(lint(engine_repository))

    def test_its_uuid_is_minted_as_a_standing_identity(self, engine_repository: Path) -> None:
        uuid = make(engine_repository).read_text().split("agent_definition_uuid: ")[1].split("\n")[0]
        assert uuid_version(uuid) == 4

    @pytest.mark.parametrize(
        ("conduct", "line"),
        [(AgentConduct(identity=True), "identity: true"), (AgentConduct(model_grade="standard"), "model_grade: standard")],
    )
    def test_its_conduct_is_written(self, engine_repository: Path, conduct: AgentConduct, line: str) -> None:
        assert f"\n{line}\n---\n" in make(engine_repository, conduct).read_text()

    def test_with_no_conduct_it_names_no_model(self, engine_repository: Path) -> None:
        header = make(engine_repository).read_text().split("---")[1]
        assert "model" not in header and "identity" not in header

    @pytest.mark.parametrize(
        "conduct",
        [
            AgentConduct(identity=True, model="claude-opus-5-5"),
            AgentConduct(model="claude-opus-5-5", model_grade="standard"),
            AgentConduct(identity=True, model_grade="standard"),
        ],
    )
    def test_conduct_that_contradicts_itself_is_refused(self, engine_repository: Path, conduct: AgentConduct) -> None:
        with pytest.raises(InvalidArgument, match="exclude one another"):
            make(engine_repository, conduct)
        assert not (engine_repository / ".agent-definitions" / "agents" / "schema-reader.md").exists()

    def test_an_unknown_model_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="not a known model"):
            make(engine_repository, AgentConduct(model="claude-unknown-1"))

    def test_an_unknown_grade_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="capability-grades"):
            make(engine_repository, AgentConduct(model_grade="mythic"))

    def test_an_existing_definition_is_never_overwritten(self, engine_repository: Path) -> None:
        path = make(engine_repository)
        before = path.read_text()
        with pytest.raises(DocumentExists):
            make(engine_repository)
        assert path.read_text() == before

    @pytest.mark.parametrize("slug", ["engine-lead", "engine-delegate"])
    def test_a_kernel_definitions_name_is_refused(self, engine_repository: Path, slug: str) -> None:
        with pytest.raises(DocumentExists, match="the kernel's own"):
            make(engine_repository, slug=slug)

    @pytest.mark.parametrize("slug", ["Schema-Reader", "schema_reader", ""])
    def test_a_slug_not_in_words_is_refused(self, engine_repository: Path, slug: str) -> None:
        with pytest.raises(InvalidArgument):
            make(engine_repository, slug=slug)


class TestCli:
    def test_new_agent_definition(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        model = sorted(known_models(engine_repository).all)[0]
        arguments = ["new", "--root", str(engine_repository), "agent-definition", "--slug", "reader", "--title", "Reader"]
        assert document_main([*arguments, "--description", "Reads.", "--model", model]) == 0
        assert capsys.readouterr().out.strip() == ".agent-definitions/agents/reader.md"

    def test_a_description_is_required(self, engine_repository: Path) -> None:
        with pytest.raises(SystemExit):
            document_main(["new", "--root", str(engine_repository), "agent-definition", "--slug", "reader", "--title", "Reader"])
