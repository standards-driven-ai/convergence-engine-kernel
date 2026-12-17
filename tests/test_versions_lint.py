"""What engine-lint checks for versions and shapes: read points, union tables, older shapes; and the two repair commands."""

import datetime
import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.declarations import check_declaration
from convergence_engine_kernel.lint.checks import RecordReference, RecordSummary, Vocabularies, check_record
from convergence_engine_kernel.lint.config import config_from_mapping
from convergence_engine_kernel.lint.read_point_checks import VersionLookup, check_read_points
from convergence_engine_kernel.lint.table_checks import order_key, sorted_table_text, table_order_problems
from convergence_engine_kernel.migrations.cli import main as migrate_main
from convergence_engine_kernel.migrations.steps import STEPS, MigrationStep, migrated, pending_steps
from convergence_engine_kernel.record_kinds import LocatedRecord, kernel_kinds, kinds_from_declaration, referenceable_uuid_versions
from convergence_engine_kernel.records.cli import main as record_main
from convergence_engine_kernel.records.create import ChangeLinks, create_backlog_item, create_change
from convergence_engine_kernel.versions.change_records import change_record_folder
from tests.conftest import check_ids, lint
from tests.test_declarations import with_field
from tests.versions_repository import change_uuid, standing_uuid

FIXTURES = Path(__file__).parent / "fixtures" / "migrations"
LINE_COMMIT, BRANCH_COMMIT = "a" * 40, "b" * 40
CITED, ELSEWHERE = standing_uuid(1), standing_uuid(2)


def git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True)
    return completed.stdout.strip()


def committed(root: Path) -> None:
    git(root, "init", "-q", "-b", "main")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "Start")


def summary(references: tuple[RecordReference, ...], read_at_commit: str | None = None) -> RecordSummary:
    return RecordSummary(
        path="results/r.md", kind_name="decision", cited_as="decision", slug="r", record_uuid=standing_uuid(9),
        references=references, read_at_commit=read_at_commit,
    )  # fmt: skip


def reference(
    record_uuid: str = CITED, read_at: str | None = None, version: str | None = None, workspace: str | None = None
) -> RecordReference:
    return RecordReference("cites_decisions", "decision", record_uuid, "Cited", None, None, workspace, read_at, version)


def tag(change: str, length: int = 6) -> str:
    return change.replace("-", "")[-length:]


def read_point_findings(
    record: RecordSummary, open_changes: frozenset[str] = frozenset(), merged: dict[str, int] | None = None, newest: int = 3
) -> list[str]:
    lookup = VersionLookup(
        current_number=lambda _: newest,
        merged_changes=lambda record_uuid: (merged or {}) if record_uuid == CITED else {},
        open_changes=lambda record_uuid: open_changes if record_uuid == CITED else frozenset(),
    )
    return check_ids(check_read_points([record], frozenset({CITED}), lambda commit: commit == LINE_COMMIT, lookup))


class TestReadPoints:
    def test_a_merged_commit_on_the_result_or_the_citation_passes(self) -> None:
        assert read_point_findings(summary((reference(),), read_at_commit=LINE_COMMIT)) == []
        assert read_point_findings(summary((reference(read_at=LINE_COMMIT),), read_at_commit=None)) == []

    def test_a_branch_commit_is_refused_on_the_result_and_on_a_citation(self) -> None:
        assert read_point_findings(summary((reference(),), read_at_commit=BRANCH_COMMIT)) == ["READ_AT_COMMIT", "READ_AT_COMMIT"]
        assert read_point_findings(summary((reference(read_at=BRANCH_COMMIT),), read_at_commit=LINE_COMMIT)) == ["READ_AT_COMMIT"]

    def test_a_citations_own_commit_wins_over_the_results(self) -> None:
        assert read_point_findings(summary((reference(read_at=LINE_COMMIT),), read_at_commit=None)) == []

    def test_a_merged_version_passes_up_to_the_newest_and_no_further(self) -> None:
        for number in (1, 2, 3):
            assert read_point_findings(summary((reference(version=f"v{number}"),)), newest=3) == []
        assert read_point_findings(summary((reference(version="v4"),)), newest=3) == ["CITATION_VERSION"]

    def test_a_pending_version_is_reported_while_its_change_is_open_or_once_merged(self) -> None:
        change = change_uuid(1)
        pending = summary((reference(version=f"v3+{tag(change)}"),))
        assert read_point_findings(pending, open_changes=frozenset({change})) == ["CITATION_PENDING"]
        assert read_point_findings(pending, merged={change: 4}) == ["CITATION_PENDING"]

    def test_a_pending_version_whose_change_is_nowhere_is_unresolved(self) -> None:
        pending = summary((reference(version=f"v3+{tag(change_uuid(1))}"),))
        assert read_point_findings(pending) == ["CITATION_UNRESOLVED"]
        assert read_point_findings(pending, open_changes=frozenset({change_uuid(2)})) == ["CITATION_UNRESOLVED"]

    def test_the_base_is_a_hint_only_and_the_tag_resolves(self) -> None:
        change = change_uuid(1)
        assert read_point_findings(summary((reference(version=f"v1+{tag(change)}"),)), merged={change: 4}) == ["CITATION_PENDING"]

    def test_a_tag_naming_two_changes_is_refused_until_lengthened(self) -> None:
        first, second = change_uuid(0x1000001), change_uuid(0x2000001)  # the same last six digits
        assert tag(first) == tag(second)
        both = frozenset({first, second})
        assert read_point_findings(summary((reference(version=f"v3+{tag(first)}"),)), open_changes=both) == ["CITATION_VERSION"]
        assert read_point_findings(summary((reference(version=f"v3+{tag(first, 7)}"),)), open_changes=both) == ["CITATION_PENDING"]
        assert read_point_findings(
            summary((reference(version=f"v3+{tag(first)}"),)), open_changes=frozenset({first}), merged={second: 2}
        ) == ["CITATION_VERSION"]

    def test_a_record_held_elsewhere_is_left_to_its_repository(self) -> None:
        assert read_point_findings(summary((reference(record_uuid=ELSEWHERE, read_at=BRANCH_COMMIT),))) == []
        assert read_point_findings(summary((reference(read_at=BRANCH_COMMIT, workspace=standing_uuid(5)),))) == []


