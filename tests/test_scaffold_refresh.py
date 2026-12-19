"""Moving an engine's kernel pin and refreshing its scaffold files: only a file the engine left as the old kernel wrote it is
rewritten, a file the kernel did not change stays as the engine has it, and anything else is listed, never guessed."""

import os
import shutil
import subprocess
from pathlib import Path, PurePosixPath

import pytest

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.kernel_data import ENGINE_REPOSITORY_TEMPLATES, RECORD_TEMPLATES, kernel_data_root
from convergence_engine_kernel.scaffold import cli
from convergence_engine_kernel.scaffold.create import read_engine_repository_templates, read_record_templates, workspace_only_templates
from convergence_engine_kernel.scaffold.refresh import (
    PROPOSALS_DIRECTORY,
    MergeProposal,
    RefreshAction,
    RefreshStep,
    moved_pin,
    refresh_scaffold,
    refresh_step,
)
from tests.conftest import KERNEL_REV

PATH = PurePosixPath("a.txt")
NEW_REV = "fedcba9876543210fedcba9876543210fedcba98"
PIN = 'convergence-engine-kernel = { git = "https://example.invalid/kernel.git", rev = "' + KERNEL_REV + '" }'


class TestRefreshStep:
    @pytest.mark.parametrize(
        ("engine", "old", "new", "expected"),
        [
            ("mine", "same", "same", None),  # the kernel did not change it: the engine's edit stays
            (None, "same", "same", None),  # nor its removal
            ("old", "old", "new", RefreshAction.REFRESH),
            ("new", "old", "new", None),
            ("mine", "old", "new", RefreshAction.UNRESOLVED),
            (None, "old", "new", RefreshAction.UNRESOLVED),
            (None, None, "new", RefreshAction.ADD),
            ("new", None, "new", None),
            ("mine", None, "new", RefreshAction.UNRESOLVED),
            ("old", "old", None, RefreshAction.REMOVE),
            ("mine", "old", None, RefreshAction.UNRESOLVED),
            (None, "old", None, None),
        ],
    )
    def test_each_case_of_engine_old_and_new(
        self, engine: str | None, old: str | None, new: str | None, expected: RefreshAction | None
    ) -> None:
        step = refresh_step(PATH, engine, old, new)
        assert (step.action if step else None) == expected

    def test_an_unresolved_step_says_why(self) -> None:
        assert refresh_step(PATH, "mine", "old", "new") == RefreshStep(
            PATH, RefreshAction.UNRESOLVED, "both the engine and the new kernel changed it"
        )


class TestMovedPin:
    def test_the_pin_moves_and_the_old_commit_is_returned(self) -> None:
        text, old = moved_pin(f"[tool.uv.sources]\n{PIN}\n", NEW_REV)
        assert old == KERNEL_REV and f'rev = "{NEW_REV}" }}' in text and KERNEL_REV not in text

    def test_a_short_commit_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="40-character"):
            moved_pin(f"{PIN}\n", "abc123")

    def test_a_file_without_the_pin_line_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="no single"):
            moved_pin("[project]\nname = 'x'\n", NEW_REV)


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.invalid", *arguments],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


@pytest.fixture
def old_kernel(tmp_path: Path) -> tuple[str, str]:
    """A kernel clone whose one commit holds today's templates: the kernel the engine was scaffolded from."""
    source = tmp_path / "old-kernel"
    for templates in (ENGINE_REPOSITORY_TEMPLATES, RECORD_TEMPLATES):
        shutil.copytree(kernel_data_root() / templates, source / templates)
    git(source, "init", "-q", "-b", "main")
    git(source, "add", "-A")
    git(source, "commit", "-q", "-m", "old kernel")
    return str(source), git(source, "rev-parse", "HEAD")


def new_templates(changes: dict[str, str | None]) -> dict[PurePosixPath, str]:
    """Today's engine repository templates with some changed (text), added (text) or dropped (None)."""
    templates = read_engine_repository_templates()
    for path, text in changes.items():
        if text is None:
            del templates[PurePosixPath(path)]
        else:
            templates[PurePosixPath(path)] = text
    return templates


def refresh(engine: Path, old_kernel: tuple[str, str], templates: dict[PurePosixPath, str], check: bool = False) -> list[RefreshStep]:
    return refresh_with_proposals(engine, old_kernel, templates, check)[0]


def refresh_with_proposals(
    engine: Path, old_kernel: tuple[str, str], templates: dict[PurePosixPath, str], check: bool = False
) -> tuple[list[RefreshStep], list[MergeProposal]]:
    source, old_rev = old_kernel
    return refresh_scaffold(
        engine,
        old_rev,
        source,
        templates,
        read_record_templates(),
        workspace_only_templates(),
        "2026-01-01T00:00:00Z",
        check,
        lambda: "minted",
    )


