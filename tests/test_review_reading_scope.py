"""The reading-scope measurement: what a reviewer read, split between the change, the battery's files, the reference
material and anything else."""

import json
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.lint.checks import check_run_log
from convergence_engine_kernel.review import costs
from convergence_engine_kernel.review.reading_scope import ReadingTally, reading_kind, reading_split
from convergence_engine_kernel.review.tool_call_paths import named_paths
from tests.test_run_log import MEASURED, PATH, REVIEWER, VOCABULARIES, record

ROOT = "/w/repo"
CHANGED = frozenset({"guidelines/changed.md"})


def call(call_id: str, name: str, **tool_input: str) -> dict[str, Any]:
    return {"type": "tool_use", "id": call_id, "name": name, "input": tool_input}


def result(call_id: str, text: str | list[dict[str, str]]) -> str:
    return json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": call_id, "content": text}]}})


def asked(*calls: dict[str, Any]) -> str:
    return json.dumps({"type": "assistant", "message": {"content": list(calls)}})


class TestKinds:
    @pytest.mark.parametrize(
        "tool_use, kind",
        [
            (call("a", "Read", file_path=f"{ROOT}/guidelines/changed.md"), "change"),
            (call("a", "Bash", command=f"git -C {ROOT} diff origin/main -- src"), "change"),
            (call("a", "Bash", command="git log -p -3"), "change"),
            (call("a", "Read", file_path=f"{ROOT}/.claude/guard-reports/2026-12-16-x.context.md"), "battery"),
            (call("a", "Read", file_path=f"{ROOT}/.agent-definitions/agents/guard-x.md"), "battery"),
            (call("a", "Read", file_path=f"{ROOT}/decisions/2026/12/a.md"), "reference"),
            (call("a", "Grep", pattern="x", path=ROOT), "reference"),
            (call("a", "Bash", command=f"sed -n 1,9p {ROOT}/guidelines/other.md {ROOT}/guidelines/changed.md"), "change"),
            (call("a", "Read", file_path="/w/repo-other/guidelines/changed.md"), "other"),
            (call("a", "WebFetch", url="https://example.invalid"), "other"),
            (call("a", "Bash", command="git log --oneline -3"), "other"),
            (call("a", "Bash", command=f"cd {ROOT} && cat .claude/agents/guard-x.md"), "battery"),
            (call("a", "Bash", command=f"cd {ROOT} && sed -n 1,40p ./decisions/a.md"), "reference"),
            (call("a", "Bash", command=f"cd {ROOT}-other && cat decisions/a.md"), "other"),
            (call("a", "Bash", command=f"cd {ROOT} && uv run --frozen engine-context-retrieval read decision:x"), "reference"),
            (call("a", "Bash", command="task context -- governs guidelines/a.md"), "reference"),
            # what a command does decides before the paths it names, as for turns (registry:turn-classes)
            (call("a", "Bash", command=f"git -C {ROOT} log --oneline -- guidelines/changed.md"), "other"),
            (call("a", "Bash", command=f"grep -n x {ROOT}/guidelines/changed.md"), "reference"),
            (call("a", "Bash", command=f"git -C {ROOT} diff --stat origin/main"), "change"),
            (call("a", "Bash", command=f"cd {ROOT} && git show HEAD:decisions/a.md"), "reference"),
            (call("a", "Bash", command=f"cd {ROOT} && git show HEAD:guidelines/changed.md"), "change"),
        ],
    )
    def test_a_call_is_placed_by_what_it_names(self, tool_use: dict[str, Any], kind: str) -> None:
        assert reading_kind(tool_use, ROOT, CHANGED)[0] == kind

    def test_paths_are_read_relative_to_the_root(self) -> None:
        tool_use = call("a", "Bash", command=f"cat '{ROOT}/a b' {ROOT}/c.md|head; ls {ROOT}")
        assert named_paths(tool_use, ROOT) == ["a", "c.md"]
        assert named_paths(call("a", "Glob", path=ROOT), ROOT) == ["."]
        changed_into = call("a", "Bash", command=f"cd '{ROOT}' && cat guidelines/changed.md README.md -n | grep -v ~/x")
        assert named_paths(changed_into, ROOT) == ["guidelines/changed.md", "README.md"]


