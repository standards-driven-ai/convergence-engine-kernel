"""What made a record: `recorded_by`, its two forms, how the tools resolve it from the harness, and lint's RECORDED_BY
(artifact-types/registry.md § What Made a Record)."""

import datetime
from pathlib import Path
from typing import Any, ClassVar

import pytest

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.records import cli as record_cli
from convergence_engine_kernel.records.recorded_by import (
    DefinitionCitation,
    DefinitionRecord,
    MadeByAgent,
    MadeByMember,
    definition_for,
    definition_records,
    harness_agent,
    recorded_by_problems,
    recorded_by_value,
    repository_engine_uuid,
    resolve_recorded_by,
)
from tests.conftest import check_ids, lint
from tests.recorded_by_values import ENGINE, ENGINE_LEAD_UUID, MEMBER

PINNED = frozenset({"claude-opus-5-5", "claude-sonnet-5-5"})
LEAD = DefinitionRecord("engine-lead", ENGINE_LEAD_UUID, "Engine Lead")
CRITIC = DefinitionRecord("consideration-critic", "00000000-0000-4000-8000-0000000000c1", "Consideration Critic")
DEFINITIONS = {"engine-lead": LEAD, "consideration-critic": CRITIC}
MAIN_SESSION = {"ENGINE_AGENT_NAME": "", "ENGINE_AGENT_MODEL": "claude-opus-5-5"}


def version_of(record_uuid: str) -> str:
    return f"v3+{record_uuid[-6:]}"


def resolve(environment: dict[str, str], member_uuid: str | None = None, engine_uuid: str | None = ENGINE) -> Any:
    return resolve_recorded_by(environment, member_uuid, engine_uuid, DEFINITIONS, PINNED, version_of)


def header(path: Path) -> dict[str, Any]:
    front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
    assert front_matter is not None
    fields = parse_front_matter(front_matter).fields
    assert fields is not None
    return dict(fields)


class TestTheValueWritten:
    def test_an_agent_is_written_with_the_engine_first_and_its_definition_at_its_version(self) -> None:
        made_by = MadeByAgent(ENGINE, DefinitionCitation(ENGINE_LEAD_UUID, "Engine Lead", "v2"), "claude-opus-5-5")
        assert recorded_by_value(made_by) == (
            f"{{engine_uuid: {ENGINE}, agent_definition: {{record_kind: agent_definition, record_uuid: {ENGINE_LEAD_UUID}, "
            'record_title: "Engine Lead", version: v2}, model: claude-opus-5-5}'
        )

    def test_a_member_with_no_engine_leaves_the_engine_out(self) -> None:
        assert recorded_by_value(MadeByMember(None, MEMBER)) == f"{{member_uuid: {MEMBER}}}"
        assert recorded_by_value(MadeByMember(ENGINE, MEMBER)) == f"{{engine_uuid: {ENGINE}, member_uuid: {MEMBER}}}"


class TestWhatTheHarnessSays:
    @pytest.mark.parametrize(
        "environment",
        [{}, {"ENGINE_AGENT_NAME": "x"}, {"ENGINE_AGENT_MODEL": "claude-opus-5-5"}, {"ENGINE_AGENT_NAME": "", "ENGINE_AGENT_MODEL": " "}],
    )
    def test_without_both_variables_the_harness_names_no_agent(self, environment: dict[str, str]) -> None:
        assert harness_agent(environment) is None

    def test_an_empty_name_is_the_main_session(self) -> None:
        agent = harness_agent(MAIN_SESSION)
        assert agent is not None and agent.name == "" and agent.model == "claude-opus-5-5"


