"""Records follow an updated template in the same run, where the repository chooses it (`.engine-migrate.yaml`)."""

from pathlib import Path

import pytest

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.kernel_data import RECORD_TEMPLATES, read_template
from convergence_engine_kernel.migrations import cli
from convergence_engine_kernel.migrations.record_updates import TemplateChanges, record_work, template_changes
from convergence_engine_kernel.migrations.settings import (
    IN_THE_SAME_RUN,
    JUST_IN_TIME,
    MIGRATE_CONFIG_FILE,
    migrate_settings_from,
    read_migrate_settings,
)

BACKLOG_TEMPLATE = "backlog.template.md"
COPY = f"{RECORD_TEMPLATES}/{BACKLOG_TEMPLATE}"
DECISION_COPY = f"{RECORD_TEMPLATES}/decision.template.md"

RECORD = """---
backlog_item_uuid: 00000000-0000-4000-8000-000000000001
backlog_item_slug: an-item
title: "An item"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-16
discovered_by: "A test"
trigger: "on-request"
concerns: [efficiency]
related_records: []
---

# An item

## What

W.

## Why It Matters

Y.

## Context to Resume

C.
"""


def older_copy(kernel_text: str) -> str:
    """The kernel's backlog template as an engine copied it before the kernel added `Intended Shape` and `related_paths`."""
    lines = [line for line in kernel_text.splitlines(keepends=True) if not line.startswith("# related_paths:")]
    text = "".join(lines)
    return text[: text.index("## Intended Shape")].rstrip() + "\n"


def write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def same_run(root: Path) -> None:
    write(root, MIGRATE_CONFIG_FILE, f"existing_records_follow_templates: {IN_THE_SAME_RUN}\n")


class TestSettings:
    def test_the_default_is_just_in_time(self, tmp_path: Path) -> None:
        assert read_migrate_settings(tmp_path).existing_records_follow_templates == JUST_IN_TIME
        assert migrate_settings_from(None).existing_records_follow_templates == JUST_IN_TIME
        assert migrate_settings_from({}).existing_records_follow_templates == JUST_IN_TIME

    def test_a_repository_chooses_the_same_run(self, tmp_path: Path) -> None:
        same_run(tmp_path)
        assert read_migrate_settings(tmp_path).records_follow_in_the_same_run

    @pytest.mark.parametrize(
        ("raw", "message"),
        [
            ({"existing_records_follow_templates": "always"}, "not 'always'"),
            ({"existing_records_follow_templates": True}, "not True"),
            ({"unknown": 1}, "holding only"),
            (["in-the-same-run"], "holding only"),
        ],
    )
    def test_an_unknown_key_or_value_is_refused(self, raw: object, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            migrate_settings_from(raw)


class TestTemplateChanges:
    def test_added_sections_and_fields_are_found(self) -> None:
        kernel = read_template(BACKLOG_TEMPLATE)
        changes = template_changes(older_copy(kernel), kernel)
        assert changes == TemplateChanges(sections_added=("Intended Shape",), fields_added=("related_paths",))

    def test_removed_sections_and_fields_are_found(self) -> None:
        kernel = read_template(BACKLOG_TEMPLATE)
        changes = template_changes(kernel, older_copy(kernel))
        assert changes == TemplateChanges(sections_removed=("Intended Shape",), fields_removed=("related_paths",))

    def test_an_identical_copy_has_no_changes(self) -> None:
        kernel = read_template(BACKLOG_TEMPLATE)
        assert not template_changes(kernel, kernel).any


class TestRecordWork:
    CHANGES = TemplateChanges(("Intended Shape",), ("Context to Resume",), ("related_paths",), ("trigger",))

    def test_each_change_the_record_lacks_or_holds_is_listed(self) -> None:
        assert record_work(RECORD, self.CHANGES) == [
            "add § Intended Shape where it applies: the template now has it",
            "§ Context to Resume is no longer in the template: move what it holds where the template now puts it",
            "set `related_paths` where it applies: the template now offers it",
            "`trigger` is no longer in the template: move what it holds where the template now puts it",
        ]

    def test_a_record_already_up_to_date_needs_nothing(self) -> None:
        current = RECORD.replace("related_records: []", "related_records: []\nrelated_paths: [a.md]") + "\n## Intended Shape\n\nS.\n"
        changes = TemplateChanges(sections_added=("Intended Shape",), fields_added=("related_paths",))
        assert record_work(current, changes) == []


class TestEngineMigrate:
    def test_in_the_same_run_lists_each_records_work_and_exits_3(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        same_run(tmp_path)
        write(tmp_path, COPY, older_copy(read_template(BACKLOG_TEMPLATE)))
        write(tmp_path, "backlog/an-item.md", RECORD)

        assert cli.main([str(tmp_path)]) == cli.WORK_OWED

        out = capsys.readouterr().out
        assert "work\tbacklog/an-item.md\tadd § Intended Shape where it applies: the template now has it" in out
        assert "work\tbacklog/an-item.md\tset `related_paths` where it applies: the template now offers it" in out
        assert "1 file(s) migrated" in out  # the guidance refresh still ran

    def test_check_lists_the_same_work_and_changes_nothing(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        same_run(tmp_path)
        copy = write(tmp_path, COPY, older_copy(read_template(BACKLOG_TEMPLATE)))
        before = copy.read_text(encoding="utf-8")
        write(tmp_path, "backlog/an-item.md", RECORD)

        assert cli.main([str(tmp_path), "--check"]) == 1

        assert "work\tbacklog/an-item.md\tadd § Intended Shape" in capsys.readouterr().out
        assert copy.read_text(encoding="utf-8") == before

    def test_just_in_time_lists_nothing(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        write(tmp_path, COPY, older_copy(read_template(BACKLOG_TEMPLATE)))
        write(tmp_path, "backlog/an-item.md", RECORD)

        assert cli.main([str(tmp_path)]) == 0

        assert "work\t" not in capsys.readouterr().out

    def test_a_sealed_record_is_never_listed(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        same_run(tmp_path)
        kernel = read_template("decision.template.md")
        write(tmp_path, DECISION_COPY, kernel.replace("## Consequences", "## Former Section\n\n{x}\n\n## Consequences"))
        write(tmp_path, "decisions/2026/12/2026-12-16-a-decision.md", "---\ndecision_uuid: x\n---\n\n# A\n\n## Former Section\n\nx\n")

        cli.main([str(tmp_path)])

        assert "work\t" not in capsys.readouterr().out

    def test_an_unreadable_setting_stops_the_run(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        write(tmp_path, MIGRATE_CONFIG_FILE, "existing_records_follow_templates: sometimes\n")

        assert cli.main([str(tmp_path)]) == 2

        assert "not 'sometimes'" in capsys.readouterr().err