HOOK_TEMPLATE = "dot-githooks/pre-push.tmpl"


class TestRefresh:
    def test_unchanged_kernels_leave_everything(self, engine_repository: Path, old_kernel: tuple[str, str]) -> None:
        assert refresh(engine_repository, old_kernel, read_engine_repository_templates()) == []

    def test_a_file_the_engine_left_unchanged_takes_the_new_kernels_version(
        self, engine_repository: Path, old_kernel: tuple[str, str]
    ) -> None:
        templates = new_templates({HOOK_TEMPLATE: read_engine_repository_templates()[PurePosixPath(HOOK_TEMPLATE)] + "# newer\n"})
        steps = refresh(engine_repository, old_kernel, templates)
        hook = engine_repository / ".githooks" / "pre-push"
        assert steps == [RefreshStep(PurePosixPath(".githooks/pre-push"), RefreshAction.REFRESH)]
        assert hook.read_text().endswith("# newer\n") and os.access(hook, os.X_OK)

    def test_a_file_both_changed_is_listed_and_left_alone(self, engine_repository: Path, old_kernel: tuple[str, str]) -> None:
        hook = engine_repository / ".githooks" / "pre-push"
        hook.write_text(hook.read_text() + "# the engine's own step\n")
        templates = new_templates({HOOK_TEMPLATE: read_engine_repository_templates()[PurePosixPath(HOOK_TEMPLATE)] + "# newer\n"})
        steps = refresh(engine_repository, old_kernel, templates)
        assert [(step.path, step.action) for step in steps] == [(PurePosixPath(".githooks/pre-push"), RefreshAction.UNRESOLVED)]
        assert hook.read_text().endswith("# the engine's own step\n")

    def test_a_file_both_changed_gets_a_merge_proposal_that_is_never_applied(
        self, engine_repository: Path, old_kernel: tuple[str, str]
    ) -> None:
        hook = engine_repository / ".githooks" / "pre-push"
        original = hook.read_text()
        hook.write_text("# the engine's own first line\n" + original)
        templates = new_templates({HOOK_TEMPLATE: read_engine_repository_templates()[PurePosixPath(HOOK_TEMPLATE)] + "# newer\n"})
        _, proposals = refresh_with_proposals(engine_repository, old_kernel, templates)
        proposal = PROPOSALS_DIRECTORY / ".githooks" / "pre-push"
        assert proposals == [MergeProposal(PurePosixPath(".githooks/pre-push"), proposal, 0)]
        assert (engine_repository / proposal).read_text() == "# the engine's own first line\n" + original + "# newer\n"
        assert hook.read_text() == "# the engine's own first line\n" + original

    def test_overlapping_changes_are_proposed_with_their_conflicts_marked(
        self, engine_repository: Path, old_kernel: tuple[str, str]
    ) -> None:
        hook = engine_repository / ".githooks" / "pre-push"
        hook.write_text(hook.read_text() + "# the engine's last line\n")
        templates = new_templates(
            {HOOK_TEMPLATE: read_engine_repository_templates()[PurePosixPath(HOOK_TEMPLATE)] + "# the kernel's last line\n"}
        )
        _, proposals = refresh_with_proposals(engine_repository, old_kernel, templates)
        assert proposals[0].conflicts == 1
        text = (engine_repository / proposals[0].proposal).read_text()
        assert "<<<<<<< engine" in text and ">>>>>>> new kernel" in text

    def test_check_writes_no_proposal(self, engine_repository: Path, old_kernel: tuple[str, str]) -> None:
        hook = engine_repository / ".githooks" / "pre-push"
        hook.write_text("# mine\n" + hook.read_text())
        templates = new_templates({HOOK_TEMPLATE: read_engine_repository_templates()[PurePosixPath(HOOK_TEMPLATE)] + "# newer\n"})
        assert refresh_with_proposals(engine_repository, old_kernel, templates, check=True)[1] == []
        assert not (engine_repository / PROPOSALS_DIRECTORY).exists()

    def test_an_engines_change_to_a_file_the_kernel_did_not_change_stays(
        self, engine_repository: Path, old_kernel: tuple[str, str]
    ) -> None:
        readme = engine_repository / "README.md"
        readme.write_text(readme.read_text() + "\nThe engine's own words.\n")
        assert refresh(engine_repository, old_kernel, read_engine_repository_templates()) == []
        assert readme.read_text().endswith("The engine's own words.\n")

    def test_a_new_template_is_added_and_a_dropped_unchanged_one_removed(
        self, engine_repository: Path, old_kernel: tuple[str, str]
    ) -> None:
        templates = new_templates({"dot-githooks/post-merge.tmpl": "#!/bin/sh\nexit 0\n", HOOK_TEMPLATE: None})
        steps = refresh(engine_repository, old_kernel, templates)
        assert [(str(step.path), step.action) for step in steps] == [
            (".githooks/post-merge", RefreshAction.ADD),
            (".githooks/pre-push", RefreshAction.REMOVE),
        ]
        assert os.access(engine_repository / ".githooks" / "post-merge", os.X_OK)
        assert not (engine_repository / ".githooks" / "pre-push").exists()

    def test_an_added_file_gets_a_minted_uuid_where_the_template_mints_one(
        self, engine_repository: Path, old_kernel: tuple[str, str]
    ) -> None:
        templates = new_templates({"guidelines/another.md.tmpl": "registry_uuid: ${registry_uuid}\n"})
        refresh(engine_repository, old_kernel, templates)
        assert (engine_repository / "guidelines" / "another.md").read_text() == "registry_uuid: minted\n"

    def test_a_copied_record_templates_guidance_never_counts_as_the_engines_change(
        self, engine_repository: Path, old_kernel: tuple[str, str]
    ) -> None:
        copy = engine_repository / RECORD_TEMPLATES / "backlog.template.md"
        front, body = copy.read_text().split("\n---\n", 1)
        copy.write_text(front + "\n# guidance an older migrate run left\n---\n" + body)
        records = read_record_templates()
        records["backlog.template.md"] += "\n## A New Section\n"
        source, old_rev = old_kernel
        steps, _ = refresh_scaffold(
            engine_repository,
            old_rev,
            source,
            read_engine_repository_templates(),
            records,
            workspace_only_templates(),
            "x",
            False,
            lambda: "m",
        )
        assert steps == [RefreshStep(PurePosixPath(RECORD_TEMPLATES) / "backlog.template.md", RefreshAction.REFRESH)]
        assert copy.read_text() == records["backlog.template.md"]

    def test_check_changes_nothing(self, engine_repository: Path, old_kernel: tuple[str, str]) -> None:
        templates = new_templates({HOOK_TEMPLATE: "#!/bin/sh\nexit 0\n"})
        hook = engine_repository / ".githooks" / "pre-push"
        before = hook.read_text()
        assert refresh(engine_repository, old_kernel, templates, check=True)[0].action is RefreshAction.REFRESH
        assert hook.read_text() == before

    def test_a_pin_not_yet_moved_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="move the pin first"):
            refresh(engine_repository, ("unused", KERNEL_REV), read_engine_repository_templates())

    def test_a_repository_that_is_not_an_engine_is_refused(self, engine_repository: Path, old_kernel: tuple[str, str]) -> None:
        (engine_repository / "engine.yaml").unlink()
        with pytest.raises(InvalidArgument, match=r"no engine\.yaml"):
            refresh(engine_repository, old_kernel, read_engine_repository_templates())