class TestResolving:
    def test_a_main_session_runs_under_engine_lead_at_its_version(self) -> None:
        made_by = resolve(MAIN_SESSION)
        assert made_by == MadeByAgent(
            ENGINE, DefinitionCitation(ENGINE_LEAD_UUID, "Engine Lead", version_of(ENGINE_LEAD_UUID)), "claude-opus-5-5"
        )

    def test_a_named_agent_runs_under_its_own_definition_and_model(self) -> None:
        made_by = resolve({"ENGINE_AGENT_NAME": "consideration-critic", "ENGINE_AGENT_MODEL": "claude-sonnet-5-5"})
        assert isinstance(made_by, MadeByAgent)
        assert made_by.agent_definition.record_uuid == CRITIC.record_uuid and made_by.model == "claude-sonnet-5-5"

    def test_a_copy_rendered_for_a_further_model_is_its_definitions(self) -> None:
        assert definition_for("consideration-critic-claude-sonnet-5-5", "claude-sonnet-5-5", DEFINITIONS) == CRITIC

    def test_a_copy_named_for_another_model_than_the_one_running_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="no agent definition"):
            definition_for("consideration-critic-claude-sonnet-5-5", "claude-opus-5-5", DEFINITIONS)

    def test_an_agent_with_no_definition_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="`Explore`"):
            resolve({"ENGINE_AGENT_NAME": "Explore", "ENGINE_AGENT_MODEL": "claude-opus-5-5"})

    def test_a_model_the_pins_do_not_list_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="not a model ID the pins list"):
            resolve({"ENGINE_AGENT_NAME": "", "ENGINE_AGENT_MODEL": "claude-opus-4-6[1m]"})

    def test_with_neither_the_harness_nor_a_member_the_record_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="ENGINE_AGENT_NAME"):
            resolve({})

    def test_a_member_records_their_own(self) -> None:
        assert resolve({}, member_uuid=MEMBER) == MadeByMember(ENGINE, MEMBER)
        assert resolve({}, member_uuid=MEMBER, engine_uuid=None) == MadeByMember(None, MEMBER)

    def test_an_agent_cannot_claim_to_be_a_member(self) -> None:
        with pytest.raises(InvalidArgument, match="an agent's record names the agent"):
            resolve(MAIN_SESSION, member_uuid=MEMBER)

    @pytest.mark.parametrize(
        ("member_uuid", "engine_uuid", "phrase"), [("not-a-uuid", ENGINE, "--member-uuid"), (MEMBER, "x", "--engine-uuid")]
    )
    def test_a_malformed_uuid_is_refused(self, member_uuid: str, engine_uuid: str, phrase: str) -> None:
        with pytest.raises(InvalidArgument, match=phrase):
            resolve({}, member_uuid=member_uuid, engine_uuid=engine_uuid)


class TestTheRepository:
    def test_the_kernels_definitions_include_engine_lead(self, tmp_path: Path) -> None:
        assert definition_records(tmp_path)["engine-lead"] == LEAD

    def test_a_repositorys_own_definition_replaces_the_kernels_of_its_slug(self, tmp_path: Path) -> None:
        directory = tmp_path / ".agent-definitions" / "agents"
        directory.mkdir(parents=True)
        text = "---\nagent_definition_uuid: 00000000-0000-4000-8000-0000000000e1\nagent_definition_slug: engine-lead\n"
        (directory / "engine-lead.md").write_text(text + 'title: "Our Lead"\n---\n\n# Our Lead\n', encoding="utf-8")
        assert definition_records(tmp_path)["engine-lead"].title == "Our Lead"

    def test_the_engine_is_read_from_its_identity_file(self, tmp_path: Path) -> None:
        assert repository_engine_uuid(tmp_path) is None
        (tmp_path / "engine.yaml").write_text(f"engine_uuid: {ENGINE}\n", encoding="utf-8")
        assert repository_engine_uuid(tmp_path) == ENGINE
        (tmp_path / "engine.yaml").write_text("engine_uuid: [", encoding="utf-8")
        assert repository_engine_uuid(tmp_path) is None


