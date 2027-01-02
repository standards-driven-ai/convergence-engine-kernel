"""What made a document: `written_by`, its three forms, how the tools resolve it from the harness, and lint's WRITTEN_BY,
ATTESTATION, BRIEF_STORED and BRIEF_REUSED (artifact-types/registry.md § What Made a Document)."""

import datetime
import subprocess
from pathlib import Path
from typing import Any, ClassVar

import pytest

from convergence_engine_kernel.documents import cli as document_cli
from convergence_engine_kernel.documents.written_by import (
    AttestationCitation,
    BriefGiven,
    BriefRecorded,
    DefinitionCitation,
    DefinitionDocument,
    MadeByAgent,
    MadeByMember,
    MakerNotKnown,
    RecordingContext,
    WrittenByContext,
    attested_groups,
    brief_content_problems,
    brief_file_text,
    brief_sha256,
    definition_documents,
    definition_for,
    harness_agent,
    repository_engine_uuid,
    resolve_written_by,
    stored_brief_text,
    written_by_problems,
    written_by_value,
)
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.grants.workspaces import register_workspace
from convergence_engine_kernel.harness.known_models import KnownModels
from tests.conftest import check_ids, lint, outside_a_harness
from tests.written_by_values import ENGINE, ENGINE_LEAD_UUID, MEMBER

TESTED = {"claude-opus-5-5": datetime.date(2026, 12, 9), "claude-sonnet-5-5": datetime.date(2026, 12, 9)}
KNOWN = KnownModels(TESTED, frozenset({"zhipuai/glm-5.4"}))
LEAD = DefinitionDocument("engine-lead", ENGINE_LEAD_UUID, "Engine Lead")
DELEGATE_UUID = "00000000-0000-4000-8000-0000000000d1"
DELEGATE = DefinitionDocument("engine-delegate", DELEGATE_UUID, "Engine Delegate")
CRITIC = DefinitionDocument("consideration-critic", "00000000-0000-4000-8000-0000000000c1", "Consideration Critic")
DEFINITIONS = {"engine-lead": LEAD, "engine-delegate": DELEGATE, "consideration-critic": CRITIC}
CLAUDE_CODE_LEAD = {"CLAUDECODE": "1", "CLAUDE_EFFORT": "high", "ENGINE_AGENT_NAME": "engine-lead", "ENGINE_AGENT_MODEL": "claude-opus-5-5"}
OPENCODE_LEAD = {"OPENCODE": "1", "ENGINE_AGENT_NAME": "engine-lead", "ENGINE_AGENT_MODEL": "anthropic/claude-opus-5-5#max"}
ATTESTATION_UUID = "00000000-0000-4000-8000-0000000000a1"
DIGEST = "a" * 64
BRIEFS_WORKSPACE = "00000000-0000-4000-8000-0000000000e1"


def version_of(document_uuid: str) -> str:
    return f"v3+{document_uuid[-6:]}"


def context(tested_required: bool = False, brief_recording: str = "off") -> RecordingContext:
    return RecordingContext(ENGINE, DEFINITIONS, KNOWN, tested_required, brief_recording, version_of)


def resolve(
    environment: dict[str, str],
    member_uuid: str | None = None,
    engine_uuid: str | None = None,
    given: BriefGiven | None = None,
    supplied: RecordingContext | None = None,
) -> Any:
    return resolve_written_by(environment, member_uuid, given or BriefGiven(), lambda: supplied or context(), engine_uuid)


def header(path: Path) -> dict[str, Any]:
    front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
    assert front_matter is not None
    fields = parse_front_matter(front_matter).fields
    assert fields is not None
    return dict(fields)


def lead_citation(version: str = "v2") -> DefinitionCitation:
    return DefinitionCitation(ENGINE_LEAD_UUID, "Engine Lead", version)


class TestTheValueWritten:
    def test_an_agent_is_written_with_the_engine_first_then_definition_model_harness_and_effort(self) -> None:
        made_by = MadeByAgent(ENGINE, lead_citation(), "claude-opus-5-5", "claude-code", "high")
        assert written_by_value(made_by) == (
            f"{{engine_uuid: {ENGINE}, agent_definition: {{document_kind: agent_definition, document_uuid: {ENGINE_LEAD_UUID}, "
            'document_title: "Engine Lead", version: v2}, model: claude-opus-5-5, harness: claude-code, effort: high}'
        )

    def test_a_delegates_brief_is_written_as_its_purpose_or_its_digest(self) -> None:
        purpose = MadeByAgent(None, lead_citation(), "claude-opus-5-5", "opencode", "max", BriefRecorded(purpose="Review a diff"))
        assert written_by_value(purpose).endswith('harness: opencode, effort: max, brief: {purpose: "Review a diff"}}')
        digest = MadeByAgent(None, lead_citation(), "claude-opus-5-5", "opencode", "max", BriefRecorded(sha256=DIGEST))
        assert written_by_value(digest).endswith(f"brief: {{sha256: {DIGEST}}}}}")

    def test_a_backfill_names_the_attestation_it_stands_on(self) -> None:
        attested = AttestationCitation(ATTESTATION_UUID, "What made the earlier records")
        value = written_by_value(MadeByAgent(ENGINE, lead_citation(), "claude-opus-5-5", "claude-code", "not-known", None, attested))
        assert value.endswith(
            f"effort: not-known, attested_in: {{document_kind: attestation, document_uuid: {ATTESTATION_UUID}, "
            'document_title: "What made the earlier records"}}'
        )

    def test_a_member_and_a_maker_not_known_leave_out_an_engine_that_wrote_nothing(self) -> None:
        assert written_by_value(MadeByMember(None, MEMBER)) == f"{{member_uuid: {MEMBER}}}"
        assert written_by_value(MadeByMember(ENGINE, MEMBER)) == f"{{engine_uuid: {ENGINE}, member_uuid: {MEMBER}}}"
        assert written_by_value(MakerNotKnown(None, "predates-field")) == "{not_known_because: predates-field}"
        assert (
            written_by_value(MakerNotKnown(ENGINE, "predates-named-agents"))
            == f"{{engine_uuid: {ENGINE}, not_known_because: predates-named-agents}}"
        )


