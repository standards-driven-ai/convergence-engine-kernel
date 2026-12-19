"""What each reviewer turn was spent on: one request, classed by its first tool call."""

import json
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.review import turn_classes
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.turn_classes import Turn, call_class, classify_turns, render_turns, signature
from tests.test_review_costs import SESSION_ID, measured_engine  # noqa: F401  (a fixture)

ROOT = "/w/repo"
CHANGED = frozenset({"guidelines/changed.md"})


def bash(command: str) -> dict[str, Any]:
    return {"type": "tool_use", "id": "x", "name": "Bash", "input": {"command": command}}


def tool(name: str, **tool_input: str) -> dict[str, Any]:
    return {"type": "tool_use", "id": "x", "name": name, "input": tool_input}


class TestCallClass:
    @pytest.mark.parametrize(
        "tool_use, turn_class",
        [
            (bash(f"cd {ROOT} && git diff origin/main -- src"), "read-change"),
            (bash("git show HEAD~1"), "read-change"),
            (tool("Read", file_path=f"{ROOT}/guidelines/changed.md"), "read-change"),
            (bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read guidelines/changed.md"), "read-change"),
            (bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read decision:2026-12-01-x"), "read-reference"),
            (bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval cited-by decision:x"), "read-reference"),
            (bash("task context -- governs guidelines/a.md"), "read-reference"),
            (tool("Read", file_path=f"{ROOT}/decisions/a.md"), "read-reference"),
            (bash(f"sed -n 1,40p {ROOT}/guidelines/other.md"), "read-reference"),
            (bash(f"cd {ROOT} && cat .claude/agents/guard-x.md"), "read-battery-files"),
            (bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval find 'defined once'"), "search"),
            (bash(f"git -C {ROOT} grep -n x"), "search"),
            (bash(f"grep -rn x {ROOT}/guidelines"), "search"),
            (tool("Grep", pattern="x"), "search"),
            (bash("git log --oneline -5"), "history"),
            (bash("git status --short"), "repository-state"),
            (bash(f"wc -l {ROOT}/a.md"), "repository-state"),
            (bash("uv run --frozen engine-lint ."), "run-check"),
            (bash("task test"), "run-check"),
            (bash("uv run --frozen engine-record new --help"), "tool-help"),
            (tool("Write", file_path="/tmp/report.md"), "report"),
            (tool("SubagentHandback", message="done"), "report"),
            (tool("WebFetch", url="https://example.invalid"), "other"),
            (bash("sleep 30"), "other"),
            (tool("Read", file_path="/elsewhere/a.md"), "other"),
        ],
    )
    def test_a_call_is_classed_by_what_it_does(self, tool_use: dict[str, Any], turn_class: str) -> None:
        assert call_class(tool_use, ROOT, CHANGED) == turn_class

    def test_a_signature_leaves_out_the_root_and_the_runner(self) -> None:
        assert (
            signature(bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read x"), ROOT) == "Bash engine-context-retrieval read"
        )
        assert signature(tool("Read", file_path=f"{ROOT}/a"), ROOT) == "Read"


def request(request_id: str, calls: list[dict[str, Any]], context: int = 100, output: int = 10) -> str:
    usage = {"input_tokens": 1, "cache_creation_input_tokens": 9, "cache_read_input_tokens": context - 10, "output_tokens": output}
    return json.dumps({"type": "assistant", "requestId": request_id, "message": {"content": calls, "usage": usage}})


class TestClassifyTurns:
    def test_each_request_is_one_turn_and_a_second_read_is_a_re_read(self) -> None:
        read = tool("Read", file_path=f"{ROOT}/decisions/a.md")
        lines = [
            request("r1", [read]),
            request("r1", []),  # the same request written over a second line
            request("r2", [read], context=300),
            request("r3", [bash("git status")]),
            request("r4", []),
            json.dumps({"type": "user", "message": {"content": []}}),
        ]
        turns = classify_turns(lines, ROOT, CHANGED)
        assert [turn.turn_class for turn in turns] == ["read-reference", "re-read", "repository-state", "report"]
        assert (turns[1].context_tokens, turns[1].output_tokens) == (300, 10)

    def test_the_first_call_decides_and_every_read_in_the_turn_is_remembered(self) -> None:
        lines = [
            request("r1", [bash("git status"), {**tool("Read", file_path=f"{ROOT}/decisions/a.md"), "id": "y"}]),
            request("r2", [tool("Read", file_path=f"{ROOT}/decisions/a.md")]),
        ]
        assert [turn.turn_class for turn in classify_turns(lines, ROOT, CHANGED)] == ["repository-state", "re-read"]

    def test_another_part_of_a_file_already_read_is_a_re_read(self) -> None:
        lines = [
            request("r1", [bash(f"sed -n 1,40p {ROOT}/decisions/a.md")]),
            request("r2", [bash(f"sed -n 41,80p {ROOT}/decisions/a.md")]),
            request("r3", [bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read decision:x")]),
            request("r4", [bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read decision:y")]),
            request("r5", [bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read decision:x")]),
        ]
        assert [turn.turn_class for turn in classify_turns(lines, ROOT, CHANGED)] == [
            "read-reference",
            "re-read",
            "read-reference",
            "read-reference",
            "re-read",
        ]

    def test_reading_a_saved_output_is_of_the_class_of_the_call_that_made_it(self) -> None:
        saved = "/harness/tool-results/b1.txt"
        diff = {**bash(f"git -C {ROOT} diff origin/main"), "id": "c1"}
        answer = {"type": "tool_result", "tool_use_id": "c1", "content": f"Output too large (43KB). Full output saved to: {saved}\n"}
        lines = [
            request("r1", [diff]),
            json.dumps({"type": "user", "message": {"content": [answer]}}),
            request("r2", [{**tool("Read", file_path=saved), "id": "c2"}]),
            request("r3", [{**tool("Read", file_path="/harness/tool-results/other.txt"), "id": "c3"}]),
        ]
        assert [turn.turn_class for turn in classify_turns(lines, ROOT, CHANGED)] == ["read-change", "read-change", "other"]

    def test_a_signature_names_no_local_folder(self) -> None:
        assert signature(bash("cat /home/someone/notes.txt"), ROOT) == "Bash cat PATH"


class TestRender:
    def test_shares_per_class_per_guardrail_and_what_fell_in_other(self) -> None:
        turns = {
            "a": [Turn("read-change", "Bash git diff", 300, 30), Turn("other", "Bash sleep 30", 100, 10)],
            "b": [Turn("report", "SubagentHandback", 600, 60)],
        }
        text = render_turns(turns)
        assert "| read-change | 1 | 33.3% | 30.0% | 30.0% |" in text
        assert "| all | 3 | 100% | 1,000 tokens | 100 tokens |" in text
        assert "| a | 2 | 50.0% |  | 50.0% |" in text
        assert "- 1 of `Bash sleep 30`" in text
        assert "other" not in render_turns({"b": turns["b"]}).split("\n\n")[-1]

    def test_every_class_is_named_in_the_module(self) -> None:
        assert all(f"`{name}`" in (turn_classes.__doc__ or "") for name in turn_classes.TURN_CLASSES)


def test_the_command_classes_a_measured_sessions_turns(
    measured_engine: Path,  # noqa: F811
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert review_main(["--root", str(measured_engine), "classify-turns", "--session", SESSION_ID]) == 0
    out = capsys.readouterr().out
    assert "| read-change | 1 | 100.0% |" in out and "| standards-conformance | 1 |" in out
