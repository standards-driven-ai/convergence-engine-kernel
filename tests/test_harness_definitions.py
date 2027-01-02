"""Harness-neutral agent and skill definitions: parsed strictly, rendered per harness, installed idempotently, and every
field a harness cannot carry reported."""

from pathlib import Path, PurePosixPath
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.harness import cli as harness_cli
from convergence_engine_kernel.harness.definitions import (
    EXPERIMENT_SUBJECT_AGENT,
    AgentDefinition,
    SkillDefinition,
    parse_agent_definition,
    parse_skill_definition,
)
from convergence_engine_kernel.harness.install import CREATED, REMOVED, UNCHANGED, UPDATED, install, read_definitions, read_grade_models
from convergence_engine_kernel.harness.installations import CLAUDE_CODE, OPENCODE
from convergence_engine_kernel.harness.renderers import harness_model, is_rendered, render_agent, render_skill

KERNEL_ROOT = Path(__file__).resolve().parents[1]
READER = """---
name: reader
description: "Reads a diff: what it does, file by file."
model: claude-haiku-5-5
tools: [read, grep, glob, shell]
shell_commands: ["git diff *", "git log *"]
---

Explain the diff.
"""
SKILL = """---
name: battery
description: Run the battery before the pull request.
---

# Battery

1. Lint.
"""


def front_matter(text: str) -> dict[str, Any]:
    split = split_front_matter(text)
    assert split.front_matter_text is not None
    loaded = yaml.safe_load(split.front_matter_text)
    assert isinstance(loaded, dict)
    return loaded


def agent(**overrides: Any) -> AgentDefinition:
    fields: dict[str, Any] = {
        "name": "reader",
        "description": "Reads.",
        "model": "claude-haiku-5-5",
        "tools": ("read", "shell"),
        "shell_commands": None,
        "instructions": "Read.\n",
    }
    return AgentDefinition(**(fields | overrides))


@pytest.fixture
def home(tmp_path: Path) -> Path:
    directory = tmp_path / "home"
    directory.mkdir()
    return directory


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    directory = tmp_path / "repository"
    (directory / ".agent-definitions" / "agents").mkdir(parents=True)
    (directory / ".agent-definitions" / "skills").mkdir()
    (directory / ".agent-definitions" / "agents" / "reader.md").write_text(READER, encoding="utf-8")
    (directory / ".agent-definitions" / "skills" / "battery.md").write_text(SKILL, encoding="utf-8")
    return directory