class TestWhatTheHarnessSays:
    def test_a_persons_own_shell_names_no_agent(self) -> None:
        assert harness_agent({}) is None
        assert harness_agent({"ENGINE_AGENT_NAME": "engine-lead", "ENGINE_AGENT_MODEL": "claude-opus-5-5"}) is None

    def test_claude_code_gives_its_marker_and_its_effort_setting(self) -> None:
        agent = harness_agent(CLAUDE_CODE_LEAD)
        assert agent is not None and (agent.harness, agent.name, agent.model, agent.effort) == (
            "claude-code",
            "engine-lead",
            "claude-opus-5-5",
            "high",
        )

    def test_claude_codes_context_window_suffix_is_not_part_of_the_model(self) -> None:
        agent = harness_agent({**CLAUDE_CODE_LEAD, "ENGINE_AGENT_MODEL": "claude-opus-5-5[1m]"})
        assert agent is not None and agent.model == "claude-opus-5-5"

    def test_an_effort_claude_code_does_not_report_is_written_as_not_reported(self) -> None:
        environment = {key: value for key, value in CLAUDE_CODE_LEAD.items() if key != "CLAUDE_EFFORT"}
        agent = harness_agent(environment)
        assert agent is not None and agent.effort == "not-reported"

    def test_opencode_folds_the_effort_into_the_models_variant(self) -> None:
        agent = harness_agent(OPENCODE_LEAD)
        assert agent is not None and (agent.harness, agent.model, agent.effort) == ("opencode", "claude-opus-5-5", "max")
        plain = harness_agent({**OPENCODE_LEAD, "ENGINE_AGENT_MODEL": "moonshotai/kimi-k3.1-pro"})
        assert plain is not None and (plain.model, plain.effort) == ("moonshotai/kimi-k3.1-pro", "not-reported")

    @pytest.mark.parametrize(
        ("environment", "phrase"),
        [
            ({**CLAUDE_CODE_LEAD, "ENGINE_AGENT_NAME": ""}, "names engine-lead in full"),
            ({**CLAUDE_CODE_LEAD, "ENGINE_AGENT_NAME": "  "}, "names engine-lead in full"),
            ({key: value for key, value in CLAUDE_CODE_LEAD.items() if key != "ENGINE_AGENT_NAME"}, "ENGINE_AGENT_NAME is unset"),
            ({key: value for key, value in CLAUDE_CODE_LEAD.items() if key != "ENGINE_AGENT_MODEL"}, "ENGINE_AGENT_MODEL is unset"),
            ({**CLAUDE_CODE_LEAD, "OPENCODE": "1"}, "more than one harness"),
        ],
    )
    def test_inside_a_harness_the_agent_is_named_in_full_on_a_set_model(self, environment: dict[str, str], phrase: str) -> None:
        with pytest.raises(InvalidArgument, match=phrase):
            harness_agent(environment)


