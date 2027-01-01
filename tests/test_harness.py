"""engine-harness install: what each harness needs, merged into a repository's files, never the person's own."""

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.harness import cli as harness_cli
from convergence_engine_kernel.harness.install import CREATED, UNCHANGED, UPDATED, install, read_harness_config
from convergence_engine_kernel.harness.installations import (
    CLAUDE_CODE,
    CLAUDE_CODE_HOOKS,
    KERNEL_IN_LOCKFILE,
    OPENCODE,
    detected_harnesses,
    harness_config_from,
    hook_command,
    merged_claude_code_settings,
    require_harnesses,
)
from tests.conftest import configuration_path

KERNEL_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_TEMPLATE = KERNEL_ROOT / "templates" / "engine-repository" / "dot-opencode" / "plugins" / "engine-stop-guard.js.tmpl"
EVENTS = ["SessionStart", "Stop", "SubagentStart", "SubagentStop"]


def commands(settings: dict[str, Any], event: str) -> list[str]:
    return [handler["command"] for group in settings["hooks"].get(event, []) for handler in group["hooks"]]


@pytest.fixture
def home(tmp_path: Path) -> Path:
    """A stand-in for the person's home directory; nothing outside tmp_path is ever written."""
    directory = tmp_path / "home"
    directory.mkdir()
    return directory


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    directory = tmp_path / "repository"
    directory.mkdir()
    return directory


