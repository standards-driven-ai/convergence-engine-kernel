"""Capability grades: pinned per discipline and harness, several models a grade, `standard` a per-discipline tag,
replaced by a repository, resolved past the models a person lacks with every fallback named; rendered into agent
definitions, a copy per further model for the lead to choose; the consideration procedure and its shipped agents; and
the guardrail reviewers' model on OpenCode."""

import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.harness import cli as harness_cli
from convergence_engine_kernel.harness.definitions import AgentDefinition, parse_agent_definition
from convergence_engine_kernel.harness.install import capability_grades, install, read_definitions, read_grade_models
from convergence_engine_kernel.harness.installations import CLAUDE_CODE, OPENCODE
from convergence_engine_kernel.harness.model_grades import (
    GRADE_FALLBACK_ORDER_KEY,
    GRADE_FALLBACK_ORDERS,
    LESS_CAPABLE_FIRST,
    MORE_CAPABLE_FIRST,
    GradeModels,
    GradePins,
    fallback_grades,
    grade_pins_from,
    merged_pins,
    standard_grades_from,
    unavailable_models_from,
)
from convergence_engine_kernel.harness.renderers import render_agent, render_agent_files
from convergence_engine_kernel.procedures.definitions import DONE, SKIPPED, resolve_procedure
from convergence_engine_kernel.procedures.store import load_procedures
from convergence_engine_kernel.review.config import AgentModels
from convergence_engine_kernel.review.reviewers import plan_reviewer_files
from tests.conftest import configuration_path

KERNEL_ROOT = Path(__file__).resolve().parents[1]
GRADES = ("frontier", "advanced", "proficient", "light")
FABLE, OPUS, SONNET, HAIKU, KIMI = (
    "claude-fable-5-2",
    "claude-opus-5-5",
    "claude-sonnet-5-5",
    "claude-haiku-5-5",
    "moonshotai/kimi-k3.1-pro",
)
GLM = "zhipuai/glm-5.4"
PINS: GradePins = {
    "default": {
        CLAUDE_CODE: {"frontier": (FABLE,), "advanced": (OPUS,), "proficient": (SONNET,), "light": (HAIKU,)},
        OPENCODE: {"advanced": (KIMI,)},
    },
    "software-implementation": {CLAUDE_CODE: {"light": (HAIKU, SONNET)}},
}
LEAD = """---
name: lead
description: Leads.
model_grade: frontier
---

Lead.
"""


def engine_harness_settings(root: Path) -> Path:
    """The engine-managed harness configuration file in `root`, its directory made."""
    path = configuration_path(root, "harness")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def local_harness_settings(root: Path) -> Path:
    """The person's git-ignored harness configuration file in `root`, its directory made."""
    path = configuration_path(root, "harness", "local")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def front_matter(text: str) -> dict[str, Any]:
    split = split_front_matter(text)
    assert split.front_matter_text is not None
    loaded = yaml.safe_load(split.front_matter_text)
    assert isinstance(loaded, dict)
    return loaded


def grade_models(
    unavailable: dict[str, frozenset[str]] | None = None, standards: dict[str, str] | None = None, fallback_order: str = MORE_CAPABLE_FIRST
) -> GradeModels:
    return GradeModels(
        PINS, standards or {"default": "advanced", "software-implementation": "proficient"}, unavailable or {}, GRADES, fallback_order
    )


def agent(grade: str | None = "frontier", model: str | None = None, **extra: Any) -> AgentDefinition:
    return AgentDefinition("lead", "Leads.", model, None, None, "Lead.\n", grade, **extra)