class TestParsing:
    def test_an_agent_definition_is_plain_data_and_a_body(self) -> None:
        assert parse_agent_definition("reader", READER) == AgentDefinition(
            "reader",
            "Reads a diff: what it does, file by file.",
            "claude-haiku-5-5",
            ("read", "grep", "glob", "shell"),
            ("git diff *", "git log *"),
            "Explain the diff.\n",
        )

    def test_only_name_description_and_instructions_are_required(self) -> None:
        parsed = parse_agent_definition("helper", "---\nname: helper\ndescription: Helps.\n---\nHelp.\n")
        assert (parsed.model, parsed.tools, parsed.shell_commands) == (None, None, None)
        assert parsed.omits_instruction_files is False

    def test_an_agent_may_start_without_the_project_instructions(self) -> None:
        text = "---\nname: helper\ndescription: Helps.\nomits_instruction_files: true\n---\nHelp.\n"
        assert parse_agent_definition("helper", text).omits_instruction_files is True

    def test_a_skill_definition_holds_a_name_and_a_description(self) -> None:
        assert parse_skill_definition("battery", SKILL) == SkillDefinition(
            "battery", "Run the battery before the pull request.", "# Battery\n\n1. Lint.\n"
        )

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("Explain.\n", "no front matter"),
            ("---\nname: [\n---\nExplain.\n", "reader"),
            ("---\nname: reader\ndescription: R.\ncolor: red\n---\nExplain.\n", "unknown field"),
            ("---\nname: other\ndescription: R.\n---\nExplain.\n", "the file's name"),
            ("---\nname: reader\ndescription: ''\n---\nExplain.\n", "description"),
            ("---\nname: reader\ndescription: R.\n---\n\n", "no instructions"),
            ("---\nname: reader\ndescription: R.\nmodel: 5\n---\nExplain.\n", "model"),
            ("---\nname: reader\ndescription: R.\ntools: [Read]\n---\nExplain.\n", "tools are some of"),
            ("---\nname: reader\ndescription: R.\ntools: []\n---\nExplain.\n", "non-empty list"),
            ("---\nname: reader\ndescription: R.\ntools: [read]\nshell_commands: [git log]\n---\nExplain.\n", "tools must list shell"),
            ("---\nname: reader\ndescription: R.\nshell_commands: [git log]\n---\nExplain.\n", "tools must list shell"),
            ("---\nname: reader\ndescription: R.\nomits_instruction_files: 'yes'\n---\nExplain.\n", "true or false"),
        ],
    )
    def test_a_malformed_agent_definition_is_refused(self, text: str, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            parse_agent_definition("reader", text)

    def test_a_name_neither_harness_accepts_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="lowercase words"):
            parse_agent_definition("Reader_A", "---\nname: Reader_A\ndescription: R.\n---\nExplain.\n")

    def test_a_skill_takes_no_agent_fields(self) -> None:
        with pytest.raises(MalformedRecord, match="unknown field"):
            parse_skill_definition("battery", "---\nname: battery\ndescription: B.\nmodel: claude-opus-5-5\n---\nRun.\n")

    def test_the_kernels_own_definitions_parse_and_render_for_every_harness(self) -> None:
        definitions = read_definitions(KERNEL_ROOT)
        assert {each.name for each in definitions.skills} == {"migrate-to-kernel-version", "review-battery"}
        reviewers = [each for each in definitions.agents if each.name.startswith("guard-")]
        consideration = [each for each in definitions.agents if each.name.startswith("consideration-")]
        assert reviewers and all(each.shell_commands for each in reviewers)
        tool = "uv run --frozen engine-context-retrieval *"
        checklist = [each for each in reviewers if "-reader-" not in each.name]
        readers = [each for each in reviewers if "-reader-" in each.name]
        assert checklist and all(tool in (each.shell_commands or ()) for each in checklist)
        assert readers and not any(tool in (each.shell_commands or ()) for each in readers)
        assert {each.name for each in consideration} == {
            "consideration-lead",
            "consideration-critic",
            "consideration-runner",
            "consideration-runner-frontier",
            "consideration-runner-advanced",
            "consideration-runner-proficient",
            "consideration-runner-light",
        }
        assert all(each.model_grade and each.model is None for each in consideration)
        (subject,) = [each for each in definitions.agents if each.name == EXPERIMENT_SUBJECT_AGENT]
        # The experiment names the subject's model; nothing from outside the experiment reaches it but its prompt.
        assert (subject.model, subject.model_grade, subject.harness_models, subject.tools) == (None, None, (), None)
        assert subject.omits_instruction_files
        assert len(reviewers) + len(consideration) + 1 == len(definitions.agents)
        grade_models = read_grade_models(KERNEL_ROOT)
        for harness in (CLAUDE_CODE, OPENCODE):
            for each in definitions.agents:
                assert is_rendered(render_agent(harness, each, {}, grade_models).text)


