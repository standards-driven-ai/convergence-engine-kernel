"""CHANGED_PART_BACKED: a part of a standard a range adds or changes is named by a Decision the range adds."""

import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.change_trailers.part_backing import (
    NewBacking,
    changed_part_findings,
    corrected_parts,
    document_kind_of,
    new_backing,
    only_corrects,
    resolved_by_merge,
    unbacked_parts,
)
from convergence_engine_kernel.section_alterations import ADDED, ALTERED, REMOVED, RETITLED, FileAlteration, SectionAlteration

OLD_DECISION = "01a27cc1-0000-7000-8000-000000000001"
NEW_DECISION = "01a27cc1-0000-7000-8000-000000000002"
GUIDELINE = "6f6ab766-b4da-4c8c-b135-b3cf5ea357e8"
BODY = "# Guide\n\nOpening.\n\n## Alpha\n\nA.\n\n### Inner\n\nI.\n\n## Beta\n\nB.\n"


def _entry(decision: str, part: str | None) -> str:
    named = f', backs_section: "{part}"' if part else ""
    return f'  - {{document_kind: decision, document_uuid: {decision}, document_title: "D"{named}}}\n'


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

    def commit(self, files: dict[str, str | None], change_uuid: str | None = None) -> str:
        for path, text in files.items():
            target = self.root / path
            if text is None:
                target.unlink()
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "step", *(["--trailer", f"Change-UUID: {change_uuid}"] if change_uuid else []))
        return self.git("rev-parse", "HEAD").strip()


@pytest.fixture
def repository(tmp_path: Path) -> Repository:
    found = Repository(tmp_path)
    found.commit({"guidelines/guide.md": guideline(), "decisions/old.md": decision(OLD_DECISION)})
    return found


def findings_after(repository: Repository, files: dict[str, str | None], index_registries: frozenset[str] = frozenset()) -> list[str]:
    base = repository.git("rev-parse", "HEAD").strip()
    head = repository.commit(files)
    return [finding.message for finding in changed_part_findings(repository.root, base, head, index_registries, {})]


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

    def test_a_document_of_another_kind_is_outside_the_check(self, repository: Repository) -> None:
        changed = guideline(BODY.replace("B.", "B, changed."), (NEW_DECISION, "Alpha"), kind="backlog")
        repository.commit({"backlog/b.md": guideline(BODY, kind="backlog")})
        assert findings_after(repository, {**NEW, "backlog/b.md": changed}) == []

    def test_a_range_changing_no_markdown_finds_nothing(self, repository: Repository) -> None:
        assert findings_after(repository, {"src/code.py": "x = 1\n"}) == []