class TestPins:
    def test_a_files_pins_are_read_per_discipline_harness_and_grade(self) -> None:
        raw = {"default": {"claude-code": {"frontier": [FABLE]}}, "writing": {"opencode": {"light": [KIMI]}}}
        assert grade_pins_from(raw, "f", GRADES) == {
            "default": {CLAUDE_CODE: {"frontier": (FABLE,)}},
            "writing": {OPENCODE: {"light": (KIMI,)}},
        }

    def test_no_pins_is_empty(self) -> None:
        assert grade_pins_from(None, "f", GRADES) == {} and standard_grades_from(None, "f", GRADES) == {}

    @pytest.mark.parametrize(
        ("raw", "message"),
        [
            ([], "maps a discipline"),
            ({"Bad Name": {"claude-code": {"light": [HAIKU]}}}, "is not a discipline's slug"),
            ({"default": {"gemini-cli": {"light": ["x"]}}}, "maps a harness"),
            ({"default": {"claude-code": {}}}, "maps capability grades"),
            ({"default": {"claude-code": {"top": [OPUS]}}}, "top is not in registry:capability-grades"),
            ({"default": {"claude-code": {"light": []}}}, "non-empty list"),
            ({"default": {"claude-code": {"light": ["haiku"]}}}, "haiku is not a full model ID"),
            ({"default": {"opencode": {"light": ["kimi"]}}}, "kimi is not provider/model"),
            ({"default": {"claude-code": {"light": [HAIKU, HAIKU]}}}, "names a model twice"),
        ],
    )
    def test_malformed_pins_are_refused(self, raw: Any, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            grade_pins_from(raw, "f", GRADES)

    @pytest.mark.parametrize(("raw", "message"), [([], "maps a discipline"), ({"default": "top"}, "`top` is not in registry")])
    def test_malformed_standard_grades_are_refused(self, raw: Any, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            standard_grades_from(raw, "f", GRADES)

    def test_the_kernels_defaults_are_the_maintainers(self) -> None:
        models = read_grade_models(KERNEL_ROOT)
        assert capability_grades() == GRADES
        assert models.standard_grade("default") == "advanced"
        assert [models.resolve(CLAUDE_CODE, grade).models for grade in GRADES] == [(FABLE,), (OPUS,), (SONNET,), (HAIKU,)]
        assert models.resolve(OPENCODE, "advanced").models == (KIMI,)

    def test_unavailable_models_are_read_per_harness(self) -> None:
        assert unavailable_models_from({"claude-code": [FABLE]}, "f") == {CLAUDE_CODE: frozenset({FABLE})}

    @pytest.mark.parametrize("raw", [[], {"gemini-cli": []}, {"claude-code": FABLE}])
    def test_malformed_unavailable_models_are_refused(self, raw: Any) -> None:
        with pytest.raises(MalformedRecord):
            unavailable_models_from(raw, "f")

    def test_a_repository_replaces_only_the_lists_it_sets(self) -> None:
        merged = merged_pins(PINS, {"default": {CLAUDE_CODE: {"light": (SONNET,)}}, "writing": {OPENCODE: {"light": (KIMI,)}}})
        assert merged["default"][CLAUDE_CODE] == {"frontier": (FABLE,), "advanced": (OPUS,), "proficient": (SONNET,), "light": (SONNET,)}
        assert merged["writing"] == {OPENCODE: {"light": (KIMI,)}} and merged["software-implementation"] == PINS["software-implementation"]


class TestResolve:
    def test_a_grade_offers_its_models_the_first_by_default(self) -> None:
        resolved = grade_models().resolve(CLAUDE_CODE, "light", "software-implementation")
        assert (resolved.models, resolved.model, resolved.fell_back) == ((HAIKU, SONNET), HAIKU, False)

    def test_a_discipline_without_its_own_list_uses_the_default(self) -> None:
        assert grade_models().resolve(CLAUDE_CODE, "light", "writing").models == (HAIKU,)

    def test_standard_is_a_tag_per_discipline(self) -> None:
        models = grade_models()
        assert models.resolve(CLAUDE_CODE, "standard").grade == "advanced"
        assert models.resolve(CLAUDE_CODE, "standard", "software-implementation").model == SONNET
        assert "standard (proficient)" in models.resolve(CLAUDE_CODE, "standard", "software-implementation").describe()

    def test_an_unavailable_model_is_passed_over_within_the_grade(self) -> None:
        resolved = grade_models({CLAUDE_CODE: frozenset({HAIKU})}).resolve(CLAUDE_CODE, "light", "software-implementation")
        assert (resolved.models, resolved.passed_over, resolved.fell_through) == ((SONNET,), (HAIKU,), ())

    def test_a_grade_with_nothing_available_falls_to_the_next_grade_up_by_default(self) -> None:
        resolved = grade_models({CLAUDE_CODE: frozenset({SONNET})}).resolve(CLAUDE_CODE, "proficient")
        assert (resolved.grade, resolved.model, resolved.passed_over, resolved.fell_through) == (
            "advanced",
            OPUS,
            (SONNET,),
            ("proficient",),
        )
        assert resolved.describe() == (
            "claude-code default proficient: claude-opus-5-5 (nothing available at proficient, so advanced; passed over "
            "claude-sonnet-5-5, listed under harness.unavailable_models in the local settings)"
        )

    def test_less_capable_first_falls_to_the_next_grade_down(self) -> None:
        resolved = grade_models({CLAUDE_CODE: frozenset({SONNET})}, fallback_order=LESS_CAPABLE_FIRST).resolve(CLAUDE_CODE, "proficient")
        assert (resolved.grade, resolved.model, resolved.fell_through) == ("light", HAIKU, ("proficient",))

    def test_the_top_grade_with_nothing_falls_downward_in_either_order(self) -> None:
        for order in GRADE_FALLBACK_ORDERS:
            resolved = grade_models({CLAUDE_CODE: frozenset({FABLE})}, fallback_order=order).resolve(CLAUDE_CODE, "frontier")
            assert (resolved.grade, resolved.model, resolved.fell_through) == ("advanced", OPUS, ("frontier",))

    def test_the_lowest_grade_with_nothing_falls_upward(self) -> None:
        resolved = grade_models().resolve(OPENCODE, "light")
        assert (resolved.grade, resolved.model, resolved.fell_through) == ("advanced", KIMI, ("light", "proficient"))

    @pytest.mark.parametrize(
        ("order", "expected"),
        [
            (MORE_CAPABLE_FIRST, ["proficient", "advanced", "frontier", "light"]),
            (LESS_CAPABLE_FIRST, ["proficient", "light", "advanced", "frontier"]),
        ],
    )
    def test_the_fallback_order_tries_every_grade_once(self, order: str, expected: list[str]) -> None:
        assert fallback_grades(GRADES, "proficient", order) == expected

    def test_an_unknown_fallback_order_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="`sideways` is not a grade fallback order"):
            fallback_grades(GRADES, "advanced", "sideways")

    def test_the_fallback_orders_are_the_registry_options_values_and_its_default_is_more_capable_first(self) -> None:
        from convergence_engine_kernel.configuration.keys import kernel_configuration_keys
        from convergence_engine_kernel.configuration.sources import kernel_defaults_by_section

        setting = kernel_configuration_keys().named(GRADE_FALLBACK_ORDER_KEY)
        assert set(setting.values) == set(GRADE_FALLBACK_ORDERS)
        assert kernel_defaults_by_section()(setting.section)[setting.key] == MORE_CAPABLE_FIRST

    def test_nothing_available_anywhere_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="no model is available at any grade in opencode"):
            grade_models({OPENCODE: frozenset({KIMI})}).resolve(OPENCODE, "frontier")

    def test_an_unknown_grade_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="`top` is not a capability grade"):
            grade_models().resolve(CLAUDE_CODE, "top")

    def test_no_standard_grade_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="no grade is standard"):
            grade_models(standards={"writing": "light"}).resolve(CLAUDE_CODE, "standard", "coding")

    def test_every_grade_then_standard(self) -> None:
        assert [each.requested for each in grade_models().resolve_every_grade(CLAUDE_CODE)] == [*GRADES, "standard"]


