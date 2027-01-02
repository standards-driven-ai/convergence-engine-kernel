"""The kernel's migration steps: each is pure, recognises its old shape by its keys, and is safe to run twice."""

from pathlib import Path

import pytest

from convergence_engine_kernel import identity
from convergence_engine_kernel.document_kinds import DocumentKind, parse_kind
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.migrations import cli
from convergence_engine_kernel.migrations.steps import (
    SOURCES_MARKED_STEP_SLUG,
    STEPS,
    AttestedForm,
    Backfill,
    MigrationStep,
    migrated,
    migrated_paths,
    pending_steps,
    reads,
    recorded_by_is_required,
    records_of_own_kinds_at_their_kinds_version,
    records_state_structured_scopes,
    sources_carry_a_repository_marking,
    steps_resolving_repository,
)
from tests.test_engine_kinds import declare, posture_kind

FIXTURES = Path(__file__).parent / "fixtures" / "migrations"
STEP_BY_SLUG = {step.step_slug: step for step in STEPS}
# A step that writes nothing and refuses until the repository answers has no after fixture: it is tested on its own.
# The side every kind in the kinds fixtures states.
FIXTURE_SIDE = '    is_record: false\n    record_reason: "A fixture kind, which states its side as every kind must."\n'
# The source-marking step, as the chain holds it, refuses until engine-migrate says whether the repository is a workspace;
# tests/test_source_privacy.py tests it given the answer.
REFUSING_STEPS = frozenset({"kind-declarations-state-their-side", "sources-carry-a-repository-marking"})
WRITING_STEPS = tuple(step for step in STEPS if step.step_slug not in REFUSING_STEPS)
# The chain as engine-migrate runs it outside a workspace, so a step followed by the source-marking step runs to the end.
RESOLVED_STEPS = tuple(
    sources_carry_a_repository_marking(is_workspace=False) if step.step_slug == SOURCES_MARKED_STEP_SLUG else step for step in STEPS
)
# The UUID the one minting step writes in its after fixture.
FIXTURE_MINTED_UUID = "00000000-0000-4000-8000-0000000000ad"
# A path each step limited to some directories reads.
PATH_IT_READS = {
    "agent-definitions-as-records": ".agent-definitions/agents/record.md",
    "procedures-name-documents": "procedures/release.yaml",
}


@pytest.fixture(autouse=True)
def fixed_minting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(identity, "mint_standing_uuid", lambda: FIXTURE_MINTED_UUID)


def a_path_it_reads(step: MigrationStep) -> str:
    if step.step_slug in PATH_IT_READS:
        return PATH_IT_READS[step.step_slug]
    return step.file_names[0] if step.file_names else f"record{step.file_suffixes[0]}"


def fixture(step_slug: str, name: str) -> str:
    """A step's fixture; `.txt` for a step that reads every document, so the kernel's own migration and lint leave it alone."""
    folder = FIXTURES / step_slug
    path = folder / f"{name}.yaml" if (folder / f"{name}.yaml").is_file() else folder / f"{name}.txt"
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize("step", WRITING_STEPS, ids=lambda step: step.step_slug)
class TestEachStep:
    def test_the_before_fixture_becomes_the_after_fixture(self, step: MigrationStep) -> None:
        assert step.migrate(fixture(step.step_slug, "before")) == fixture(step.step_slug, "after")

    def test_the_old_shape_is_recognised_and_the_new_one_is_not(self, step: MigrationStep) -> None:
        assert step.in_old_shape(fixture(step.step_slug, "before"))
        assert not step.in_old_shape(fixture(step.step_slug, "after"))

    def test_running_the_chain_twice_changes_nothing(self, step: MigrationStep) -> None:
        path = f"somewhere/{a_path_it_reads(step)}"
        once = migrated(path, fixture(step.step_slug, "before"), RESOLVED_STEPS)
        assert migrated(path, once, RESOLVED_STEPS) == once
        assert pending_steps(path, once, RESOLVED_STEPS) == []
        assert migrated(path, fixture(step.step_slug, "after"), RESOLVED_STEPS) == once  # a later step may carry the file further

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
        paths = ["README.txt", "document-kinds.yaml", "a/module.yaml", "p/selected-modules.lock", "notes.json"]
        assert migrated_paths(paths) == ["a/module.yaml", "document-kinds.yaml", "p/selected-modules.lock"]

    def test_the_mark_step_reads_every_document_and_configuration(self) -> None:
        step = STEP_BY_SLUG["mark-without-quote"]
        assert all(reads(step, path) for path in ("decisions/a.md", ".engine-review.yaml", "config/x.yml"))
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
        assert self.STEP.migrate(before) == self.header("pattern_uuid", 2, f"governed_by:\n{self.RULING}related_paths: [src/a.py]\n")

    def test_a_standard_with_no_decision_entry_is_only_raised(self) -> None:
        only_items = self.header("guideline_uuid", 1, f"related_records:\n{self.ITEM}")
        assert self.STEP.migrate(only_items) == self.header("guideline_uuid", 2, f"related_records:\n{self.ITEM}")

    def test_entries_join_a_governed_by_already_written(self) -> None:
        before = self.header(
            "guideline_uuid", 1, f"governed_by:\n{self.RULING}related_records:\n{self.ITEM}{self.RULING.replace('71', '73')}"
        )
        assert self.STEP.migrate(before) == self.header(
            "guideline_uuid", 2, f"governed_by:\n{self.RULING}{self.RULING.replace('71', '73')}related_records:\n{self.ITEM}"
        )

    def test_a_one_line_list_is_written_as_a_block_list_and_moved(self) -> None:
        flow = (
            'related_records: [{record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, record_title: "A ruling"}, '
            '{record_kind: backlog_item, record_uuid: 00000000-0000-4000-8000-000000000072, record_title: "An item"}]\n'
        )
        assert self.STEP.migrate(self.header("guideline_uuid", 1, flow)) == self.header(
            "guideline_uuid", 2, f"governed_by:\n{self.RULING}related_records:\n{self.ITEM}"
        )

    def test_a_one_line_list_keeps_each_entrys_keys_in_their_order(self) -> None:
        flow = (
            "governed_by: [{record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, "
            'record_title: "A ruling: why", section: "Decision", read_at_commit: 1a2b3c4d5e6f}]\n'
        )
        assert self.STEP.migrate(self.header("guideline_uuid", 1, flow)) == self.header(
            "guideline_uuid",
            2,
            "governed_by:\n  - {record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, "
            'record_title: "A ruling: why", section: Decision, read_at_commit: 1a2b3c4d5e6f}\n',
        )

    @pytest.mark.parametrize("text", ["null", "true", "1.0", "123", "2026-12-09", "a: b", "~"])
    def test_a_string_yaml_would_read_as_something_else_is_quoted(self, text: str) -> None:
        flow = f'governed_by: [{{record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, section: "{text}"}}]\n'
        written = self.STEP.migrate(self.header("guideline_uuid", 1, flow))
        assert f'section: "{text}"}}' in written

    def test_an_empty_one_line_list_is_dropped(self) -> None:
        before = self.header("pattern_uuid", 1, "related_records: []\n")
        assert self.STEP.migrate(before) == self.header("pattern_uuid", 2, "")

    @pytest.mark.parametrize("kind", ["guideline", "pattern"])
    def test_a_decision_the_kinds_own_governed_by_names_is_dropped(self, kind: str) -> None:
        kinds_own = '  - {record_kind: decision, record_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de, record_title: "Typed"}\n'
        before = self.header(f"{kind}_uuid", 1, f"related_records:\n{kinds_own}{self.ITEM}{self.RULING}")
        assert self.STEP.migrate(before) == self.header(f"{kind}_uuid", 2, f"governed_by:\n{self.RULING}related_records:\n{self.ITEM}")

    @pytest.mark.parametrize("kind", ["guideline", "pattern"])
    @pytest.mark.parametrize("beside", ["", ITEM], ids=["alone", "beside another record"])
    def test_a_list_whose_only_decisions_are_the_kinds_own_loses_them(self, kind: str, beside: str) -> None:
        kinds_own = '  - {record_kind: decision, record_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de, record_title: "Typed"}\n'
        before = self.header(f"{kind}_uuid", 1, f"related_records:\n{kinds_own}{beside}related_paths: [src/a.py]\n")
        remaining = f"related_records:\n{beside}" if beside else ""
        assert self.STEP.migrate(before) == self.header(f"{kind}_uuid", 2, f"{remaining}related_paths: [src/a.py]\n")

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
        assert self.STEP.migrate(before) == self.header(f"{kind}_uuid", 2, f"governed_by:\n{entry}")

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
        assert self.STEP.migrate(unreadable) == unreadable
        assert "standards-with-governed-by" in pending_steps("guidelines/g.md", unreadable)

    @pytest.mark.parametrize(
        ("identity", "version"),
        [("decision_uuid", 1), ("backlog_item_uuid", 1), ("registry_uuid", 1), ("guideline_uuid", 2)],
        ids=["decision", "backlog item", "registry", "migrated"],
    )
    def test_other_kinds_and_migrated_standards_are_left_alone(self, identity: str, version: int) -> None:
        before = self.header(identity, version, f"related_records:\n{self.RULING}")
        assert not self.STEP.in_old_shape(before)
        assert "standards-with-governed-by" not in pending_steps("records/r.md", before)


