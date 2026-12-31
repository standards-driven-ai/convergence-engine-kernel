"""Known models (`guideline:model-pinning` § Known Models), an identity definition (`agent-definition:engine-delegate`),
where a delegate's brief setting is read, and the attestation kind with its checks."""

import datetime
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.group_configuration.reading import brief_recording_for, forbidden_terms_of, is_workspace_repository
from convergence_engine_kernel.harness.definitions import AgentDefinition, parse_agent_definition
from convergence_engine_kernel.harness.installations import CLAUDE_CODE, OPENCODE
from convergence_engine_kernel.harness.known_models import (
    KnownModels,
    NormalisedModel,
    kernel_known_models_from,
    known_models,
    normalised_model,
    repository_additions_from,
)
from convergence_engine_kernel.harness.renderers import render_agent_files
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.known_model_checks import PINS_SOURCE, check_known_models
from convergence_engine_kernel.lint.written_by_checks import run_models
from tests.agent_definition_texts import as_document
from tests.conftest import check_ids, lint

PINNED_ON = datetime.date(2026, 12, 9)
KNOWN = KnownModels({"claude-opus-5-5": PINNED_ON}, frozenset({"zhipuai/glm-5.4"}))


def definition(model: str | None = None, harness_models: tuple[tuple[str, str], ...] = ()) -> AgentDefinition:
    return AgentDefinition("reader", "Reads.", model, None, None, "Read.", harness_models=harness_models)


