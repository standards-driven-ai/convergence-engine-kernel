"""CHANGED_PART_BACKED: a part of a standard a range adds or changes is named by a Decision the range adds."""

import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.change_trailers.part_backing import (
    NewBacking,
    changed_part_findings,
    new_backing,
    record_kind_of,
    unbacked_parts,
)
from convergence_engine_kernel.section_alterations import ADDED, ALTERED, REMOVED, RETITLED, FileAlteration, SectionAlteration

OLD_DECISION = "01a27cc1-0000-7000-8000-000000000001"
NEW_DECISION = "01a27cc1-0000-7000-8000-000000000002"
GUIDELINE = "6f6ab766-b4da-4c8c-b135-b3cf5ea357e8"
BODY = "# Guide\n\nOpening.\n\n## Alpha\n\nA.\n\n### Inner\n\nI.\n\n## Beta\n\nB.\n"


def _entry(decision: str, part: str | None) -> str:
    named = f', backs_section: "{part}"' if part else ""
    return f'  - {{record_kind: decision, record_uuid: {decision}, record_title: "D"{named}}}\n'


def guideline(body: str = BODY, *entries: tuple[str, str | None], kind: str = "guideline") -> str:
    governed = "".join(_entry(decision, part) for decision, part in entries) or _entry(OLD_DECISION, None)
    return f'---\n{kind}_uuid: {GUIDELINE}\n{kind}_slug: guide\ntitle: "Guide"\ngoverned_by:\n{governed}---\n\n{body}'


def decision(decision_uuid: str) -> str:
    return f'---\ndecision_uuid: {decision_uuid}\ndecision_slug: 2026-12-28-d\ntitle: "D"\n---\n\n# D\n'


class Repository:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "tester@example.org")
        self.git("config", "user.name", "Tester")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *arguments: str) -> str:
        return subprocess.run(["git", "-C", str(self.root), *arguments], capture_output=True, text=True, check=True).stdout

    def commit(self, files: dict[str, str | None]) -> str:
        for path, text in files.items():
            target = self.root / path
            if text is None:
                target.unlink()
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "step")
        return self.git("rev-parse", "HEAD").strip()


@pytest.fixture
def repository(tmp_path: Path) -> Repository:
    found = Repository(tmp_path)
    found.commit({"guidelines/guide.md": guideline(), "decisions/old.md": decision(OLD_DECISION)})
    return found


def findings_after(repository: Repository, files: dict[str, str | None], index_registries: frozenset[str] = frozenset()) -> list[str]:
    base = repository.git("rev-parse", "HEAD").strip()
    head = repository.commit(files)
    return [finding.message for finding in changed_part_findings(repository.root, base, head, index_registries)]


NEW = {"decisions/new.md": decision(NEW_DECISION)}