class TestResolving:
    def test_the_main_session_runs_under_engine_lead_at_its_version_with_harness_and_effort(self) -> None:
        assert resolve(CLAUDE_CODE_LEAD) == MadeByAgent(
            ENGINE, lead_citation(version_of(ENGINE_LEAD_UUID)), "claude-opus-5-5", "claude-code", "high"
        )

    def test_a_given_engine_replaces_the_repositorys(self) -> None:
        other = "11111111-1111-4111-8111-111111111111"
        assert resolve(CLAUDE_CODE_LEAD, engine_uuid=other).engine_uuid == other

    def test_a_named_agent_runs_under_its_own_definition_and_model(self) -> None:
        made_by = resolve({**CLAUDE_CODE_LEAD, "ENGINE_AGENT_NAME": "consideration-critic", "ENGINE_AGENT_MODEL": "claude-sonnet-5-5"})
        assert made_by.agent_definition.document_uuid == CRITIC.document_uuid and made_by.model == "claude-sonnet-5-5"

    def test_a_copy_rendered_for_a_further_model_is_its_definitions(self) -> None:
        assert definition_for("consideration-critic-claude-sonnet-5-5", "claude-sonnet-5-5", DEFINITIONS) == CRITIC

    def test_a_copy_named_for_another_model_than_the_one_running_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="no agent definition"):
            definition_for("consideration-critic-claude-sonnet-5-5", "claude-opus-5-5", DEFINITIONS)

    def test_an_agent_with_no_definition_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="`Explore`"):
            resolve({**CLAUDE_CODE_LEAD, "ENGINE_AGENT_NAME": "Explore"})

    def test_a_model_not_known_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="not a known model"):
            resolve({**CLAUDE_CODE_LEAD, "ENGINE_AGENT_MODEL": "claude-opus-4-6"})

    def test_an_untested_model_is_refused_only_where_tested_models_are_required(self) -> None:
        environment = {**OPENCODE_LEAD, "ENGINE_AGENT_MODEL": "zhipuai/glm-5.4"}
        assert resolve(environment).model == "zhipuai/glm-5.4"
        with pytest.raises(InvalidArgument, match="untested"):
            resolve(environment, supplied=context(tested_required=True))

    def test_an_untested_model_refused_in_an_official_repository_is_told_how_to_run_it_for_evaluation(self) -> None:
        opencode = {"OPENCODE": "1", "ENGINE_AGENT_NAME": "engine-lead", "ENGINE_AGENT_MODEL": "zhipuai/glm-5.4#high"}
        with pytest.raises(InvalidArgument, match="for evaluation, give it tested_since"):
            resolve(opencode, supplied=context(tested_required=True))
        evaluated = KnownModels({**TESTED, "zhipuai/glm-5.4": datetime.date(2026, 12, 30)}, frozenset())
        supplied = RecordingContext(ENGINE, DEFINITIONS, evaluated, True, "off", version_of)
        assert resolve(opencode, supplied=supplied).model == "zhipuai/glm-5.4"

    def test_the_agent_form_is_refused_where_no_harness_marks_the_shell(self) -> None:
        with pytest.raises(InvalidArgument, match="no harness marks this shell"):
            resolve({"ENGINE_AGENT_NAME": "engine-lead", "ENGINE_AGENT_MODEL": "claude-opus-5-5"})

    def test_with_neither_an_agent_nor_a_member_the_document_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="not given"):
            resolve({})

    def test_a_member_records_their_own_outside_a_harness(self) -> None:
        assert resolve({}, member_uuid=MEMBER, engine_uuid=ENGINE) == MadeByMember(ENGINE, MEMBER)
        assert resolve({}, member_uuid=MEMBER) == MadeByMember(None, MEMBER)

    @pytest.mark.parametrize("environment", [CLAUDE_CODE_LEAD, {"CLAUDECODE": "1"}, {"OPENCODE": "1"}])
    def test_a_member_is_refused_wherever_a_harness_marks_the_shell(self, environment: dict[str, str]) -> None:
        with pytest.raises(InvalidArgument, match="runs this command: an agent's document names the agent"):
            resolve(environment, member_uuid=MEMBER)

    def test_the_repository_is_not_read_for_a_member(self) -> None:
        def unread() -> RecordingContext:
            raise AssertionError("read")

        assert resolve_written_by({}, MEMBER, BriefGiven(), unread, None) == MadeByMember(None, MEMBER)

    @pytest.mark.parametrize(
        ("member_uuid", "engine_uuid", "phrase"), [("not-a-uuid", ENGINE, "--member-uuid"), (MEMBER, "x", "--engine-uuid")]
    )
    def test_a_malformed_uuid_is_refused(self, member_uuid: str, engine_uuid: str, phrase: str) -> None:
        with pytest.raises(InvalidArgument, match=phrase):
            resolve({}, member_uuid=member_uuid, engine_uuid=engine_uuid)