class TestModels:
    def test_each_harness_has_its_own_name_for_a_claude_model(self) -> None:
        assert harness_model(CLAUDE_CODE, "claude-opus-5-5", {}) == "claude-opus-5-5"
        assert harness_model(CLAUDE_CODE, "sonnet", {}) == "sonnet"
        assert harness_model(OPENCODE, "claude-opus-5-5", {}) == "anthropic/claude-opus-5-5"

    def test_the_repositorys_map_comes_first(self) -> None:
        model_map = {OPENCODE: {"claude-opus-5-5": "ollama/qwen2.5:3b"}}
        assert harness_model(OPENCODE, "claude-opus-5-5", model_map) == "ollama/qwen2.5:3b"
        assert harness_model(CLAUDE_CODE, "claude-opus-5-5", model_map) == "claude-opus-5-5"
        assert harness_model(CLAUDE_CODE, "local-model", {CLAUDE_CODE: {"local-model": "haiku"}}) == "haiku"

    @pytest.mark.parametrize("harness", [CLAUDE_CODE, OPENCODE])
    def test_a_model_a_harness_cannot_name_is_refused_never_dropped(self, harness: str) -> None:
        with pytest.raises(MalformedRecord, match=f"models.{harness}"):
            harness_model(harness, "gpt-6", {})


class TestClaudeCode:
    def test_an_agent_renders_with_claude_codes_tools_and_model(self) -> None:
        rendered = render_agent(CLAUDE_CODE, agent(tools=("read", "glob", "grep", "shell", "edit", "web-fetch", "web-search")), {})
        assert rendered.path == PurePosixPath("agents/reader.md") and rendered.gaps == ()
        assert front_matter(rendered.text) == {
            "name": "reader",
            "description": "Reads.",
            "tools": "Read, Glob, Grep, Bash, Edit, Write, WebFetch, WebSearch",
            "model": "claude-haiku-5-5",
        }
        assert split_front_matter(rendered.text).body == "\nRead.\n" and is_rendered(rendered.text)

    def test_an_agent_without_tools_or_model_leaves_both_to_claude_code(self) -> None:
        rendered = render_agent(CLAUDE_CODE, agent(tools=None, model=None), {})
        assert set(front_matter(rendered.text)) == {"name", "description"}

    def test_an_agent_without_the_project_instructions_omits_claude_md(self) -> None:
        rendered = render_agent(CLAUDE_CODE, agent(omits_instruction_files=True), {})
        assert front_matter(rendered.text)["omitClaudeMd"] is True and rendered.gaps == ()
        assert "omitClaudeMd" not in front_matter(render_agent(CLAUDE_CODE, agent(), {}).text)

    def test_shell_commands_are_a_gap_named_in_the_result_and_the_file(self) -> None:
        rendered = render_agent(CLAUDE_CODE, agent(shell_commands=("git log *",)), {})
        (gap,) = rendered.gaps
        assert (gap.harness, gap.definition, gap.field) == (CLAUDE_CODE, ".agent-definitions/agents/reader.md", "shell_commands")
        assert front_matter(rendered.text)["tools"] == "Read, Bash"
        assert "# Not carried by claude-code: shell_commands." in rendered.text


class TestOpenCode:
    def test_an_agent_is_a_subagent_whose_permissions_allow_only_its_tools(self) -> None:
        rendered = render_agent(OPENCODE, parse_agent_definition("reader", READER), {})
        assert rendered.path == PurePosixPath("agents/reader.md") and rendered.gaps == ()
        assert front_matter(rendered.text) == {
            "description": "Reads a diff: what it does, file by file.",
            "mode": "subagent",
            "model": "anthropic/claude-haiku-5-5",
            "permissions": [
                {"action": "*", "resource": "*", "effect": "deny"},
                {"action": "read", "resource": "*", "effect": "allow"},
                {"action": "grep", "resource": "*", "effect": "allow"},
                {"action": "glob", "resource": "*", "effect": "allow"},
                {"action": "shell", "resource": "git diff *", "effect": "allow"},
                {"action": "shell", "resource": "git log *", "effect": "allow"},
            ],
        }
        assert split_front_matter(rendered.text).body == "\nExplain the diff.\n"

    def test_the_shell_unlimited_and_the_tools_left_open(self) -> None:
        open_shell = front_matter(render_agent(OPENCODE, agent(tools=("shell", "web-fetch")), {}).text)["permissions"]
        assert open_shell[1:] == [
            {"action": "shell", "resource": "*", "effect": "allow"},
            {"action": "webfetch", "resource": "*", "effect": "allow"},
        ]
        assert set(front_matter(render_agent(OPENCODE, agent(tools=None, model=None), {}).text)) == {"description", "mode"}

    def test_the_project_instructions_cannot_be_omitted_and_that_is_a_gap(self) -> None:
        rendered = render_agent(OPENCODE, agent(omits_instruction_files=True), {})
        (gap,) = rendered.gaps
        assert (gap.harness, gap.field) == (OPENCODE, "omits_instruction_files")
        assert "# Not carried by opencode: omits_instruction_files." in rendered.text
        assert render_agent(OPENCODE, agent(), {}).gaps == ()

    def test_a_mapped_model_is_used(self) -> None:
        rendered = render_agent(OPENCODE, agent(), {OPENCODE: {"claude-haiku-5-5": "ollama/qwen2.5:3b"}})
        assert front_matter(rendered.text)["model"] == "ollama/qwen2.5:3b"


