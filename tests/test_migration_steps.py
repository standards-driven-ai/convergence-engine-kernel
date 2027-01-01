"""The kernel's migration steps: each is pure, recognises its old shape by its keys, and is safe to run twice."""

from pathlib import Path

import pytest

from convergence_engine_kernel.migrations import cli
from convergence_engine_kernel.migrations.steps import STEPS, MigrationStep, migrated, migrated_paths, pending_steps, reads

FIXTURES = Path(__file__).parent / "fixtures" / "migrations"
STEP_BY_SLUG = {step.step_slug: step for step in STEPS}


def a_path_it_reads(step: MigrationStep) -> str:
    return step.file_names[0] if step.file_names else f"record{step.file_suffixes[0]}"


def fixture(step_slug: str, name: str) -> str:
    """A step's fixture; `.txt` for a step that reads every record, so the kernel's own migration and lint leave it alone."""
    folder = FIXTURES / step_slug
    path = folder / f"{name}.yaml" if (folder / f"{name}.yaml").is_file() else folder / f"{name}.txt"
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize("step", STEPS, ids=lambda step: step.step_slug)
class TestEachStep:
    def test_the_before_fixture_becomes_the_after_fixture(self, step: MigrationStep) -> None:
        assert step.migrate(fixture(step.step_slug, "before")) == fixture(step.step_slug, "after")

    def test_the_old_shape_is_recognised_and_the_new_one_is_not(self, step: MigrationStep) -> None:
        assert step.in_old_shape(fixture(step.step_slug, "before"))
        assert not step.in_old_shape(fixture(step.step_slug, "after"))

    def test_running_the_chain_twice_changes_nothing(self, step: MigrationStep) -> None:
        path = f"somewhere/{a_path_it_reads(step)}"
        once = migrated(path, fixture(step.step_slug, "before"))
        assert migrated(path, once) == once == fixture(step.step_slug, "after")
        assert pending_steps(path, once) == []

    def test_a_file_of_another_name_is_left_alone(self, step: MigrationStep) -> None:
        before = fixture(step.step_slug, "before")
        assert migrated("other.txt", before) == before
        assert pending_steps("other.txt", before) == []


class TestMatching:
    def test_a_step_reads_its_file_at_the_root_and_in_any_directory(self) -> None:
        step = STEP_BY_SLUG["module-manifest-without-manifest-version"]
        assert reads(step, "module.yaml")
        assert reads(step, "standard-modules/result-kind/use-case/module.yaml")
        assert not reads(step, "standard-modules/use-case/module.yaml.bak")

    def test_only_paths_some_step_reads_are_listed(self) -> None:
        paths = ["README.txt", "record-kinds.yaml", "a/module.yaml", "p/selected-modules.lock", "notes.json"]
        assert migrated_paths(paths) == ["a/module.yaml", "p/selected-modules.lock", "record-kinds.yaml"]

    def test_the_mark_step_reads_every_record_and_configuration(self) -> None:
        step = STEP_BY_SLUG["mark-without-quote"]
        paths = ("decisions/a.md", ".engine-review.yaml", ".engine-configuration/group-managed/repository.yaml", "config/x.yml")
        assert all(reads(step, path) for path in paths)
        assert not reads(step, "decisions/a.md.bak")

    def test_a_mark_without_a_stated_approval_or_a_quote_in_prose_is_left_alone(self) -> None:
        text = (
            "ratified: {member_uuid: m, ratified_on: 2026-11-27, source: x, quote: kept}\n"
            '   > ratified: {member_uuid: m, stated_at: 2026-11-27T08:14:30Z, quote: "a copy in prose"}\n'
        )
        assert pending_steps("decisions/a.md", text) == []

    def test_a_nested_key_of_the_same_name_is_not_a_format_integer(self) -> None:
        text = "kinds:\n  - lock_version: 3\n"
        assert pending_steps("selected-modules.lock", text) == []