class TestTypedRelationships:
    """A document's `related_records` entries move into `cites_{plural of each entry's kind}`, and the document is raised one
    schema version (decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind)."""

    STEP = STEP_BY_SLUG["records-with-typed-relationships"]
    RULING = '  - {record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, record_title: "A ruling"}\n'
    ITEM = '  - {record_kind: backlog_item, record_uuid: 00000000-0000-4000-8000-000000000072, record_title: "An item"}\n'
    REGISTRY = '  - {record_kind: registry, record_uuid: 00000000-0000-4000-8000-000000000073, record_title: "A registry"}\n'

    def header(self, identity: str, version: int, fields: str) -> str:
        return f'---\n{identity}: 00000000-0000-4000-8000-000000000070\ntitle: "T"\nrecord_schema_version: {version}\n{fields}---\n\n# T\n'

    def test_each_entry_moves_to_the_field_of_its_kind_in_order(self) -> None:
        before = self.header("backlog_item_uuid", 1, f"related_records:\n{self.ITEM}{self.RULING}{self.REGISTRY}related_paths: [a]\n")
        assert self.STEP.migrate(before) == self.header(
            "backlog_item_uuid",
            2,
            f"cites_backlog_items:\n{self.ITEM}cites_decisions:\n{self.RULING}cites_registries:\n{self.REGISTRY}",
        )

    @pytest.mark.parametrize(
        "paths",
        ["related_paths: [src/a.py]\n", "related_paths:\n  - src/a.py\n  - src/b.py\n", "related_paths: []\n"],
        ids=["flow", "block", "empty"],
    )
    def test_related_paths_is_dropped_and_its_guidance_with_it(self, paths: str) -> None:
        before = self.header("backlog_item_uuid", 1, f"related_records:\n{self.ITEM}{paths}# related_paths: [<path>]   guidance\n")
        assert self.STEP.migrate(before) == self.header("backlog_item_uuid", 2, f"cites_backlog_items:\n{self.ITEM}")

    def test_a_document_already_raised_that_holds_only_related_paths_loses_it_and_keeps_its_version(self) -> None:
        before = self.header("backlog_item_uuid", 2, f"cites_backlog_items:\n{self.ITEM}related_paths: [src/a.py]\n")
        assert self.STEP.in_old_shape(before)
        after = self.STEP.migrate(before)
        assert after == self.header("backlog_item_uuid", 2, f"cites_backlog_items:\n{self.ITEM}")
        assert not self.STEP.in_old_shape(after)

    @pytest.mark.parametrize(
        ("record_kind", "field"),
        [("registry", "cites_registries"), ("box", "cites_boxes"), ("branch", "cites_branches"), ("day", "cites_days")],
    )
    def test_the_field_is_named_for_the_plural_of_the_cited_kind(self, record_kind: str, field: str) -> None:
        entry = f"  - {{record_kind: {record_kind}, record_uuid: 00000000-0000-4000-8000-000000000074, record_title: X}}\n"
        before = self.header("decision_uuid", 1, f"related_records:\n{entry}")
        assert self.STEP.migrate(before) == self.header("decision_uuid", 2, f"{field}:\n{entry}")

    def test_entries_join_a_field_already_written_and_exact_duplicates_go(self) -> None:
        second = self.RULING.replace("71", "75")
        before = self.header(
            "decision_uuid", 1, f"cites_decisions:\n{self.RULING}extends: []\nrelated_records:\n{second}{self.RULING}{second}"
        )
        assert self.STEP.migrate(before) == self.header("decision_uuid", 2, f"cites_decisions:\n{self.RULING}{second}extends: []\n")

    def test_an_entry_naming_another_section_is_kept_beside_the_whole_document(self) -> None:
        with_section = self.RULING.replace('"A ruling"}', '"A ruling", section: Decision}')
        before = self.header("decision_uuid", 1, f"related_records:\n{self.RULING}{with_section}")
        assert self.STEP.migrate(before) == self.header("decision_uuid", 2, f"cites_decisions:\n{self.RULING}{with_section}")

    def test_one_line_lists_are_written_as_block_lists(self) -> None:
        flow = (
            'cites_decisions: [{record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000071, record_title: "A ruling"}]\n'
            'related_records: [{record_kind: backlog_item, record_uuid: 00000000-0000-4000-8000-000000000072, record_title: "An item"}]\n'
        )
        assert self.STEP.migrate(self.header("decision_uuid", 1, flow)) == self.header(
            "decision_uuid", 2, f"cites_decisions:\n{self.RULING}cites_backlog_items:\n{self.ITEM}"
        )

    def test_an_empty_list_is_dropped(self) -> None:
        assert self.STEP.migrate(self.header("fact_uuid", 1, "related_records: []\nsupersedes: []\n")) == self.header(
            "fact_uuid", 2, "supersedes: []\n"
        )

    @pytest.mark.parametrize(
        "fields",
        [
            'related_records: [{record_kind: decision, record_title: "unterminated}]\n',
            "related_records: [decision]\n",
            "related_records: [{record_uuid: 00000000-0000-4000-8000-000000000071}]\n",
            "related_records:\n  - {record_kind: Not A Kind, record_uuid: x}\n",
            "related_records:\n  - record_kind: decision\n    record_uuid: x\n",
        ],
    )
    def test_entries_that_cannot_be_read_are_left_for_lint_to_report(self, fields: str) -> None:
        unreadable = self.header("decision_uuid", 1, fields)
        assert self.STEP.migrate(unreadable) == unreadable
        assert pending_steps("decisions/d.md", unreadable) == ["records-with-typed-relationships"]

    @pytest.mark.parametrize(("identity", "version"), [("decision_uuid", 1), ("guideline_uuid", 2), ("use_case_uuid", 1)])
    def test_a_document_of_a_kind_that_declared_the_field_is_raised_without_it(self, identity: str, version: int) -> None:
        before = self.header(identity, version, "scope: repository\n")
        assert self.STEP.in_old_shape(before)
        assert self.STEP.migrate(before) == self.header(identity, version + 1, "scope: repository\n")

    def test_a_document_of_a_kind_the_step_does_not_know_is_moved_and_keeps_its_version(self) -> None:
        plain = self.header("outline_uuid", 1, "scope: repository\n")
        assert not self.STEP.in_old_shape(plain)
        holding = self.header("outline_uuid", 1, f"related_records:\n{self.RULING}")
        assert self.STEP.migrate(holding) == self.header("outline_uuid", 1, f"cites_decisions:\n{self.RULING}")

    def test_a_document_already_past_the_step_is_moved_without_being_raised(self) -> None:
        before = self.header("decision_uuid", 2, f"related_records:\n{self.RULING}")
        assert self.STEP.migrate(before) == self.header("decision_uuid", 2, f"cites_decisions:\n{self.RULING}")

    @pytest.mark.parametrize(
        "text",
        [
            '---\ndecision_uuid: x\ntitle: "T"\nrecord_schema_version: 2\n---\n\nrelated_records:\n  - {record_kind: decision}\n',
            '---\ndecision_uuid: x\ntitle: "T"\nrelated_records: []\n---\n',
            '---\ntitle: "T"\nrecord_schema_version: 1\nrelated_records: []\n---\n',
            "related_records: []\n",
            '---\nregistry_uuid: x\ntitle: "T"\nrecord_schema_version: 1\n---\n',
        ],
        ids=["in prose only", "no stated version", "no identity first", "no header", "a kind that never declared it"],
    )
    def test_anything_not_in_the_old_shape_is_left_alone(self, text: str) -> None:
        assert not self.STEP.in_old_shape(text)

    def test_a_templates_guidance_for_the_field_goes_and_its_version_is_raised(self) -> None:
        template = (
            '---\nuse_case_uuid: {a UUID}\ntitle: "{Title}"\nrecord_schema_version: 1\n# guidance\n# supersedes:\n'
            "#   - {record_kind: use_case}\n# related_records:\n#   - {record_kind: {kind}, record_uuid: {UUID}}\n# written_on: x\n---\n"
        )
        assert self.STEP.migrate(template) == (
            '---\nuse_case_uuid: {a UUID}\ntitle: "{Title}"\nrecord_schema_version: 2\n# guidance\n# supersedes:\n'
            "#   - {record_kind: use_case}\n# written_on: x\n---\n"
        )