class TestADelegatesBrief:
    DELEGATE_SHELL: ClassVar[dict[str, str]] = {**CLAUDE_CODE_LEAD, "ENGINE_AGENT_NAME": "engine-delegate"}

    def test_off_records_nothing_and_refuses_what_is_given(self) -> None:
        assert resolve(self.DELEGATE_SHELL).brief is None
        with pytest.raises(InvalidArgument, match="records no delegate's brief"):
            resolve(self.DELEGATE_SHELL, given=BriefGiven(purpose="Review"))

    def test_purpose_summary_records_one_line(self) -> None:
        made_by = resolve(
            self.DELEGATE_SHELL, given=BriefGiven(purpose=" Review a diff "), supplied=context(brief_recording="purpose-summary")
        )
        assert made_by.brief == BriefRecorded(purpose="Review a diff")

    def test_full_brief_records_the_digest(self) -> None:
        made_by = resolve(self.DELEGATE_SHELL, given=BriefGiven(text="Do X.\n\n"), supplied=context(brief_recording="full-brief"))
        assert made_by.brief == BriefRecorded(sha256=brief_sha256("Do X."))

    @pytest.mark.parametrize(
        ("recording", "given", "phrase"),
        [
            ("purpose-summary", BriefGiven(), "give --purpose"),
            ("full-brief", BriefGiven(), "give --brief-file"),
            ("purpose-summary", BriefGiven(purpose="two\nlines"), "one line"),
            ("full-brief", BriefGiven(purpose="Review"), "give --brief-file"),
        ],
    )
    def test_a_setting_that_asks_for_what_was_not_given_is_refused(self, recording: str, given: BriefGiven, phrase: str) -> None:
        with pytest.raises(InvalidArgument, match=phrase):
            resolve(self.DELEGATE_SHELL, given=given, supplied=context(brief_recording=recording))

    def test_a_definition_that_is_not_a_delegate_takes_no_brief(self) -> None:
        with pytest.raises(InvalidArgument, match="a delegate's"):
            resolve(CLAUDE_CODE_LEAD, given=BriefGiven(purpose="Review"), supplied=context(brief_recording="purpose-summary"))
        assert resolve(CLAUDE_CODE_LEAD, supplied=context(brief_recording="full-brief")).brief is None

    def test_a_member_gives_no_brief(self) -> None:
        with pytest.raises(InvalidArgument, match="never a member's"):
            resolve({}, member_uuid=MEMBER, given=BriefGiven(purpose="Review"))

    def test_the_digest_ignores_surrounding_blank_lines_and_tells_briefs_apart(self) -> None:
        assert brief_sha256("\nDo X.\n\n") == brief_sha256("Do X.") != brief_sha256("Do Y.")

    def test_a_stored_file_holds_the_brief_and_reads_back(self) -> None:
        text = "Do X.\n\nThen Y."
        assert stored_brief_text(brief_file_text(text)) == "Do X.\n\nThen Y.\n"
        assert stored_brief_text("other: 1\n") is None and stored_brief_text("[") is None

    @pytest.mark.parametrize(
        "text", ["Read /Users/someone/x", "Read /home/someone/x", "Read /private/tmp/x", "Write to someone@example.com"]
    )
    def test_a_brief_holding_personal_data_is_refused_where_the_repository_holds_none(self, text: str) -> None:
        assert len(brief_content_problems(text, False, ())) == 1
        assert brief_content_problems(text, True, ()) == []

    def test_a_brief_using_a_forbidden_term_is_refused(self) -> None:
        assert brief_content_problems("Write the Widget", True, ("widget",)) == ["the brief uses the forbidden term `widget`"]
        assert brief_content_problems("Write the design", True, ("widget",)) == []


class TestTheRepository:
    def test_the_kernels_definitions_include_both_identities(self, tmp_path: Path) -> None:
        found = definition_documents(tmp_path)
        assert found["engine-lead"] == LEAD and found["engine-delegate"].title == "Engine Delegate"

    def test_a_repositorys_own_definition_replaces_the_kernels_of_its_slug(self, tmp_path: Path) -> None:
        directory = tmp_path / ".agent-definitions" / "agents"
        directory.mkdir(parents=True)
        text = "---\nagent_definition_uuid: 00000000-0000-4000-8000-0000000000e1\nagent_definition_slug: engine-lead\n"
        (directory / "engine-lead.md").write_text(text + 'title: "Our Lead"\n---\n\n# Our Lead\n', encoding="utf-8")
        assert definition_documents(tmp_path)["engine-lead"].title == "Our Lead"

    def test_the_engine_is_read_from_its_identity_file(self, tmp_path: Path) -> None:
        assert repository_engine_uuid(tmp_path) is None
        (tmp_path / "engine.yaml").write_text(f"engine_uuid: {ENGINE}\n", encoding="utf-8")
        assert repository_engine_uuid(tmp_path) == ENGINE
        (tmp_path / "engine.yaml").write_text("engine_uuid: [", encoding="utf-8")
        assert repository_engine_uuid(tmp_path) is None