class TestPureParts:
    def test_document_kind_is_read_from_the_first_field(self) -> None:
        assert document_kind_of({"guideline_uuid": GUIDELINE, "title": "t"}) == "guideline"
        assert document_kind_of({"guideline_uuid": "$guideline_uuid"}) is None
        assert document_kind_of({"title": "t"}) is None
        assert document_kind_of(None) is None

    def test_new_backing_reads_only_new_decisions(self) -> None:
        fields = {
            "governed_by": [
                {"document_kind": "decision", "document_uuid": NEW_DECISION, "backs_section": "A"},
                {"document_kind": "decision", "document_uuid": OLD_DECISION, "backs_section": "B"},
                {"document_kind": "guideline", "document_uuid": NEW_DECISION},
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


CORRECTING_CHANGE = "01a27cc1-0000-7000-8000-00000000000c"
ALTERING_CHANGE = "01a27cc1-0000-7000-8000-00000000000a"
EFFECTS = {CORRECTING_CHANGE: {GUIDELINE: "corrected"}, ALTERING_CHANGE: {GUIDELINE: "altered"}}


def _altered(*parts: str, whole: str | None = None) -> FileAlteration:
    return FileAlteration(whole, False, tuple(SectionAlteration((part,), ALTERED) for part in parts))


class TestCorrections:
    def test_a_part_only_corrections_changed_is_exempt(self) -> None:
        assert corrected_parts([(True, _altered("Beta")), (False, _altered("Alpha"))]) == {"Beta"}

    def test_a_part_an_altering_commit_also_changed_is_not(self) -> None:
        assert corrected_parts([(True, _altered("Beta")), (False, _altered("Beta"))]) == frozenset()

    def test_an_altering_commit_that_adds_the_standard_leaves_nothing_exempt(self) -> None:
        assert corrected_parts([(False, _altered(whole=ADDED)), (True, _altered("Beta"))]) == frozenset()

    @pytest.mark.parametrize(
        ("changes", "corrects"),
        [((CORRECTING_CHANGE,), True), ((ALTERING_CHANGE,), False), ((CORRECTING_CHANGE, ALTERING_CHANGE), False), ((), False)],
    )
    def test_a_commit_corrects_only_when_every_change_it_names_corrects(self, changes: tuple[str, ...], corrects: bool) -> None:
        assert only_corrects(changes, GUIDELINE, EFFECTS) is corrects

    def test_a_change_covering_the_standard_under_no_effect_does_not_correct(self) -> None:
        assert only_corrects(("01a27cc1-0000-7000-8000-0000000000ff",), GUIDELINE, EFFECTS) is False

    def _range(self, repository: Repository, beta_change: str, alpha_change: str = ALTERING_CHANGE) -> list[str]:
        base = repository.git("rev-parse", "HEAD").strip()
        named = guideline(BODY, (OLD_DECISION, None), (NEW_DECISION, "Alpha"))
        repository.commit({**NEW, "guidelines/guide.md": named.replace("A.", "A, ruled.")}, alpha_change)
        head = repository.commit(
            {"guidelines/guide.md": named.replace("A.", "A, ruled.").replace("B.", "B, spelled right.")}, beta_change or None
        )
        return [finding.message for finding in changed_part_findings(repository.root, base, head, frozenset(), EFFECTS)]

    def test_over_a_range_a_part_changed_only_by_a_correction_needs_no_decision(self, repository: Repository) -> None:
        assert self._range(repository, CORRECTING_CHANGE) == []

    def test_over_a_range_the_same_part_changed_by_an_altering_change_needs_one(self, repository: Repository) -> None:
        assert self._range(repository, ALTERING_CHANGE) == [
            "§ Beta is changed in this range, but no Decision this range adds names § Beta in backs_section"
        ]

    def test_over_a_range_a_commit_naming_no_change_is_no_correction(self, repository: Repository) -> None:
        assert len(self._range(repository, "")) == 1


class TestMerges:
    def test_a_merge_counts_only_for_the_parts_it_changed_against_every_parent(self) -> None:
        assert resolved_by_merge([_altered("Alpha", "Beta"), _altered("Beta")]) == _altered("Beta")

    def test_a_clean_merge_resolves_nothing(self) -> None:
        assert resolved_by_merge([_altered("Alpha"), _altered("Beta")]) is None
        assert resolved_by_merge([_altered("Alpha"), None]) is None

    def test_a_correction_brought_in_by_a_clean_merge_stays_a_correction(self, repository: Repository) -> None:
        base = repository.git("rev-parse", "HEAD").strip()
        repository.git("checkout", "-q", "-b", "fix")
        repository.commit({"guidelines/guide.md": guideline(BODY.replace("B.", "B, spelled right."))}, CORRECTING_CHANGE)
        repository.git("checkout", "-q", "main")
        named = guideline(BODY.replace("A.", "A, ruled."), (OLD_DECISION, None), (NEW_DECISION, "Alpha"))
        repository.commit({**NEW, "guidelines/guide.md": named}, ALTERING_CHANGE)
        repository.git("merge", "-q", "--no-edit", "fix")
        head = repository.git("rev-parse", "HEAD").strip()
        assert [finding.message for finding in changed_part_findings(repository.root, base, head, frozenset(), EFFECTS)] == []

    def test_a_merges_own_edit_is_no_correction_whatever_its_trailer_names(self, repository: Repository) -> None:
        # A merge counts toward no Change, so a correcting Change its trailer names does not exempt the part it rewrote.
        base = repository.git("rev-parse", "HEAD").strip()
        repository.git("checkout", "-q", "-b", "side")
        repository.commit({"notes.txt": "side\n"}, CORRECTING_CHANGE)
        repository.git("checkout", "-q", "main")
        named = guideline(BODY.replace("A.", "A, ruled."), (OLD_DECISION, None), (NEW_DECISION, "Alpha"))
        repository.commit({**NEW, "guidelines/guide.md": named}, ALTERING_CHANGE)
        repository.git("merge", "-q", "--no-ff", "--no-commit", "side")
        (repository.root / "guidelines/guide.md").write_text(named.replace("B.", "B, spelled right."), encoding="utf-8")
        repository.git("add", "-A")
        repository.git("commit", "-q", "-m", f"Merge side\n\nChange-UUID: {CORRECTING_CHANGE}")
        head = repository.git("rev-parse", "HEAD").strip()
        assert [finding.message for finding in changed_part_findings(repository.root, base, head, frozenset(), EFFECTS)] == [
            "§ Beta is changed in this range, but no Decision this range adds names § Beta in backs_section"
        ]