class TestTheKernelsList:
    def test_a_model_with_a_date_is_tested_and_one_without_is_not(self) -> None:
        raw = {"known_models": {"claude-opus-5-5": {"tested_since": PINNED_ON}, "zhipuai/glm-5.4": {}}}
        assert kernel_known_models_from(raw) == KNOWN
        assert KNOWN.all == {"claude-opus-5-5", "zhipuai/glm-5.4"}

    @pytest.mark.parametrize(
        "raw",
        [
            None,
            {"models": {}},
            {"known_models": ["claude-opus-5-5"]},
            {"known_models": {"claude-opus-5-5": {"tested": PINNED_ON}}},
            {"known_models": {"claude-opus-5-5": {"tested_since": "soon"}}},
            {"known_models": {"claude-opus-5-5": {"tested_since": datetime.datetime(2026, 12, 9, 1, 0)}}},
            {"known_models": {"": {}}},
        ],
    )
    def test_a_malformed_list_is_refused(self, raw: object) -> None:
        with pytest.raises(MalformedDocument):
            kernel_known_models_from(raw)

    def test_a_tested_model_may_stand_on_a_members_statement(self) -> None:
        raw = {"known_models": {"claude-fable-5-2": {"tested_since": PINNED_ON, "tested_basis": "member-statement"}}}
        parsed = kernel_known_models_from(raw)
        assert parsed.tested == {"claude-fable-5-2": PINNED_ON} and parsed.stated == {"claude-fable-5-2"}
        assert kernel_known_models_from({"known_models": {"claude-fable-5-2": {"tested_since": PINNED_ON}}}).stated == set()

    @pytest.mark.parametrize(
        "entry",
        [{"tested_basis": "member-statement"}, {"tested_since": PINNED_ON, "tested_basis": "a-hunch"}],
    )
    def test_a_basis_without_a_date_or_outside_its_vocabulary_is_refused(self, entry: dict[str, object]) -> None:
        with pytest.raises(MalformedDocument, match="tested_basis"):
            kernel_known_models_from({"known_models": {"claude-fable-5-2": entry}})

    def test_the_shipped_list_tests_the_models_run_or_stated_used_and_leaves_the_rest_for_evaluation(self) -> None:
        shipped = known_models(Path(__file__).resolve().parents[1])
        assert frozenset(shipped.tested) == {"claude-opus-5-5", "claude-fable-5-2", "claude-sonnet-5-5", "claude-haiku-5-5"}
        assert shipped.stated == {"claude-fable-5-2", "claude-sonnet-5-5", "claude-haiku-5-5"}
        # Kimi stays OpenCode's default pin, untested until a run for evaluation uses it.
        assert {"moonshotai/kimi-k3.1-pro", "zhipuai/glm-5.4"} <= shipped.untested

    def test_a_model_the_branch_gives_tested_since_is_tested_there(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        # A run for evaluation: the kernel's list on the branch gives the model its date, so the run's documents are accepted.
        (tmp_path / "known-models.yaml").write_text("known_models:\n  moonshotai/kimi-k3.1-pro: {tested_since: 2026-12-30}\n")
        monkeypatch.setattr("convergence_engine_kernel.harness.known_models.kernel_data_root", lambda: tmp_path)
        assert known_models(tmp_path).tested == {"moonshotai/kimi-k3.1-pro": datetime.date(2026, 12, 30)}


class TestARepositorysAdditions:
    def test_additions_are_known_and_never_tested(self, tmp_path: Path) -> None:
        (tmp_path / ".engine-harness.yaml").write_text("known_models: [ollama/qwen2.5:3b, claude-opus-5-5]\n", encoding="utf-8")
        found = known_models(tmp_path)
        assert "ollama/qwen2.5:3b" in found.untested and "ollama/qwen2.5:3b" not in found.tested
        assert "claude-opus-5-5" in found.tested and "claude-opus-5-5" not in found.untested

    def test_a_repository_with_no_additions_knows_the_kernels_list(self, tmp_path: Path) -> None:
        assert "ollama/qwen2.5:3b" not in known_models(tmp_path).all

    @pytest.mark.parametrize("raw", [{"known_models": "a-model"}, {"known_models": [""]}, {"known_models": [3]}])
    def test_malformed_additions_are_refused(self, raw: object) -> None:
        with pytest.raises(MalformedDocument):
            repository_additions_from(raw)

    def test_no_key_adds_nothing(self) -> None:
        assert repository_additions_from({"models": {}}) == frozenset()
        assert repository_additions_from(None) == frozenset()


class TestNormalising:
    @pytest.mark.parametrize(
        ("harness", "reported", "expected"),
        [
            (CLAUDE_CODE, "claude-opus-4-6[1m]", NormalisedModel("claude-opus-4-6", None)),
            (CLAUDE_CODE, " claude-opus-5-5 ", NormalisedModel("claude-opus-5-5", None)),
            (OPENCODE, "anthropic/claude-opus-5-5#max", NormalisedModel("claude-opus-5-5", "max")),
            (OPENCODE, "anthropic/claude-opus-5-5", NormalisedModel("claude-opus-5-5", None)),
            (OPENCODE, "zhipuai/glm-5.4#high", NormalisedModel("zhipuai/glm-5.4", "high")),
            (OPENCODE, "anthropic/other-model", NormalisedModel("anthropic/other-model", None)),
            ("another-harness", "claude-opus-5-5[1m]", NormalisedModel("claude-opus-5-5[1m]", None)),
        ],
    )
    def test_each_harness_form_becomes_the_kernels_id(self, harness: str, reported: str, expected: NormalisedModel) -> None:
        assert normalised_model(harness, reported) == expected


class TestTheCheck:
    def test_known_pins_and_definitions_pass(self) -> None:
        defined = [("agents/reader.md", definition("claude-opus-5-5", ((OPENCODE, "zhipuai/glm-5.4#high"),)))]
        assert check_known_models(KNOWN, ["claude-opus-5-5"], defined, None) == []

    def test_a_pin_not_known_is_reported(self) -> None:
        assert [(f.path, f.check_id) for f in check_known_models(KNOWN, ["a-model"], [], None)] == [(PINS_SOURCE, "KNOWN_MODELS")]

    def test_a_definitions_model_and_harness_model_not_known_are_reported(self) -> None:
        defined = [("agents/reader.md", definition("a-model", ((OPENCODE, "anthropic/claude-b-model#max"),)))]
        found = check_known_models(KNOWN, [], defined, None)
        assert [f.path for f in found] == ["agents/reader.md", "agents/reader.md"]
        assert "as `claude-b-model`" in found[1].message

    def test_a_tested_model_no_recorded_run_used_is_reported_only_in_the_kernel(self) -> None:
        assert check_known_models(KNOWN, [], [], None) == []
        found = check_known_models(KNOWN, [], [], [])
        assert check_ids(found) == ["KNOWN_MODELS"] * len(KNOWN.tested)
        assert check_known_models(KNOWN, [], [], list(KNOWN.tested)) == []

    def test_a_model_tested_on_a_members_statement_needs_no_recorded_run(self) -> None:
        stated = KnownModels({"claude-opus-5-5": PINNED_ON, "claude-fable-5-2": PINNED_ON}, frozenset(), frozenset({"claude-fable-5-2"}))
        assert check_known_models(stated, [], [], ["claude-opus-5-5"]) == []
        assert [f.message for f in check_known_models(stated, [], [], [])] == [
            "`claude-opus-5-5` has tested_since, and no document here was made by a run on it"
        ]

    def test_a_pinned_model_no_run_used_is_known_and_untested_without_a_finding(self) -> None:
        assert check_known_models(KNOWN, ["zhipuai/glm-5.4"], [], list(KNOWN.tested)) == []

    def test_lint_reports_a_definition_naming_a_model_not_known(self, engine_repository: Path) -> None:
        agents = engine_repository / ".agent-definitions" / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        text = as_document("---\nname: reader\ndescription: Reads.\nmodel: a-model\n---\nRead.\n")
        (agents / "reader.md").write_text(text, encoding="utf-8")
        assert "KNOWN_MODELS" in check_ids(lint(engine_repository))


class TestAnIdentity:
    DELEGATE = as_document(
        "---\nname: engine-delegate\ndescription: A subagent given a brief.\nidentity: true\n---\nIt follows its brief.\n"
    )

    def test_an_identity_parses_and_renders_nowhere(self) -> None:
        parsed = parse_agent_definition("engine-delegate", self.DELEGATE)
        assert parsed.identity
        assert render_agent_files(CLAUDE_CODE, parsed, {}) == []
        assert render_agent_files(OPENCODE, parsed, {}) == []

    def test_a_definition_is_not_an_identity_unless_it_says_so(self) -> None:
        parsed = parse_agent_definition("helper", as_document("---\nname: helper\ndescription: Helps.\n---\nHelp.\n"))
        assert not parsed.identity
        assert render_agent_files(CLAUDE_CODE, parsed, {}) != []

    @pytest.mark.parametrize(
        ("old", "new"), [("identity: true", "identity: yes-please"), ("identity: true", "identity: true\ntools: [read]")]
    )
    def test_an_identity_that_is_not_a_flag_or_limits_tools_is_refused(self, old: str, new: str) -> None:
        with pytest.raises(MalformedDocument):
            parse_agent_definition("engine-delegate", self.DELEGATE.replace(old, new, 1))

    def test_the_kernel_ships_both_identities(self) -> None:
        agents = Path(__file__).resolve().parents[1] / ".kernel-agent-definitions" / "agents"
        for name in ("engine-lead", "engine-delegate"):
            assert parse_agent_definition(name, (agents / f"{name}.md").read_text(encoding="utf-8")).identity


class TestWhereTheBriefSettingIsRead:
    def write_lint_settings(self, root: Path, extra: str = "") -> None:
        (root / ".engine-lint.yaml").write_text(f"forbidden_terms:\n  - {{term: widget, use: design}}\n{extra}", encoding="utf-8")

    def test_an_official_repository_records_no_brief(self, tmp_path: Path) -> None:
        self.write_lint_settings(tmp_path)
        (tmp_path / "group-configuration.yaml").write_text("advanced:\n  recording:\n    delegate_brief: full-brief\n", encoding="utf-8")
        assert not is_workspace_repository(tmp_path)
        assert brief_recording_for(tmp_path) == "off"

    def test_an_official_repository_records_the_full_brief_where_a_local_file_names_a_workspace(self, tmp_path: Path) -> None:
        self.write_lint_settings(tmp_path)
        (tmp_path / ".engine-harness.local.yaml").write_text("delegate_briefs_workspace_uuid: 00000000-0000-4000-8000-0000000000e1\n")
        assert brief_recording_for(tmp_path) == "full-brief"

    @pytest.mark.parametrize(
        "text",
        ["delegate_briefs_workspace_uuid: ../my-workspace\n", "briefs_directory: /somewhere\n", "- a list\n"],
    )
    def test_a_local_file_naming_anything_but_a_workspace_uuid_is_refused(self, tmp_path: Path, text: str) -> None:
        (tmp_path / ".engine-harness.local.yaml").write_text(text)
        with pytest.raises(MalformedDocument):
            brief_recording_for(tmp_path)

    def test_a_workspace_is_told_apart_and_its_terms_read(self, tmp_path: Path) -> None:
        self.write_lint_settings(tmp_path, "workspace_identity_file: workspace.yaml\n")
        assert is_workspace_repository(tmp_path)
        assert forbidden_terms_of(tmp_path) == ("widget",)


ATTESTATION = """---
attestation_uuid: 00000000-0000-4000-8000-0000000000a1
attestation_slug: 2026-12-28-what-made-the-records
title: "What made the records"
document_schema_version: 2
scope: {{scope_kind: repository-wide}}
attested_on: 2026-12-28
attested_by_member_uuid: 00000000-0000-4000-8000-0000000000b1
states_written_by: {states}
---

# What made the records

## Statement

- The main session made them.
"""
LEAD = '{document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1}'


class TestAnAttestation:
    def write(self, root: Path, states: str) -> None:
        home = root / "attestations"
        home.mkdir(exist_ok=True)
        text = ATTESTATION.format(states=states)
        (home / "2026-12-28-what-made-the-records.md").write_text(text, encoding="utf-8")
        config = root / ".engine-lint.yaml"
        if "attestations" not in config.read_text(encoding="utf-8"):
            config.write_text(config.read_text(encoding="utf-8").replace("governed_dirs:\n", "governed_dirs:\n  - attestations\n"))

    def found(self, root: Path) -> list[str]:
        return sorted(f for f in check_ids(lint(root)) if f.startswith("ATTESTATION"))

    def test_an_unsigned_attestation_stating_an_agent_form_is_pending(self, engine_repository: Path) -> None:
        agent = f"{{agent_definition: {LEAD}, model: claude-opus-5-5, harness: claude-code, effort: medium}}"
        self.write(engine_repository, f"[{{applies_to: remaining, written_by: {agent}}}]")
        assert self.found(engine_repository) == ["ATTESTATION_UNSIGNED"]

    @pytest.mark.parametrize(
        "states",
        [
            "[{applies_to: remaining, written_by: {member_uuid: 00000000-0000-4000-8000-0000000000b1}}]",
            "[{applies_to: remaining, written_by: {not_known_because: predates-field}}]",
            f"[{{applies_to: remaining, written_by: {{agent_definition: {LEAD}, model: a-model, harness: claude-code, effort: high}}}}]",
            f"{{agent_definition: {LEAD}, model: claude-opus-5-5, harness: claude-code, effort: high}}",
            f"[{{applies_to: [00000000-0000-4000-8000-0000000000c9], written_by: {{agent_definition: {LEAD}, model: claude-opus-5-5, "
            "harness: claude-code, effort: high}}]",
        ],
    )
    def test_an_attestation_stating_anything_but_valid_groups_of_known_documents_is_reported(
        self, engine_repository: Path, states: str
    ) -> None:
        self.write(engine_repository, states)
        assert "ATTESTATION" in self.found(engine_repository)


class TestRunModels:
    """Which models made documents here in a run the harness reported: what makes a model tested in the kernel."""

    AGENT = "agent_definition: " + LEAD.replace("{", "{{").replace("}", "}}") + ", model: {model}, harness: claude-code, effort: medium"
    ATTESTED = '{document_kind: attestation, document_uuid: 00000000-0000-4000-8000-0000000000a1, document_title: "Earlier"}'

    def models(self, values: dict[str, tuple[str, str]]) -> frozenset[str]:
        summaries = [
            DocumentSummary(path, kind, kind, "s", f"00000000-0000-4000-8000-00000000000{i}")
            for i, (path, (kind, _)) in enumerate(values.items())
        ]
        texts = {path: f"---\nwritten_by: {value}\n---\n" for path, (_, value) in values.items()}
        return run_models(summaries, texts.__getitem__, kernel_kinds())

    def test_a_harness_written_agent_form_counts_its_model(self) -> None:
        found = self.models(
            {
                "changes/a.md": ("change", "{" + self.AGENT.format(model="claude-opus-5-5") + "}"),
                "backlog/b.md": ("backlog_item", "{" + self.AGENT.format(model="claude-sonnet-5-5") + "}"),
            }
        )
        assert found == {"claude-opus-5-5", "claude-sonnet-5-5"}

    def test_a_backfill_a_member_a_maker_not_known_and_another_kind_count_nothing(self) -> None:
        backfilled = "{" + self.AGENT.format(model="claude-opus-5-5") + f", attested_in: {self.ATTESTED}}}"
        found = self.models(
            {
                "changes/a.md": ("change", backfilled),
                "changes/b.md": ("change", "{member_uuid: 00000000-0000-4000-8000-0000000000b1}"),
                "changes/c.md": ("change", "{not_known_because: predates-field}"),
                "decisions/d.md": ("decision", "{" + self.AGENT.format(model="claude-haiku-5-5") + "}"),
            }
        )
        assert found == frozenset()