def _backlog_item_citing_the_registry(root: Path, extra: str) -> Path:
    registry_uuid = (root / "decisions" / "registry.md").read_text().split("registry_uuid: ")[1].split("\n")[0]
    path = create_backlog_item(
        root,
        "cites-the-registry",
        "Cites the registry",
        "on-request",
        ["gap"],
        ["vocabulary"],
        "a test",
        [registry_uuid],
        datetime.date(2026, 12, 8),
    )
    text = path.read_text()
    path.write_text(text.replace('record_title: "Decision Registry"}', f'record_title: "Decision Registry"{extra}}}', 1))
    return path


class TestReadPointsInARepository:
    def test_a_commit_on_main_passes_and_a_branch_commit_is_refused(self, engine_repository: Path) -> None:
        committed(engine_repository)
        merged = git(engine_repository, "rev-parse", "HEAD")
        path = _backlog_item_citing_the_registry(engine_repository, f", read_at_commit: {merged}")
        assert lint(engine_repository) == []
        git(engine_repository, "checkout", "-q", "-b", "work")
        git(
            engine_repository,
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "Branch",
        )
        branch = git(engine_repository, "rev-parse", "HEAD")
        path.write_text(path.read_text().replace(merged, branch))
        assert check_ids(lint(engine_repository)) == ["READ_AT_COMMIT"]

    def test_a_pending_version_of_a_change_in_the_tree_is_reported_as_pending(self, engine_repository: Path) -> None:
        change = change_uuid(3)
        _backlog_item_citing_the_registry(engine_repository, f", version: v1+{tag(change)}")
        registry_uuid = (engine_repository / "decisions" / "registry.md").read_text().split("registry_uuid: ")[1].split("\n")[0]
        path = create_change(
            engine_repository,
            "alter-the-registry",
            "Alter the registry",
            ["vocabulary"],
            ChangeLinks(covers_records=((registry_uuid, "altered"),)),
            lambda: change,
        )
        assert path.parent == engine_repository / change_record_folder(change)
        committed(engine_repository)
        assert check_ids(lint(engine_repository)) == ["CITATION_PENDING", "CHANGE_UNSIGNED"]  # the Change itself is a draft

    def test_without_history_the_check_is_reported_as_not_run(self, engine_repository: Path) -> None:
        _backlog_item_citing_the_registry(engine_repository, f", read_at_commit: {LINE_COMMIT}")
        findings = lint(engine_repository)
        assert check_ids(findings) == ["READ_AT_UNCHECKED"]
        kinds = kernel_kinds()
        assert config_from_mapping({}, kinds).severities["READ_AT_UNCHECKED"] == "warning"

    def test_a_short_hash_or_two_read_points_is_a_malformed_reference(self, engine_repository: Path) -> None:
        _backlog_item_citing_the_registry(engine_repository, ", read_at_commit: abc1234")
        assert "REFERENCE_OBJECT" in check_ids(lint(engine_repository))


TABLE = """# Decisions

| Decision | Title |
| --- | --- |
| `decision:2026-11-25-b` | B |
| `decision:2026-11-25-a` | A |
| `decision:2026-11-26-c` | C |
"""