class TestKindsWithTypedRelationships:
    STEP = STEP_BY_SLUG["record-kinds-with-typed-relationships"]

    def test_only_a_known_kind_that_declares_the_field_is_raised(self) -> None:
        after = self.STEP.migrate(fixture("record-kinds-with-typed-relationships", "before"))
        assert "      related_records:" not in after and "Comments that name related_records stay." in after
        assert f"brief\n    cited_as: brief\n{FIXTURE_SIDE}    record_schema_version: 2\n" in after
        assert f"note\n    cited_as: note\n{FIXTURE_SIDE}    record_schema_version: 3\n" in after
        assert f"outline\n    cited_as: outline\n{FIXTURE_SIDE}    record_schema_version: 2\n" in after

    def test_a_known_kind_at_another_version_drops_the_field_without_being_raised(self) -> None:
        text = "kinds:\n  - name: brief\n    record_schema_version: 4\n    fields:\n      related_records: {type: references}\n"
        assert self.STEP.migrate(text) == "kinds:\n  - name: brief\n    record_schema_version: 4\n    fields:\n"

    def test_a_field_written_as_a_block_mapping_goes_whole(self) -> None:
        text = (
            "kinds:\n- name: brief\n  record_schema_version: 1\n  fields:\n    related_records:\n      type: references\n"
            "    supersedes:\n      type: references\n  sections: []\n"
        )
        assert self.STEP.migrate(text) == (
            "kinds:\n- name: brief\n  record_schema_version: 2\n  fields:\n    supersedes:\n      type: references\n  sections: []\n"
        )

    def test_related_paths_goes_with_related_records_and_the_kind_is_raised_once(self) -> None:
        text = (
            "kinds:\n  - name: brief\n    record_schema_version: 1\n    fields:\n"
            "      related_records: {type: references}\n      related_paths: {type: paths}\n      mechanism: {type: paths}\n"
        )
        after = self.STEP.migrate(text)
        assert after == "kinds:\n  - name: brief\n    record_schema_version: 2\n    fields:\n      mechanism: {type: paths}\n"
        assert not self.STEP.in_old_shape(after)

    def test_a_kind_declaring_only_related_paths_drops_it(self) -> None:
        text = "kinds:\n  - name: note\n    record_schema_version: 1\n    fields:\n      related_paths: {type: paths}\n"
        assert self.STEP.in_old_shape(text)
        assert self.STEP.migrate(text) == "kinds:\n  - name: note\n    record_schema_version: 1\n    fields:\n"

    def test_a_declaration_without_the_field_is_left_alone(self) -> None:
        text = (
            'kinds:\n  - name: note\n    document_schema_version: 1\n    is_record: false\n    record_reason: "A note."\n'
            "    fields:\n      note_uuid: {type: uuid}\n"
        )
        assert not self.STEP.in_old_shape(text)
        assert pending_steps("document-kinds.yaml", text) == []

    def test_the_kernels_own_declaration_is_in_the_new_shape(self) -> None:
        kernel = (Path(__file__).parents[1] / "document-kinds.yaml").read_text(encoding="utf-8")
        assert pending_steps("document-kinds.yaml", kernel) == []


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


class TestLivingRecordsStoreNoDraftStanding:
    STEP = STEP_BY_SLUG["living-records-store-no-draft-standing"]

    def test_a_documents_header_stores_active_and_its_body_is_left_alone(self) -> None:
        text = "---\nguideline_uuid: u\nguideline_slug: g\ntitle: G\nstanding: draft\n---\n\n# G\n\nstanding: draft\n"
        assert self.STEP.in_old_shape(text)
        assert self.STEP.migrate(text) == text.replace("standing: draft\n---", "standing: active\n---")

    @pytest.mark.parametrize(
        "text",
        [
            "---\ndecision_uuid: u\ntitle: D\n---\n\nstanding: draft\n",
            "---\nguideline_uuid: u\ntitle: G\nstanding: active\n---\n",
            "# Notes\n\nstanding: draft\n",
        ],
        ids=["only in a body", "already active", "a page with no header"],
    )
    def test_what_stores_no_draft_standing_is_left_alone(self, text: str) -> None:
        assert not self.STEP.in_old_shape(text) and self.STEP.migrate(text) == text

    def test_a_quoted_draft_in_a_manifest_is_migrated_too(self) -> None:
        assert (
            STEP_BY_SLUG["manifests-store-no-draft-standing"].migrate("module_slug: m\nstanding: 'draft'\n")
            == "module_slug: m\nstanding: active\n"
        )


class TestLeaveOutEmptyFields:
    STEP = STEP_BY_SLUG["leave-out-empty-fields"]

    def test_a_template_is_never_read(self) -> None:
        assert reads(self.STEP, "backlog/an-item.md")
        assert not reads(self.STEP, "templates/records/backlog.template.md")
        assert not reads(self.STEP, "standard-modules/x/templates/thing.md")
        assert not reads(self.STEP, "elsewhere/thing.template.md")

    def test_a_file_that_is_not_a_document_is_left_alone(self) -> None:
        text = "---\ndescription:\nname: a-skill\n---\n\nBody.\n"
        assert not self.STEP.in_old_shape(text)
        assert migrated("skills/SKILL.md", text) == text

    def test_no_record_schema_version_rises(self) -> None:
        assert "record_schema_version: 3" in self.STEP.migrate(fixture(self.STEP.step_slug, "before"))


class TestAgentDefinitionsAsRecords:
    STEP = STEP_BY_SLUG["agent-definitions-as-records"]
    HAND_WRITTEN = "---\nname: helper\ndescription: Helps.\n---\n\nHelp.\n"

    @pytest.mark.parametrize("path", [".agent-definitions/agents/helper.md", "engines/x/.kernel-agent-definitions/agents/helper.md"])
    def test_it_reads_definitions_in_either_home(self, path: str) -> None:
        # The definition it makes is then named in the current keys.
        assert pending_steps(path, self.HAND_WRITTEN) == ["agent-definitions-as-records", "keys-name-documents-and-written-by"]

    @pytest.mark.parametrize("path", [".agent-definitions/skills/helper.md", "agents/helper.md", "docs/agents/helper.md"])
    def test_a_skill_or_a_file_elsewhere_is_left_alone(self, path: str) -> None:
        assert migrated(path, self.HAND_WRITTEN) == self.HAND_WRITTEN

    def test_a_reviewer_write_reviewers_wrote_is_left_to_it(self) -> None:
        generated = "---\nname: guard-x\ndescription: R.\n---\n\n<!-- Written by `engine-review write-reviewers` from guardrail:x -->\n"
        assert not self.STEP.in_old_shape(generated)

    def test_the_slug_and_title_come_from_the_name_and_the_uuid_is_minted(self) -> None:
        text = self.STEP.migrate(self.HAND_WRITTEN)
        assert text.startswith(f'---\nagent_definition_uuid: {FIXTURE_MINTED_UUID}\nagent_definition_slug: helper\ntitle: "Helper"\n')
        assert "\nname:" not in text and "---\n\n# Helper\n\nHelp.\n" in text