class TestProblems:
    TITLES: ClassVar[dict[str, str]] = {ENGINE_LEAD_UUID: "Engine Lead"}

    def problems(self, value: Any, known: KnownModels | None = KNOWN, tested_required: bool = False) -> list[str]:
        def reference_problem(entry: Any) -> str | None:
            return (
                None if isinstance(entry, dict) and {"document_kind", "document_uuid", "document_title"} <= set(entry) else "is malformed"
            )

        checking = WrittenByContext(
            known, tested_required, reference_problem, self.TITLES.get, {ATTESTATION_UUID: "Earlier"}.get, lambda digest: digest == DIGEST
        )
        return written_by_problems(value, checking)

    def agent(self, **changes: Any) -> dict[str, Any]:
        cited = {"document_kind": "agent_definition", "document_uuid": ENGINE_LEAD_UUID, "document_title": "Engine Lead", "version": "v1"}
        value: dict[str, Any] = {"engine_uuid": ENGINE, "model": "claude-opus-5-5", "harness": "claude-code", "effort": "high"}
        value["agent_definition"] = {**cited, **changes.pop("cited", {})}
        return {**value, **changes}

    def attested(self) -> dict[str, Any]:
        return {"document_kind": "attestation", "document_uuid": ATTESTATION_UUID, "document_title": "Earlier"}

    def test_each_form_passes(self) -> None:
        assert self.problems(self.agent()) == []
        assert self.problems(self.agent(brief={"purpose": "Review a diff"})) == []
        assert self.problems(self.agent(brief={"sha256": DIGEST})) == []
        assert self.problems(self.agent(effort="not-known", attested_in=self.attested())) == []
        assert self.problems({"engine_uuid": ENGINE, "member_uuid": MEMBER}) == []
        assert self.problems({"not_known_because": "predates-field"}) == []
        assert self.problems({"engine_uuid": ENGINE, "not_known_because": "predates-named-agents"}) == []

    @pytest.mark.parametrize(
        "value",
        [
            "engine-lead",
            {},
            {"engine_uuid": ENGINE},
            {"member_uuid": MEMBER, "model": "claude-opus-5-5"},
            {"member_uuid": MEMBER, "not_known_because": "predates-field"},
            {"agent_definition": {}, "model": "claude-opus-5-5"},
            {"agent_definition": {}, "model": "claude-opus-5-5", "harness": "claude-code"},
        ],
    )
    def test_anything_but_exactly_one_form_is_refused(self, value: Any) -> None:
        assert len(self.problems(value)) == 1

    @pytest.mark.parametrize(
        ("value", "phrase"),
        [
            ({"engine_uuid": "x", "member_uuid": MEMBER}, "writing engine's version 4"),
            ({"member_uuid": "x"}, "member's version 4"),
            ({"not_known_because": "lost"}, "predates-field, predates-named-agents"),
        ],
    )
    def test_each_malformed_part_is_named(self, value: Any, phrase: str) -> None:
        problems = self.problems(value)
        assert len(problems) == 1 and phrase in problems[0]

    @pytest.mark.parametrize(
        ("changes", "phrase"),
        [
            ({"cited": {"document_kind": "guideline"}}, "names an agent_definition"),
            ({"cited": {"version": None}}, "names the definition's version"),
            ({"cited": {"version": "latest"}}, "names the definition's version"),
            ({"cited": {"document_uuid": "00000000-0000-4000-8000-000000000009"}}, "names no agent definition"),
            ({"cited": {"document_title": "Lead"}}, "`Engine Lead`"),
            ({"agent_definition": "engine-lead"}, "a reference object, is malformed"),
            ({"model": "gpt-5"}, "`gpt-5` is not a known model"),
            ({"harness": "cursor"}, "harness is one of claude-code, opencode"),
            ({"effort": "High"}, "the effort the harness reported"),
            ({"effort": "not-known"}, "only on a backfill"),
            ({"brief": {"purpose": "a", "sha256": DIGEST}}, "holds purpose, a line of text, or sha256"),
            ({"brief": {"purpose": "two\nlines"}}, "one line of text"),
            ({"brief": {"sha256": "abc"}}, "64 lowercase hex digits"),
            ({"brief": {"sha256": "b" * 64}}, "names no brief stored"),
            ({"attested_in": {"document_kind": "attestation"}}, "attested_in, a reference object, is malformed"),
            (
                {"attested_in": {"document_kind": "decision", "document_uuid": ATTESTATION_UUID, "document_title": "Earlier"}},
                "names an attestation",
            ),
            (
                {"attested_in": {"document_kind": "attestation", "document_uuid": ENGINE, "document_title": "Earlier"}},
                "names no attestation",
            ),
            ({"attested_in": {"document_kind": "attestation", "document_uuid": ATTESTATION_UUID, "document_title": "Later"}}, "`Earlier`"),
        ],
    )
    def test_each_wrong_agent_part_is_named(self, changes: dict[str, Any], phrase: str) -> None:
        problems = self.problems(self.agent(**changes))
        assert len(problems) == 1 and phrase in problems[0]

    def test_an_untested_model_is_reported_only_where_tested_models_are_required(self) -> None:
        assert self.problems(self.agent(model="zhipuai/glm-5.4")) == []
        (problem,) = self.problems(self.agent(model="zhipuai/glm-5.4"), tested_required=True)
        assert "untested" in problem

    def test_a_model_is_not_judged_where_the_list_cannot_be_read(self) -> None:
        assert self.problems(self.agent(model="gpt-5"), known=None) == []


