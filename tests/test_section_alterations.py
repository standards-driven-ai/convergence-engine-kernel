"""Which sections a diff altered: hunks mapped to the headings of the file on each side."""

import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.context_retrieval import commit_sections
from convergence_engine_kernel.section_alterations import (
    ADDED,
    ALTERED,
    MOVED,
    REMOVED,
    RETITLED,
    FileAlteration,
    Hunk,
    SectionAlteration,
    line_sections,
    parse_patch,
    section_label,
    sections_altered,
)

HEADER = "---\nguideline_uuid: x\ntitle: T\n---\n"
BASE = HEADER + "\n# T\n\nOpening.\n\n## One\n\nFirst.\n\n### Deep\n\nDeeper.\n\n## Two\n\nSecond.\n\n```\n## not a heading\n```\n"


def _git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True).stdout


def altered(old: str | None, new: str | None, tmp_path: Path) -> FileAlteration:
    """Diff two texts with git, as the tools do, and map the hunks to sections."""
    _git(tmp_path, "init", "-q")
    if old is None or new is None:
        return sections_altered(old, new, ())
    (tmp_path / "old.md").write_text(old, encoding="utf-8")
    (tmp_path / "new.md").write_text(new, encoding="utf-8")
    completed = subprocess.run(
        ["git", "-C", str(tmp_path), "diff", "--no-index", "-U0", "--full-index", "--no-color", "old.md", "new.md"],
        capture_output=True,
        text=True,
        check=False,
    )
    patches = parse_patch(completed.stdout)
    return sections_altered(old, new, patches[0].hunks if patches else ())


def trails(found: FileAlteration) -> set[tuple[tuple[str, ...], str]]:
    return {(alteration.trail, alteration.effect) for alteration in found.sections}


class TestLineSections:
    def test_each_line_takes_its_innermost_heading_below_the_title(self) -> None:
        sections = line_sections(BASE)
        lines = BASE.splitlines()
        assert sections.trail(lines.index("Opening.")) == ()
        assert sections.trail(lines.index("First.")) == ("One",)
        assert sections.trail(lines.index("Deeper.")) == ("One", "Deep")
        assert sections.trail(lines.index("Second.")) == ("Two",)

    def test_a_heading_in_a_fence_or_the_header_is_not_a_heading(self) -> None:
        sections = line_sections(BASE)
        lines = BASE.splitlines()
        assert sections.heading_level(lines.index("## not a heading")) == 0
        assert sections.trail(lines.index("## not a heading")) == ("Two",)
        assert sections.in_header(1) and not sections.in_header(lines.index("# T"))
        assert sections.heading_level(lines.index("## Two")) == 2

    def test_an_indented_fence_hides_its_headings_and_a_line_before_any_heading_is_the_opening(self) -> None:
        text = "Before.\n# T\n\n## A\n\n   ~~~\n## hidden\n   ~~~\n\n### B\n\nIn B.\n"
        sections = line_sections(text)
        lines = text.splitlines()
        assert sections.trail(0) == ()
        assert sections.heading_level(lines.index("## hidden")) == 0 and sections.trail(lines.index("## hidden")) == ("A",)
        assert sections.trail(lines.index("In B.")) == ("A", "B")
        assert sections.heading_level(lines.index("### B")) == 3

    def test_a_text_without_a_header_has_none(self) -> None:
        assert not line_sections("# T\n\n## A\n").in_header(0)