class TestProblems:
    TITLES: ClassVar[dict[str, str]] = {ENGINE_LEAD_UUID: "Engine Lead"}

    def problems(self, value: Any, pinned: frozenset[str] | None = PINNED) -> list[str]:
        def reference_problem(entry: Any) -> str | None:
            return None if isinstance(entry, dict) and {"record_kind", "record_uuid", "record_title"} <= set(entry) else "is malformed"

        return recorded_by_problems(value, pinned, reference_problem, self.TITLES.get)

    def agent(self, **changes: Any) -> dict[str, Any]:
        cited = {"record_kind": "agent_definition", "record_uuid": ENGINE_LEAD_UUID, "record_title": "Engine Lead", "version": "v1"}
        value: dict[str, Any] = {"engine_uuid": ENGINE, "agent_definition": cited, "model": "claude-opus-5-5"}
        value["agent_definition"] = {**cited, **changes.pop("cited", {})}
        return {**value, **changes}

    def test_both_forms_pass(self) -> None:
        assert self.problems(self.agent()) == []
        assert self.problems({"engine_uuid": ENGINE, "member_uuid": MEMBER}) == []
        assert self.problems({"member_uuid": MEMBER}) == []

    @pytest.mark.parametrize(
        "value",
        [
            "engine-lead",
            {},
            {"engine_uuid": ENGINE},
            {"member_uuid": MEMBER, "model": "claude-opus-5-5"},
            {"agent_definition": {}, "member_uuid": MEMBER, "model": "claude-opus-5-5"},
        ],
    )
    def test_anything_but_exactly_one_form_is_refused(self, value: Any) -> None:
        assert len(self.problems(value)) == 1

    @pytest.mark.parametrize(
        ("value", "phrase"),
        [
            ({"engine_uuid": "x", "member_uuid": MEMBER}, "recording engine's version 4"),
            ({"member_uuid": "x"}, "member's version 4"),
            ({"agent_definition": "engine-lead", "model": "claude-opus-5-5"}, "a reference object, is malformed"),
        ],
    )
    def test_each_malformed_part_is_named(self, value: Any, phrase: str) -> None:
        problems = self.problems(value)
        assert len(problems) == 1 and phrase in problems[0]

    @pytest.mark.parametrize(
        ("changes", "phrase"),
        [
            ({"cited": {"record_kind": "guideline"}}, "names an agent_definition"),
            ({"cited": {"version": None}}, "names the definition's version"),
            ({"cited": {"version": "latest"}}, "names the definition's version"),
            ({"cited": {"record_uuid": "00000000-0000-4000-8000-000000000009"}}, "names no agent definition"),
            ({"cited": {"record_title": "Lead"}}, "`Engine Lead`"),
            ({"model": "gpt-5"}, "`gpt-5` is not a model ID"),
        ],
    )
    def test_each_wrong_agent_part_is_named(self, changes: dict[str, Any], phrase: str) -> None:
        problems = self.problems(self.agent(**changes))
        assert len(problems) == 1 and phrase in problems[0]

    def test_a_model_is_not_judged_where_the_pins_cannot_be_read(self) -> None:
        assert self.problems(self.agent(model="gpt-5"), pinned=None) == []


class TestLint:
    def write_change(self, root: Path, recorded_by: str) -> Path:
        path = root / "changes" / "2026" / "12" / "08" / "a-change.md"
        path.parent.mkdir(parents=True)
        path.write_text(
            '---\nchange_uuid: 01a2a000-0000-7000-8000-000000000001\nchange_slug: a-change\ntitle: "A change"\n'
            f"record_schema_version: 2\nscope: {{scope_kind: repository-wide}}\nconcerns: [privacy]\nrecorded_by: {recorded_by}\n---\n\n"
            "# A change\n\n## Change\n\nA.\n\n## Rationale\n\nB.\n\n## Consequences\n\nC.\n",
            encoding="utf-8",
        )
        return path

    def found(self, root: Path) -> list[str]:
        return [f for f in check_ids(lint(root)) if f in ("RECORDED_BY", "FIELDS_ALLOWED")]

    def test_an_agent_form_naming_the_kernels_engine_lead_passes(self, engine_repository: Path) -> None:
        cited = f'{{record_kind: agent_definition, record_uuid: {ENGINE_LEAD_UUID}, record_title: "Engine Lead", version: v1}}'
        self.write_change(engine_repository, f"{{agent_definition: {cited}, model: claude-opus-5-5}}")
        assert self.found(engine_repository) == []

    def test_a_model_no_pin_lists_is_reported(self, engine_repository: Path) -> None:
        cited = f'{{record_kind: agent_definition, record_uuid: {ENGINE_LEAD_UUID}, record_title: "Engine Lead", version: v1}}'
        self.write_change(engine_repository, f"{{agent_definition: {cited}, model: a-model}}")
        assert self.found(engine_repository) == ["RECORDED_BY"]

    def test_a_change_naming_only_its_engine_is_reported(self, engine_repository: Path) -> None:
        self.write_change(engine_repository, f"{{engine_uuid: {ENGINE}}}")
        assert self.found(engine_repository) == ["RECORDED_BY"]

    def test_a_change_without_the_field_is_missing_it(self, engine_repository: Path) -> None:
        path = self.write_change(engine_repository, f"{{member_uuid: {MEMBER}}}")
        path.write_text(path.read_text().replace(f"recorded_by: {{member_uuid: {MEMBER}}}\n", ""))
        assert self.found(engine_repository) == ["FIELDS_ALLOWED"]