class TestDefinitions:
    def test_an_agent_names_a_grade_and_a_discipline(self) -> None:
        text = LEAD.replace("model_grade: frontier", "model_grade: light\ndiscipline: software-implementation\nlead_chooses_model: true")
        parsed = parse_agent_definition("lead", text)
        assert (parsed.model_grade, parsed.discipline, parsed.lead_chooses_model) == ("light", "software-implementation", True)

    @pytest.mark.parametrize(
        ("line", "message"),
        [
            ("model_grade: frontier\nmodel: claude-opus-5-5", "never both"),
            ("model_grade: Top", "model_grade is a capability grade"),
            ("model: claude-opus-5-5\ndiscipline: writing", "beside model_grade"),
            ("model: claude-opus-5-5\nlead_chooses_model: true", "true only beside model_grade"),
            ("model_grade: light\nharness_models: {gemini-cli: x}", "harness_models names harnesses"),
            ("model_grade: light\nharness_models: [x]", "harness_models maps a harness"),
        ],
    )
    def test_malformed_model_fields_are_refused(self, line: str, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            parse_agent_definition("lead", LEAD.replace("model_grade: frontier", line))


class TestRender:
    @pytest.mark.parametrize(("harness", "model"), [(CLAUDE_CODE, FABLE), (OPENCODE, KIMI)])
    def test_a_grade_renders_as_its_first_model_named_in_the_file(self, harness: str, model: str) -> None:
        rendered = render_agent(harness, agent(), {}, grade_models())
        assert front_matter(rendered.text)["model"] == model
        assert "# Capability grade" in rendered.text

    def test_a_copy_per_further_model_when_the_lead_chooses(self) -> None:
        files = render_agent_files(
            CLAUDE_CODE, agent("light", discipline="software-implementation", lead_chooses_model=True), {}, grade_models()
        )
        assert [str(file.path) for file in files] == ["agents/lead.md", "agents/lead-claude-sonnet-5-5.md"]
        assert [front_matter(file.text)["model"] for file in files] == [HAIKU, SONNET]
        assert front_matter(files[1].text)["name"] == "lead-claude-sonnet-5-5"

    def test_no_copies_unless_the_lead_chooses(self) -> None:
        assert len(render_agent_files(CLAUDE_CODE, agent("light", discipline="software-implementation"), {}, grade_models())) == 1

    def test_a_harness_model_wins_there(self) -> None:
        definition = agent(None, OPUS, harness_models=((OPENCODE, KIMI),))
        assert front_matter(render_agent(OPENCODE, definition, {}).text)["model"] == KIMI
        assert front_matter(render_agent(CLAUDE_CODE, definition, {}).text)["model"] == OPUS

    def test_a_grade_without_pins_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="no grades are pinned"):
            render_agent(CLAUDE_CODE, agent(), {}, None)

    def test_an_agent_naming_a_model_is_unchanged(self) -> None:
        rendered = render_agent(CLAUDE_CODE, agent(None, OPUS), {}, grade_models())
        assert front_matter(rendered.text)["model"] == OPUS
        assert rendered.resolved_grade is None and "# Capability grade" not in rendered.text


