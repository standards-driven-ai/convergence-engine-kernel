"""A source's privacy marking and the rule that no model-run check reads a workspace source (artifact-types/registry.md
§ Source; decision:2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-a-model-run-check-reads-a-workspace-source-only-
where-its-model-is-cleared).

A workspace source is a source in a workspace, or one marked `repository: workspace` or `group` wherever it sits. The review
battery holds it apart from the files it reviews: out of the diff and every closed question, listed by path, and still
scanned for forbidden strings. Lint refuses a source marked for a workspace outside one.
"""

import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from convergence_engine_kernel.context_retrieval import cli as context_cli
from convergence_engine_kernel.context_retrieval.withholding import MODEL_RUN_CHECK_OPTION, WithheldSource, refusal
from convergence_engine_kernel.declarations import REPOSITORIES
from convergence_engine_kernel.documents import cli as document_cli
from convergence_engine_kernel.documents.create import create_source
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.migrations.steps import (
    SOURCES_MARKED_STEP_SLUG,
    STEPS,
    migrated,
    pending_steps,
    sources_carry_a_repository_marking,
)
from convergence_engine_kernel.review.battery import disclosure_gate, load_change_set, read_review_config, reviewed_diff
from convergence_engine_kernel.review.config import ForbiddenString
from convergence_engine_kernel.review.context import diff_command, review_context
from convergence_engine_kernel.review.forbidden import forbidden_string_matches
from convergence_engine_kernel.review.selection import Selection
from convergence_engine_kernel.source_privacy import is_workspace_source, received_lines
from tests.conftest import check_ids, fixed_uuid, lint

SOURCE_UUID = "01a2d000-0000-7000-8000-0000000000a1"
WHERE = "a member's statement, 2027-01-02T10:00:00Z"
IDENTITY = ("-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false")
WORKSPACE_LINT = "workspace_identity_file: workspace.yaml\n"


def source_text(marking: str | None, received: str = "Received.\n", version: int = 4) -> str:
    repository = f"repository: {marking}\n" if marking is not None else ""
    where_key = "obtained_from" if version >= 4 else "source"
    return (
        f'---\nsource_uuid: {SOURCE_UUID}\nsource_slug: a-reading\ntitle: "A Reading"\ndocument_schema_version: {version}\n'
        f'scope: {{scope_kind: repository-wide}}\n{repository}source_form: statement\n{where_key}: "{WHERE}"\n'
        f"---\n\n# A Reading\n\n{received}"
    )


class TestTheMarking:
    def test_the_registry_holds_the_kernels_repository_classes(self) -> None:
        assert read_vocabulary("repository-classes") == REPOSITORIES

    @pytest.mark.parametrize("marking", ["workspace", "group"])
    def test_a_source_marked_for_a_workspace_is_withheld_wherever_it_sits(self, marking: str) -> None:
        assert is_workspace_source(source_text(marking), in_workspace=False)
        assert is_workspace_source(source_text(marking), in_workspace=True)

    def test_a_source_marked_engine_is_read_outside_a_workspace_and_withheld_in_one(self) -> None:
        assert not is_workspace_source(source_text("engine"), in_workspace=False)
        assert is_workspace_source(source_text("engine"), in_workspace=True)

    def test_another_document_is_never_a_workspace_source(self) -> None:
        decision = "---\ndecision_uuid: x\nrepository: workspace\n---\n\n# A\n"
        assert not is_workspace_source(decision, in_workspace=True)
        assert not is_workspace_source("no header\nsource_uuid: x\n", in_workspace=True)
        assert not is_workspace_source(None, in_workspace=True)

    def test_a_source_header_that_cannot_be_read_is_withheld(self) -> None:
        assert is_workspace_source(f"---\nsource_uuid: {SOURCE_UUID}\nrepository: [engine\n---\n\nReceived.\n", in_workspace=False)


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *IDENTITY, *arguments], check=True, capture_output=True, text=True).stdout


def write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


OFFICIAL_PATH = "sources/2027/01/02/official-reading.md"
PRIVATE_PATH = "sources/2027/01/02/private-reading.md"
NOTE_PATH = "notes.md"
SECRET = "Secretword"


