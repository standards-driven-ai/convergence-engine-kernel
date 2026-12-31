"""A standard's part as last ratified, beside its latest text: `read --ratified` over generated git repositories."""

from pathlib import Path

import pytest

from convergence_engine_kernel.context_retrieval import ratified_texts
from convergence_engine_kernel.context_retrieval.ratified_texts import BackingEntry, NoRatifiedText, RatifiedText
from tests.test_context_versions import blocks, run
from tests.versions_repository import Repository, standing_uuid

STANDARD = standing_uuid(31)
STANDARD_PATH = "guidelines/standard.md"
D1, D2, D3 = standing_uuid(41), standing_uuid(42), standing_uuid(43)
MARK = "ratified: {member_uuid: 00000000-0000-4000-8000-000000000001, capability: ratify, ratified_on: 2026-12-29}\n"


def decision_text(document_uuid: str, slug: str, ratified: bool) -> str:
    mark = MARK if ratified else ""
    return f'---\ndecision_uuid: {document_uuid}\ndecision_slug: {slug}\ntitle: "{slug}"\n{mark}---\n\n# {slug}\n\nDecided.\n'


def standard_text(backing: list[tuple[str, str | None]], part_a: str, part_b: str = "B text.") -> str:
    entries = "".join(
        f'  - {{document_kind: decision, document_uuid: {uuid}, document_title: "d"'
        + (f', backs_section: "{part}"' if part else "")
        + "}\n"
        for uuid, part in backing
    )
    return (
        f'---\nguideline_uuid: {STANDARD}\nguideline_slug: standard\ntitle: "standard"\nstanding: active\ngoverned_by:\n{entries}---\n\n'
        f"# standard\n\nOpening.\n\n## Part A\n\n{part_a}\n\n### Detail\n\nDetail of A.\n\n## Part B\n\n{part_b}\n"
    )


@pytest.fixture
def revised(tmp_path: Path) -> Repository:
    """Part A and Part B ratified by D1 and D2; then Part A revised under D3, still draft."""
    repository = Repository(tmp_path)
    repository.write("decisions/d1.md", decision_text(D1, "d1", ratified=True))
    repository.write("decisions/d2.md", decision_text(D2, "d2", ratified=True))
    repository.write(STANDARD_PATH, standard_text([(D1, "Part A"), (D2, "Part B")], "A text."))
    repository.commit("Ratified standard")
    repository.write("decisions/d3.md", decision_text(D3, "d3", ratified=False))
    repository.write(STANDARD_PATH, standard_text([(D1, "Part A"), (D2, "Part B"), (D3, "Part A")], "A revised."))
    repository.commit("Revise Part A under a draft Decision")
    return repository


# ---------- pure parts ----------


def test_a_part_waits_on_the_decisions_named_for_it_or_the_nearest_heading_above() -> None:
    entries = [BackingEntry(D1, "Part A"), BackingEntry(D2, None), BackingEntry(D3, "Part B")]
    assert ratified_texts.governing_decisions(entries, ("Part A",)) == (D1,)
    assert ratified_texts.governing_decisions(entries, ("Part A", "Detail")) == (D1,)
    assert ratified_texts.governing_decisions(entries, ("Part C",)) == (D2,)
    assert ratified_texts.governing_decisions(entries, None) == (D1, D2, D3)


def test_a_part_named_by_none_with_no_whole_backing_waits_on_every_decision() -> None:
    entries = [BackingEntry(D1, "Part A"), BackingEntry(D3, "Part B")]
    assert ratified_texts.governing_decisions(entries, ("Part C",)) == (D1, D3)
    assert ratified_texts.governing_decisions([], ("Part C",)) == ()


def test_a_parts_text_runs_to_the_next_heading_at_its_level() -> None:
    text = standard_text([], "A text.")
    assert ratified_texts.part_text(text, "Part A") == "## Part A\n\nA text.\n\n### Detail\n\nDetail of A.\n\n"
    assert ratified_texts.part_text(text, "Detail") == "### Detail\n\nDetail of A.\n\n"
    assert ratified_texts.part_text(text, "Missing") is None
    assert ratified_texts.part_text(text, None) == text
    assert ratified_texts.part_trail(text, "Detail") == ("Part A", "Detail")
    assert ratified_texts.part_trail(text, "Missing") is None


def test_backing_entries_read_every_decision_reference_and_its_part() -> None:
    fields = {
        "governed_by": [{"document_kind": "decision", "document_uuid": D1, "backs_section": "Part A"}],
        "other": {"document_kind": "guideline"},
    }
    assert ratified_texts.backing_entries(fields) == [BackingEntry(D1, "Part A")]


# ---------- read from history ----------