class TestSectionsAltered:
    def test_a_body_edit_alters_only_its_section(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE.replace("Second.", "Second, edited."), tmp_path)
        assert trails(found) == {(("Two",), ALTERED)} and not found.header

    def test_a_hunk_spanning_headings_names_each_section_it_changes(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE.replace("Deeper.\n\n## Two\n\nSecond.", "Deeper, now.\n\n## Two\n\nSecond, now."), tmp_path)
        assert trails(found) == {(("One", "Deep"), ALTERED), (("Two",), ALTERED)}

    def test_a_retitled_heading_names_its_new_and_former_titles(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE.replace("## Two", "## Second Part"), tmp_path)
        assert found.sections == (SectionAlteration(("Second Part",), RETITLED, ("Two",)),)

    def test_a_retitled_heading_with_an_edited_body_is_one_retitling(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE.replace("## Two\n\nSecond.", "## Second Part\n\nSecond, edited."), tmp_path)
        assert trails(found) == {(("Second Part",), RETITLED)}

    def test_a_moved_section_is_moved(self, tmp_path: Path) -> None:
        moved = BASE.replace(
            "## One\n\nFirst.\n\n### Deep\n\nDeeper.\n\n## Two\n\nSecond.\n",
            "## Two\n\nSecond.\n\n## One\n\nFirst.\n\n### Deep\n\nDeeper.\n",
        )
        found = altered(BASE, moved, tmp_path)
        assert trails(found) == {(("Two",), MOVED)}  # git moves the shorter section; the other is untouched

    def test_an_added_section_absorbs_its_own_subsections(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE + "\n## Three\n\nThird.\n\n### Under\n\nBelow.\n", tmp_path)
        assert trails(found) == {(("Three",), ADDED)}

    def test_a_removed_section_is_removed(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE.replace("### Deep\n\nDeeper.\n\n", ""), tmp_path)
        assert trails(found) == {(("One", "Deep"), REMOVED)}

    def test_a_front_matter_only_edit_alters_the_header_and_no_section(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE.replace("title: T", "title: T2"), tmp_path)
        assert found.header and found.sections == ()

    def test_an_opening_edit_alters_the_opening(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE.replace("Opening.", "Opening, edited."), tmp_path)
        assert trails(found) == {((), ALTERED)}

    def test_a_blank_line_only_edit_alters_nothing(self, tmp_path: Path) -> None:
        found = altered(BASE, BASE.replace("First.\n\n", "First.\n\n\n"), tmp_path)
        assert found.sections == () and not found.header

    @pytest.mark.parametrize(("old", "new", "whole"), [(None, BASE, ADDED), (BASE, None, REMOVED)])
    def test_a_whole_file_add_or_delete_is_the_whole_file(self, old: str | None, new: str | None, whole: str, tmp_path: Path) -> None:
        assert altered(old, new, tmp_path) == FileAlteration(whole, False, ())

    def test_lines_outside_either_text_are_ignored(self) -> None:
        assert sections_altered("a\n", "b\n", (Hunk((5,), (9,)),)).sections == ()


class TestParsePatch:
    def test_reads_blobs_and_numbers_from_a_zero_context_patch(self) -> None:
        patch = (
            "diff --git a/g.md b/g.md\nindex " + "a" * 40 + ".." + "b" * 40 + " 100644\n--- a/g.md\n+++ b/g.md\n"
            "@@ -3,2 +3 @@ x\n-old one\n-old two\n+new\n@@ -9,0 +9,2 @@\n+more\n+more\n"
        )
        (found,) = parse_patch(patch)
        assert (found.path, found.old_blob, found.new_blob) == ("g.md", "a" * 40, "b" * 40)
        assert found.hunks == (Hunk((3, 4), (3,)), Hunk((), (9, 10)))

    def test_a_new_file_has_no_old_blob(self) -> None:
        patch = "diff --git a/n.md b/n.md\nnew file mode 100644\nindex " + "0" * 40 + ".." + "c" * 40 + "\n@@ -0,0 +1 @@\n+x\n"
        assert parse_patch(patch)[0].old_blob is None

    def test_a_combined_hunk_keeps_only_the_merges_own_lines(self) -> None:
        patch = (
            "diff --cc m.md\nindex " + "a" * 40 + "," + "b" * 40 + ".." + "c" * 40 + "\n"
            "@@@ -4,1 -4,1 +4,3 @@@\n- left\n -right\n++resolved\n+ from right\n +from left\n"
        )
        (found,) = parse_patch(patch)
        assert (found.path, found.old_blob, found.new_blob) == ("m.md", "a" * 40, "c" * 40)
        assert found.hunks == (Hunk((), (4,)),)


class TestSectionLabel:
    @pytest.mark.parametrize(
        ("alteration", "label"),
        [
            (SectionAlteration(("A", "B"), ALTERED), "§ A § B"),
            (SectionAlteration((), ALTERED), "the opening"),
            (SectionAlteration(("A",), ADDED), "§ A (added)"),
            (SectionAlteration(("New",), RETITLED, ("Old",)), "§ New (retitled from § Old)"),
        ],
    )
    def test_names_the_section_and_what_was_done(self, alteration: SectionAlteration, label: str) -> None:
        assert section_label(alteration) == label


class TestSectionRows:
    def test_reading_texts_a_run_of_commits_at_a_time_finds_the_same_rows(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _git(tmp_path, "init", "-q", "-b", "main")
        _git(tmp_path, "config", "user.name", "t")
        _git(tmp_path, "config", "user.email", "t@example.invalid")
        text = BASE
        for number, (old, new) in enumerate([("First.", "First, one."), ("Second.", "Second, two."), ("Deeper.", "Deeper, three.")]):
            text = text.replace(old, new)
            (tmp_path / "record.md").write_text(text, encoding="utf-8")
            _git(tmp_path, "add", "-A")
            _git(tmp_path, "commit", "-q", "-m", f"c{number}")
        whole = commit_sections.section_rows(tmp_path, "HEAD", None)
        monkeypatch.setattr(commit_sections, "COMMITS_PER_READ", 1)
        assert commit_sections.section_rows(tmp_path, "HEAD", None) == whole
        assert {(row.trail, row.effect) for row in whole} == {(None, ADDED), (("Two",), ALTERED), (("One", "Deep"), ALTERED)}