class TestOverARange:
    def test_a_changed_part_named_by_a_new_decision_passes(self, repository: Repository) -> None:
        body = BODY.replace("B.", "B, changed.")
        assert (
            findings_after(repository, {**NEW, "guidelines/guide.md": guideline(body, (OLD_DECISION, None), (NEW_DECISION, "Beta"))}) == []
        )

    def test_a_changed_part_the_new_decision_does_not_name_fails(self, repository: Repository) -> None:
        body = BODY.replace("B.", "B, changed.")
        found = findings_after(repository, {**NEW, "guidelines/guide.md": guideline(body, (OLD_DECISION, None), (NEW_DECISION, "Alpha"))})
        assert found == ["§ Beta is changed in this range, but no Decision this range adds names § Beta in backs_section"]

    def test_a_new_decision_backing_the_whole_standard_does_not_name_a_changed_part(self, repository: Repository) -> None:
        body = BODY.replace("B.", "B, changed.")
        assert len(findings_after(repository, {**NEW, "guidelines/guide.md": guideline(body, (NEW_DECISION, None))})) == 1

    def test_naming_the_part_above_a_changed_subsection_passes(self, repository: Repository) -> None:
        body = BODY.replace("I.", "I, changed.")
        assert (
            findings_after(repository, {**NEW, "guidelines/guide.md": guideline(body, (OLD_DECISION, None), (NEW_DECISION, "Alpha"))}) == []
        )

    def test_a_retitled_part_is_named_by_its_new_title(self, repository: Repository) -> None:
        body = BODY.replace("## Beta", "## Gamma")
        named_old = findings_after(
            repository, {**NEW, "guidelines/guide.md": guideline(body, (OLD_DECISION, None), (NEW_DECISION, "Alpha"))}
        )
        assert named_old == [
            "§ Gamma (retitled from § Beta) is changed in this range, but no Decision this range adds names § Gamma in backs_section"
        ]

    def test_a_retitled_part_named_by_its_new_title_passes(self, repository: Repository) -> None:
        body = BODY.replace("## Beta", "## Gamma")
        assert (
            findings_after(repository, {**NEW, "guidelines/guide.md": guideline(body, (OLD_DECISION, None), (NEW_DECISION, "Gamma"))}) == []
        )

    def test_a_removed_subsection_is_answered_for_by_its_part(self, repository: Repository) -> None:
        body = BODY.replace("### Inner\n\nI.\n\n", "")
        assert (
            findings_after(repository, {**NEW, "guidelines/guide.md": guideline(body, (OLD_DECISION, None), (NEW_DECISION, "Alpha"))}) == []
        )

    def test_a_removed_part_needs_a_new_decision_backing_the_whole_standard(self, repository: Repository) -> None:
        body = BODY.replace("## Beta\n\nB.\n", "").rstrip("\n") + "\n"
        named = findings_after(repository, {**NEW, "guidelines/guide.md": guideline(body, (OLD_DECISION, None), (NEW_DECISION, "Alpha"))})
        assert named == ["§ Beta (removed) is changed in this range, but no Decision this range adds backs the standard whole"]

    def test_a_removed_part_with_a_new_decision_backing_the_whole_standard_passes(self, repository: Repository) -> None:
        body = BODY.replace("## Beta\n\nB.\n", "").rstrip("\n") + "\n"
        assert findings_after(repository, {**NEW, "guidelines/guide.md": guideline(body, (NEW_DECISION, None))}) == []

    def test_a_standard_changed_with_no_new_decision_behind_it_is_outside_the_check(self, repository: Repository) -> None:
        assert findings_after(repository, {**NEW, "guidelines/guide.md": guideline(BODY.replace("B.", "B, changed."))}) == []

    def test_a_header_only_change_is_no_part(self, repository: Repository) -> None:
        assert (
            findings_after(repository, {**NEW, "guidelines/guide.md": guideline(BODY, (OLD_DECISION, None), (NEW_DECISION, "Alpha"))}) == []
        )

    def test_an_existing_decision_newly_named_is_not_new(self, repository: Repository) -> None:
        body = BODY.replace("B.", "B, changed.")
        assert findings_after(repository, {"guidelines/guide.md": guideline(body, (OLD_DECISION, "Alpha"), (OLD_DECISION, None))}) == []

    def test_an_added_standard_backed_whole_by_a_new_decision_passes(self, repository: Repository) -> None:
        added = guideline(BODY, (NEW_DECISION, None)).replace(GUIDELINE, "7f6ab766-b4da-4c8c-b135-b3cf5ea357e8")
        assert findings_after(repository, {**NEW, "guidelines/other.md": added}) == []

    def test_an_added_standard_backed_part_by_part_names_every_part(self, repository: Repository) -> None:
        added = guideline(BODY, (NEW_DECISION, "Alpha")).replace(GUIDELINE, "7f6ab766-b4da-4c8c-b135-b3cf5ea357e8")
        assert findings_after(repository, {**NEW, "guidelines/other.md": added}) == [
            "§ Beta is added and no Decision this range adds backs it: name one in backs_section"
        ]

    def test_an_index_registry_is_no_standard(self, repository: Repository) -> None:
        registry = guideline(BODY.replace("B.", "B, changed."), (NEW_DECISION, "Alpha"), kind="registry")
        repository.commit({"registries/registry.md": guideline(BODY, kind="registry")})
        assert findings_after(repository, {**NEW, "registries/registry.md": registry}, frozenset({"registries/registry.md"})) == []
        assert findings_after(repository, {"registries/registry.md": registry.replace("B, changed.", "B, again.")}) == []

    def test_a_registry_that_is_not_an_index_is_a_standard(self, repository: Repository) -> None:
        repository.commit({"registries/values.md": guideline(BODY, kind="registry")})
        changed = guideline(BODY.replace("B.", "B, changed."), (OLD_DECISION, None), (NEW_DECISION, "Alpha"), kind="registry")
        assert len(findings_after(repository, {**NEW, "registries/values.md": changed})) == 1

    def test_a_record_of_another_kind_is_outside_the_check(self, repository: Repository) -> None:
        changed = guideline(BODY.replace("B.", "B, changed."), (NEW_DECISION, "Alpha"), kind="backlog")
        repository.commit({"backlog/b.md": guideline(BODY, kind="backlog")})
        assert findings_after(repository, {**NEW, "backlog/b.md": changed}) == []

    def test_a_range_changing_no_markdown_finds_nothing(self, repository: Repository) -> None:
        assert findings_after(repository, {"src/code.py": "x = 1\n"}) == []