class TestSkills:
    def test_both_harnesses_read_the_same_skill_file_from_their_own_directory(self) -> None:
        definition = parse_skill_definition("battery", SKILL)
        claude_code, opencode = render_skill(CLAUDE_CODE, definition), render_skill(OPENCODE, definition)
        assert claude_code == opencode and claude_code.path == PurePosixPath("skills/battery/SKILL.md")
        assert front_matter(claude_code.text) == {"name": "battery", "description": "Run the battery before the pull request."}
        assert split_front_matter(claude_code.text).body == "\n# Battery\n\n1. Lint.\n"

    def test_a_harness_without_a_renderer_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="no renderer"):
            render_skill("gemini-cli", parse_skill_definition("battery", SKILL))
        with pytest.raises(MalformedRecord, match="no renderer"):
            render_agent("gemini-cli", agent(), {})


@pytest.mark.usefixtures("without_shipped_definitions")
class TestInstall:
    def test_definitions_are_rendered_into_each_harnesss_project_directory(self, repository: Path, home: Path) -> None:
        installation = install(repository, [CLAUDE_CODE, OPENCODE])
        written = {each.path.relative_to(repository).as_posix(): each.outcome for each in installation.installed}
        assert written == {
            ".claude/settings.json": CREATED,
            ".claude/agents/reader.md": CREATED,
            ".claude/skills/battery/SKILL.md": CREATED,
            ".opencode/plugins/engine-stop-guard.js": CREATED,
            ".opencode/agents/reader.md": CREATED,
            ".opencode/skills/battery/SKILL.md": CREATED,
        }
        assert [gap.harness for gap in installation.gaps] == [CLAUDE_CODE]
        assert list(home.rglob("*")) == []

    def test_a_second_install_changes_nothing(self, repository: Path, home: Path) -> None:
        install(repository, [CLAUDE_CODE, OPENCODE])
        before = {path: path.read_text() for path in repository.rglob("*") if path.is_file()}
        assert {each.outcome for each in install(repository, [CLAUDE_CODE, OPENCODE]).installed} == {UNCHANGED}
        assert {path: path.read_text() for path in repository.rglob("*") if path.is_file()} == before

    def test_a_changed_definition_updates_and_a_deleted_one_is_removed(self, repository: Path, home: Path) -> None:
        install(repository, [OPENCODE])
        source = repository / ".agent-definitions" / "agents" / "reader.md"
        source.write_text(READER.replace("Explain the diff.", "Explain it."), encoding="utf-8")
        (repository / ".agent-definitions" / "skills" / "battery.md").unlink()
        written = {each.path.relative_to(repository).as_posix(): each.outcome for each in install(repository, [OPENCODE]).installed}
        assert written[".opencode/agents/reader.md"] == UPDATED and written[".opencode/skills/battery/SKILL.md"] == REMOVED
        assert not (repository / ".opencode" / "skills" / "battery").exists()
        assert "Explain it." in (repository / ".opencode" / "agents" / "reader.md").read_text()

    def test_files_install_did_not_write_are_never_touched(self, repository: Path, home: Path) -> None:
        agents = repository / ".claude" / "agents"
        agents.mkdir(parents=True)
        (agents / "mine.md").write_text("---\nname: mine\ndescription: Mine.\n---\nMine.\n", encoding="utf-8")
        install(repository, [CLAUDE_CODE])
        assert (agents / "mine.md").read_text().startswith("---\nname: mine")
        (agents / "reader.md").write_text("---\nname: reader\ndescription: By hand.\n---\nMine.\n", encoding="utf-8")
        with pytest.raises(MalformedRecord, match="not written by engine-harness install"):
            install(repository, [CLAUDE_CODE])
        assert "By hand." in (agents / "reader.md").read_text()

    def test_a_file_engine_review_wrote_before_is_replaced(self, repository: Path, home: Path) -> None:
        earlier = repository / ".claude" / "agents" / "reader.md"
        earlier.parent.mkdir(parents=True)
        earlier.write_text("---\nname: reader\n---\n\n<!-- Written by `engine-review write-reviewers` from x -->\n", encoding="utf-8")
        install(repository, [CLAUDE_CODE])
        assert is_rendered(earlier.read_text())

    def test_a_repository_without_definitions_installs_none(self, tmp_path: Path, home: Path) -> None:
        (tmp_path / "bare").mkdir()
        assert [each.path.name for each in install(tmp_path / "bare", [CLAUDE_CODE]).installed] == ["settings.json"]

    def test_a_malformed_definition_stops_the_install_before_anything_is_written(self, repository: Path, home: Path) -> None:
        (repository / ".agent-definitions" / "agents" / "broken.md").write_text("no front matter\n", encoding="utf-8")
        with pytest.raises(MalformedRecord, match=r"broken\.md has no front matter"):
            install(repository, [CLAUDE_CODE])
        assert not (repository / ".claude").exists()