class TestLint:
    CITED: ClassVar[str] = (
        f'{{document_kind: agent_definition, document_uuid: {ENGINE_LEAD_UUID}, document_title: "Engine Lead", version: v1}}'
    )

    def write_change(self, root: Path, written_by: str, slug: str = "a-change", number: int = 1) -> Path:
        path = root / "changes" / "2026" / "12" / "08" / f"{slug}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f'---\nchange_uuid: 01a2a000-0000-7000-8000-00000000000{number}\nchange_slug: {slug}\ntitle: "A change {number}"\n'
            f"document_schema_version: 2\nscope: {{scope_kind: repository-wide}}\nconcerns: [privacy]\nwritten_by: {written_by}\n---\n\n"
            f"# A change {number}\n\n## Change\n\nA.\n\n## Rationale\n\nB.\n\n## Consequences\n\nC.\n",
            encoding="utf-8",
        )
        return path

    def found(self, root: Path, *checks: str) -> list[str]:
        wanted = checks or ("WRITTEN_BY", "FIELDS_ALLOWED")
        return sorted(f for f in check_ids(lint(root, notices=True)) if f in wanted)

    def test_an_agent_form_naming_the_kernels_engine_lead_passes(self, engine_repository: Path) -> None:
        self.write_change(
            engine_repository, f"{{agent_definition: {self.CITED}, model: claude-opus-5-5, harness: claude-code, effort: high}}"
        )
        assert self.found(engine_repository) == []

    def test_the_old_agent_form_without_harness_and_effort_is_reported(self, engine_repository: Path) -> None:
        self.write_change(engine_repository, f"{{agent_definition: {self.CITED}, model: claude-opus-5-5}}")
        assert self.found(engine_repository) == ["WRITTEN_BY"]

    def test_a_model_not_known_is_reported(self, engine_repository: Path) -> None:
        self.write_change(engine_repository, f"{{agent_definition: {self.CITED}, model: a-model, harness: claude-code, effort: high}}")
        assert self.found(engine_repository) == ["WRITTEN_BY"]

    def test_an_untested_model_is_reported_in_an_official_repository(self, engine_repository: Path) -> None:
        self.write_change(engine_repository, f"{{agent_definition: {self.CITED}, model: zhipuai/glm-5.4, harness: opencode, effort: high}}")
        assert self.found(engine_repository) == ["WRITTEN_BY"]

    def test_a_model_a_repository_adds_is_known_there(self, engine_repository: Path) -> None:
        (engine_repository / ".engine-harness.yaml").write_text("known_models: [ollama/qwen2.5:3b]\n", encoding="utf-8")
        self.write_change(
            engine_repository, f"{{agent_definition: {self.CITED}, model: ollama/qwen2.5:3b, harness: opencode, effort: high}}"
        )
        assert "not a known model" not in str(lint(engine_repository))

    def test_a_change_naming_only_its_engine_is_reported(self, engine_repository: Path) -> None:
        self.write_change(engine_repository, f"{{engine_uuid: {ENGINE}}}")
        assert self.found(engine_repository) == ["WRITTEN_BY"]

    def test_a_change_without_the_field_is_missing_it(self, engine_repository: Path) -> None:
        path = self.write_change(engine_repository, f"{{member_uuid: {MEMBER}}}")
        path.write_text(path.read_text().replace(f"written_by: {{member_uuid: {MEMBER}}}\n", ""))
        assert self.found(engine_repository) == ["FIELDS_ALLOWED"]

    def test_a_stored_brief_cited_by_two_documents_is_reported_as_reused(self, engine_repository: Path) -> None:
        text = "Review the diff."
        digest = brief_sha256(text)
        (engine_repository / "briefs").mkdir()
        (engine_repository / "briefs" / f"{digest}.yaml").write_text(brief_file_text(text), encoding="utf-8")
        value = (
            f"{{agent_definition: {self.CITED}, model: claude-opus-5-5, harness: claude-code, effort: high, brief: {{sha256: {digest}}}}}"
        )
        self.write_change(engine_repository, value)
        assert self.found(engine_repository, "WRITTEN_BY", "BRIEF_STORED", "BRIEF_REUSED") == []
        self.write_change(engine_repository, value, "another-change", 2)
        assert self.found(engine_repository, "WRITTEN_BY", "BRIEF_STORED", "BRIEF_REUSED") == ["BRIEF_REUSED"]

    def test_an_official_repositorys_document_citing_a_brief_kept_elsewhere_passes(self, engine_repository: Path) -> None:
        value = (
            f"{{agent_definition: {self.CITED}, model: claude-opus-5-5, harness: claude-code, effort: high, brief: {{sha256: {DIGEST}}}}}"
        )
        self.write_change(engine_repository, value)
        assert self.found(engine_repository, "WRITTEN_BY", "BRIEF_STORED") == []
        self.write_change(engine_repository, value, "another-change", 2)
        assert self.found(engine_repository, "WRITTEN_BY", "BRIEF_STORED", "BRIEF_REUSED") == ["BRIEF_REUSED"]

    def test_a_workspaces_document_citing_a_brief_not_stored_there_is_reported(self, engine_repository: Path) -> None:
        lint_settings = engine_repository / ".engine-lint.yaml"
        lint_settings.write_text(lint_settings.read_text() + "workspace_identity_file: workspace.yaml\n")
        self.write_change(
            engine_repository,
            f"{{agent_definition: {self.CITED}, model: claude-opus-5-5, harness: claude-code, effort: high, brief: {{sha256: {DIGEST}}}}}",
        )
        assert any("names no brief stored" in f.message for f in lint(engine_repository) if f.check_id == "WRITTEN_BY")

    @pytest.mark.parametrize(
        ("name", "text"),
        [
            (f"{'0' * 64}.yaml", brief_file_text("Review the diff.")),
            (f"{brief_sha256('Read /Users/x')}.yaml", brief_file_text("Read /Users/x")),
            ("notes.txt", "free text"),
        ],
    )
    def test_a_stored_brief_misnamed_or_holding_personal_data_is_reported(self, engine_repository: Path, name: str, text: str) -> None:
        (engine_repository / "briefs").mkdir()
        (engine_repository / "briefs" / name).write_text(text, encoding="utf-8")
        assert "BRIEF_STORED" in check_ids(lint(engine_repository))