@pytest.fixture
def official(tmp_path: Path) -> Path:
    """An official repository (a lint configuration naming no workspace identity) with one change adding two sources."""
    write(tmp_path, ".engine-lint.yaml", "governed_dirs: []\n")
    write(tmp_path, NOTE_PATH, "Start.\n")
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "start")
    git(tmp_path, "checkout", "-q", "-b", "change")
    write(tmp_path, OFFICIAL_PATH, source_text("engine", "An official page said so.\n"))
    write(tmp_path, PRIVATE_PATH, source_text("workspace", f"{SECRET} said so.\n"))
    write(tmp_path, NOTE_PATH, "Start.\nMore.\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "change")
    return tmp_path


class TestTheReviewBattery:
    def test_a_workspace_source_is_held_apart_from_the_files_reviewed(self, official: Path) -> None:
        change_set = load_change_set(official, "main", "HEAD", ())
        assert sorted(change_set.paths) == [NOTE_PATH, OFFICIAL_PATH]
        assert [changed.path for changed in change_set.workspace_sources] == [PRIVATE_PATH]
        assert PRIVATE_PATH not in change_set.selecting_paths

    def test_the_diff_leaves_it_out(self, official: Path) -> None:
        change_set = load_change_set(official, "main", "HEAD", ())
        assert f":(exclude){PRIVATE_PATH}" in diff_command(change_set)
        diff = reviewed_diff(official, change_set)
        assert OFFICIAL_PATH in diff and PRIVATE_PATH not in diff and SECRET not in diff

    def test_the_review_context_lists_it_by_path_and_never_its_text(self, official: Path) -> None:
        change_set = load_change_set(official, "main", "HEAD", ())
        text = review_context(change_set, {}, Selection({}, (), ()), [], 0, [])
        assert "## Workspace Sources" in text and f"- `{PRIVATE_PATH}`" in text and "never open" in text
        assert SECRET not in text

    def test_the_forbidden_strings_still_scan_it(self, official: Path) -> None:
        change_set = load_change_set(official, "main", "HEAD", ())
        matches = forbidden_string_matches(change_set, (ForbiddenString(SECRET.lower(), (), True),))
        assert [(match.string_number, match.path) for match in matches] == [(1, PRIVATE_PATH)]

    def test_in_a_workspace_every_source_is_withheld(self, official: Path) -> None:
        write(official, ".engine-lint.yaml", WORKSPACE_LINT)
        git(official, "commit", "-q", "-am", "a workspace")
        change_set = load_change_set(official, "main", "HEAD", ())
        assert sorted(changed.path for changed in change_set.workspace_sources) == [OFFICIAL_PATH, PRIVATE_PATH]
        assert sorted(change_set.paths) == [".engine-lint.yaml", NOTE_PATH]

    def test_a_change_cannot_unhide_its_sources_by_dropping_the_workspace(self, tmp_path: Path) -> None:
        write(tmp_path, ".engine-lint.yaml", WORKSPACE_LINT)
        git(tmp_path, "init", "-q", "-b", "main")
        git(tmp_path, "add", "-A")
        git(tmp_path, "commit", "-q", "-m", "start")
        git(tmp_path, "checkout", "-q", "-b", "change")
        write(tmp_path, ".engine-lint.yaml", "governed_dirs: []\n")
        write(tmp_path, OFFICIAL_PATH, source_text("engine"))
        git(tmp_path, "add", "-A")
        git(tmp_path, "commit", "-q", "-m", "change")
        change_set = load_change_set(tmp_path, "main", "HEAD", ())
        assert [changed.path for changed in change_set.workspace_sources] == [OFFICIAL_PATH]

    def test_a_source_whose_marking_the_change_widens_is_still_withheld(self, official: Path) -> None:
        git(official, "checkout", "-q", "main")
        write(official, PRIVATE_PATH, source_text("workspace"))
        git(official, "add", "-A")
        git(official, "commit", "-q", "-m", "a private source")
        git(official, "checkout", "-q", "-b", "widen")
        write(official, PRIVATE_PATH, source_text("engine"))
        git(official, "commit", "-q", "-am", "widen")
        change_set = load_change_set(official, "main", "HEAD", ())
        assert [changed.path for changed in change_set.workspace_sources] == [PRIVATE_PATH]


class TestTheDisclosureGate:
    def test_a_workspace_with_a_lint_configuration_is_never_framework_content(self, tmp_path: Path) -> None:
        kernel = Path(__file__).resolve().parents[1]
        config = read_review_config(kernel)
        for base_config, head_config, framework in (
            ("governed_dirs: []\n", "governed_dirs: []\n", True),
            (WORKSPACE_LINT, WORKSPACE_LINT, False),
            ("governed_dirs: []\n", WORKSPACE_LINT, False),
        ):
            root = tmp_path / str(len(list(tmp_path.iterdir())))
            root.mkdir()
            write(root, ".engine-lint.yaml", base_config)
            git(root, "init", "-q", "-b", "main")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "start")
            base = git(root, "rev-parse", "HEAD").strip()
            write(root, ".engine-lint.yaml", head_config)
            assert disclosure_gate(root, base, config).is_framework_repository is framework