class TestRecordsNameWhatMadeThem:
    STEP = STEP_BY_SLUG["records-name-what-made-them"]
    ENGINE = "0f63a40f-56d9-494f-82af-fbef5e8bc1bb"
    MEMBER = "d34b098e-07cd-4331-9010-6bf509f0f0dc"

    def only(self, path: str, text: str) -> str:
        """This step alone, as the chain ran it before later steps existed."""
        del path
        return self.STEP.migrate(text) if self.STEP.in_old_shape(text) else text

    def test_a_changes_recording_engine_moves_into_recorded_by_without_a_version_rise(self) -> None:
        before = f"---\nchange_uuid: x\nrecord_schema_version: 2\nrecorded_by_engine_uuid: {self.ENGINE}\n---\n\n# C\n"
        after = self.only("changes/2026/12/08/c.md", before)
        assert after == f"---\nchange_uuid: x\nrecord_schema_version: 2\nrecorded_by: {{engine_uuid: {self.ENGINE}}}\n---\n\n# C\n"

    def test_an_assumptions_member_moves_and_what_it_never_stated_is_left(self) -> None:
        member = f"---\nassumption_uuid: x\nrecord_schema_version: 2\nassumed_on: 2026-12-08\nassumed_by_member_uuid: {self.MEMBER}\n---\n"
        assert f"recorded_by: {{member_uuid: {self.MEMBER}}}\n" in self.only("a.md", member)
        assert "assumed_on: 2026-12-08\n" in self.only("a.md", member)
        agent = "---\nassumption_uuid: x\nrecord_schema_version: 2\nassumed_by_agent_name: implementer\n---\n"
        assert not self.STEP.in_old_shape(agent) and self.only("a.md", agent) == agent

    def test_an_objection_rises_with_nothing_else_changed(self) -> None:
        before = "---\nobjection_uuid: x\nrecord_schema_version: 2\nurgent: true\n---\n\n# O\n"
        assert self.only("o.md", before) == before.replace("record_schema_version: 2", "record_schema_version: 3")

    @pytest.mark.parametrize("version", [1, 3])
    def test_an_objection_at_another_version_is_left(self, version: int) -> None:
        assert not self.STEP.in_old_shape(f"---\nobjection_uuid: x\nrecord_schema_version: {version}\n---\n")

    def test_a_backlog_item_without_the_section_gains_it(self) -> None:
        before = '---\nbacklog_item_uuid: x\nrecord_schema_version: 2\ndiscovered_by: "Planning"\n---\n\n# B\n\n## What\n\nW.\n'
        after = self.only("b.md", before)
        assert after.endswith("## What\n\nW.\n\n## Context to Resume\n\nFound during: Planning.\n") and "discovered_by" not in after

    def test_a_backlog_item_with_no_discovered_by_only_rises(self) -> None:
        before = "---\nbacklog_item_uuid: x\nrecord_schema_version: 2\n---\n\n# B\n"
        assert self.only("b.md", before) == before.replace("version: 2", "version: 3")

    def test_a_template_is_left_to_the_kernel(self) -> None:
        template = "---\nchange_uuid: $change_uuid\nrecorded_by_engine_uuid: <…>\n---\n"
        # Only the later step naming documents renames its key; this one adds nothing.
        expected = template.replace("recorded_by_engine_uuid", "written_by_engine_uuid")
        assert migrated("templates/records/change.template.md", template) == expected

    @pytest.mark.parametrize("kind", ["decision", "waiver", "guideline"])
    def test_other_kinds_are_left(self, kind: str) -> None:
        text = f"---\n{kind}_uuid: x\nrecord_schema_version: 2\ndiscovered_by: x\n---\n"
        assert not self.STEP.in_old_shape(text)


class TestRecordsStateStructuredScopes:
    STEP = STEP_BY_SLUG["records-state-structured-scopes"]
    MODULE_UUID = "00000000-0000-4000-8000-000000000401"
    REPOSITORY_WIDE = "scope: {scope_kind: repository-wide}\n"

    def record(self, kind: str, version: int, scope: str) -> str:
        return f"---\n{kind}_uuid: x\n{kind}_slug: s\ntitle: T\nrecord_schema_version: {version}\nscope: {scope}\n---\n\n# T\n"

    def resolving(self, modules: dict[str, str]) -> MigrationStep:
        return records_state_structured_scopes(modules)

    @pytest.mark.parametrize(
        ("kind", "version"),
        [("decision", 2), ("objection", 3), ("waiver", 3), ("backlog_item", 3), ("pattern", 3), ("checklist", 2), ("fact", 2)],
    )
    def test_each_kernel_kind_rises_one_version(self, kind: str, version: int) -> None:
        after = self.STEP.migrate(self.record(kind, version, "repository"))
        assert f"record_schema_version: {version + 1}\n{self.REPOSITORY_WIDE}" in after

    @pytest.mark.parametrize("kind", ["change", "assumption", "use_case"])
    def test_a_change_an_assumption_and_a_kind_outside_the_kernel_keep_their_version(self, kind: str) -> None:
        assert f"record_schema_version: 2\n{self.REPOSITORY_WIDE}" in self.STEP.migrate(self.record(kind, 2, "repository"))

    @pytest.mark.parametrize(("kind", "version"), [("decision", 1), ("waiver", 2), ("backlog_item", 2)])
    def test_a_kernel_kind_behind_the_version_it_raises_waits_for_the_earlier_steps(self, kind: str, version: int) -> None:
        # Restated early, it would never rise: the earlier step raises it to the version before, and the scope is current.
        before = self.record(kind, version, "repository")
        assert not self.STEP.in_old_shape(before) and self.STEP.migrate(before) == before

    def test_a_kernel_kind_without_a_version_waits_too(self) -> None:
        before = "---\ndecision_uuid: x\ndecision_slug: s\ntitle: T\nscope: repository\n---\n"
        assert not self.STEP.in_old_shape(before)

    def test_through_the_whole_chain_a_document_two_versions_behind_rises_to_the_current(self) -> None:
        before = self.record("waiver", 2, "repository").replace("title: T\n", "title: T\nwaives_check: SECRET_SHAPE\n")
        after = migrated("waivers/2026/12/2026-12-08-w.md", before)
        assert f"document_schema_version: 5\n{self.REPOSITORY_WIDE}" in after
        assert pending_steps("waivers/2026/12/2026-12-08-w.md", after) == []

    def test_a_modules_document_resolves_by_the_slug_it_names(self) -> None:
        after = self.resolving({"principles": self.MODULE_UUID, "other": "00000000-0000-4000-8000-000000000402"}).migrate(
            self.record("principle", 2, "principles")
        )
        expected = f"scope: {{scope_kind: standard-module, standard_module_uuid: {self.MODULE_UUID}, standard_module_slug: principles}}"
        assert f"record_schema_version: 3\n{expected}\n" in after

    def test_in_lints_chain_a_modules_document_stays_pending(self) -> None:
        before = self.record("principle", 2, "principles")
        assert self.STEP.migrate(before) == before
        assert pending_steps("standard-modules/general/principles/principles/p.md", before) == ["records-state-structured-scopes"]

    @pytest.mark.parametrize("scope", ["framework", "[framework, workspace]", "''"])
    def test_engine_migrate_refuses_a_scope_it_cannot_resolve(self, scope: str) -> None:
        with pytest.raises(MalformedDocument, match="scope"):
            self.resolving({"principles": self.MODULE_UUID}).migrate(self.record("decision", 2, scope))

    def test_a_structured_scope_or_a_document_without_one_is_not_the_old_shape(self) -> None:
        assert not self.STEP.in_old_shape(self.record("decision", 3, "{scope_kind: repository-wide}"))
        assert not self.STEP.in_old_shape("---\nguideline_uuid: x\ntitle: T\nrecord_schema_version: 3\n---\n\nscope: repository\n")

    def test_a_template_is_left_to_the_kernel(self) -> None:
        assert not reads(self.STEP, "templates/records/decision.template.md")
        assert reads(self.STEP, "decisions/2026/12/d.md")

    def test_engine_migrate_resolves_a_modules_documents_from_its_manifest_and_refuses_what_it_cannot(self, tmp_path: Path) -> None:
        module = tmp_path / "standard-modules" / "general" / "principles"
        (module / "principles").mkdir(parents=True)
        (module / "module.yaml").write_text(f"module_uuid: {self.MODULE_UUID}\nmodule_slug: principles\n", encoding="utf-8")
        held = module / "principles" / "p.md"
        held.write_text(self.record("principle", 2, "principles"), encoding="utf-8")
        assert cli.main([str(tmp_path)]) == 0
        assert f"standard_module_uuid: {self.MODULE_UUID}, standard_module_slug: principles}}" in held.read_text(encoding="utf-8")
        stray = tmp_path / "decisions" / "d.md"
        stray.parent.mkdir()
        stray.write_text(self.record("decision", 2, "writing"), encoding="utf-8")
        assert cli.main([str(tmp_path)]) == 2
        assert "scope: writing" in stray.read_text(encoding="utf-8")

    def test_two_modules_sharing_a_slug_are_refused(self, tmp_path: Path) -> None:
        for number, directory in enumerate(("a/principles", "b/principles"), start=1):
            (tmp_path / directory).mkdir(parents=True)
            (tmp_path / directory / "module.yaml").write_text(
                f"module_uuid: 00000000-0000-4000-8000-00000000040{number}\nmodule_slug: principles\n", encoding="utf-8"
            )
        assert cli.main([str(tmp_path)]) == 2