class TestTheCommand:
    ASSUMPTION: ClassVar[list[str]] = [
        "assumption",
        "--slug",
        "a-limit",
        "--title",
        "A limit",
        "--gap-kind",
        "missing-requirement",
        "--loss-if-wrong",
        "none",
    ]
    BACKLOG: ClassVar[list[str]] = [
        "backlog",
        "--slug",
        "b",
        "--title",
        "B",
        "--trigger",
        "on-request",
        "--category",
        "gap",
        "--concern",
        "privacy",
    ]

    def new(self, root: Path, *arguments: str) -> int:
        return document_cli.main(["new", "--root", str(root), *arguments])

    def test_the_main_sessions_assumption_is_stamped_from_the_clock_and_names_engine_lead_harness_and_effort(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr(document_cli, "now", lambda: datetime.datetime(2026, 12, 9, 8, 30, 5, tzinfo=datetime.UTC))
        assert self.new(engine_repository, *self.ASSUMPTION) == 0
        path = engine_repository / capsys.readouterr().out.strip()
        assert path.name == "2026-12-09-a-limit.md" and "assumed_at: 2026-12-09T08:30:05Z\n" in path.read_text()
        made_by = header(path)["written_by"]
        assert made_by["agent_definition"]["document_uuid"] == ENGINE_LEAD_UUID and made_by["model"] == "claude-opus-5-5"
        assert (made_by["harness"], made_by["effort"]) == ("claude-code", "high")
        assert made_by["engine_uuid"] == repository_engine_uuid(engine_repository) is not None
        assert "WRITTEN_BY" not in check_ids(lint(engine_repository))

    def test_with_nothing_from_a_harness_and_no_member_the_document_is_refused(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        outside_a_harness(monkeypatch)
        assert self.new(engine_repository, *self.ASSUMPTION) == 2
        assert "not given" in capsys.readouterr().err and not (engine_repository / "assumptions").exists()

    def test_an_empty_agent_name_is_refused(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setenv("ENGINE_AGENT_NAME", "")
        assert self.new(engine_repository, *self.ASSUMPTION) == 2
        assert "names engine-lead in full" in capsys.readouterr().err

    def test_a_member_outside_a_harness_records_their_own_backlog_item(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        outside_a_harness(monkeypatch)
        index = header(engine_repository / "decisions" / "registry.md")["registry_uuid"]
        assert self.new(engine_repository, *self.BACKLOG, "--cites", index, "--member-uuid", MEMBER, "--engine-uuid", ENGINE) == 0
        written = header(engine_repository / capsys.readouterr().out.strip())
        assert written["written_by"] == {"engine_uuid": ENGINE, "member_uuid": MEMBER} and "discovered_by" not in written

    def test_a_member_inside_a_harness_is_refused(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new(engine_repository, *self.ASSUMPTION, "--member-uuid", MEMBER) == 2
        assert "an agent's document names the agent" in capsys.readouterr().err

    def test_an_official_repository_records_no_brief(
        self, engine_repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setenv("ENGINE_AGENT_NAME", "engine-delegate")
        assert self.new(engine_repository, *self.ASSUMPTION) == 0
        assert (
            header(engine_repository / capsys.readouterr().out.strip())["written_by"]["agent_definition"]["document_title"]
            == "Engine Delegate"
        )
        assert self.new(engine_repository, *self.ASSUMPTION[:2], "b-limit", *self.ASSUMPTION[3:], "--purpose", "Review") == 2
        assert "records no delegate's brief" in capsys.readouterr().err

    def keep_briefs_in(self, engine_repository: Path, tmp_path: Path, personal_data_permitted: bool = False) -> Path:
        """A workspace listed in this machine's directory, named in the official repository's git-ignored local file."""
        checkout = tmp_path / "member-workspace"
        checkout.mkdir()
        (checkout / "workspace.yaml").write_text(f"workspace_uuid: {BRIEFS_WORKSPACE}\nworkspace_slug: own\nworkspace_name: Own\n")
        if personal_data_permitted:
            (checkout / ".engine-lint.yaml").write_text("personal_data_permitted: true\nworkspace_identity_file: workspace.yaml\n")
        for arguments in (["init", "-q", "-b", "main"], ["add", "-A"]):
            subprocess.run(["git", "-C", str(checkout), *arguments], check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(checkout), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "w"],
            check=True,
            capture_output=True,
        )
        register_workspace(BRIEFS_WORKSPACE, checkout)
        (engine_repository / ".engine-harness.local.yaml").write_text(f"delegate_briefs_workspace_uuid: {BRIEFS_WORKSPACE}\n")
        return checkout

    def test_an_official_repositorys_brief_is_kept_in_the_named_workspace_and_cited_by_digest(
        self, engine_repository: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        checkout = self.keep_briefs_in(engine_repository, tmp_path)
        monkeypatch.setenv("ENGINE_AGENT_NAME", "engine-delegate")
        brief = tmp_path / "brief.md"
        brief.write_text("Review the diff.\n")
        assert self.new(engine_repository, *self.ASSUMPTION, "--brief-file", str(brief)) == 0
        made_by = header(engine_repository / capsys.readouterr().out.strip())["written_by"]
        digest = brief_sha256("Review the diff.")
        assert made_by["brief"] == {"sha256": digest}
        assert stored_brief_text((checkout / "briefs" / f"{digest}.yaml").read_text()) == "Review the diff.\n"
        assert not (engine_repository / "briefs").exists()
        assert not {"WRITTEN_BY", "BRIEF_STORED"} & set(check_ids(lint(engine_repository)))

    def test_with_a_workspace_named_a_delegate_in_an_official_repository_gives_its_brief(
        self, engine_repository: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self.keep_briefs_in(engine_repository, tmp_path)
        monkeypatch.setenv("ENGINE_AGENT_NAME", "engine-delegate")
        assert self.new(engine_repository, *self.ASSUMPTION) == 2
        assert "give --brief-file" in capsys.readouterr().err

    def test_a_named_workspace_this_machine_cannot_find_is_refused_and_nothing_is_written(
        self, engine_repository: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        (engine_repository / ".engine-harness.local.yaml").write_text(f"delegate_briefs_workspace_uuid: {BRIEFS_WORKSPACE}\n")
        monkeypatch.setenv("ENGINE_AGENT_NAME", "engine-delegate")
        brief = tmp_path / "brief.md"
        brief.write_text("Review the diff.\n")
        assert self.new(engine_repository, *self.ASSUMPTION, "--brief-file", str(brief)) == 2
        assert "not in this machine's workspace directory" in capsys.readouterr().err
        assert not (engine_repository / "assumptions").exists()

    @pytest.mark.parametrize(("permitted", "exit_code"), [(False, 2), (True, 0)])
    def test_a_brief_kept_in_a_workspace_meets_that_workspaces_rules(
        self,
        engine_repository: Path,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        permitted: bool,
        exit_code: int,
    ) -> None:
        self.keep_briefs_in(engine_repository, tmp_path, personal_data_permitted=permitted)
        monkeypatch.setenv("ENGINE_AGENT_NAME", "engine-delegate")
        brief = tmp_path / "brief.md"
        brief.write_text("Read /Users/someone/notes.\n")
        assert self.new(engine_repository, *self.ASSUMPTION, "--brief-file", str(brief)) == exit_code
        assert ("path on one machine" in capsys.readouterr().err) is not permitted

    def test_an_unreadable_brief_file_is_refused(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new(engine_repository, *self.ASSUMPTION, "--brief-file", str(engine_repository / "absent.md")) == 2
        assert "cannot be read" in capsys.readouterr().err

    @pytest.mark.parametrize("removed", ["--discovered-by", "--written-by-engine-uuid", "--assumed-by-agent-name"])
    def test_the_old_arguments_are_gone(self, engine_repository: Path, removed: str) -> None:
        with pytest.raises(SystemExit):
            self.new(engine_repository, *self.ASSUMPTION, removed, "x")


class TestAttestedGroups:
    AGENT: ClassVar[dict[str, Any]] = {
        "agent_definition": {"document_kind": "agent_definition"},
        "model": "m",
        "harness": "h",
        "effort": "e",
    }
    FIRST, SECOND = "00000000-0000-4000-8000-0000000000c1", "00000000-0000-4000-8000-0000000000c2"

    def test_listed_groups_and_one_remaining_group_are_read_in_order(self) -> None:
        groups, problems = attested_groups(
            [{"applies_to": [self.FIRST, self.SECOND], "written_by": self.AGENT}, {"applies_to": "remaining", "written_by": self.AGENT}]
        )
        assert problems == []
        assert [group.document_uuids for group in groups] == [(self.FIRST, self.SECOND), None]

    @pytest.mark.parametrize(
        ("value", "problem"),
        [
            (None, "list of groups"),
            ([], "list of groups"),
            ([{"written_by": AGENT}], "list of groups"),
            ([{"applies_to": "remaining", "written_by": {"member_uuid": MEMBER}}], "an agent form"),
            ([{"applies_to": "remaining", "written_by": {**AGENT, "attested_in": {}}}], "without attested_in"),
            ([{"applies_to": [], "written_by": AGENT}], "non-empty list of document UUIDs"),
            ([{"applies_to": ["not-a-uuid"], "written_by": AGENT}], "non-empty list of document UUIDs"),
            ([{"applies_to": [FIRST], "written_by": AGENT}, {"applies_to": [FIRST], "written_by": AGENT}], "in more than one"),
            ([{"applies_to": "remaining", "written_by": AGENT}, {"applies_to": "remaining", "written_by": AGENT}], "at most one group"),
        ],
    )
    def test_a_malformed_statement_reads_as_no_groups_and_says_why(self, value: Any, problem: str) -> None:
        groups, problems = attested_groups(value)
        assert groups == ()
        assert any(problem in found for found in problems)