class TestUnionTables:
    def test_rows_of_one_date_keep_their_order_and_dates_rise(self) -> None:
        assert table_order_problems(TABLE) == []
        assert order_key("| `decision:2026-11-25-b` | B |") == "2026-11-25"
        assert order_key("| `guideline:writing` | W |") == "`guideline:writing`"

    def test_a_row_out_of_order_and_a_key_twice_are_found(self) -> None:
        swapped = TABLE.replace("| `decision:2026-11-26-c` | C |\n", "").replace(
            "| --- | --- |\n", "| --- | --- |\n| `decision:2026-11-26-c` | C |\n"
        )
        assert len(table_order_problems(swapped)) == 1
        doubled = TABLE + "| `decision:2026-11-26-c` | C, edited |\n"
        assert any("more than once" in problem for problem in table_order_problems(doubled))

    def test_the_resort_orders_rows_and_drops_word_for_word_duplicates(self) -> None:
        merged = TABLE.replace("| --- | --- |\n", "| --- | --- |\n| `decision:2026-11-26-c` | C |\n")
        assert sorted_table_text(merged) == TABLE
        assert sorted_table_text(TABLE) == TABLE
        assert sorted_table_text("no table\n") == "no table\n"

    def test_lint_checks_only_tables_merged_by_union(self, engine_repository: Path) -> None:
        registry = engine_repository / "decisions" / "registry.md"
        text = registry.read_text()
        registry.write_text(text + "| `decision:2026-11-26-c` | C |\n| `decision:2026-11-25-a` | A |\n")
        committed(engine_repository)
        assert "TABLE_ORDER" in check_ids(lint(engine_repository))
        (engine_repository / ".gitattributes").write_text("")
        assert "TABLE_ORDER" not in check_ids(lint(engine_repository))

    def test_sort_tables_repairs_the_order(self, engine_repository: Path) -> None:
        registry = engine_repository / "decisions" / "registry.md"
        registry.write_text(registry.read_text() + "| `decision:2026-11-26-c` | C |\n| `decision:2026-11-25-a` | A |\n")
        committed(engine_repository)
        assert record_main(["sort-tables", "--root", str(engine_repository)]) == 0
        assert table_order_problems(registry.read_text()) == []


class TestMigrations:
    @pytest.mark.parametrize("step", STEPS, ids=lambda step: step.step_slug)
    def test_each_step_turns_its_before_fixture_into_its_after_fixture(self, step: MigrationStep) -> None:
        folder = FIXTURES / step.step_slug
        extension = "yaml" if (folder / "before.yaml").is_file() else "txt"  # a step reading every record keeps .txt fixtures
        before, after = (folder / f"before.{extension}").read_text(), (folder / f"after.{extension}").read_text()
        name = step.file_names[0] if step.file_names else f"record{step.file_suffixes[0]}"
        assert step.migrate(before) == after and not step.in_old_shape(after)
        assert step.step_slug in pending_steps(name, before) and step.step_slug not in pending_steps(name, after)
        once = migrated(name, before)  # a later step may carry the file further, and the chain settles in one run
        assert migrated(name, once) == once and pending_steps(name, once) == []

    def test_a_file_no_step_reads_is_left_alone(self) -> None:
        assert migrated("other.yaml", "declaration_version: 1\n") == "declaration_version: 1\n"

    def test_lint_reports_a_file_in_an_older_shape_naming_the_command(self, engine_repository: Path) -> None:
        (engine_repository / "record-kinds.yaml").write_text("declaration_version: 1\nkinds: []\n")
        findings = [finding for finding in lint(engine_repository) if finding.check_id == "SHAPE_CURRENT"]
        assert len(findings) == 1 and "engine-migrate" in findings[0].message

    def test_the_command_checks_migrates_and_changes_nothing_the_second_time(self, tmp_path: Path) -> None:
        before = (FIXTURES / "record-kinds-without-declaration-version" / "before.yaml").read_text()
        (tmp_path / "record-kinds.yaml").write_text(before)
        assert migrate_main([str(tmp_path), "--check"]) == 1
        assert migrate_main([str(tmp_path)]) == 0
        assert migrate_main([str(tmp_path), "--check"]) == 0
        once = (tmp_path / "record-kinds.yaml").read_text()
        assert migrate_main([str(tmp_path)]) == 0
        assert (tmp_path / "record-kinds.yaml").read_text() == once

    def test_the_declaration_reader_refuses_an_unknown_key_naming_the_command(self) -> None:
        [problem] = check_declaration({"declaration_version": 1, "kinds": []})
        assert "engine-migrate" in problem.message


class TestCommitFieldType:
    def _findings(self, value: str) -> list[str]:
        kinds = kinds_from_declaration({"kinds": [with_field("read_at_commit", {"type": "commit"})]}, "x")
        header = f'ruling_uuid: {standing_uuid(3)}\nruling_slug: 2026-12-08-r\ntitle: "R"\nrecord_schema_version: 1\nruled_on: 2026-12-08\nread_at_commit: {value}\n'  # noqa: E501
        text = f"---\n{header}---\n\n# R\n\n## Ruling\n"
        located = LocatedRecord(kind=kinds["ruling"], expected_slug="2026-12-08-r")
        return check_ids(
            check_record("rulings/2026-12-08-r.md", located, text, Vocabularies({}), referenceable_uuid_versions(kinds)).findings
        )

    def test_a_declared_commit_field_takes_a_full_hash(self) -> None:
        assert self._findings(LINE_COMMIT) == []

    def test_a_short_or_uppercase_hash_is_refused(self) -> None:
        assert self._findings("abc1234") == ["FIELD_VALUE"]
        assert self._findings("A" * 40) == ["FIELD_VALUE"]