@pytest.fixture
def home(tmp_path: Path) -> Path:
    directory = tmp_path / "home"
    directory.mkdir()
    return directory


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    directory = tmp_path / "repository"
    (directory / ".agent-definitions" / "agents").mkdir(parents=True)
    (directory / ".agent-definitions" / "agents" / "lead.md").write_text(LEAD, encoding="utf-8")
    return directory


def rendered_model(repository: Path, harness_directory: str = ".claude", name: str = "lead") -> Any:
    return front_matter((repository / harness_directory / "agents" / f"{name}.md").read_text(encoding="utf-8"))["model"]


class TestInstall:
    def test_the_kernels_defaults_apply_without_configuration(self, repository: Path, home: Path) -> None:
        installation = install(repository, [CLAUDE_CODE])
        assert rendered_model(repository) == FABLE
        assert installation.fallbacks == []

    def test_the_kernels_consideration_agents_reach_every_repository(self, repository: Path, home: Path) -> None:
        install(repository, [CLAUDE_CODE])
        assert rendered_model(repository, name="consideration-critic") == FABLE
        assert rendered_model(repository, name="consideration-runner") == OPUS
        assert rendered_model(repository, name="consideration-runner-light") == HAIKU

    def test_a_repository_definition_replaces_a_kernel_one_of_the_same_name(self, repository: Path, home: Path) -> None:
        own = LEAD.replace("name: lead", "name: consideration-critic").replace("model_grade: frontier", "model_grade: light")
        (repository / ".agent-definitions" / "agents" / "consideration-critic.md").write_text(own, encoding="utf-8")
        install(repository, [CLAUDE_CODE])
        assert rendered_model(repository, name="consideration-critic") == HAIKU

    def test_on_opencode_a_frontier_role_falls_to_kimi_and_is_reported(self, repository: Path, home: Path) -> None:
        installation = install(repository, [OPENCODE])
        assert rendered_model(repository, ".opencode") == KIMI
        assert any(each.requested == "frontier" and each.grade == "advanced" for each in installation.fallbacks)

    def test_a_persons_unavailable_model_falls_back_and_is_reported(self, repository: Path, home: Path) -> None:
        local_harness_settings(repository).write_text("unavailable_models: {claude-code: [claude-fable-5-2]}\n")
        installation = install(repository, [CLAUDE_CODE])
        assert rendered_model(repository) == OPUS
        assert any(each.passed_over == (FABLE,) for each in installation.fallbacks)

    def test_a_repository_replaces_a_list_and_shifts_standard(self, repository: Path, home: Path) -> None:
        engine_harness_settings(repository).write_text(
            "standard_grade: {default: proficient}\nmodel_grades: {default: {opencode: {frontier: [ollama/qwen2.5:3b]}}}\n"
        )
        install(repository, [CLAUDE_CODE, OPENCODE])
        assert rendered_model(repository, ".opencode") == "ollama/qwen2.5:3b"
        assert rendered_model(repository, name="consideration-runner") == SONNET

    def test_a_malformed_repository_list_is_refused(self, repository: Path, home: Path) -> None:
        engine_harness_settings(repository).write_text("model_grades: {default: {claude-code: {frontier: [opus]}}}\n")
        with pytest.raises(MalformedRecord, match="opus is not a full model ID"):
            install(repository, [CLAUDE_CODE])

    def test_the_local_file_holds_only_unavailable_models(self, repository: Path, home: Path) -> None:
        local_harness_settings(repository).write_text("model_grades: {default: {claude-code: {frontier: [claude-opus-5-5]}}}\n")
        with pytest.raises(MalformedRecord, match="`model_grades` is not set here"):
            install(repository, [CLAUDE_CODE])

    def test_the_main_checkouts_local_file_and_a_worktrees_add_up(self, tmp_path: Path) -> None:
        main = tmp_path / "main"
        main.mkdir()
        for arguments in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "start"], ["worktree", "add", "-q", "../tree"]):
            subprocess.run(
                ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments], cwd=main, check=True, capture_output=True
            )
        local_harness_settings(main).write_text("unavailable_models: {claude-code: [claude-fable-5-2]}\n")
        local_harness_settings(tmp_path / "tree").write_text("unavailable_models: {opencode: [moonshotai/kimi-k3.1-pro]}\n")
        models = read_grade_models(tmp_path / "tree")
        assert models.unavailable == {CLAUDE_CODE: frozenset({FABLE}), OPENCODE: frozenset({KIMI})}
        assert models.resolve(CLAUDE_CODE, "frontier").model == OPUS