class TestGrantsNameStandardModules:
    STEP = STEP_BY_SLUG["grants-name-standard-modules"]

    def test_a_grant_at_version_2_rises_whether_or_not_it_names_packages(self) -> None:
        before = "---\ngrant_uuid: x\ngrant_slug: g\ntitle: G\nrecord_schema_version: 2\nstatements: []\n---\n"
        assert self.STEP.migrate(before) == before.replace("version: 2", "version: 3")

    def test_a_grant_at_version_3_is_left(self) -> None:
        assert not self.STEP.in_old_shape("---\ngrant_uuid: x\ngrant_slug: g\ntitle: G\nrecord_schema_version: 3\nstatements: []\n---\n")

    def test_a_marks_covered_as_package_is_renamed_on_any_document_without_a_rise(self) -> None:
        before = "---\ndecision_uuid: x\ntitle: T\nrecord_schema_version: 3\nratified: {covered_as: {package_uuid: u, concerns: []}}\n---\n"
        after = migrated("decisions/d.md", before)
        renamed = before.replace("package_uuid:", "standard_module_uuid:")
        assert after == renamed.replace("record_schema_version: 3", "document_schema_version: 4")

    def test_scopes_outside_a_grant_and_outside_a_mark_are_left(self) -> None:
        text = "---\ndecision_uuid: x\ntitle: T\nrecord_schema_version: 3\nnotes_scopes: [repository]\n---\n\npackage_uuid: prose\n"
        assert not self.STEP.in_old_shape(text)


class TestRecordedByIsRequired:
    ENGINE = "0f63a40f-56d9-494f-82af-fbef5e8bc1bb"
    MEMBER = "d34b098e-07cd-4331-9010-6bf509f0f0dc"
    LEAD = '{record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1}'
    ATTESTED = '{record_kind: attestation, record_uuid: 00000000-0000-4000-8000-0000000000a1, record_title: "Earlier"}'
    ATTESTATION = "00000000-0000-4000-8000-0000000000a1"
    LEAD_MEDIUM = AttestedForm(f"agent_definition: {LEAD}, model: claude-opus-5-5, harness: claude-code, effort: medium", ENGINE)
    DELEGATE = (
        '{record_kind: agent_definition, record_uuid: 0b64b4e0-0000-4000-8000-000000000001, record_title: "Engine Delegate", version: v1}'
    )
    DELEGATE_MEDIUM = AttestedForm(f"agent_definition: {DELEGATE}, model: claude-opus-5-5, harness: claude-code, effort: medium", ENGINE)
    LISTED = "00000000-0000-4000-8000-0000000000c1"
    BACKFILL = Backfill(ATTESTATION, ATTESTED, {}, LEAD_MEDIUM)
    GROUPED = Backfill(ATTESTATION, ATTESTED, {LISTED: DELEGATE_MEDIUM}, LEAD_MEDIUM)
    # An attestation is read in the current keys, so what it states names documents.
    GROUPED_READ = Backfill(
        ATTESTATION,
        ATTESTED.replace("record_", "document_"),
        {LISTED: AttestedForm(DELEGATE_MEDIUM.agent_pairs.replace("record_", "document_"), ENGINE)},
        AttestedForm(LEAD_MEDIUM.agent_pairs.replace("record_", "document_"), ENGINE),
    )

    def change(self, recorded_by: str | None, change_uuid: str = "x") -> str:
        line = f"recorded_by: {recorded_by}\n" if recorded_by is not None else ""
        return f"---\nchange_uuid: {change_uuid}\nrecord_schema_version: 2\nrequest_uuid: r\n{line}---\n\n# C\n"

    def step(self, backfill: Backfill | None = None) -> MigrationStep:
        return recorded_by_is_required(backfill)

    def test_with_no_attestation_an_old_agent_form_predates_named_agents_and_keeps_its_engine(self) -> None:
        before = self.change(f"{{engine_uuid: {self.ENGINE}, agent_definition: {self.LEAD}, model: claude-opus-5-5}}")
        after = self.step().migrate(before)
        assert after == self.change(f"{{engine_uuid: {self.ENGINE}, not_known_because: predates-named-agents}}")

    def test_with_no_attestation_an_engine_alone_or_nothing_predates_the_field(self) -> None:
        assert self.step().migrate(self.change(f"{{engine_uuid: {self.ENGINE}}}")) == self.change(
            f"{{engine_uuid: {self.ENGINE}, not_known_because: predates-field}}"
        )
        assert self.step().migrate(self.change(None)) == self.change("{not_known_because: predates-field}")

    def test_an_attestation_backfills_the_agent_form_it_states_and_cites_itself(self) -> None:
        after = self.step(self.BACKFILL).migrate(self.change(None))
        expected = f"{{engine_uuid: {self.ENGINE}, {self.LEAD_MEDIUM.agent_pairs}, attested_in: {self.ATTESTED}}}"
        assert after == self.change(expected)

    def test_a_listed_document_takes_its_groups_form_and_any_other_the_remaining_groups(self) -> None:
        listed = self.step(self.GROUPED).migrate(self.change(None, self.LISTED))
        other = self.step(self.GROUPED).migrate(self.change(None))
        assert f"{self.DELEGATE_MEDIUM.agent_pairs}, attested_in:" in listed
        assert f"{self.LEAD_MEDIUM.agent_pairs}, attested_in:" in other

    def test_with_no_remaining_group_an_unlisted_document_says_why_its_maker_is_not_known(self) -> None:
        only_listed = Backfill(self.ATTESTATION, self.ATTESTED, {self.LISTED: self.DELEGATE_MEDIUM}, None)
        after = self.step(only_listed).migrate(self.change(f"{{engine_uuid: {self.ENGINE}}}"))
        assert after == self.change(f"{{engine_uuid: {self.ENGINE}, not_known_because: predates-field}}")

    def test_a_value_written_from_the_attestation_follows_it_when_it_now_states_otherwise(self) -> None:
        earlier = f"{{engine_uuid: {self.ENGINE}, {self.LEAD_MEDIUM.agent_pairs}, attested_in: {self.ATTESTED}}}"
        record = self.change(earlier, self.LISTED)
        assert self.step(self.GROUPED).in_old_shape(record)
        assert f"{self.DELEGATE_MEDIUM.agent_pairs}, attested_in:" in self.step(self.GROUPED).migrate(record)
        assert not self.step(self.BACKFILL).in_old_shape(record)

    def test_a_value_citing_another_attestation_is_left(self) -> None:
        other = self.ATTESTED.replace(self.ATTESTATION, "00000000-0000-4000-8000-0000000000a2")
        record = self.change(f"{{engine_uuid: {self.ENGINE}, {self.LEAD_MEDIUM.agent_pairs}, attested_in: {other}}}", self.LISTED)
        assert not self.step(self.GROUPED).in_old_shape(record)

    def test_a_document_keeps_the_engine_it_names_over_the_attestations(self) -> None:
        other = "11111111-1111-4111-8111-111111111111"
        after = self.step(self.BACKFILL).migrate(self.change(f"{{engine_uuid: {other}}}"))
        assert f"recorded_by: {{engine_uuid: {other}, agent_definition:" in after

    @pytest.mark.parametrize(
        "recorded_by",
        [
            "{member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc}",
            "{not_known_because: predates-field}",
            f"{{agent_definition: {LEAD}, model: claude-opus-5-5, harness: claude-code, effort: high}}",
        ],
    )
    def test_a_member_a_maker_not_known_and_a_current_agent_form_are_left(self, recorded_by: str) -> None:
        assert not self.step(self.BACKFILL).in_old_shape(self.change(recorded_by))

    def test_an_objection_and_a_backlog_item_rise_from_4_and_a_change_does_not(self) -> None:
        objection = (
            "---\nobjection_uuid: x\nrecord_schema_version: 4\nobjects_to: {o}\nrecorded_by: {not_known_because: predates-field}\n---\n"
        )
        assert self.step().migrate(objection) == objection.replace("version: 4", "version: 5")
        assert "record_schema_version: 2\n" in self.step().migrate(self.change(None))
        assert not self.step().in_old_shape(objection.replace("version: 4", "version: 5"))

    def test_the_value_is_placed_after_the_field_it_follows_in_the_template(self) -> None:
        backlog = "---\nbacklog_item_uuid: x\nrecord_schema_version: 4\ndiscovered_on: 2026-12-08\ntrigger: t\n---\n"
        assert "discovered_on: 2026-12-08\nrecorded_by: {not_known_because: predates-field}\ntrigger: t\n" in self.step().migrate(backlog)

    def test_a_document_of_another_kind_and_a_template_are_left(self) -> None:
        assert not self.step().in_old_shape("---\ndecision_uuid: x\nrecord_schema_version: 3\n---\n")
        assert (
            migrated("templates/records/change.template.md", "---\nchange_uuid: $change_uuid\n---\n")
            == "---\nchange_uuid: $change_uuid\n---\n"
        )

    def test_the_attestation_in_a_repository_is_read_for_the_step(self, tmp_path: Path) -> None:
        assert cli.attestation_backfill(tmp_path) is None
        directory = tmp_path / "attestations"
        directory.mkdir()
        lead = f"{{engine_uuid: {self.ENGINE}, {self.LEAD_MEDIUM.agent_pairs}}}"
        delegate = f"{{engine_uuid: {self.ENGINE}, {self.DELEGATE_MEDIUM.agent_pairs}}}"
        stated = f"[{{applies_to: [{self.LISTED}], recorded_by: {delegate}}}, {{applies_to: remaining, recorded_by: {lead}}}]"
        text = f'---\nattestation_uuid: {self.ATTESTATION}\ntitle: "Earlier"\nstates_recorded_by: {stated}\n---\n'
        (directory / "2026-12-28-earlier.md").write_text(text, encoding="utf-8")
        assert cli.attestation_backfill(tmp_path) == self.GROUPED_READ
        (directory / "2026-12-28-again.md").write_text(text, encoding="utf-8")
        with pytest.raises(MalformedDocument, match="one applies"):
            cli.attestation_backfill(tmp_path)

    def test_engine_migrate_rewrites_a_value_the_attestation_now_states_otherwise(self, tmp_path: Path) -> None:
        # Root cause: the run found the steps a file needed with the default chain, which holds no attestation, so a value
        # an earlier run wrote from a draft attestation never followed the attestation's later groups.
        (tmp_path / "attestations").mkdir()
        delegate = f"{{engine_uuid: {self.ENGINE}, {self.DELEGATE_MEDIUM.agent_pairs}}}"
        lead = f"{{engine_uuid: {self.ENGINE}, {self.LEAD_MEDIUM.agent_pairs}}}"
        stated = f"[{{applies_to: [{self.LISTED}], recorded_by: {delegate}}}, {{applies_to: remaining, recorded_by: {lead}}}]"
        attestation = (
            f'---\nattestation_uuid: {self.ATTESTATION}\ntitle: "Earlier"\nrecord_schema_version: 1\nstates_recorded_by: {stated}\n---\n'
        )
        (tmp_path / "attestations" / "2026-12-28-earlier.md").write_text(attestation, encoding="utf-8")
        (tmp_path / "changes").mkdir()
        earlier = f"{{engine_uuid: {self.ENGINE}, {self.LEAD_MEDIUM.agent_pairs}, attested_in: {self.ATTESTED}}}"
        record = tmp_path / "changes" / "c.md"
        record.write_text(self.change(earlier, self.LISTED), encoding="utf-8")
        assert cli.main([str(tmp_path), "--check"]) == 1
        assert cli.main([str(tmp_path)]) == 0
        assert f"{self.GROUPED_READ.by_record[self.LISTED].agent_pairs}, attested_in:" in record.read_text(encoding="utf-8")
        assert cli.main([str(tmp_path), "--check"]) == 0

    def test_an_attestation_stating_no_agent_form_is_refused(self, tmp_path: Path) -> None:
        (tmp_path / "attestations").mkdir()
        groups = "[{applies_to: remaining, recorded_by: {agent_definition: {record_kind: agent_definition}, model: m}}]"
        for stated, refusal in (("{model: m}", "list of groups"), (groups, "agent form")):
            (tmp_path / "attestations" / "a.md").write_text(f"---\nattestation_uuid: x\ntitle: T\nstates_recorded_by: {stated}\n---\n")
            with pytest.raises(MalformedDocument, match=refusal):
                cli.attestation_backfill(tmp_path)