@pytest.mark.usefixtures("without_shipped_definitions")
class TestCommandReportsGaps:
    def test_each_gap_is_one_line_naming_its_definitions(
        self, repository: Path, home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setenv("HOME", str(home))
        assert harness_cli.main(["--root", str(repository), "install", "--harness", "claude-code", "--harness", "opencode"]) == 0
        (line,) = capsys.readouterr().err.splitlines()
        assert line.startswith("claude-code: not carried: shell_commands, set by .agent-definitions/agents/reader.md.")

    def test_quiet_reports_no_gaps(
        self, repository: Path, home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setenv("HOME", str(home))
        assert harness_cli.main(["--root", str(repository), "install", "--harness", "claude-code"]) == 0
        capsys.readouterr()
        assert harness_cli.main(["--root", str(repository), "install", "--harness", "claude-code", "--quiet"]) == 0
        assert capsys.readouterr() == ("", "")


class TestTheMigrationSkill:
    """`guideline:shapes-and-migrations` § Moving the Kernel Pin, 7: the draft pull request lists each unsettled `PIN-n` as a
    fact and carries no questions; the agent asks them in its report to whoever asked for the migration."""

    @pytest.fixture
    def step_11(self) -> str:
        skill = next(each for each in read_definitions(KERNEL_ROOT).skills if each.name == "migrate-to-kernel-version")
        return skill.instructions[skill.instructions.index("11. ") :]

    def test_the_description_lists_each_unsettled_id_as_a_fact_and_carries_no_questions(self, step_11: str) -> None:
        assert "`PIN-1`" in step_11 and "under **Unsettled**" in step_11 and "The description carries no questions." in step_11
        assert "**Questions**" not in step_11

    def test_the_questions_go_in_the_report_to_whoever_asked(self, step_11: str) -> None:
        assert "In your report to whoever asked for the migration, ask one question per ID." in step_11
