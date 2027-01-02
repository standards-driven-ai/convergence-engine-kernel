"""What each harness needs installed, and where. Pure.

- Claude Code reads hooks from a project's `.claude/settings.json` (code.claude.com/docs/en/hooks § Configuration, read
  2026-12-05). The installer owns only its own hook handlers, those whose command runs `engine-stop-guard hook` or
  `engine-harness install`, and `env.TZ`; every other key and handler is kept as it was.
- OpenCode loads every plugin in a project's `.opencode/plugins/` (opencode.ai/docs/plugins § Discover, read
  2026-12-02). The installer owns only the files it copies there.
- Installs go only to those two project paths, committed so that a clone carries them: never to a person's own
  configuration, which belongs to the person.
- A repository whose locked environment has no kernel providing the command, the standards repository or a workspace
  say, carries the same hooks and plugin, and they do nothing there (`hook_command`), so one set fits every repository.
- A repository's `.engine-harness.yaml` may map the kernel's model IDs to each harness's own names (`models`), for the agents rendered from
  harness-neutral definitions (`harness/renderers.py`), and replace the kernel's pinned models for a model class
  (`model_grades` and `standard_grade`, read by `harness/model_grades.py`).
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from convergence_engine_kernel.commit_timezone import DEFAULT_COMMIT_TIMEZONE
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument

CLAUDE_CODE = "claude-code"
OPENCODE = "opencode"
HARNESSES = (CLAUDE_CODE, OPENCODE)
CONFIG_FILE = ".engine-harness.yaml"
LOCAL_CONFIG_FILE = ".engine-harness.local.yaml"  # git-ignored: what one person's plan or provider lacks
# The kernel is in a repository's environment when its lockfile names it: the kernel's own and every engine's do.
KERNEL_IN_LOCKFILE = 'name = "convergence-engine-kernel"'
# What uv prints when the locked environment has no such command, as when the pinned kernel predates it.
UV_COMMAND_MISSING = "Failed to spawn"
CLAUDE_CODE_SETTINGS = PurePosixPath(".claude/settings.json")
OPENCODE_PLUGIN_TEMPLATE = PurePosixPath("templates/engine-repository/dot-opencode/plugins/engine-stop-guard.js.tmpl")
OPENCODE_PLUGIN = PurePosixPath("plugins/engine-stop-guard.js")  # under `.opencode/`
_OWNED_COMMANDS = ("engine-stop-guard hook", "engine-harness install")
TIME_ZONE_VARIABLE = "TZ"  # the one `env` entry the installer owns
# Each harness marks the shell commands it runs (code.claude.com/docs/en/env-vars § CLAUDECODE, read 2026-12-05;
# OpenCode v2.4.4 source packages/core/src/tool/plugin/shell.ts sets OPENCODE=1, read 2026-12-05).
_HARNESS_MARKERS = {CLAUDE_CODE: "CLAUDECODE", OPENCODE: "OPENCODE"}


@dataclass(frozen=True)
class HookHandler:
    event: str  # the Claude Code hook event
    command: str  # run from the project's root
    timeout_seconds: int


_UV = "uv run --quiet --frozen"
CLAUDE_CODE_HOOKS = (
    # Runs at every start, so a session installs what a newer kernel adds; prints nothing, so adds nothing to context.
    HookHandler("SessionStart", f"{_UV} engine-harness install --harness {CLAUDE_CODE} --quiet", 120),
    HookHandler("Stop", f"{_UV} engine-stop-guard hook claude-code", 60),
    HookHandler("SubagentStart", f"{_UV} engine-stop-guard hook claude-code-subagent-start", 60),
    HookHandler("SubagentStop", f"{_UV} engine-stop-guard hook claude-code-subagent-stop", 60),
)


def detected_harnesses(environment: Mapping[str, str]) -> list[str]:
    """The harnesses whose shell this is, from the variables each sets in the commands it runs."""
    return [harness for harness, variable in _HARNESS_MARKERS.items() if environment.get(variable) == "1"]


@dataclass(frozen=True)
class HarnessConfig:
    model_map: dict[str, dict[str, str]]  # harness -> the kernel's model ID -> the harness's name for it


def harness_config_from(raw: Any) -> HarnessConfig:
    """What a `.engine-harness.yaml` sets, validated; no model map when the file is empty."""
    if raw is None:
        return HarnessConfig({})
    if not isinstance(raw, dict) or set(raw) - {"models", "model_grades", "standard_grade", "known_models"}:
        raise MalformedDocument(f"{CONFIG_FILE} is a mapping holding models, model_grades, standard_grade and known_models")
    models = raw.get("models", {})
    if not isinstance(models, dict) or set(models) - set(HARNESSES):
        raise MalformedDocument(f"{CONFIG_FILE}: models maps a harness ({', '.join(HARNESSES)}) to its model names")
    for harness, names in models.items():
        if not isinstance(names, dict) or not all(
            isinstance(key, str) and isinstance(value, str) and value for key, value in names.items()
        ):
            raise MalformedDocument(f"{CONFIG_FILE}: models.{harness} maps each of the kernel's model IDs to {harness}'s name for it")
    return HarnessConfig({harness: dict(names) for harness, names in models.items()})


def hook_command(handler: HookHandler) -> str:
    """`handler`'s command, run from the project's root, that never blocks by accident and does nothing where the kernel
    is not installed. Claude Code reads exit code 2 from a Stop hook as a block (code.claude.com/docs/en/hooks § Exit
    code 2, read 2026-12-08), and uv exits 2 when it cannot run the command, so: a repository whose lockfile does not
    name the kernel exits 0 at once; uv's own report that the command is missing exits 0 silently; any other exit 2 becomes
    1, a non-blocking error the person sees. The command's output and exit codes 0 and 1 pass through unchanged."""
    return (
        f"cd \"$CLAUDE_PROJECT_DIR\" && grep -qsF '{KERNEL_IN_LOCKFILE}' uv.lock || exit 0; "
        f"{{ failure=$({handler.command} 2>&1 1>&3); exit_code=$?; }} 3>&1; "
        f'case "$failure" in *"{UV_COMMAND_MISSING}"*) exit 0 ;; esac; '
        '[ -z "$failure" ] || printf \'%s\\n\' "$failure" >&2; '
        '[ "$exit_code" -ne 2 ] || exit 1; exit "$exit_code"'
    )