class TestConcernsNameStandardModules:
    """decision:2026-12-28-one-term-standard-module-and-the-standards-package-is-retired: the concern is renamed, nothing
    else."""

    STEP = STEP_BY_SLUG["concerns-name-standard-modules"]

    def test_a_block_list_is_renamed(self) -> None:
        text = "---\ndecision_uuid: u\ntitle: D\nconcerns:\n  - vocabulary\n  - standards-packages\n---\n\n# D\n"
        assert self.STEP.in_old_shape(text)
        assert self.STEP.migrate(text) == text.replace("  - standards-packages\n", "  - standard-modules\n")

    def test_the_value_alone_is_renamed_wherever_it_stands_in_the_list(self) -> None:
        text = "---\ndecision_uuid: u\ntitle: D\nconcerns: [standards-packages]\n---\n"
        assert self.STEP.migrate(text) == "---\ndecision_uuid: u\ntitle: D\nconcerns: [standard-modules]\n---\n"

    @pytest.mark.parametrize(
        "text",
        [
            "---\ndecision_uuid: u\ntitle: D\nconcerns: [vocabulary]\n---\n\nconcerns: [standards-packages]\n",
            '---\ndecision_uuid: u\ntitle: "Standards-packages"\nconcerns: [standards-packages-old, my-standards-packages]\n---\n',
            "---\ndecision_uuid: u\ntitle: D\nnotes: [standards-packages]\n---\n",
            "# Notes\n\nconcerns: [standards-packages]\n",
        ],
        ids=["only in a body", "a longer value", "another field", "a page with no header"],
    )
    def test_what_names_no_retired_concern_is_left_alone(self, text: str) -> None:
        assert not self.STEP.in_old_shape(text) and self.STEP.migrate(text) == text

    def test_a_template_is_left_alone(self) -> None:
        assert not reads(self.STEP, "templates/records/decision.template.md")
        assert reads(self.STEP, "decisions/2026/12/d.md")


class TestRecordsOfOwnKindsAtTheirKindsVersion:
    SLUG = "records-of-own-kinds-at-their-kinds-version"

    @staticmethod
    def kind(version: int = 2, **overrides: object) -> DocumentKind:
        return parse_kind(posture_kind(document_schema_version=version, **overrides))

    def step(self, version: int = 2, **overrides: object) -> MigrationStep:
        return records_of_own_kinds_at_their_kinds_version({"posture": self.kind(version, **overrides)})

    def test_the_before_fixture_becomes_the_after_fixture_and_rises_once(self) -> None:
        before, after = fixture(self.SLUG, "before"), fixture(self.SLUG, "after")
        step = self.step()
        assert step.in_old_shape(before) and step.migrate(before) == after
        assert not step.in_old_shape(after) and step.migrate(after) == after

    def test_a_document_at_its_kinds_version_or_of_another_kind_is_left_alone(self) -> None:
        before = fixture(self.SLUG, "before")
        assert not self.step(version=1).in_old_shape(before)
        assert not records_of_own_kinds_at_their_kinds_version({}).in_old_shape(before)
        decision = fixture("records-state-structured-scopes", "after")
        assert not self.step().in_old_shape(decision)

    def test_a_document_not_in_its_kinds_shape_is_refused_naming_what_it_lacks_or_holds_beyond_it(self) -> None:
        fields = {**posture_kind()["fields"], "severity": {"type": "text", "required": True}}
        lacking = self.step(fields=fields)
        with pytest.raises(MalformedDocument, match=r"missing fields.*severity"):
            lacking.migrate(fixture(self.SLUG, "before"))
        beyond = fixture(self.SLUG, "before").replace("standing: active\n", "standing: active\nretired_key: x\n")
        with pytest.raises(MalformedDocument, match="not allowed on a posture: retired_key"):
            self.step().migrate(beyond)

    def test_it_is_not_in_the_kernels_chain_and_engine_migrate_appends_it_last(self) -> None:
        assert self.SLUG not in STEP_BY_SLUG
        chain = steps_resolving_repository(lambda slug: slug, {}, None, {"posture": self.kind()})
        assert chain[-1].step_slug == self.SLUG and len(chain) == len(STEPS) + 1
        assert len(steps_resolving_repository(lambda slug: slug, {}, None, {})) == len(STEPS)

    def test_engine_migrate_raises_a_repositorys_own_documents_and_refuses_one_out_of_shape(self, tmp_path: Path) -> None:
        declare(tmp_path, posture_kind(document_schema_version=2))
        (tmp_path / "postures").mkdir()
        record = tmp_path / "postures" / "careful.md"
        record.write_text(fixture(self.SLUG, "before"), encoding="utf-8")
        assert cli.main([str(tmp_path), "--check"]) == 1
        assert cli.main([str(tmp_path)]) == 0
        assert record.read_text(encoding="utf-8") == fixture(self.SLUG, "after")
        assert cli.main([str(tmp_path), "--check"]) == 0
        stray = tmp_path / "postures" / "stray.md"
        stray.write_text(fixture(self.SLUG, "before").replace("careful", "stray").replace("standing: active\n", "extra: x\n"))
        assert cli.main([str(tmp_path), "--check"]) == 1
        assert cli.main([str(tmp_path)]) == 2
        assert "document_schema_version: 1" in stray.read_text(encoding="utf-8")

    def test_own_kinds_are_read_from_the_repositorys_own_declaration_alone(self, tmp_path: Path) -> None:
        (tmp_path / "decisions").mkdir()
        assert cli.own_kinds(tmp_path) == {}
        declare(tmp_path, posture_kind(document_schema_version=2))
        assert set(cli.own_kinds(tmp_path)) == {"posture"}