class TestGovernedBy:
    """A guideline's or a pattern's governing Decisions move from `related_records` to `governed_by`, and nothing else does."""

    STEP = STEP_BY_SLUG["standards-with-governed-by"]
    RULING = '  - {record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, record_title: "A ruling"}\n'
    ITEM = '  - {record_kind: backlog_item, record_uuid: 00000000-0000-4000-8000-000000000072, record_title: "An item"}\n'

    def header(self, identity: str, version: int, fields: str) -> str:
        return f'---\n{identity}: 00000000-0000-4000-8000-000000000070\ntitle: "T"\nrecord_schema_version: {version}\n{fields}---\n\n# T\n'

    def test_a_list_of_only_decisions_becomes_governed_by(self) -> None:
        before = self.header("pattern_uuid", 1, f"related_records:\n{self.RULING}related_paths: [src/a.py]\n")
        assert migrated("patterns/p.md", before) == self.header(
            "pattern_uuid", 2, f"governed_by:\n{self.RULING}related_paths: [src/a.py]\n"
        )

    def test_a_standard_with_no_decision_entry_is_only_raised(self) -> None:
        only_items = self.header("guideline_uuid", 1, f"related_records:\n{self.ITEM}")
        assert migrated("guidelines/g.md", only_items) == self.header("guideline_uuid", 2, f"related_records:\n{self.ITEM}")

    def test_entries_join_a_governed_by_already_written(self) -> None:
        before = self.header(
            "guideline_uuid", 1, f"governed_by:\n{self.RULING}related_records:\n{self.ITEM}{self.RULING.replace('71', '73')}"
        )
        assert migrated("guidelines/g.md", before) == self.header(
            "guideline_uuid", 2, f"governed_by:\n{self.RULING}{self.RULING.replace('71', '73')}related_records:\n{self.ITEM}"
        )

    def test_a_one_line_list_is_written_as_a_block_list_and_moved(self) -> None:
        flow = (
            'related_records: [{record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, record_title: "A ruling"}, '
            '{record_kind: backlog_item, record_uuid: 00000000-0000-4000-8000-000000000072, record_title: "An item"}]\n'
        )
        assert migrated("guidelines/g.md", self.header("guideline_uuid", 1, flow)) == self.header(
            "guideline_uuid", 2, f"governed_by:\n{self.RULING}related_records:\n{self.ITEM}"
        )

    def test_a_one_line_list_keeps_each_entrys_keys_in_their_order(self) -> None:
        flow = (
            "governed_by: [{record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, "
            'record_title: "A ruling: why", section: "Decision", read_at_commit: 1a2b3c4d5e6f}]\n'
        )
        assert migrated("guidelines/g.md", self.header("guideline_uuid", 1, flow)) == self.header(
            "guideline_uuid",
            2,
            "governed_by:\n  - {record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, "
            'record_title: "A ruling: why", section: Decision, read_at_commit: 1a2b3c4d5e6f}\n',
        )

    @pytest.mark.parametrize("text", ["null", "true", "1.0", "123", "2026-12-09", "a: b", "~"])
    def test_a_string_yaml_would_read_as_something_else_is_quoted(self, text: str) -> None:
        flow = f'governed_by: [{{record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, section: "{text}"}}]\n'
        written = migrated("guidelines/g.md", self.header("guideline_uuid", 1, flow))
        assert f'section: "{text}"}}' in written

    def test_an_empty_one_line_list_is_dropped(self) -> None:
        before = self.header("pattern_uuid", 1, "related_records: []\n")
        assert migrated("patterns/p.md", before) == self.header("pattern_uuid", 2, "")

    @pytest.mark.parametrize("kind", ["guideline", "pattern"])
    def test_a_decision_the_kinds_own_governed_by_names_is_dropped(self, kind: str) -> None:
        kinds_own = '  - {record_kind: decision, record_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de, record_title: "Typed"}\n'
        before = self.header(f"{kind}_uuid", 1, f"related_records:\n{kinds_own}{self.ITEM}{self.RULING}")
        assert migrated(f"{kind}s/s.md", before) == self.header(
            f"{kind}_uuid", 2, f"governed_by:\n{self.RULING}related_records:\n{self.ITEM}"
        )

    @pytest.mark.parametrize("kind", ["guideline", "pattern"])
    @pytest.mark.parametrize("beside", ["", ITEM], ids=["alone", "beside another record"])
    def test_a_list_whose_only_decisions_are_the_kinds_own_loses_them(self, kind: str, beside: str) -> None:
        kinds_own = '  - {record_kind: decision, record_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de, record_title: "Typed"}\n'
        before = self.header(f"{kind}_uuid", 1, f"related_records:\n{kinds_own}{beside}related_paths: [src/a.py]\n")
        remaining = f"related_records:\n{beside}" if beside else ""
        assert migrated(f"{kind}s/s.md", before) == self.header(f"{kind}_uuid", 2, f"{remaining}related_paths: [src/a.py]\n")

    @pytest.mark.parametrize(
        ("kind", "other_kinds_decision"),
        [
            ("guideline", "e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f"),
            ("pattern", "c20daaaf-f59e-4e03-af0f-afad49ad8acf"),
        ],
    )
    def test_a_decision_only_another_kind_names_moves(self, kind: str, other_kinds_decision: str) -> None:
        entry = f'  - {{record_kind: decision, record_uuid: {other_kinds_decision}, record_title: "Other"}}\n'
        before = self.header(f"{kind}_uuid", 1, f"related_records:\n{entry}")
        assert migrated(f"{kind}s/s.md", before) == self.header(f"{kind}_uuid", 2, f"governed_by:\n{entry}")

    @pytest.mark.parametrize(
        "flow",
        [
            'related_records: [{record_kind: decision, record_title: "unterminated}]\n',
            "related_records: [{record_kind: decision, oops}]\n",
            "related_records: [decision]\n",
            "related_records: [{record_uuid: 00000000-0000-4000-8000-000000000071}]\n",
            "related_records: [{record_kind: decision, section: [a, b]}]\n",
            "related_records: [{record_kind: decision, section: true}]\n",
        ],
        ids=[
            "not YAML",
            "a key with no value",
            "an entry that is not a mapping",
            "an entry with no kind",
            "a value that is a list",
            "a value that is a boolean",
        ],
    )
    def test_a_one_line_list_that_cannot_be_read_is_left_for_lint_to_report(self, flow: str) -> None:
        unreadable = self.header("guideline_uuid", 1, flow)
        assert migrated("guidelines/g.md", unreadable) == unreadable
        assert pending_steps("guidelines/g.md", unreadable) == ["standards-with-governed-by"]

    @pytest.mark.parametrize(
        ("identity", "version"),
        [("decision_uuid", 1), ("backlog_item_uuid", 1), ("registry_uuid", 1), ("guideline_uuid", 2)],
        ids=["decision", "backlog item", "registry", "migrated"],
    )
    def test_other_kinds_and_migrated_standards_are_left_alone(self, identity: str, version: int) -> None:
        before = self.header(identity, version, f"related_records:\n{self.RULING}")
        assert not self.STEP.in_old_shape(before)
        assert migrated("records/r.md", before) == before