class TestModelsCommand:
    def test_each_grade_is_printed_with_its_fallback(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        local_harness_settings(repository).write_text("unavailable_models: {claude-code: [claude-fable-5-2]}\n")
        assert harness_cli.main(["--root", str(repository), "models", "--harness", "claude-code"]) == 0
        assert capsys.readouterr().out.splitlines() == [
            "claude-code default frontier: claude-opus-5-5 (nothing available at frontier, so advanced; passed over claude-fable-5-2, "
            "listed under harness.unavailable_models in the local settings)",
            "claude-code default advanced: claude-opus-5-5",
            "claude-code default proficient: claude-sonnet-5-5",
            "claude-code default light: claude-haiku-5-5",
            "claude-code default standard (advanced): claude-opus-5-5",
        ]

    def test_a_discipline_is_named(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        engine_harness_settings(repository).write_text("standard_grade: {writing: light}\n")
        assert harness_cli.main(["--root", str(repository), "models", "--harness", "claude-code", "--discipline", "writing"]) == 0
        assert capsys.readouterr().out.splitlines()[-1] == "claude-code writing standard (light): claude-haiku-5-5"

    def test_nothing_available_exits_2(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        local_harness_settings(repository).write_text("unavailable_models: {opencode: [moonshotai/kimi-k3.1-pro]}\n")
        assert harness_cli.main(["--root", str(repository), "models", "--harness", "opencode"]) == 2
        assert "no model is available at any grade in opencode" in capsys.readouterr().err

    def test_install_names_each_fallback(
        self, repository: Path, home: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("HOME", str(home))
        local_harness_settings(repository).write_text("unavailable_models: {claude-code: [claude-fable-5-2]}\n")
        assert harness_cli.main(["--root", str(repository), "install", "--harness", "claude-code"]) == 0
        assert "capability grade claude-code default frontier: claude-opus-5-5 (nothing available at frontier" in capsys.readouterr().err


class TestReviewersOnOpenCode:
    def test_every_reviewer_carries_the_harness_model(self) -> None:
        models = AgentModels(default=OPUS, by_agent={}, by_harness={OPENCODE: KIMI})
        from convergence_engine_kernel.review.battery import findings_contract, reviewer_templates
        from convergence_engine_kernel.review.guardrails import available_guardrails

        guardrails = [available_guardrails(KERNEL_ROOT, KERNEL_ROOT)["ratification-backing"]]
        planned = plan_reviewer_files(guardrails, models, reviewer_templates(), findings_contract())
        definition = parse_agent_definition("guard-ratification-backing", planned[0].text)
        assert definition.model == OPUS and dict(definition.harness_models) == {OPENCODE: KIMI}

    def test_the_kernel_pins_kimi_for_its_reviewers_on_opencode_and_glm_for_the_second_reader(self) -> None:
        for path in sorted((KERNEL_ROOT / ".agent-definitions" / "agents").glob("guard-*.md")):
            definition = parse_agent_definition(path.stem, path.read_text(encoding="utf-8"))
            expected = GLM if path.stem == "guard-explain-back-reader-b" else KIMI
            assert dict(definition.harness_models) == {OPENCODE: expected}

    def test_a_reviewers_own_harness_model_wins_over_every_reviewers(self) -> None:
        models = AgentModels(OPUS, {}, {OPENCODE: KIMI}, {OPENCODE: {"guard-ratification-backing": GLM}})
        assert models.harness_model_of(OPENCODE, "guard-ratification-backing") == GLM
        assert models.harness_model_of(OPENCODE, "guard-other") == KIMI
        assert models.harness_model_of(CLAUDE_CODE, "guard-other") is None

    def test_blind_readers_on_one_model_in_a_harness_are_refused(self) -> None:
        from convergence_engine_kernel.review.battery import findings_contract, reviewer_templates
        from convergence_engine_kernel.review.guardrails import available_guardrails

        guardrails = [available_guardrails(KERNEL_ROOT, KERNEL_ROOT)["explain-back"]]
        pairing = {"guard-explain-back-reader-a": HAIKU, "guard-explain-back-reader-b": SONNET}
        same = AgentModels(OPUS, pairing, {OPENCODE: KIMI})
        with pytest.raises(MalformedRecord, match=r"different model \(agent_models.by_agent_in_harness.opencode\)"):
            plan_reviewer_files(guardrails, same, reviewer_templates(), findings_contract())
        apart = AgentModels(OPUS, pairing, {OPENCODE: KIMI}, {OPENCODE: {"guard-explain-back-reader-b": GLM}})
        planned = plan_reviewer_files(guardrails, apart, reviewer_templates(), findings_contract())
        assert {parse_agent_definition(p.path.rsplit("/", 1)[-1][:-3], p.text).harness_models for p in planned[:2]} == {
            ((OPENCODE, KIMI),),
            ((OPENCODE, GLM),),
        }

    def test_a_reviewer_named_for_a_harness_must_exist(self) -> None:
        from convergence_engine_kernel.review.battery import findings_contract, reviewer_templates
        from convergence_engine_kernel.review.guardrails import available_guardrails

        guardrails = [available_guardrails(KERNEL_ROOT, KERNEL_ROOT)["ratification-backing"]]
        models = AgentModels(OPUS, {}, {}, {OPENCODE: {"guard-nobody": GLM}})
        with pytest.raises(MalformedRecord, match="guard-nobody"):
            plan_reviewer_files(guardrails, models, reviewer_templates(), findings_contract())


class TestConsiderationProcedure:
    def test_it_resolves_with_states_for_every_outcome(self) -> None:
        procedure, problems = resolve_procedure("consideration", load_procedures(KERNEL_ROOT).declarations)
        assert problems == [] and procedure is not None
        assert procedure.step_states == {"completed": DONE, "completed-on-fallback-model": DONE, "failed": DONE, "skipped": SKIPPED}
        assert {"blocked-by-permission-prompt", "experimental-posture", "no-scale-dimension"} <= procedure.skip_reasons
        assert "short-term-posture" not in procedure.skip_reasons

    def test_its_steps_run_research_critic_response_joint_in_order(self) -> None:
        procedure, _ = resolve_procedure("consideration", load_procedures(KERNEL_ROOT).declarations)
        assert procedure is not None
        assert [step.step_slug for step in procedure.steps] == [
            "state-variant",
            "assign-models",
            "scope-scale-testing",
            "research",
            "critique",
            "respond",
            "joint",
            "harvest-options",
            "final-report",
        ]
        assert all(step.after == (earlier.step_slug,) for earlier, step in zip(procedure.steps, procedure.steps[1:], strict=False))

    def test_the_critic_takes_the_top_grade_and_every_role_resolves_in_every_harness(self) -> None:
        definitions = {each.name: each for each in read_definitions(KERNEL_ROOT).agents if each.name.startswith("consideration-")}
        assert definitions["consideration-critic"].model_grade == GRADES[0]
        assert {name: each.model_grade for name, each in definitions.items()} == {
            "consideration-critic": "frontier",
            "consideration-lead": "frontier",
            "consideration-runner": "standard",
            "consideration-runner-advanced": "advanced",
            "consideration-runner-frontier": "frontier",
            "consideration-runner-light": "light",
            "consideration-runner-proficient": "proficient",
        }
        models = read_grade_models(KERNEL_ROOT)
        for each in definitions.values():
            assert each.model_grade is not None
            for harness in (CLAUDE_CODE, OPENCODE):
                assert models.resolve(harness, each.model_grade).model


class TestReviewerModelsConfiguration:
    def test_a_reviewers_own_model_in_a_harness_is_read(self) -> None:
        from convergence_engine_kernel.review.config import _agent_models

        models = _agent_models({"default": OPUS, "by_harness": {"opencode": KIMI}, "by_agent_in_harness": {"opencode": {"guard-x": GLM}}})
        assert models.by_agent_in_harness == {OPENCODE: {"guard-x": GLM}}

    @pytest.mark.parametrize(
        "by_agent_in_harness",
        [{"claude-code": {"guard-x": GLM}}, {"opencode": {"guard-x": "glm"}}, {"opencode": ["guard-x"]}],
    )
    def test_a_reviewers_model_in_a_harness_that_is_not_opencodes_provider_model_is_refused(self, by_agent_in_harness: Any) -> None:
        from convergence_engine_kernel.review.config import _agent_models

        with pytest.raises(MalformedRecord, match="by_agent_in_harness"):
            _agent_models({"default": OPUS, "by_agent_in_harness": by_agent_in_harness})