class TestPureParts:
    def test_record_kind_is_read_from_the_first_field(self) -> None:
        assert record_kind_of({"guideline_uuid": GUIDELINE, "title": "t"}) == "guideline"
        assert record_kind_of({"guideline_uuid": "$guideline_uuid"}) is None
        assert record_kind_of({"title": "t"}) is None
        assert record_kind_of(None) is None

    def test_new_backing_reads_only_new_decisions(self) -> None:
        fields = {
            "governed_by": [
                {"record_kind": "decision", "record_uuid": NEW_DECISION, "backs_section": "A"},
                {"record_kind": "decision", "record_uuid": OLD_DECISION, "backs_section": "B"},
                {"record_kind": "guideline", "record_uuid": NEW_DECISION},
            ]
        }
        assert new_backing(fields, frozenset({NEW_DECISION})) == NewBacking(frozenset({"A"}), False)
        assert new_backing(fields, frozenset()) == NewBacking(frozenset(), False)

    @pytest.mark.parametrize(
        ("alteration", "backing", "fails"),
        [
            (SectionAlteration(("A", "B"), ALTERED), NewBacking(frozenset({"B"}), False), False),
            (SectionAlteration(("A", "B"), ALTERED), NewBacking(frozenset({"A"}), False), False),
            (SectionAlteration(("A", "B"), ALTERED), NewBacking(frozenset({"C"}), True), True),
            (SectionAlteration((), ALTERED), NewBacking(frozenset(), True), False),
            (SectionAlteration((), ALTERED), NewBacking(frozenset({"A"}), False), True),
            (SectionAlteration(("A", "B"), REMOVED), NewBacking(frozenset({"B"}), False), True),
            (SectionAlteration(("A", "B"), REMOVED), NewBacking(frozenset({"A"}), False), False),
            (SectionAlteration(("N",), RETITLED, ("O",)), NewBacking(frozenset({"O"}), False), True),
            (SectionAlteration(("A",), ADDED), NewBacking(frozenset({"A"}), False), False),
        ],
    )
    def test_each_alteration_needs_a_heading_on_its_trail(self, alteration: SectionAlteration, backing: NewBacking, fails: bool) -> None:
        assert bool(unbacked_parts(FileAlteration(None, False, (alteration,)), backing, ())) is fails

    def test_the_header_is_never_a_part(self) -> None:
        assert unbacked_parts(FileAlteration(None, True, ()), NewBacking(frozenset({"A"}), False), ()) == []