def test_a_part_revised_under_a_draft_decision_gives_its_text_before_the_revision(revised: Repository) -> None:
    first = revised.git("rev-parse", "HEAD~1")
    found = ratified_texts.last_ratified(revised.path, STANDARD_PATH, "Part A")
    assert isinstance(found, RatifiedText)
    assert "A text." in found.text and "A revised." not in found.text
    assert (found.commit, found.decision_uuids) == (first, (D1,))


def test_a_heading_under_a_revised_part_waits_on_the_same_decisions(revised: Repository) -> None:
    found = ratified_texts.last_ratified(revised.path, STANDARD_PATH, "Detail")
    assert isinstance(found, RatifiedText)
    assert found.commit == revised.git("rev-parse", "HEAD~1")


def test_a_part_the_revision_left_alone_is_ratified_at_the_tip(revised: Repository) -> None:
    found = ratified_texts.last_ratified(revised.path, STANDARD_PATH, "Part B")
    assert isinstance(found, RatifiedText)
    assert found.commit == revised.head() and found.decision_uuids == (D2,)


def test_the_whole_standard_waits_on_every_decision(revised: Repository) -> None:
    found = ratified_texts.last_ratified(revised.path, STANDARD_PATH, None)
    assert isinstance(found, RatifiedText)
    assert found.commit == revised.git("rev-parse", "HEAD~1") and "A text." in found.text


def test_ratifying_the_draft_decision_makes_the_latest_text_ratified(revised: Repository) -> None:
    revised.write("decisions/d3.md", decision_text(D3, "d3", ratified=True))
    revised.commit("Ratify D3")
    found = ratified_texts.last_ratified(revised.path, STANDARD_PATH, "Part A")
    assert isinstance(found, RatifiedText)
    assert "A revised." in found.text and found.commit == revised.head()


def test_a_part_never_ratified_has_no_ratified_text(tmp_path: Path) -> None:
    repository = Repository(tmp_path)
    repository.write("decisions/d3.md", decision_text(D3, "d3", ratified=False))
    repository.write(STANDARD_PATH, standard_text([(D3, None)], "A text."))
    repository.commit("A draft standard")
    found = ratified_texts.last_ratified(tmp_path, STANDARD_PATH, "Part A")
    assert isinstance(found, NoRatifiedText) and "never ratified" in found.detail


def test_a_part_added_after_the_last_ratification_has_no_ratified_text(revised: Repository) -> None:
    text = standard_text([(D1, "Part A"), (D2, "Part B"), (D3, "Part A"), (D3, "Part C")], "A revised.") + "\n## Part C\n\nNew.\n"
    revised.write(STANDARD_PATH, text)
    revised.commit("Add Part C")
    found = ratified_texts.last_ratified(revised.path, STANDARD_PATH, "Part C")
    assert isinstance(found, NoRatifiedText) and "is not in" in found.detail


def test_a_standard_naming_no_decision_has_no_ratified_text(tmp_path: Path) -> None:
    repository = Repository(tmp_path)
    repository.write(STANDARD_PATH, standard_text([], "A text."))
    repository.commit("Unbacked")
    found = ratified_texts.last_ratified(tmp_path, STANDARD_PATH, "Part A")
    assert isinstance(found, NoRatifiedText) and "names no Decision" in found.detail


def test_a_file_not_on_the_default_branch_has_no_ratified_text(revised: Repository) -> None:
    found = ratified_texts.last_ratified(revised.path, "guidelines/absent.md", None)
    assert isinstance(found, NoRatifiedText) and "never ratified" in found.detail


# ---------- the command ----------


def test_read_ratified_gives_the_last_ratified_part_as_a_diff_to_the_latest(
    revised: Repository, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(revised.path, capsys, "read", "guideline:standard", "--section", "Part A", "--ratified")
    assert code == 0
    tag = blocks(out)["guideline:standard § Part A@ratified"]
    assert f'ratified-at="{revised.git("rev-parse", "HEAD~1")}"' in tag and 'diff-to="guideline:standard § Part A"' in tag
    assert "-A text.\n+A revised." in out


def test_read_ratified_says_unchanged_and_why_a_part_has_none(revised: Repository, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(revised.path, capsys, "read", "guideline:standard", "--section", "Part B", "--ratified")
    assert code == 0 and "unchanged: the latest text is the text last ratified" in out
    revised.write("guidelines/unbacked.md", standard_text([], "A text.").replace("standard", "unbacked"))
    revised.commit("Unbacked")
    code, out = run(revised.path, capsys, "read", "guideline:unbacked", "--ratified")
    assert code == 0 and "No ratified text (1): guideline:unbacked: guidelines/unbacked.md names no Decision" in out


def test_read_without_ratified_gives_no_ratified_text(revised: Repository, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(revised.path, capsys, "read", "guideline:standard", "--section", "Part A")
    assert "@ratified" not in out