class TestSplit:
    def test_each_result_counts_once_by_its_size(self) -> None:
        lines = [
            asked(call("1", "Read", file_path=f"{ROOT}/guidelines/changed.md"), call("2", "Read", file_path=f"{ROOT}/decisions/a.md")),
            result("1", "x" * 400),
            result("1", "x" * 400),  # a result recorded twice counts once
            result("2", [{"type": "text", "text": "y" * 80}]),
            result("9", "z" * 999),  # a result with no call in this transcript counts nowhere
        ]
        split = reading_split(lines, ROOT, CHANGED)
        assert split == {
            "change": ReadingTally(1, 100),
            "battery": ReadingTally(0, 0),
            "reference": ReadingTally(1, 20),
            "other": ReadingTally(0, 0),
        }
        assert reading_split(lines, ROOT, frozenset())["reference"] == ReadingTally(2, 120)  # what is changed decides

    def test_an_output_saved_by_the_harness_counts_as_the_call_that_produced_it(self) -> None:
        saved = "/harness/tool-results/b1.txt"
        lines = [
            asked(call("1", "Bash", command=f"git -C {ROOT} diff origin/main")),
            result("1", f"<persisted-output>\nOutput too large (43KB). Full output saved to: {saved}\n\nPreview"),
            asked(call("2", "Read", file_path=saved)),
            result("2", "d" * 400),
            asked(call("3", "Read", file_path="/harness/tool-results/unknown.txt")),
            result("3", "u" * 40),
            asked(call("4", "Bash", command=f"sed -n 400,800p {saved}")),
            result("4", "e" * 400),
        ]
        split = reading_split(lines, ROOT, CHANGED)
        assert split["change"].approximate_tokens > 200 and split["other"] == ReadingTally(0, 10)


class TestInTheRunLog:
    def test_a_reviewer_entry_carries_its_reading_when_the_change_is_known(self) -> None:
        lines = [
            json.dumps({"type": "assistant", "timestamp": "2026-12-09T10:00:00Z", "requestId": "r", "message": {"usage": {}}}),
            asked(call("1", "Read", file_path=f"{ROOT}/decisions/a.md")),
            result("1", "y" * 40),
        ]
        run = costs.parse_transcript({"agentType": "guard-x"}, lines)
        assert run is not None and "reading" not in costs.reviewer_entry(run)
        entry = costs.reviewer_entry(costs.with_reading(run, lines, ROOT, CHANGED))
        assert entry["reading"]["reference"] == {"files": 1, "approximate_tokens": 10}

    def test_lint_checks_the_reading_block(self) -> None:
        reading = {kind: {"files": 0, "approximate_tokens": 0} for kind in ("change", "battery", "reference", "other")}
        good = {**MEASURED, "reviewers": [{**REVIEWER, "reading": reading}]}
        assert check_run_log(PATH, record(cost=good), VOCABULARIES) == []
        bad = {**MEASURED, "reviewers": [{**REVIEWER, "reading": {"change": {"files": 1}}}]}
        assert "reading holds exactly" in check_run_log(PATH, record(cost=bad), VOCABULARIES)[0].message
        negative = {**MEASURED, "reviewers": [{**REVIEWER, "reading": {**reading, "other": {"files": -1, "approximate_tokens": 0}}}]}
        assert "reading.other counts are whole numbers" in check_run_log(PATH, record(cost=negative), VOCABULARIES)[0].message
        unread = {**MEASURED, "reviewers": [{key: value for key, value in REVIEWER.items() if key != "reading"}]}
        assert "reading and turns_by_class are required" in check_run_log(PATH, record(cost=unread), VOCABULARIES)[0].message
        assert yaml.safe_dump(good)  # stays plain data