class TestLintConfigurationWithoutIndexRegistries:
    step = STEP_BY_SLUG["lint-configuration-without-index-registries"]

    @pytest.mark.parametrize(
        ("before", "after"),
        [
            ("a: 1\nindex_registries: {}\nb: 2\n", "a: 1\nb: 2\n"),
            ("a: 1\n\nindex_registries:\n  - decisions/registry.md\n  - guidelines/registry.md\n\nb: 2\n", "a: 1\n\nb: 2\n"),
            ("index_registries:\n- decisions/registry.md\nb: 2\n", "b: 2\n"),
            ("a: 1\n\nindex_registries:\n  decisions/registry.md: decision", "a: 1\n\n"),
        ],
    )
    def test_the_key_goes_with_every_line_of_its_value(self, before: str, after: str) -> None:
        assert self.step.migrate(before) == after

    def test_a_nested_key_of_the_same_name_and_its_neighbours_stay(self) -> None:
        text = "extensions:\n  index_registries: {}\n# about b\nb: 2\n"
        assert not self.step.in_old_shape(text)
        assert self.step.migrate(text) == text


class TestDocumentKeysAndWrittenBy:
    """decision:2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time: every key and
    check that said "record" for any governed file says "document", `recorded_by` becomes `written_by`, and each kernel
    kind but the Change and the Assumption rises one schema version."""

    step = STEP_BY_SLUG["keys-name-documents-and-written-by"]

    def test_a_change_and_an_assumption_are_renamed_and_not_raised(self) -> None:
        for kind in ("change", "assumption"):
            before = f"---\n{kind}_uuid: x\nrecord_schema_version: 2\ncovers_records: []\nrecorded_by: {{engine_uuid: e}}\n---\n\n# C\n"
            after = f"---\n{kind}_uuid: x\ndocument_schema_version: 2\ncovers_documents: []\nwritten_by: {{engine_uuid: e}}\n---\n\n# C\n"
            assert self.step.migrate(before) == after

    @pytest.mark.parametrize(
        ("kind", "before", "after"),
        [("decision", 3, 4), ("backlog_item", 5, 6), ("objection", 5, 6), ("registry", 1, 2), ("attestation", 1, 2)],
    )
    def test_each_other_kernel_kind_rises_one_version(self, kind: str, before: int, after: int) -> None:
        text = f"---\n{kind}_uuid: x\nrecord_schema_version: {before}\n---\n\n# T\n"
        assert self.step.migrate(text) == f"---\n{kind}_uuid: x\ndocument_schema_version: {after}\n---\n\n# T\n"

    def test_a_document_behind_the_version_it_raises_is_left_to_the_earlier_steps_and_the_chain_carries_it(self) -> None:
        behind = "---\ndecision_uuid: x\ndecision_slug: s\ntitle: T\nrecord_schema_version: 2\nscope: repository\n---\n\n# T\n"
        assert not self.step.in_old_shape(behind)
        assert "document_schema_version: 4\n" in migrated("decisions/s.md", behind)

    def test_a_kind_declared_outside_the_kernel_keeps_its_version(self) -> None:
        text = "---\nposture_uuid: x\nrecord_schema_version: 7\nrecorded_by: {engine_uuid: e}\n---\n"
        assert self.step.migrate(text) == "---\nposture_uuid: x\ndocument_schema_version: 7\nwritten_by: {engine_uuid: e}\n---\n"

    def test_a_waivers_checks_are_renamed_in_its_header_and_the_body_and_a_longer_check_stay(self) -> None:
        before = (
            "---\nwaiver_uuid: x\nrecord_schema_version: 4\nwaives_lint_check: RECORDED_BY\nalso: RECORDED_BY_EXTRA\n---\n\n"
            "Waives RECORDED_BY.\n"
        )
        after = self.step.migrate(before)
        assert after == (
            "---\nwaiver_uuid: x\ndocument_schema_version: 5\nwaives_lint_check: WRITTEN_BY\nalso: RECORDED_BY_EXTRA\n---\n\n"
            "Waives RECORDED_BY.\n"
        )

    def test_a_key_that_only_ends_or_starts_like_an_old_one_stays(self) -> None:
        text = "---\ndecision_uuid: x\nrecord_schema_version: 3\nmy_record_kind: a\nrecorded_by_hand: b\n---\n"
        assert self.step.migrate(text) == "---\ndecision_uuid: x\ndocument_schema_version: 4\nmy_record_kind: a\nrecorded_by_hand: b\n---\n"

    def test_a_reference_to_a_renamed_kernel_standard_takes_its_new_title_and_heading_and_another_keeps_its_own(self) -> None:
        artifact_types = "c9b2d606-3378-4e04-9f80-bdc87e7beeef"
        before = (
            f"---\nguideline_uuid: x\nrecord_schema_version: 3\ngoverned_by:\n"
            f'  - {{record_kind: registry, record_uuid: {artifact_types}, record_title: "Record Kinds and the Record Header", '
            f'backs_section: "What Made a Record"}}\n'
            f'  - {{record_kind: registry, record_uuid: {artifact_types}, record_title: "Record Kinds and the Record Header", '
            f"section: Kinds}}\n---\n"
        )
        assert self.step.migrate(before) == (
            f"---\nguideline_uuid: x\ndocument_schema_version: 4\ngoverned_by:\n"
            f'  - {{document_kind: registry, document_uuid: {artifact_types}, document_title: "Document Kinds and the Document Header", '
            f'backs_section: "What Made a Document"}}\n'
            f'  - {{document_kind: registry, document_uuid: {artifact_types}, document_title: "Document Kinds and the Document Header", '
            f"section: Kinds}}\n---\n"
        )

    def test_a_template_is_left_to_the_template_step_and_a_file_without_a_header_to_none(self) -> None:
        template = "---\nruling_uuid: $ruling_uuid\nrecord_schema_version: 1\n---\n"
        assert not reads(self.step, "templates/ruling.template.md")
        assert migrated("templates/ruling.template.md", template) == template.replace("record_schema_version", "document_schema_version")
        assert not self.step.in_old_shape("No header; record_kind: decision.\n")

    def test_a_document_already_in_the_document_shape_is_left_alone_by_the_earlier_steps(self) -> None:
        current = (
            "---\ndecision_uuid: x\ndecision_slug: s\ntitle: T\ndocument_schema_version: 4\nscope: {scope_kind: repository-wide}\n---\n"
        )
        assert migrated("decisions/s.md", current) == current
        assert pending_steps("decisions/s.md", current) == []

    def test_a_procedure_outside_a_procedures_folder_is_left_alone(self) -> None:
        text = fixture("procedures-name-documents", "before")
        assert migrated("procedures/release.yaml", text) == fixture("procedures-name-documents", "after")
        assert migrated("elsewhere/release.yaml", text) == text

    def test_a_quoted_subject_form_is_renamed_and_another_form_stays(self) -> None:
        recipes = STEP_BY_SLUG["recipes-name-documents"]
        assert recipes.migrate('recipes:\n  - subject_form: "records"\n') == "recipes:\n  - subject_form: documents\n"
        assert not recipes.in_old_shape("recipes:\n  - subject_form: records_of_kind\n")

    def test_the_attestation_is_read_in_its_new_keys_too(self, tmp_path: Path) -> None:
        directory = tmp_path / "attestations"
        directory.mkdir()
        form = "{engine_uuid: 00000000-0000-4000-8000-000000000001, not_known_because: predates-named-agents}"
        stated = f"[{{applies_to: remaining, written_by: {form}}}]"
        text = f"---\nattestation_uuid: a\ntitle: T\ndocument_schema_version: 2\nstates_written_by: {stated}\n---\n"
        (directory / "a.md").write_text(text, encoding="utf-8")
        with pytest.raises(MalformedDocument, match="agent form"):
            cli.attestation_backfill(tmp_path)

    def test_lint_names_a_kinds_declaration_left_under_its_old_name(self, tmp_path: Path) -> None:
        from convergence_engine_kernel.document_kinds import kernel_kinds
        from convergence_engine_kernel.lint.config import read_config
        from convergence_engine_kernel.lint.runner import kernel_vocabularies, lint_repository

        (tmp_path / ".engine-lint.yaml").write_text("changes_required: false\n", encoding="utf-8")
        (tmp_path / "record-kinds.yaml").write_text("kinds: []\n", encoding="utf-8")
        kinds = kernel_kinds()
        findings = lint_repository(tmp_path, read_config(tmp_path, kinds), kernel_vocabularies(kinds), None, kinds)
        old_name = [finding for finding in findings if finding.check_id == "SHAPE_CURRENT"]
        assert len(old_name) == 1 and "old name" in old_name[0].message
        (tmp_path / "record-kinds.yaml").rename(tmp_path / "document-kinds.yaml")
        findings = lint_repository(tmp_path, read_config(tmp_path, kinds), kernel_vocabularies(kinds), None, kinds)
        assert not [finding for finding in findings if "old name" in finding.message]


