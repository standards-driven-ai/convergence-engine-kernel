"""CONFLICT_MARKER: a merge's leftover conflict markers are found in every tracked text file, and nothing else is."""

import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.lint.conflict_markers import check_conflict_markers, conflict_marker_lines
from tests.conftest import lint

OPENING, SEPARATOR, CLOSING = "<" * 7 + " ", "=" * 7, ">" * 7 + " "
CONFLICT = f"before\n{OPENING}HEAD\nours\n{SEPARATOR}\ntheirs\n{CLOSING}origin/main\nafter\n"


class TestConflictMarkerLines:
    def test_every_marker_of_a_conflict_is_found(self) -> None:
        assert conflict_marker_lines(CONFLICT) == [2, 4, 6]

    @pytest.mark.parametrize("line", [f"{OPENING}HEAD", f"{CLOSING}abc123", SEPARATOR, f"{SEPARATOR}\r"])
    def test_each_marker_alone_is_found(self, line: str) -> None:
        assert conflict_marker_lines(f"text\n{line}\n") == [2]

    @pytest.mark.parametrize(
        "text",
        [
            "a heading\n" + "=" * 9 + "\n",
            f"{SEPARATOR} not alone\n",
            f" {OPENING}indented\n",
            "<" * 7 + "no space\n",
            f"quoted {CLOSING}mid-line\n",
            "",
        ],
    )
    def test_text_that_only_resembles_a_marker_is_not_found(self, text: str) -> None:
        assert conflict_marker_lines(text) == []

    @pytest.mark.parametrize("fence", ["```", "~~~"])
    def test_a_separator_inside_a_code_fence_is_not_a_marker(self, fence: str) -> None:
        assert conflict_marker_lines(f"{fence}text\n{SEPARATOR}\n{fence}\n{SEPARATOR}\n") == [4]

    def test_an_opening_or_closing_marker_counts_even_inside_a_fence(self) -> None:
        assert conflict_marker_lines(f"```\n{OPENING}HEAD\n```\n") == [2]

    def test_findings_name_the_file_and_line(self) -> None:
        findings = check_conflict_markers("backlog/x.md", CONFLICT)
        assert [(finding.check_id, finding.path) for finding in findings] == [("CONFLICT_MARKER", "backlog/x.md")] * 3
        assert findings[0].message.startswith("line 2 is a git conflict marker")


def _git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)


class TestInARepository:
    def test_a_marker_in_a_tracked_file_fails_lint_and_an_untracked_one_does_not(self, engine_repository: Path) -> None:
        _git(engine_repository, "init", "-q")
        (engine_repository / "backlog" / "notes.txt").write_text(CONFLICT)
        (engine_repository / "README.md").write_text(CONFLICT)
        (engine_repository / "image.bin").write_bytes(b"\xff\xfe" + CONFLICT.encode())
        _git(engine_repository, "add", "backlog/notes.txt", "image.bin")
        findings = lint(engine_repository)
        assert {finding.path for finding in findings if finding.check_id == "CONFLICT_MARKER"} == {"backlog/notes.txt"}

    def test_a_clean_tracked_repository_has_no_findings(self, engine_repository: Path) -> None:
        _git(engine_repository, "init", "-q")
        _git(engine_repository, "add", "-A")
        assert lint(engine_repository) == []

    def test_outside_git_the_scanned_files_are_checked(self, engine_repository: Path) -> None:
        (engine_repository / "decisions" / "README.md").write_text(CONFLICT)
        findings = lint(engine_repository)
        assert ("CONFLICT_MARKER", "decisions/README.md") in {(finding.check_id, finding.path) for finding in findings}