class TestTheCommand:
    ASSUMPTION: ClassVar[list[str]] = ["assumption", "--slug", "a-limit", "--title", "A limit", "--gap-kind", "missing-requirement"]

    def new(self, root: Path, *arguments: str) -> int:
        return record_cli.main(["new", "--root", str(root), *arguments])

    def test_a_main_sessions_assumption_is_stamped_from_the_clock_and_names_engine_lead(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr(record_cli, "now", lambda: datetime.datetime(2026, 12, 9, 8, 30, 5, tzinfo=datetime.UTC))
        assert self.new(engine_repository, *self.ASSUMPTION) == 0
        path = engine_repository / capsys.readouterr().out.strip()
        assert path.name == "2026-12-09-a-limit.md" and "assumed_at: 2026-12-09T08:30:05Z\n" in path.read_text()
        made_by = header(path)["recorded_by"]
        assert made_by["agent_definition"]["record_uuid"] == ENGINE_LEAD_UUID and made_by["model"] == "claude-opus-5-5"
        assert made_by["engine_uuid"] == repository_engine_uuid(engine_repository) is not None
        assert "RECORDED_BY" not in check_ids(lint(engine_repository))

    def test_with_nothing_from_the_harness_and_no_member_the_record_is_refused(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.delenv("ENGINE_AGENT_NAME")
        monkeypatch.delenv("ENGINE_AGENT_MODEL")
        assert self.new(engine_repository, *self.ASSUMPTION) == 2
        assert "ENGINE_AGENT_MODEL" in capsys.readouterr().err and not (engine_repository / "assumptions").exists()

    def test_a_member_outside_a_harness_records_their_own_backlog_item(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.delenv("ENGINE_AGENT_MODEL")
        index = header(engine_repository / "decisions" / "registry.md")["registry_uuid"]
        backlog = ["backlog", "--slug", "b", "--title", "B", "--trigger", "on-request", "--category", "gap", "--concern", "privacy"]
        assert self.new(engine_repository, *backlog, "--cites", index, "--member-uuid", MEMBER, "--engine-uuid", ENGINE) == 0
        written = header(engine_repository / capsys.readouterr().out.strip())
        assert written["recorded_by"] == {"engine_uuid": ENGINE, "member_uuid": MEMBER} and "discovered_by" not in written

    def test_an_agent_giving_a_member_is_refused(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new(engine_repository, *self.ASSUMPTION, "--member-uuid", MEMBER) == 2
        assert "an agent's record names the agent" in capsys.readouterr().err

    @pytest.mark.parametrize("removed", ["--discovered-by", "--recorded-by-engine-uuid", "--assumed-by-agent-name"])
    def test_the_old_arguments_are_gone(self, engine_repository: Path, removed: str) -> None:
        with pytest.raises(SystemExit):
            self.new(engine_repository, *self.ASSUMPTION, removed, "x")