class TestTheMigration:
    def test_a_source_outside_a_workspace_is_marked_engine_and_rises(self) -> None:
        step = sources_carry_a_repository_marking(is_workspace=False)
        text = step.migrate(source_text(None, version=2))
        assert "scope: {scope_kind: repository-wide}\nrepository: engine\nsource_form: statement\n" in text
        assert "document_schema_version: 3\n" in text
        assert not step.in_old_shape(text)

    def test_a_source_in_a_workspace_is_marked_workspace(self) -> None:
        text = sources_carry_a_repository_marking(is_workspace=True).migrate(source_text(None, version=2))
        assert "repository: workspace\n" in text

    def test_lints_chain_reports_it_and_writes_nothing(self) -> None:
        assert SOURCES_MARKED_STEP_SLUG in pending_steps("sources/2027/01/02/a.md", source_text(None, version=2), STEPS)
        with pytest.raises(MalformedDocument, match="engine-migrate"):
            migrated("sources/2027/01/02/a.md", source_text(None, version=2), STEPS)

    def test_a_marked_source_and_another_document_are_left_alone(self) -> None:
        step = sources_carry_a_repository_marking(is_workspace=False)
        assert not step.in_old_shape(source_text("engine"))
        assert not step.in_old_shape("---\nfact_uuid: x\ndocument_schema_version: 2\nscope: x\n---\n")

    def test_a_source_already_holding_a_marking_at_version_2_is_refused(self) -> None:
        with pytest.raises(MalformedDocument, match="already holds a repository field"):
            sources_carry_a_repository_marking(is_workspace=False).migrate(source_text("engine", version=2))


@pytest.fixture
def source_minter() -> Callable[[], str]:
    numbers = iter(range(1, 1000))
    return lambda: fixed_uuid(next(numbers), 7)


def findings_on(root: Path, path: Path) -> list[str]:
    relative = path.relative_to(root).as_posix()
    return check_ids([finding for finding in lint(root) if finding.path == relative])