class TestMerge:
    def test_an_empty_file_gets_every_hook_from_the_project_root(self) -> None:
        settings = merged_claude_code_settings({})
        assert list(settings["hooks"]) == EVENTS
        (subagent_stop,) = commands(settings, "SubagentStop")
        assert subagent_stop.startswith('cd "$CLAUDE_PROJECT_DIR" && ')
        assert "uv run --quiet --frozen engine-stop-guard hook claude-code-subagent-stop" in subagent_stop
        assert (
            "--quiet" in commands(settings, "SessionStart")[0]
            and "engine-harness install --harness claude-code" in (commands(settings, "SessionStart")[0])
        )

    def test_other_keys_and_hooks_are_kept(self) -> None:
        theirs = {"hooks": [{"type": "command", "command": "notify.sh"}]}
        current: dict[str, Any] = {
            "permissions": {"allow": ["Bash(ls)"]},
            "hooks": {"Stop": [theirs], "PreToolUse": [{"matcher": "Bash", **theirs}]},
        }
        settings = merged_claude_code_settings(current)
        assert settings["permissions"] == {"allow": ["Bash(ls)"]}
        assert settings["hooks"]["PreToolUse"] == current["hooks"]["PreToolUse"]
        assert settings["hooks"]["Stop"][0] == theirs and len(commands(settings, "Stop")) == 2

    def test_a_second_install_changes_nothing(self) -> None:
        once = merged_claude_code_settings({"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "a"}]}]}})
        assert merged_claude_code_settings(once) == once

    def test_an_earlier_kernel_handler_is_replaced_not_duplicated(self) -> None:
        stale = {"type": "command", "command": "cd x && uv run engine-stop-guard hook claude-code --old", "timeout": 5}
        mine = {"type": "command", "command": "mine.sh"}
        settings = merged_claude_code_settings({"hooks": {"Stop": [{"hooks": [stale, mine]}], "Notification": [{"hooks": [stale]}]}})
        assert commands(settings, "Stop") == ["mine.sh", hook_command(CLAUDE_CODE_HOOKS[1])]
        assert "Notification" not in settings["hooks"]  # a kernel handler in an event the kernel no longer uses is removed

    @pytest.mark.parametrize("current", [[], {"hooks": []}, {"hooks": {"Stop": {}}}])
    def test_settings_of_another_shape_are_refused(self, current: Any) -> None:
        with pytest.raises(MalformedRecord):
            merged_claude_code_settings(current)


class TestConfiguration:
    def test_detection_follows_each_harnesss_own_variable(self) -> None:
        assert detected_harnesses({"CLAUDECODE": "1"}) == [CLAUDE_CODE]
        assert detected_harnesses({"OPENCODE": "1", "CLAUDECODE": "0"}) == [OPENCODE]
        assert detected_harnesses({}) == []

    def test_harnesses_are_validated_and_deduplicated(self) -> None:
        assert require_harnesses([OPENCODE, OPENCODE]) == [OPENCODE]
        with pytest.raises(InvalidArgument, match="gemini"):
            require_harnesses(["gemini"])

    def test_there_is_no_scope_to_set_and_other_shapes_are_refused(self, repository: Path) -> None:
        assert harness_config_from(None).model_map == {} and read_harness_config(repository).model_map == {}
        # Installs go only to the repository's own files; the earlier global scope is refused, not silently ignored.
        for raw in ({"install_scope": "global"}, {"install_scope": "project"}, {"other": 1}, ["global"]):
            with pytest.raises(MalformedRecord):
                harness_config_from(raw)
        unparsable = configuration_path(repository, "harness")
        unparsable.parent.mkdir(parents=True, exist_ok=True)
        unparsable.write_text("models: [\n", encoding="utf-8")
        with pytest.raises(MalformedRecord, match="does not parse"):
            read_harness_config(repository)

    def test_a_model_map_names_each_harnesss_model(self) -> None:
        config = harness_config_from({"models": {OPENCODE: {"claude-opus-5-5": "ollama/qwen2.5:3b"}}})
        assert config.model_map == {OPENCODE: {"claude-opus-5-5": "ollama/qwen2.5:3b"}}
        malformed: tuple[dict[str, Any], ...] = (
            {"models": {"gemini": {}}},
            {"models": {OPENCODE: {"claude-opus-5-5": ""}}},
            {"models": {OPENCODE: ["x"]}},
            {"models": []},
        )
        for raw in malformed:
            with pytest.raises(MalformedRecord, match="models"):
                harness_config_from(raw)


@pytest.mark.usefixtures("without_shipped_definitions")
class TestInstall:
    def test_claude_code_is_installed_in_the_project_and_only_there(self, repository: Path, home: Path) -> None:
        (installed,) = install(repository, [CLAUDE_CODE]).installed
        assert installed.outcome == CREATED and installed.path == repository / ".claude" / "settings.json"
        assert list(json.loads(installed.path.read_text())["hooks"]) == EVENTS
        assert install(repository, [CLAUDE_CODE]).installed[0].outcome == UNCHANGED
        assert list(home.rglob("*")) == []

    def test_existing_settings_are_merged(self, repository: Path, home: Path) -> None:
        settings = repository / ".claude" / "settings.json"
        settings.parent.mkdir()
        settings.write_text('{"env": {"A": "1"}}', encoding="utf-8")
        assert install(repository, [CLAUDE_CODE]).installed[0].outcome == UPDATED
        assert json.loads(settings.read_text())["env"] == {"A": "1"}

    def test_a_settings_file_that_is_not_json_is_left_as_it_is(self, repository: Path, home: Path) -> None:
        settings = repository / ".claude" / "settings.json"
        settings.parent.mkdir()
        settings.write_text("{broken", encoding="utf-8")
        with pytest.raises(MalformedRecord, match="not JSON"):
            install(repository, [CLAUDE_CODE])
        assert settings.read_text() == "{broken"

    def test_opencode_gets_the_kernels_plugin(self, repository: Path, home: Path) -> None:
        (installed,) = install(repository, [OPENCODE]).installed
        assert installed.path == repository / ".opencode" / "plugins" / "engine-stop-guard.js"
        assert installed.path.read_text() == PLUGIN_TEMPLATE.read_text() and installed.outcome == CREATED
        installed.path.write_text("// an older plugin\n", encoding="utf-8")
        assert install(repository, [OPENCODE]).installed[0].outcome == UPDATED
        assert install(repository, [OPENCODE]).installed[0].outcome == UNCHANGED


@pytest.mark.usefixtures("without_shipped_definitions")
class TestCommand:
    def test_install_detects_the_harness_and_reports(
        self, repository: Path, home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.delenv("OPENCODE", raising=False)
        monkeypatch.setenv("CLAUDECODE", "1")
        monkeypatch.setenv("HOME", str(home))
        assert harness_cli.main(["--root", str(repository), "install"]) == 0
        assert capsys.readouterr().out == f"claude-code: created {repository / '.claude' / 'settings.json'}\n"
        assert harness_cli.main(["--root", str(repository), "install", "--quiet"]) == 0
        assert capsys.readouterr() == ("", "")

    def test_without_a_harness_nothing_is_installed(
        self, repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.delenv("OPENCODE", raising=False)
        monkeypatch.delenv("CLAUDECODE", raising=False)
        assert harness_cli.main(["--root", str(repository), "install"]) == 0
        assert "no harness runs this shell" in capsys.readouterr().out and list(repository.iterdir()) == []

    def test_a_failure_exits_2_naming_it(self, repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert harness_cli.main(["--root", str(repository / "missing"), "install", "--harness", "opencode"]) == 2
        assert "is not a directory" in capsys.readouterr().err


STOP_HOOK = next(handler for handler in CLAUDE_CODE_HOOKS if handler.event == "Stop")


@pytest.mark.skipif(shutil.which("sh") is None, reason="sh is not installed")
class TestHookCommand:
    """The Stop hook's command as Claude Code runs it (`sh -c`, code.claude.com/docs/en/hooks § Exec form and shell form,
    read 2026-12-08), against a stand-in for uv: it never exits 2, which would block, and does nothing where the kernel
    is not installed."""

    def run(self, tmp_path: Path, project: Path, uv_script: str | None, shell: str = "sh") -> subprocess.CompletedProcess[str]:
        bin_directory = tmp_path / "bin"
        bin_directory.mkdir(exist_ok=True)
        calls = tmp_path / "uv-calls.txt"
        if uv_script is not None:
            fake_uv = bin_directory / "uv"
            fake_uv.write_text(f'#!/bin/sh\necho "$*" >> "{calls}"\n{uv_script}\n', encoding="utf-8")
            fake_uv.chmod(0o755)
        environment = {"PATH": f"{bin_directory}{os.pathsep}/usr/bin:/bin", "CLAUDE_PROJECT_DIR": str(project)}
        return subprocess.run(
            [shell, "-c", hook_command(STOP_HOOK)],
            input='{"session_id": "s", "stop_hook_active": false}',
            capture_output=True,
            text=True,
            env=environment,
            check=False,
            timeout=30,
        )

    @pytest.fixture
    def engine(self, tmp_path: Path) -> Path:
        directory = tmp_path / "engine"
        directory.mkdir()
        (directory / "uv.lock").write_text(f'version = 1\n\n[[package]]\n{KERNEL_IN_LOCKFILE}\nversion = "0.1.0"\n', encoding="utf-8")
        return directory

    def test_without_the_kernel_in_the_lockfile_it_does_nothing_and_runs_no_uv(self, tmp_path: Path) -> None:
        for lockfile in (None, 'version = 1\n\n[[package]]\nname = "pyyaml"\n'):
            project = tmp_path / f"workspace-{lockfile is None}"
            project.mkdir()
            if lockfile is not None:
                (project / "uv.lock").write_text(lockfile, encoding="utf-8")
            completed = self.run(tmp_path, project, "exit 2")
            assert (completed.returncode, completed.stdout, completed.stderr) == (0, "", "")
        assert not (tmp_path / "uv-calls.txt").exists()

    def test_a_missing_project_directory_does_nothing(self, tmp_path: Path) -> None:
        completed = self.run(tmp_path, tmp_path / "gone", "exit 2")
        assert completed.returncode == 0 and completed.stdout == ""

    def test_a_kernel_without_the_command_does_nothing(self, tmp_path: Path, engine: Path) -> None:
        missing = 'echo "error: Failed to spawn: engine-stop-guard" >&2; echo "  cause: No such file or directory (os error 2)" >&2; exit 2'
        completed = self.run(tmp_path, engine, missing)
        assert (completed.returncode, completed.stdout, completed.stderr) == (0, "", "")

    @pytest.mark.parametrize("shell", ["sh", "bash", "zsh"])
    def test_the_guards_verdict_and_input_pass_through(self, tmp_path: Path, engine: Path, shell: str) -> None:
        if shutil.which(shell) is None:
            pytest.skip(f"{shell} is not installed")
        verdict = '{"decision": "block", "reason": "owed"}'
        completed = self.run(tmp_path, engine, f"cat > /dev/null; echo '{verdict}'", shell)
        assert (completed.returncode, completed.stdout.strip(), completed.stderr) == (0, verdict, "")
        assert (tmp_path / "uv-calls.txt").read_text() == "run --quiet --frozen engine-stop-guard hook claude-code\n"
        echoed = self.run(tmp_path, engine, "cat")
        assert json.loads(echoed.stdout) == {"session_id": "s", "stop_hook_active": False}

    def test_any_other_exit_2_becomes_a_visible_non_blocking_error(self, tmp_path: Path, engine: Path) -> None:
        completed = self.run(tmp_path, engine, 'echo "error: failed to fetch the kernel" >&2; exit 2')
        assert completed.returncode == 1 and completed.stderr == "error: failed to fetch the kernel\n"

    def test_the_guards_own_failure_keeps_its_exit_code_and_message(self, tmp_path: Path, engine: Path) -> None:
        completed = self.run(tmp_path, engine, 'echo "engine-stop-guard: broken" >&2; exit 1')
        assert completed.returncode == 1 and completed.stderr == "engine-stop-guard: broken\n"

    def test_without_uv_the_failure_is_visible_and_never_blocks(self, tmp_path: Path, engine: Path) -> None:
        completed = self.run(tmp_path, engine, None)
        assert completed.returncode not in (0, 2) and "uv" in completed.stderr


def test_a_session_starts_with_the_settings_notices_after_the_install() -> None:
    settings = merged_claude_code_settings({})
    commands_at_start = [group["hooks"][0]["command"] for group in settings["hooks"]["SessionStart"]]
    assert len(commands_at_start) == 2 and "engine-harness install" in commands_at_start[0]
    assert "engine-config notices" in commands_at_start[1]
    assert merged_claude_code_settings(settings) == settings  # owned, so a second install changes nothing