class TestCommand:
    def test_check_reports_without_changing_and_a_run_migrates_every_file(self, tmp_path: Path) -> None:
        (tmp_path / "project").mkdir()
        (tmp_path / "project" / "selected-modules.yaml").write_text(fixture("selection-without-selection-version", "before"))
        (tmp_path / ".venv").mkdir()
        (tmp_path / ".venv" / "module.yaml").write_text("manifest_version: 1\n")
        assert cli.main([str(tmp_path), "--check"]) == 1
        assert "selection_version" in (tmp_path / "project" / "selected-modules.yaml").read_text()
        assert cli.main([str(tmp_path)]) == 0
        assert (tmp_path / "project" / "selected-modules.yaml").read_text() == fixture("selection-without-selection-version", "after")
        assert (tmp_path / ".venv" / "module.yaml").read_text() == "manifest_version: 1\n"
        assert cli.main([str(tmp_path), "--check"]) == 0


class TestClassificationByEcosystem:
    STEP = STEP_BY_SLUG["module-manifest-classification-by-ecosystem"]

    def test_a_block_classification_is_renamed(self) -> None:
        before = "module_slug: m\nclassifications:\n  domain: [technology]\n  stack: [python, rust]\nrequires: []\n"
        after = "module_slug: m\nclassifications:\n  domain: [technology]\n  ecosystem: [python, rust]\nrequires: []\n"
        assert self.STEP.migrate(before) == after
        assert not self.STEP.in_old_shape(after)

    def test_a_stack_key_outside_classifications_is_left_alone(self) -> None:
        text = "module_slug: m\nprovides:\n  stack: [python]\nclassifications: {domain: [technology]}\n"
        assert not self.STEP.in_old_shape(text)
        assert self.STEP.migrate(text) == text