class TestCreatingAndLinting:
    def a_source(self, root: Path, mint: Callable[[], str], repository: str | None = None) -> Path:
        return create_source(root, "a-reading", "A Reading", "statement", WHERE, "Received.\n", mint=mint, repository=repository)

    def test_a_source_in_an_official_repository_is_marked_engine_and_lints_clean(
        self, engine_repository: Path, source_minter: Callable[[], str]
    ) -> None:
        path = self.a_source(engine_repository, source_minter)
        assert "\nrepository: engine\n" in path.read_text(encoding="utf-8")
        assert findings_on(engine_repository, path) == []

    @pytest.mark.parametrize("marking", ["workspace", "group"])
    def test_marking_one_for_a_workspace_outside_a_workspace_is_refused(
        self, engine_repository: Path, source_minter: Callable[[], str], marking: str
    ) -> None:
        with pytest.raises(InvalidArgument, match="held only in a workspace"):
            self.a_source(engine_repository, source_minter, marking)

    def test_an_unknown_marking_is_refused(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        with pytest.raises(InvalidArgument, match="repository-classes"):
            self.a_source(engine_repository, source_minter, "somewhere")

    @pytest.mark.parametrize("marking", ["workspace", "group"])
    def test_lint_refuses_a_source_marked_for_a_workspace_outside_one(
        self, engine_repository: Path, source_minter: Callable[[], str], marking: str
    ) -> None:
        path = self.a_source(engine_repository, source_minter)
        path.write_text(path.read_text(encoding="utf-8").replace("repository: engine", f"repository: {marking}"), encoding="utf-8")
        assert findings_on(engine_repository, path) == ["KIND_REPOSITORY"]

    def test_lint_refuses_a_source_without_its_marking(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = self.a_source(engine_repository, source_minter)
        path.write_text(path.read_text(encoding="utf-8").replace("repository: engine\n", ""), encoding="utf-8")
        assert "FIELDS_ALLOWED" in findings_on(engine_repository, path)

    def test_the_command_takes_repository(self, engine_repository: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        content = tmp_path / "received.md"
        content.write_text("Received.\n", encoding="utf-8")
        arguments = ["new", "--root", str(engine_repository), "source", "--slug", "read", "--title", "Read", "--form", "statement"]
        assert document_cli.main([*arguments, "--obtained-from", WHERE, "--content-file", str(content), "--repository", "engine"]) == 0
        written = engine_repository / capsys.readouterr().out.strip()
        assert "\nrepository: engine\n" in written.read_text(encoding="utf-8")
        assert document_cli.main([*arguments, "--obtained-from", WHERE, "--content-file", str(content), "--repository", "workspace"]) == 2


PRIVATE_LINE = "Thirty requests a minute, the member's account said."
PUBLIC_LINE = "Sixty requests a minute, the vendor's page said."
CITING_PATH = "decisions/2027/01/2027-01-02-the-quota-is-read.md"


def reading(slug: str, marking: str, line: str, number: int) -> str:
    return (
        f'---\nsource_uuid: {fixed_uuid(number, 7)}\nsource_slug: {slug}\ntitle: "{slug.replace("-", " ").title()}"\n'
        f"document_schema_version: 4\nscope: {{scope_kind: repository-wide}}\nrepository: {marking}\nsource_form: statement\n"
        f'obtained_from: "{WHERE}"\n---\n\n# {slug.replace("-", " ").title()}\n\n{line}\n'
    )


READINGS = {
    "sources/2027/01/02/private-quota.md": reading("private-quota", "workspace", PRIVATE_LINE, 11),
    "sources/2027/01/02/public-quota.md": reading("public-quota", "engine", PUBLIC_LINE, 12),
    CITING_PATH: (
        '---\ndecision_uuid: 01a2d000-0000-7000-8000-0000000000d1\ndecision_slug: 2027-01-02-the-quota-is-read\ntitle: "The quota '
        'is read"\ndocument_schema_version: 4\nscope: {scope_kind: repository-wide}\ndecided_on: 2027-01-02\nconcerns: [sourcing]\n---\n\n'
        "# The quota is read\n\n## Decision\n\nRead from `source:private-quota` and `source:public-quota`.\n"
    ),
}
PRIVATE_SOURCE, PUBLIC_SOURCE = list(READINGS)[:2]


def repository_holding(root: Path, lint_configuration: str) -> Path:
    write(root, ".engine-lint.yaml", lint_configuration)
    for relative, text in READINGS.items():
        write(root, relative, text)
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    return root


@pytest.fixture
def engine_holding(tmp_path: Path) -> Path:
    return repository_holding(tmp_path, "governed_dirs: []\n")


@pytest.fixture
def workspace_holding(tmp_path: Path) -> Path:
    return repository_holding(tmp_path, WORKSPACE_LINT)


def asked(root: Path, capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, str, str]:
    capsys.readouterr()
    code = context_cli.main(["--root", str(root), *arguments])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


CHECK = MODEL_RUN_CHECK_OPTION


class TestTheContextToolForAModelRunCheck:
    def test_a_workspace_source_is_refused_to_read(self, engine_holding: Path, capsys: pytest.CaptureFixture[str]) -> None:
        code, out, err = asked(engine_holding, capsys, CHECK, "read", "source:private-quota")
        assert code == 2 and out == "" and PRIVATE_SOURCE in err and "no model-run check" in err
        code, out, _ = asked(engine_holding, capsys, "read", "source:private-quota")
        assert code == 0 and PRIVATE_LINE in out

    def test_a_source_marked_engine_is_read_outside_a_workspace(self, engine_holding: Path, capsys: pytest.CaptureFixture[str]) -> None:
        code, out, _ = asked(engine_holding, capsys, CHECK, "read", "source:public-quota")
        assert code == 0 and PUBLIC_LINE in out

    def test_in_a_workspace_every_source_is_refused(self, workspace_holding: Path, capsys: pytest.CaptureFixture[str]) -> None:
        code, out, err = asked(workspace_holding, capsys, CHECK, "read", "source:public-quota")
        assert code == 2 and out == "" and PUBLIC_SOURCE in err

    def test_reading_it_beside_another_document_refuses_the_whole_answer(
        self, engine_holding: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        code, out, err = asked(engine_holding, capsys, CHECK, "read", "source:private-quota", "source:public-quota")
        assert code == 2 and out == "" and PRIVATE_SOURCE in err and PUBLIC_SOURCE not in err

    def test_a_commits_patch_holding_its_text_is_refused(self, engine_holding: Path, capsys: pytest.CaptureFixture[str]) -> None:
        commit = git(engine_holding, "rev-parse", "HEAD").strip()
        code, out, err = asked(engine_holding, capsys, CHECK, "read", commit)
        assert code == 2 and out == "" and PRIVATE_SOURCE in err
        code, out, _ = asked(engine_holding, capsys, "read", commit)
        assert code == 0 and PRIVATE_LINE in out

    def test_relations_leave_it_out_and_say_so(self, engine_holding: Path, capsys: pytest.CaptureFixture[str]) -> None:
        code, out, _ = asked(engine_holding, capsys, CHECK, "trace", CITING_PATH, "--depth", "1")
        assert code == 0 and PUBLIC_SOURCE in out and PRIVATE_SOURCE not in out and "Left out 1 workspace source(s)" in out
        _, out, _ = asked(engine_holding, capsys, "trace", CITING_PATH, "--depth", "1")
        assert PRIVATE_SOURCE in out

    def test_a_search_never_finds_it_by_its_words(self, engine_holding: Path, capsys: pytest.CaptureFixture[str]) -> None:
        _, out, _ = asked(engine_holding, capsys, CHECK, "find", "requests")
        assert PUBLIC_SOURCE in out and PRIVATE_SOURCE not in out
        _, out, _ = asked(engine_holding, capsys, "find", "requests")
        assert PRIVATE_SOURCE in out

    def test_sql_is_refused_where_a_workspace_source_is_held(self, engine_holding: Path, capsys: pytest.CaptureFixture[str]) -> None:
        code, out, err = asked(engine_holding, capsys, CHECK, "run-sql", "SELECT token FROM tokens")
        assert code == 2 and out == "" and "run-sql" in err

    def test_sql_runs_where_none_is_held(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = tmp_path / "plain"
        root.mkdir()
        write(root, ".engine-lint.yaml", "governed_dirs: []\n")
        write(root, PUBLIC_SOURCE, READINGS[PUBLIC_SOURCE])
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "start")
        code, _, _ = asked(root, capsys, CHECK, "run-sql", "SELECT count(*) FROM documents")
        assert code == 0


class TestTheRefusal:
    SOURCE = WithheldSource("sources/a.md", received_lines(reading("private-quota", "workspace", PRIVATE_LINE, 11)))

    def test_an_answer_quoting_a_received_line_is_refused_even_in_a_diff(self) -> None:
        assert refusal("gather", f"@@ -1 +1 @@\n+{PRIVATE_LINE}\n", (self.SOURCE,)) is not None
        assert refusal("governs", f"  {PRIVATE_LINE}  \n", (self.SOURCE,)) is not None

    def test_an_answer_naming_it_without_its_text_is_given_except_by_read(self) -> None:
        assert refusal("governs", "- sources/a.md\n", (self.SOURCE,)) is None
        assert refusal("read", "- sources/a.md\n", (self.SOURCE,)) is not None

    def test_a_line_too_short_to_tell_apart_and_no_source_at_all_refuse_nothing(self) -> None:
        short = WithheldSource("sources/b.md", received_lines("---\nsource_uuid: x\n---\n\nYes\n"))
        assert short.received == frozenset()
        assert refusal("read", "Yes\n", ()) is None
        assert refusal("run-sql", "", ()) is None