class TestCli:
    def test_move_pin_rewrites_the_pin_and_prints_the_old_commit(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert cli.main(["move-pin", "--root", str(engine_repository), "--kernel-rev", NEW_REV, "--no-lock"]) == 0
        assert capsys.readouterr().out == f"from\t{KERNEL_REV}\n"
        assert f'rev = "{NEW_REV}"' in (engine_repository / "pyproject.toml").read_text()

    def test_refresh_exits_4_and_lists_each_unresolved_file(
        self, engine_repository: Path, old_kernel: tuple[str, str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        (engine_repository / ".githooks" / "pre-push").write_text("#!/bin/sh\n# the engine's own\n")
        monkeypatch.setattr(cli, "read_engine_repository_templates", lambda: new_templates({HOOK_TEMPLATE: "#!/bin/sh\nexit 0\n"}))
        source, old_rev = old_kernel
        assert cli.main(["refresh", "--root", str(engine_repository), "--from-kernel-rev", old_rev, "--kernel-source", source]) == 4
        output = capsys.readouterr()
        assert output.out == (
            "unresolved\t.githooks/pre-push\tboth the engine and the new kernel changed it"
            "\tproposal .claude/guard-reports/kernel-version-proposals/.githooks/pre-push (1 conflict(s))\n"
        )
        assert "the pin move is not done" in output.err

    def test_refresh_check_exits_1_while_anything_is_to_do(
        self, engine_repository: Path, old_kernel: tuple[str, str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr(cli, "read_engine_repository_templates", lambda: new_templates({HOOK_TEMPLATE: "#!/bin/sh\nexit 0\n"}))
        source, old_rev = old_kernel
        arguments = ["refresh", "--root", str(engine_repository), "--from-kernel-rev", old_rev, "--kernel-source", source]
        assert cli.main([*arguments, "--check"]) == 1
        assert capsys.readouterr().out == "refresh\t.githooks/pre-push\n"
        assert cli.main(arguments) == 0
        assert cli.main([*arguments, "--check"]) == 0