def _owned(handler: Any) -> bool:
    return isinstance(handler, dict) and any(owned in str(handler.get("command", "")) for owned in _OWNED_COMMANDS)


def _group(handler: HookHandler) -> dict[str, Any]:
    return {"hooks": [{"type": "command", "command": hook_command(handler), "timeout": handler.timeout_seconds}]}


def merged_claude_code_settings(current: Any, commit_timezone: str = DEFAULT_COMMIT_TIMEZONE) -> dict[str, Any]:
    """`current` settings with the kernel's hooks installed: its own earlier handlers removed wherever they are, every
    other key and handler kept as it was, and the current handlers last in their events; and `env.TZ` set to the zone
    commits here are dated in, so an agent's commits carry its offset (`guideline:changes-and-commits` § Commit Dates).
    Claude Code applies a settings file's `env` to every session (code.claude.com, "Settings files and precedence" §
    Settings files and who they affect, https://code.claude.com/docs/en/settings, read 2026-12-31). A second install
    changes nothing."""
    if not isinstance(current, dict):
        raise MalformedDocument(f"{CLAUDE_CODE_SETTINGS} is a JSON object")
    hooks = current.get("hooks", {})
    if not isinstance(hooks, dict) or not all(isinstance(groups, list) for groups in hooks.values()):
        raise MalformedDocument(f"{CLAUDE_CODE_SETTINGS}: hooks maps each event to a list of matcher groups")
    merged: dict[str, list[Any]] = {}
    for event, groups in hooks.items():
        kept = []
        for group in groups:
            if isinstance(group, dict) and isinstance(group.get("hooks"), list):
                others = [handler for handler in group["hooks"] if not _owned(handler)]
                if not others:
                    continue
                group = {**group, "hooks": others}
            kept.append(group)
        if kept:
            merged[event] = kept
    for handler in CLAUDE_CODE_HOOKS:
        merged.setdefault(handler.event, []).append(_group(handler))
    environment = current.get("env", {})
    if not isinstance(environment, dict):
        raise MalformedDocument(f"{CLAUDE_CODE_SETTINGS}: env maps each variable's name to its value")
    return {**current, "hooks": merged, "env": {**environment, TIME_ZONE_VARIABLE: commit_timezone}}


def settings_text(settings: Mapping[str, Any]) -> str:
    return json.dumps(settings, indent=2) + "\n"


def harness_directory(harness: str, root: Path) -> Path:
    """Where `harness` reads a project's configuration."""
    return root / (".claude" if harness == CLAUDE_CODE else ".opencode")


def claude_code_settings_path(root: Path) -> Path:
    return harness_directory(CLAUDE_CODE, root) / CLAUDE_CODE_SETTINGS.name


def opencode_plugin_path(root: Path) -> Path:
    return harness_directory(OPENCODE, root) / OPENCODE_PLUGIN


def require_harnesses(harnesses: list[str]) -> list[str]:
    unknown = [harness for harness in harnesses if harness not in HARNESSES]
    if unknown:
        raise InvalidArgument(f"--harness is one of {', '.join(HARNESSES)}, not {', '.join(unknown)}")
    return list(dict.fromkeys(harnesses))
