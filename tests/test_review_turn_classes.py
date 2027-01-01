"""What each reviewer turn was spent on: one request, classed by its first tool call."""

import json
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel import kernel_data
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.review import turn_classes
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.turn_classes import (
    ReviewerTurns,
    Turn,
    call_class,
    classify_turns,
    render_turns,
    signature,
    turns_by_class,
)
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
            (bash("git log -p -3 -- guidelines/a.md"), "read-change"),
            (tool("Read", file_path=f"{ROOT}/guidelines/changed.md"), "read-change"),
            (bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read guidelines/changed.md"), "read-change"),
            (bash(f"cd {ROOT} && git show HEAD:guidelines/changed.md | sed -n 1,20p"), "read-change"),
            (bash(f"cd {ROOT} && git status --short && git diff origin/main -- src"), "read-change"),
            (bash(f"wc -l {ROOT}/a.md && git diff origin/main"), "read-change"),
            (bash("git diff --stat origin/main -- ."), "list-change"),
            (bash("git diff origin/main --name-only"), "list-change"),
            (bash("git show --stat 0a7d81a && git show 0a7d81a -- guard-log"), "list-change"),
            (bash("git log --oneline 6201df0..HEAD && git diff 6201df0 --stat"), "list-change"),
            (bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read decision:2026-12-01-x"), "read-reference"),
            (bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval cited-by decision:x"), "read-reference"),
            (bash("task context -- governs guidelines/a.md"), "read-reference"),
            (bash(f"cd {ROOT} && git show 2523b39:decisions/a.md"), "read-reference"),
            (tool("Read", file_path=f"{ROOT}/decisions/a.md"), "read-reference"),
            (bash(f"sed -n 1,40p {ROOT}/guidelines/other.md"), "read-reference"),
            (bash(f"f={ROOT}/decisions/a.md; cat $f {ROOT}/decisions/a.md"), "read-reference"),
            (bash(f"cd {ROOT} && cat .claude/agents/guard-x.md"), "read-battery-files"),
            (tool("Read", file_path="/harness/tool-results/b1.txt"), "read-saved-output"),
            (bash("sed -n 150,320p /harness/tool-results/b1.txt"), "read-saved-output"),
            (bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval find 'defined once'"), "search"),
            (bash("task context -- find 'defined once'"), "search"),
            (bash(f"git -C {ROOT} grep -n x"), "search"),
            (bash(f"grep -rn x {ROOT}/guidelines"), "search"),
            (bash(f"grep -n x {ROOT}/guidelines/changed.md"), "search"),  # the command decides before the path
            (tool("Grep", pattern="x"), "search"),
            (bash("git log --oneline -5"), "history"),
            (bash(f"git -C {ROOT} log --oneline -- guidelines/changed.md"), "history"),  # the command decides before the path
            (bash(f"cd {ROOT} && git blame guidelines/changed.md"), "history"),
            (bash("git status --short"), "repository-state"),
            (bash(f"wc -l {ROOT}/a.md"), "repository-state"),
            (bash("uv run --frozen engine-lint ."), "run-check"),
            (bash("task test"), "run-check"),
            (bash("uv run --frozen engine-record new --help"), "tool-help"),
            (tool("Write", file_path="/tmp/report.md"), "report"),
            (tool("SubagentHandback", message="done"), "report"),
            (tool("WebFetch", url="https://example.invalid"), "other"),
            (bash("sleep 30"), "other"),
            (bash("git fetch"), "other"),
            (tool("Read", file_path="/elsewhere/a.md"), "other"),
        ],
    )
    def test_a_call_is_classed_by_what_it_does(self, tool_use: dict[str, Any], turn_class: str) -> None:
        assert call_class(tool_use, ROOT, CHANGED) == turn_class

    def test_the_changed_paths_decide_what_a_read_is(self) -> None:
        read = tool("Read", file_path=f"{ROOT}/decisions/a.md")
        assert (call_class(read, ROOT, CHANGED), call_class(read, ROOT, frozenset({"decisions/a.md"}))) == ("read-reference", "read-change")

    def test_a_saved_output_seen_in_the_transcript_is_known_wherever_it_was_saved(self) -> None:
        read = tool("Read", file_path="/elsewhere/b1.txt")
        assert call_class(read, ROOT, CHANGED, frozenset({"/elsewhere/b1.txt"})) == "read-saved-output"
        assert call_class(read, ROOT, CHANGED) == "other"

    def test_every_class_the_rules_give_is_in_the_registry(self) -> None:
        names: tuple[str, ...] = (
            "READ_CHANGE",
            "LIST_CHANGE",
            "READ_REFERENCE",
            "READ_BATTERY_FILES",
            "READ_SAVED_OUTPUT",
            "RE_READ",
            "SEARCH",
            "HISTORY",
        )
        names += ("REPOSITORY_STATE", "RUN_CHECK", "TOOL_HELP", "REPORT", "OTHER")
        given = {getattr(turn_classes, name) for name in names}
        assert given == set(turn_classes.class_parents())
        assert turn_classes.class_parents()["list-change"] == "read-change"
        assert turn_classes.top_class("list-change") == "read-change" and turn_classes.top_class("search") == "search"

    def test_a_signature_leaves_out_the_root_and_the_runner_and_keeps_the_options(self) -> None:
        assert (
            signature(bash(f"cd {ROOT} && uv run --frozen engine-context-retrieval read x"), ROOT) == "Bash engine-context-retrieval read"
        )
        assert signature(bash("git status && git diff --stat main -- ."), ROOT) == "Bash git diff --stat --"
        assert signature(tool("Read", file_path=f"{ROOT}/a"), ROOT) == "Read"


def request(request_id: str, calls: list[dict[str, Any]], context: int = 100, output: int = 10) -> str:
    usage = {"input_tokens": 1, "cache_creation_input_tokens": 9, "cache_read_input_tokens": context - 10, "output_tokens": output}
    return json.dumps({"type": "assistant", "requestId": request_id, "message": {"content": calls, "usage": usage}})


def saved(call_id: str, path: str) -> str:
    answer = {"type": "tool_result", "tool_use_id": call_id, "content": f"Output too large (43KB). Full output saved to: {path}\n"}
    return json.dumps({"type": "user", "message": {"content": [answer]}})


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
            request("r6", [bash(f"cd {ROOT} && git show HEAD:decisions/a.md")]),
        ]
        assert [turn.turn_class for turn in classify_turns(lines, ROOT, CHANGED)] == [
            "read-reference",
            "re-read",
            "read-reference",
            "read-reference",
            "re-read",
            "re-read",
        ]

    def test_listing_what_changed_is_never_a_re_read(self) -> None:
        lines = [request("r1", [bash("git diff --stat main")]), request("r2", [bash("git diff --stat main")])]
        assert [turn.turn_class for turn in classify_turns(lines, ROOT, CHANGED)] == ["list-change", "list-change"]

    def test_reading_a_saved_output_is_its_own_class_and_knows_what_it_followed(self) -> None:
        saved_path = "/harness/tool-results/b1.txt"
        lines = [
            request("r1", [{**bash(f"git -C {ROOT} diff origin/main"), "id": "c1"}]),
            saved("c1", saved_path),
            request("r2", [{**tool("Read", file_path=saved_path), "id": "c2"}]),
            request("r3", [{**bash(f"sed -n 400,800p {saved_path}"), "id": "c3"}]),
            request("r4", [{**tool("Read", file_path="/harness/tool-results/other.txt"), "id": "c4"}]),
        ]
        turns = classify_turns(lines, ROOT, CHANGED)
        assert [(turn.turn_class, turn.saved_from) for turn in turns] == [
            ("read-change", None),
            ("read-saved-output", "read-change"),
            ("re-read", None),
            ("read-saved-output", None),  # saved by another session: what it followed is not known here
        ]

    def test_a_signature_names_no_local_folder(self) -> None:
        assert signature(bash("cat /home/someone/notes.txt"), ROOT) == "Bash cat PATH"


class TestTurnsByClass:
    def test_each_class_in_registry_order_with_its_turns_in_a_row(self) -> None:
        turns = [Turn(name, "s", 1, 1) for name in ("report", "read-change", "read-change", "list-change", "read-change", "report")]
        assert turns_by_class(turns) == {
            "read-change": {"turns": 3, "in_a_row": 1},
            "list-change": {"turns": 1, "in_a_row": 0},
            "report": {"turns": 2, "in_a_row": 0},
        }
        assert turns_by_class([]) == {}


def reviewer(guardrail: str, *classes: str, model: str = "opus") -> ReviewerTurns:
    return ReviewerTurns(guardrail, model, tuple(Turn(name, f"Bash {name}", 100, 10) for name in classes))


class TestRender:
    def test_a_parent_counts_its_subclasses_and_figures_are_per_reviewer(self) -> None:
        text = render_turns(
            [
                reviewer("a", "read-change", "list-change", "read-change", "other"),
                reviewer("b", "read-change", "report", model="haiku"),
            ]
        )
        assert "| read-change | 4 | 2.00 | 66.7% | 50.0% | 66.7% | 66.7% |" in text
        assert "| list-change (part of read-change) | 1 | 0.50 | 16.7% | 0.0% |" in text
        assert "| all, 2 reviewers | 6 | 3.00 | 100% | 0.0% | 600 tokens | 60 tokens |" in text
        assert "| a | opus (1) | 1 | 4 | 4.00 | 0.0% | 400 | 3.00 |  | 1.00 |" in text
        assert "| b | haiku (1) | 1 | 2 | 2.00 | 0.0% | 200 | 1.00 | 1.00 |  |" in text
        assert "Commonest turns in `other`:\n- 1 of `Bash other`" in text

    def test_it_looks_inside_the_classes_asked_and_says_what_saved_outputs_followed(self) -> None:
        turns = (Turn("read-change", "Bash git diff --", 1, 1), Turn("read-saved-output", "Read", 1, 1, saved_from="read-change"))
        text = render_turns([ReviewerTurns("a", "opus", turns)], inside=("read-change", "search"))
        assert "`read-saved-output` followed: read-change 1" in text
        assert "Commonest turns in `read-change`:\n- 1 of `Bash git diff --`" in text
        assert "in `search`" not in text and "in `other`" not in text


class TestRegistry:
    def test_a_subclass_of_a_subclass_is_refused(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        (tmp_path / "registries").mkdir()
        rows = "| `a` | |  x |\n| `b` | `a` | x |\n| `c` | `b` | x |\n"
        table = f"| Value | Part of | Meaning |\n| --- | --- | --- |\n{rows}"
        (tmp_path / "registries" / "turn-classes.md").write_text(f"---\nregistry_slug: turn-classes\n---\n\n{table}")
        monkeypatch.setattr(kernel_data, "kernel_data_root", lambda: tmp_path)
        with pytest.raises(MalformedRecord, match=r"\['b'\]"):
            kernel_data.read_turn_classes()


def test_the_command_classes_a_measured_sessions_turns(
    measured_engine: Path,  # noqa: F811
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert review_main(["--root", str(measured_engine), "classify-turns", "--session", SESSION_ID, "--inside", "read-change"]) == 0
    out = capsys.readouterr().out
    assert "| read-change | 1 | 1.00 | 100.0% |" in out and "| standards-conformance | claude-opus-5-5 (1) | 1 | 1 |" in out
    assert "Commonest turns in `read-change`:" in out
    with pytest.raises(SystemExit):
        review_main(["--root", str(measured_engine), "classify-turns", "--inside", "no-such-class"])