class TestKindDeclarationsStateTheirSide:
    step = STEP_BY_SLUG["kind-declarations-state-their-side"]
    SIDE = '    is_record: false\n    record_reason: "A living text, edited as it changes."\n'

    def test_a_declaration_missing_a_side_is_refused_naming_each_kind_it_must_answer_for(self) -> None:
        text = (
            "kinds:\n  - name: posture\n    document_schema_version: 1\n"
            f"  - name: brief\n    document_schema_version: 1\n{self.SIDE}  - name: note\n    document_schema_version: 1\n"
        )
        assert self.step.in_old_shape(text)
        with pytest.raises(MalformedDocument, match=r"the kinds posture, note state no `is_record`"):
            self.step.migrate(text)
        assert pending_steps("document-kinds.yaml", text) == ["kind-declarations-state-their-side"]

    def test_a_reason_without_a_side_is_refused_too(self) -> None:
        text = 'kinds:\n  - name: posture\n    record_reason: "Why."\n'
        with pytest.raises(MalformedDocument, match="posture"):
            self.step.migrate(text)

    def test_a_declaration_stating_every_side_and_one_with_no_kinds_are_left_alone(self) -> None:
        text = f"kinds:\n  - name: posture\n    document_schema_version: 1\n{self.SIDE}"
        assert not self.step.in_old_shape(text) and self.step.migrate(text) == text
        assert not self.step.in_old_shape("kinds: []\n") and not self.step.in_old_shape("{not yaml: [")
        assert pending_steps("document-kinds.yaml", text) == []

    def test_engine_migrate_refuses_and_writes_nothing(self, tmp_path: Path) -> None:
        declaration = tmp_path / "document-kinds.yaml"
        declaration.write_text("kinds:\n  - name: posture\n    document_schema_version: 1\n", encoding="utf-8")
        assert cli.main([str(tmp_path), "--check"]) == 1
        assert cli.main([str(tmp_path)]) == 2
        assert declaration.read_text(encoding="utf-8") == "kinds:\n  - name: posture\n    document_schema_version: 1\n"


class TestSourcesNameNoSubject:
    step = STEP_BY_SLUG["sources-name-no-subject"]

    @staticmethod
    def source(version: int, *fields: str) -> str:
        subjects = "".join(
            f'{field}:\n  - {{document_kind: decision, document_uuid: 00000000-0000-4000-8000-00000000000{n}, document_title: "D"}}\n'
            for n, field in enumerate(fields, 2)
        )
        return (
            f'---\nsource_uuid: 00000000-0000-7000-8000-000000000001\nsource_slug: s\ntitle: "S"\ndocument_schema_version: {version}\n'
            f'source_form: statement\nsource: "a statement"\n{subjects}---\n\n# S\n\nbears_on_changes: as received.\n'
        )

    @pytest.mark.parametrize(
        "fields",
        [("bears_on_decisions",), ("bears_on_changes",), ("bears_on_backlog_items",), ("bears_on_changes", "bears_on_decisions"), ()],
        ids=["decisions", "changes", "backlog-items", "two", "none"],
    )
    def test_each_subject_field_is_removed_and_the_source_rises_to_two(self, fields: tuple[str, ...]) -> None:
        assert self.step.in_old_shape(self.source(1, *fields))
        assert self.step.migrate(self.source(1, *fields)) == self.source(2)

    def test_a_source_at_another_version_and_a_document_of_another_kind_are_left_alone(self) -> None:
        for text in (
            self.source(2, "bears_on_decisions"),
            self.source(1, "bears_on_decisions").replace("source_uuid", "fact_uuid"),
        ):
            assert not self.step.in_old_shape(text) and self.step.migrate(text) == text

    def test_a_template_is_left_alone(self) -> None:
        assert pending_steps("templates/documents/source.template.md", self.source(1, "bears_on_decisions")) == []
        assert pending_steps("sources/2027/01/01/s.md", self.source(1, "bears_on_decisions")) == [
            "sources-name-no-subject",
            SOURCES_MARKED_STEP_SLUG,
        ]


class TestSourcesNameWhereTheyWereObtainedFrom:
    step = STEP_BY_SLUG["sources-name-where-they-were-obtained-from"]

    @staticmethod
    def source(version: int, *where_keys: str) -> str:
        where = "".join(f'{key}: "a statement"\n' for key in where_keys)
        return (
            f'---\nsource_uuid: 00000000-0000-7000-8000-000000000001\nsource_slug: s\ntitle: "S"\ndocument_schema_version: {version}\n'
            f"scope: {{scope_kind: repository-wide}}\nrepository: engine\nsource_form: statement\n{where}"
            "---\n\n# S\n\nsource: as received.\n"
        )

    def test_the_field_is_renamed_where_it_stands_and_the_source_rises_to_four(self) -> None:
        assert self.step.in_old_shape(self.source(3, "source"))
        assert self.step.migrate(self.source(3, "source")) == self.source(4, "obtained_from")

    def test_a_source_without_the_field_only_rises(self) -> None:
        assert self.step.migrate(self.source(3)) == self.source(4)

    def test_a_source_holding_both_names_is_refused(self) -> None:
        with pytest.raises(MalformedDocument, match="both source and obtained_from"):
            self.step.migrate(self.source(3, "source", "obtained_from"))

    def test_a_source_at_another_version_and_a_document_of_another_kind_are_left_alone(self) -> None:
        for text in (self.source(2, "source"), self.source(4, "source"), self.source(3, "source").replace("source_uuid", "fact_uuid")):
            assert not self.step.in_old_shape(text) and self.step.migrate(text) == text

    def test_a_template_is_left_alone(self) -> None:
        assert pending_steps("templates/documents/source.template.md", self.source(3, "source")) == []
        assert pending_steps("sources/2027/01/01/s.md", self.source(3, "source")) == ["sources-name-where-they-were-obtained-from"]


class TestFactsCiteOnlySources:
    step = STEP_BY_SLUG["facts-cite-only-sources"]

    @staticmethod
    def fact(version: int, *cited_kinds: str) -> str:
        cited = "".join(
            f'  - {{document_kind: {kind}, document_uuid: 00000000-0000-4000-8000-00000000000{n}, document_title: "C"}}\n'
            for n, kind in enumerate(cited_kinds, 2)
        )
        return (
            f'---\nfact_uuid: 00000000-0000-4000-8000-000000000001\nfact_slug: f\ntitle: "F"\ndocument_schema_version: {version}\n'
            f"cited_sources:\n{cited}---\n\n# F\n"
        )

    def test_a_fact_citing_only_sources_rises_to_five(self) -> None:
        assert self.step.in_old_shape(self.fact(4, "source", "source"))
        assert self.step.migrate(self.fact(4, "source", "source")) == self.fact(5, "source", "source")

    def test_a_fact_citing_another_kind_is_refused_naming_each_document(self) -> None:
        text = self.fact(4, "source", "decision", "guideline")
        not_sources = "00000000-0000-4000-8000-000000000003, 00000000-0000-4000-8000-000000000004"
        with pytest.raises(MalformedDocument, match=f"names {not_sources}, which are not sources"):
            self.step.migrate(text)
        assert pending_steps("facts/f.md", text) == ["facts-cite-only-sources"]

    def test_a_fact_at_another_version_and_a_document_of_another_kind_are_left_alone(self) -> None:
        for text in (self.fact(5, "decision"), self.fact(3, "decision"), self.fact(4, "source").replace("fact_uuid", "source_uuid")):
            assert not self.step.in_old_shape(text) and self.step.migrate(text) == text

    def test_an_unreadable_header_is_left_alone(self) -> None:
        text = self.fact(4, "source").replace('title: "F"', "title: [unclosed")
        assert not self.step.in_old_shape(text)
