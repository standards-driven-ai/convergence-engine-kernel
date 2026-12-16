"""engine-migrate re-copies the kernel's template guidance into a repository's copied record templates.

The scaffold copies the kernel's record templates into an engine's `templates/records/`. A pin move ran the migration
steps over those copies, which raised their `record_schema_version` line but left their `#` guidance lines as they were
copied, so the copies drifted from the kernel's: a reader of an engine's template saw stale guidance.
"""

from pathlib import Path

import pytest

from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.kernel_data import RECORD_TEMPLATES, kernel_data_root, read_template
from convergence_engine_kernel.lint.runner import RepositoryFiles, _check_shapes_current
from convergence_engine_kernel.migrations import cli
from convergence_engine_kernel.migrations.template_guidance import (
    copied_template_paths,
    guidance_lines,
    with_kernel_guidance,
)

DECISION_TEMPLATE = "decision.template.md"
COPY = f"{RECORD_TEMPLATES}/{DECISION_TEMPLATE}"


def stale(template_text: str) -> str:
    """The template as an engine copied it before the kernel changed its guidance: one line gone, one reworded."""
    lines = template_text.splitlines(keepends=True)
    guidance = [index for index, line in enumerate(lines) if line.startswith("# ")]
    lines[guidance[0]] = "# an older wording of the first guidance line\n"
    del lines[guidance[-1]]
    return "".join(lines)


def write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def all_kernel_templates() -> list[str]:
    return sorted(path.name for path in (kernel_data_root() / RECORD_TEMPLATES).glob("*.template.md"))


class TestEngineMigrateRefreshesGuidance:
    def test_a_copied_templates_guidance_is_brought_to_the_kernels(self, tmp_path: Path) -> None:
        kernel = read_template(DECISION_TEMPLATE)
        path = write(tmp_path, COPY, stale(kernel))

        assert cli.main([str(tmp_path)]) == 0

        assert guidance_lines(path.read_text(encoding="utf-8")) == guidance_lines(kernel)

    def test_check_reports_a_stale_copy_and_changes_nothing(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        text = stale(read_template(DECISION_TEMPLATE))
        path = write(tmp_path, COPY, text)

        assert cli.main([str(tmp_path), "--check"]) == 1

        assert path.read_text(encoding="utf-8") == text
        assert COPY in capsys.readouterr().out

    def test_check_passes_once_migrated_and_a_second_run_changes_nothing(self, tmp_path: Path) -> None:
        path = write(tmp_path, COPY, stale(read_template(DECISION_TEMPLATE)))
        cli.main([str(tmp_path)])
        migrated = path.read_text(encoding="utf-8")

        assert cli.main([str(tmp_path), "--check"]) == 0
        cli.main([str(tmp_path)])
        assert path.read_text(encoding="utf-8") == migrated

    def test_an_up_to_date_copy_passes_check_and_is_left_as_it_is(self, tmp_path: Path) -> None:
        kernel = read_template(DECISION_TEMPLATE)
        path = write(tmp_path, COPY, kernel)

        assert cli.main([str(tmp_path), "--check"]) == 0
        cli.main([str(tmp_path)])
        assert path.read_text(encoding="utf-8") == kernel


class TestWithKernelGuidance:
    def test_only_guidance_lines_change_the_rest_of_the_copy_stays(self) -> None:
        kernel = read_template(DECISION_TEMPLATE)
        copy = stale(kernel).replace("scope: repository\n", "scope: repository\nengine_own_field: kept\n")
        copy = copy.replace("## Decision\n", "## Decision\n\n# not guidance: a body heading stays\n")

        refreshed = with_kernel_guidance(copy, kernel)

        assert guidance_lines(refreshed) == guidance_lines(kernel)
        assert "engine_own_field: kept\n" in refreshed
        assert "# not guidance: a body heading stays\n" in refreshed
        assert split_front_matter(refreshed).body == split_front_matter(copy).body

    def test_the_copys_own_version_line_is_kept(self) -> None:
        kernel = read_template(DECISION_TEMPLATE)
        copy = stale(kernel).replace("record_schema_version: 1\n", "record_schema_version: 7\n")

        assert "record_schema_version: 7\n" in with_kernel_guidance(copy, kernel)

    def test_a_copy_without_front_matter_is_left_as_it_is(self) -> None:
        assert with_kernel_guidance("# Just a heading\n", read_template(DECISION_TEMPLATE)) == "# Just a heading\n"

    @pytest.mark.parametrize("template_name", all_kernel_templates())
    def test_every_kernel_templates_guidance_is_the_tail_of_its_front_matter(self, template_name: str) -> None:
        """The refresh puts the kernel's guidance at the end of the copy's front matter, so it must sit there in the kernel."""
        front_matter = split_front_matter(read_template(template_name)).front_matter_text
        if front_matter is None:
            return
        lines = front_matter.splitlines()
        guidance = [index for index, line in enumerate(lines) if line.startswith("#")]
        assert guidance == list(range(len(lines) - len(guidance), len(lines)))


class TestWhichFilesAreCopies:
    def test_only_kernel_template_names_under_the_root_templates_folder(self) -> None:
        paths = [
            COPY,
            f"{RECORD_TEMPLATES}/engine-own-kind.template.md",
            f"standard-modules/m/{RECORD_TEMPLATES}/{DECISION_TEMPLATE}",
            "decisions/2026/12/2026-12-15-a-ruling.md",
        ]

        assert copied_template_paths(paths, frozenset(all_kernel_templates())) == [COPY]


class TestLintReportsAStaleCopy:
    def test_shape_current_names_the_stale_copy(self, tmp_path: Path) -> None:
        write(tmp_path, COPY, stale(read_template(DECISION_TEMPLATE)))

        findings = _check_shapes_current(RepositoryFiles(tmp_path, frozenset({COPY})))

        assert [(finding.check_id, finding.path) for finding in findings] == [("SHAPE_CURRENT", COPY)]
        assert "template-guidance-refresh" in findings[0].message

    def test_a_current_copy_gives_no_finding(self, tmp_path: Path) -> None:
        write(tmp_path, COPY, read_template(DECISION_TEMPLATE))

        assert _check_shapes_current(RepositoryFiles(tmp_path, frozenset({COPY}))) == []
