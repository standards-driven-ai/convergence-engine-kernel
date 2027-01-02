"""engine-review: configuration, change scoping, guardrail selection, the review context and the reviewer files."""

import datetime
import shutil
import subprocess
from pathlib import Path
from typing import Any, ClassVar

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.review.battery import (
    read_review_config,
    reviewed_diff,
    reviewer_file_drift,
    scope_change,
    write_review_context,
    write_reviewer_files,
)
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.config import AgentModels, ForbiddenString, ReviewConfig, config_from_mappings
from convergence_engine_kernel.review.context import diff_command, review_context, touched_headings
from convergence_engine_kernel.review.diff import FileChange, parse_diff
from convergence_engine_kernel.review.forbidden import forbidden_string_matches
from convergence_engine_kernel.review.guardrails import Guardrail, available_guardrails, merge_guardrails, parse_guardrail
from convergence_engine_kernel.review.reviewers import ReviewerTemplates, agent_names, plan_reviewer_files
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet, is_backlog_only, select_guardrails
from convergence_engine_kernel.review.surfaces import covered_paths, glob_matches, path_surfaces

KERNEL_ROOT = Path(__file__).resolve().parents[1]
OPUS = "claude-opus-5-5"
SONNET = "claude-sonnet-5-5"
HAIKU = "claude-haiku-5-5"
SECRET_NAME = "Zephyrine"  # a made-up forbidden string; no test output may carry it


TODAY = datetime.date(2026, 12, 4)


def base_config(**overrides: Any) -> dict[str, Any]:
    config: dict[str, Any] = {
        "base": "main",
        "surfaces": {"records": ["decisions/**", "guardrails/**"], "tooling": ["src/**", "pyproject.toml"]},
        "guardrails": {"standards-conformance": ["records", "tooling"], "explain-back": ["all"], "token-efficiency": ["records"]},
        "agent_models": {"default": OPUS, "by_agent": {"guard-explain-back-reader-a": HAIKU, "guard-explain-back-reader-b": SONNET}},
    }
    config.update(overrides)
    return config


def guardrail(slug: str, review_pass: str = "checklist", body: str = "Q?\n\n## Checklist\n\n- c\n\n## Findings\n\nF.") -> Guardrail:
    return Guardrail(slug, slug.title(), review_pass, body, "kernel")


def changed(path: str, added: tuple[tuple[int, str], ...] = (), after_text: str | None = None) -> ChangedFile:
    return ChangedFile(FileChange(path, None, "modified", added, ()), None, after_text)


def change_set(*files: ChangedFile, generated: tuple[str, ...] = ()) -> ChangeSet:
    return ChangeSet("main", "a" * 40, "WORKTREE", files, generated)


class TestConfig:
    def test_a_valid_configuration_with_a_local_file(self) -> None:
        config = config_from_mappings(
            base_config(forbidden_strings=["public"]), ({"forbidden_strings": [{"text": SECRET_NAME, "paths": ["decisions/**"]}]},)
        )
        assert config.base == "main"
        assert config.selected_guardrails["explain-back"] == ("all",)
        assert config.agent_models.model_of("guard-explain-back-reader-a") == HAIKU
        assert config.agent_models.model_of("guard-standards-conformance") == OPUS
        assert config.forbidden_strings == (
            ForbiddenString("public", (), False),
            ForbiddenString(SECRET_NAME, ("decisions/**",), True),
        )

    @pytest.mark.parametrize(
        "overrides, message",
        [
            ({"colour": "blue"}, "unknown keys"),
            ({"base": ""}, "base must name"),
            ({"surfaces": {"all": ["**"]}}, "built in"),
            ({"surfaces": {"Records": ["x/**"]}}, "must be a slug"),
            ({"surfaces": {"records": []}, "guardrails": {"x": ["records"]}}, "lists no globs"),
            ({"guardrails": {"standards-conformance": ["nowhere"]}}, "undefined surfaces"),
            ({"guardrails": {}}, "selects no guardrail"),
            ({"generated_files": "uv.lock"}, "generated_files"),
            ({"agent_models": {"default": "opus"}}, "never an alias"),
            ({"agent_models": {"default": "inherit"}}, "never an alias"),
            ({"agent_models": {"default": OPUS, "by_agent": {"guard-x": "sonnet"}}}, "never an alias"),
            ({"agent_models": {"by_agent": {}}}, "holds default"),
            ({"forbidden_strings": [""]}, "entry 1"),
            ({"forbidden_strings": [{"text": "x"}]}, "entry 1"),
            ({"forbidden_strings": "x"}, "must be a list"),
        ],
    )
    def test_each_breach_is_refused(self, overrides: dict[str, Any], message: str) -> None:
        raw = base_config(**overrides)
        with pytest.raises(MalformedRecord, match=message):
            config_from_mappings(raw, ())

    def test_a_missing_key_is_refused(self) -> None:
        raw = base_config()
        del raw["agent_models"]
        with pytest.raises(MalformedRecord, match="missing keys"):
            config_from_mappings(raw, ())

    def test_the_local_file_holds_only_forbidden_strings(self) -> None:
        with pytest.raises(MalformedRecord, match="holds only"):
            config_from_mappings(base_config(), ({"forbidden_strings": [], "base": "other"},))


class TestVersionBumpOnly:
    @pytest.mark.parametrize(
        "added, removed",
        [
            (((3, "version: 1.3.0"),), ((3, "version: 1.2.0"),)),
            (((3, 'version = "0.2.0"'),), ((3, 'version = "0.1.0"'),)),
            (((3, "  version: '2'"),), ((3, "  version: '1'"),)),
        ],
    )
    def test_a_change_only_to_version_lines_is_a_bump(
        self, added: tuple[tuple[int, str], ...], removed: tuple[tuple[int, str], ...]
    ) -> None:
        assert FileChange("engine.yaml", None, "modified", added, removed).is_version_bump_only

    @pytest.mark.parametrize(
        "status, added, removed",
        [
            ("modified", ((3, "version: 1.3.0"), (4, "title: new")), ((3, "version: 1.2.0"),)),
            ("modified", ((3, "engine_version: 2"),), ((3, "engine_version: 1"),)),
            ("modified", ((3, "version: 1.3.0 # and a note"),), ()),
            ("added", ((1, "version: 1.0.0"),), ()),
            ("modified", (), ()),
        ],
    )
    def test_anything_else_is_not(self, status: Any, added: tuple[tuple[int, str], ...], removed: tuple[tuple[int, str], ...]) -> None:
        assert not FileChange("engine.yaml", None, status, added, removed).is_version_bump_only


class TestDiff:
    DIFF = (
        "diff --git a/a.md b/a.md\nindex 1..2 100644\n--- a/a.md\n+++ b/a.md\n@@ -2 +2,2 @@\n-old\n+new\n+more\n"
        "diff --git a/n.md b/n.md\nnew file mode 100644\n--- /dev/null\n+++ b/n.md\n@@ -0,0 +1 @@\n+first\n"
        "diff --git a/gone.md b/gone.md\ndeleted file mode 100644\n--- a/gone.md\n+++ /dev/null\n@@ -1 +0,0 @@\n-bye\n"
        "diff --git a/x.md b/y.md\nsimilarity index 90%\nrename from x.md\nrename to y.md\n"
        "diff --git a/i.png b/i.png\nnew file mode 100644\nBinary files /dev/null and b/i.png differ\n"
    )

    def test_each_kind_of_change_is_parsed(self) -> None:
        modified, added, deleted, renamed, binary = parse_diff(self.DIFF)
        assert (modified.path, modified.status, modified.added, modified.removed) == (
            "a.md",
            "modified",
            ((2, "new"), (3, "more")),
            ((2, "old"),),
        )
        assert (added.path, added.status, added.added) == ("n.md", "added", ((1, "first"),))
        assert (deleted.path, deleted.status, deleted.removed) == ("gone.md", "deleted", ((1, "bye"),))
        assert (renamed.path, renamed.old_path, renamed.status) == ("y.md", "x.md", "renamed")
        assert (binary.path, binary.status, binary.added) == ("i.png", "added", ())

    def test_no_diff_is_no_change(self) -> None:
        assert parse_diff("") == ()


class TestSurfaces:
    @pytest.mark.parametrize(
        "pattern, path, expected",
        [
            ("**", "a/b.md", True),
            ("src/**", "src/a/b.py", True),
            ("src/**", "srcx/a.py", False),
            ("README.md", "README.md", True),
            ("README.md", "docs/README.md", False),
            ("*.md", "a.md", True),
            ("*.md", "docs/a.md", False),
            (".agent-definitions/agents/guard-*.md", ".agent-definitions/agents/guard-x.md", True),
        ],
    )
    def test_glob_matches(self, pattern: str, path: str, expected: bool) -> None:
        assert glob_matches(pattern, path) is expected

    def test_a_path_may_be_on_several_surfaces_or_none(self) -> None:
        surfaces = {"docs": ("docs/**",), "plans": ("docs/plans/**",)}
        assert path_surfaces("docs/plans/a.md", surfaces) == ["docs", "plans"]
        assert path_surfaces("src/a.py", surfaces) == []

    def test_covered_paths_follow_the_surfaces_and_all_covers_everything(self) -> None:
        surfaces = {"docs": ("docs/**",)}
        assert covered_paths(["docs/a.md", "src/b.py"], ("docs",), surfaces) == ["docs/a.md"]
        assert covered_paths(["docs/a.md", "src/b.py"], ("all",), surfaces) == ["docs/a.md", "src/b.py"]


class TestGuardrails:
    def test_a_guardrail_record_is_parsed(self) -> None:
        text = "---\nguardrail_uuid: x\nguardrail_slug: g\ntitle: G\nrecord_schema_version: 1\nstanding: active\nreview_pass: checklist\n---\n\n# G\n\nQ?\n"  # noqa: E501
        assert parse_guardrail("g.md", text, "kernel") == Guardrail("g", "G", "checklist", "Q?", "kernel")

    def test_a_file_that_is_not_a_guardrail_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="not a guardrail record"):
            parse_guardrail("g.md", "# No front matter\n", "kernel")

    def test_a_repository_guardrail_never_replaces_a_kernel_one(self) -> None:
        assert set(merge_guardrails([guardrail("a")], [guardrail("b")])) == {"a", "b"}
        with pytest.raises(MalformedRecord, match="defined by both"):
            merge_guardrails([guardrail("a")], [guardrail("a")])

    def test_the_kernel_reviewing_itself_sees_its_guardrails_once(self) -> None:
        found = available_guardrails(KERNEL_ROOT, KERNEL_ROOT)
        assert "explain-back" in found and {each.source for each in found.values()} == {"kernel"}


class TestSelection:
    AVAILABLE: ClassVar[dict[str, Guardrail]] = {
        slug: guardrail(slug) for slug in ("standards-conformance", "explain-back", "token-efficiency", "privacy")
    }

    def test_selected_not_applicable_and_not_selected(self) -> None:
        config = config_from_mappings(base_config(), ())
        selection = select_guardrails(change_set(changed("src/a.py")), config, self.AVAILABLE, today=TODAY)
        assert {slug: paths for slug, (_, paths) in selection.selected.items()} == {
            "explain-back": ("src/a.py",),
            "standards-conformance": ("src/a.py",),
        }
        assert selection.not_applicable == ("token-efficiency",)
        assert selection.not_selected == ("privacy",)

    def test_a_selection_of_a_guardrail_that_does_not_exist_is_refused(self) -> None:
        config = config_from_mappings(base_config(guardrails={"imaginary": ["all"]}), ())
        with pytest.raises(MalformedRecord, match="imaginary"):
            select_guardrails(change_set(), config, self.AVAILABLE, today=TODAY)


class TestBacklogOnly:
    """A backlog-only change runs lint and only the privacy and external-claims guardrails (guideline:review-battery)."""

    AVAILABLE: ClassVar[dict[str, Guardrail]] = {
        slug: guardrail(slug) for slug in ("privacy-and-forbidden-names", "external-claims", "standards-conformance", "explain-back")
    }
    CONFIG: ClassVar[dict[str, Any]] = {
        "surfaces": {"records": ["backlog/**", "decisions/**"]},
        "guardrails": {
            slug: ["all"] for slug in ("privacy-and-forbidden-names", "external-claims", "standards-conformance", "explain-back")
        },
    }

    @pytest.mark.parametrize(
        "paths",
        [["backlog/an-item.md"], ["backlog/an-item.md", "backlog/another-item.md"]],
    )
    def test_backlog_items_alone_are_backlog_only(self, paths: list[str]) -> None:
        assert is_backlog_only(paths, kernel_kinds())

    @pytest.mark.parametrize(
        "paths",
        [
            [],
            ["backlog/README.md"],
            ["backlog/an-item.md", "backlog/README.md"],
            ["backlog/an-item.md", "decisions/2026/12/2026-12-16-a-decision.md"],
            ["backlog/an-item.md", "src/a.py"],
            ["backlog/nested/an-item.md"],
            ["backlog/an-item.txt"],
        ],
    )
    def test_anything_else_is_not(self, paths: list[str]) -> None:
        assert not is_backlog_only(paths, kernel_kinds())

    def test_a_backlog_only_change_selects_only_the_privacy_and_external_claims_guardrails(self) -> None:
        config = config_from_mappings(base_config(**self.CONFIG), ())
        files = ChangeSet("main", "a" * 40, "WORKTREE", (changed("backlog/an-item.md"),), (), backlog_only=True)
        selection = select_guardrails(files, config, self.AVAILABLE, today=TODAY)
        assert list(selection.selected) == ["external-claims", "privacy-and-forbidden-names"]
        assert selection.held_by_backlog_only == ("explain-back", "standards-conformance")
        assert selection.not_applicable == ("explain-back", "standards-conformance")

    def test_any_other_change_selects_by_its_surfaces(self) -> None:
        config = config_from_mappings(base_config(**self.CONFIG), ())
        selection = select_guardrails(change_set(changed("backlog/an-item.md")), config, self.AVAILABLE, today=TODAY)
        assert set(selection.selected) == set(self.AVAILABLE) and selection.held_by_backlog_only == ()

    def test_the_reduced_set_still_follows_the_configured_surfaces(self) -> None:
        guardrails = dict(self.CONFIG["guardrails"], **{"external-claims": ["tooling"]})
        config = config_from_mappings(base_config(surfaces=self.CONFIG["surfaces"] | {"tooling": ["src/**"]}, guardrails=guardrails), ())
        files = ChangeSet("main", "a" * 40, "WORKTREE", (changed("backlog/an-item.md"),), (), backlog_only=True)
        selection = select_guardrails(files, config, self.AVAILABLE, today=TODAY)
        assert list(selection.selected) == ["privacy-and-forbidden-names"]
        assert "external-claims" in selection.not_applicable and "external-claims" not in selection.held_by_backlog_only


class TestForbiddenStrings:
    def test_matches_are_case_insensitive_in_added_lines_and_paths_within_their_globs(self) -> None:
        files = (
            changed("decisions/a.md", ((3, f"names {SECRET_NAME.upper()} here"), (4, "clean"))),
            changed(f"docs/{SECRET_NAME.lower()}.md"),
            changed("src/a.py", ((1, SECRET_NAME),)),
        )
        strings = (ForbiddenString(SECRET_NAME, (), True), ForbiddenString(SECRET_NAME, ("decisions/**",), False))
        matches = forbidden_string_matches([file.change for file in files], strings)
        assert [(m.string_number, m.path, m.line) for m in matches] == [
            (1, "decisions/a.md", 3),
            (1, f"docs/{SECRET_NAME.lower()}.md", None),
            (1, "src/a.py", 1),
            (2, "decisions/a.md", 3),
        ]

    def test_removed_lines_and_unlisted_strings_never_match(self) -> None:
        removed = ChangedFile(FileChange("a.md", None, "modified", (), ((1, SECRET_NAME),)), None, None)
        assert forbidden_string_matches([removed.change], (ForbiddenString(SECRET_NAME, (), True),)) == []
        assert forbidden_string_matches([changed("a.md", ((1, SECRET_NAME),)).change], ()) == []


class TestContext:
    def test_touched_headings_name_the_sections_holding_the_lines(self) -> None:
        text = "intro\n# Title\n\n## A\n\nline\n```\n## fenced\n```\n## B\n\nlast\n"
        assert touched_headings(text, {1, 6, 8, 12}) == ["(top of file)", "A", "B"]
        assert touched_headings(None, {1}) == [] and touched_headings(text, set()) == []

    def test_the_diff_command_leaves_out_generated_files(self) -> None:
        assert diff_command(change_set(generated=("uv.lock",))) == "git diff aaaaaaaaaaaa -- . ':(exclude)uv.lock'"

    def test_the_diff_command_leaves_out_version_bump_only_files(self) -> None:
        files = ChangeSet("main", "a" * 40, "WORKTREE", (), ("uv.lock",), ("engine.yaml",))
        assert diff_command(files) == "git diff aaaaaaaaaaaa -- . ':(exclude)uv.lock' ':(exclude)engine.yaml'"

    def test_the_context_lists_version_bump_only_files(self) -> None:
        config = config_from_mappings(base_config(), ())
        files = ChangeSet("main", "a" * 40, "WORKTREE", (), (), ("pyproject.toml",))
        selection = select_guardrails(files, config, TestSelection.AVAILABLE, today=TODAY)
        text = review_context(files, config.surfaces, selection, [], 0, ["No findings."])
        assert "## Version Bump Only" in text and "- `pyproject.toml`" in text
        assert "standards-conformance" in selection.selected  # a version bump still selects the guardrails over its surface

    def test_the_context_numbers_forbidden_strings_and_never_prints_them(self) -> None:
        config = config_from_mappings(base_config(), ({"forbidden_strings": [SECRET_NAME]},))
        files = change_set(changed("decisions/a.md", ((2, f"by {SECRET_NAME}"),), f"# T\nby {SECRET_NAME}\n"), generated=("uv.lock",))
        selection = select_guardrails(files, config, TestSelection.AVAILABLE, today=TODAY)
        matches = forbidden_string_matches([file.change for file in files.files], config.forbidden_strings)
        text = review_context(files, config.surfaces, selection, matches, 1, ["No findings."])
        assert SECRET_NAME.lower() not in text.lower()
        assert "- String 1 (local file): `decisions/a.md:2`" in text
        assert "| `decisions/a.md` | modified | +1/-0 | records | T |" in text
        assert "- `uv.lock`" in text and "`guardrail:standards-conformance`" in text and "No findings." in text


TEMPLATES = ReviewerTemplates(
    checklist_reviewer="name: $agent_name model: $model slug: $guardrail_slug title: $guardrail_title\n$guardrail_body\n$findings_contract",
    blind_reader="name: $agent_name model: $model slug: $guardrail_slug\n$reader_instructions",
    skill="the skill",
)
MODELS = AgentModels(OPUS, {"guard-explain-back-reader-a": HAIKU, "guard-explain-back-reader-b": SONNET})
BLIND = guardrail("explain-back", "blind-reading", "Q?\n\n## Checklist\n\n## Findings\n\n## Reader Instructions\n\nExplain the diff.")


class TestReviewers:
    def test_agent_names_follow_the_review_pass(self) -> None:
        assert agent_names(guardrail("privacy")) == ("guard-privacy",)
        assert agent_names(BLIND) == ("guard-explain-back-reader-a", "guard-explain-back-reader-b")

    def test_each_guardrail_gets_its_reviewers_and_the_skill_comes_last(self) -> None:
        planned = plan_reviewer_files([guardrail("privacy"), BLIND], MODELS, TEMPLATES, "## Contract")
        assert [file.path for file in planned] == [
            ".agent-definitions/agents/guard-explain-back-reader-a.md",
            ".agent-definitions/agents/guard-explain-back-reader-b.md",
            ".agent-definitions/agents/guard-privacy.md",
            ".agent-definitions/skills/review-battery.md",
        ]
        reader_a, reader_b, privacy, skill = (file.text for file in planned)
        assert reader_a == f"name: guard-explain-back-reader-a model: {HAIKU} slug: explain-back\nExplain the diff."
        assert SONNET in reader_b
        assert privacy.startswith(f"name: guard-privacy model: {OPUS} slug: privacy title: Privacy\nQ?\n\n### Checklist")
        assert privacy.endswith("### Contract") and skill == "the skill"

    def test_readers_on_one_model_are_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="different model"):
            plan_reviewer_files([BLIND], AgentModels(OPUS, {}), TEMPLATES, "")

    def test_a_model_for_an_agent_no_guardrail_has_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="guard-explain-back-reader-a"):
            plan_reviewer_files([guardrail("privacy")], MODELS, TEMPLATES, "")

    def test_a_blind_reading_guardrail_without_reader_instructions_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="Reader Instructions"):
            plan_reviewer_files([guardrail("explain-back", "blind-reading")], MODELS, TEMPLATES, "")

    def test_an_unknown_review_pass_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="unknown review_pass"):
            plan_reviewer_files([guardrail("odd", "glance")], AgentModels(OPUS, {}), TEMPLATES, "")

    def test_a_template_placeholder_without_a_value_is_refused(self) -> None:
        broken = ReviewerTemplates("$missing", "", "")
        with pytest.raises(MalformedRecord, match="placeholder"):
            plan_reviewer_files([guardrail("privacy")], AgentModels(OPUS, {}), broken, "")


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.invalid", *arguments],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def begin_change(engine: Path) -> None:
    """Start the change on its own branch, one commit past `main`, as every reviewed change is."""
    git(engine, "checkout", "-q", "-b", "change")
    git(engine, "commit", "-q", "--allow-empty", "-m", "begin the change")


def commit_on_main(engine: Path, message: str) -> None:
    """Commit every tracked change on disk to `main`, under the change, which is then rebuilt on top of it."""
    git(engine, "stash", "-q")
    git(engine, "checkout", "-q", "main")
    git(engine, "stash", "pop", "-q")
    git(engine, "commit", "-q", "-am", message)
    git(engine, "checkout", "-q", "change")
    git(engine, "rebase", "-q", "main")


OWN_GUARDRAIL = (
    "---\nguardrail_uuid: 00000000-0000-4000-8000-000000000001\nguardrail_slug: own-check\ntitle: Own Check\nrecord_schema_version: 1\n"
    "standing: active\nreview_pass: checklist\n---\n\n# Own Check\n\nIs it ours?\n\n## Checklist\n\n- Ours.\n\n## Findings\n\nViolation.\n"
)


@pytest.fixture
def reviewed_engine(engine_repository: Path) -> Path:
    """An engine selecting two kernel guardrails and one of its own, committed on `main`, with one change on disk."""
    config = base_config(
        surfaces={"records": ["decisions/**", "registries/**"], "guidance": ["README.md"]},
        guardrails={"standards-conformance": ["records"], "token-efficiency": ["guidance"], "own-check": ["all"]},
        agent_models={"default": OPUS},
        generated_files=["uv.lock"],
    )
    (engine_repository / ".engine-review.yaml").write_text(yaml.safe_dump(config))
    shutil.rmtree(engine_repository / ".agent-definitions")  # start without the scaffold's reviewer files
    (engine_repository / "guardrails" / "own-check.md").write_text(OWN_GUARDRAIL)
    index = engine_repository / "guardrails" / "registry.md"  # the scaffold's guardrail index lists each guardrail
    index.write_text(index.read_text() + "| `guardrail:own-check` | Own Check |\n")
    (engine_repository / "uv.lock").write_text("lock\n")
    git(engine_repository, "init", "-q", "-b", "main")
    git(engine_repository, "add", "-A")
    git(engine_repository, "commit", "-q", "-m", "start")
    begin_change(engine_repository)
    readme = engine_repository / "README.md"
    readme.write_text(readme.read_text() + f"\n## Added\n\nWritten by {SECRET_NAME}.\n")
    (engine_repository / "uv.lock").write_text("lock 2\n")
    return engine_repository


class TestBattery:
    def test_scope_selects_by_the_changed_paths(self, reviewed_engine: Path) -> None:
        scope = scope_change(reviewed_engine, None)
        assert scope.change_set.paths == ["README.md"] and scope.change_set.generated == ("uv.lock",)
        assert list(scope.selection.selected) == ["own-check", "token-efficiency"]
        assert scope.selection.selected["own-check"][0].source == "repository"
        assert scope.selection.not_applicable == ("standards-conformance",)
        assert "explain-back" in scope.selection.not_selected

    def test_a_committed_head_is_reviewed_against_the_merge_base(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "change")
        scope = scope_change(reviewed_engine, "main", "HEAD")
        assert scope.change_set.paths == ["README.md"]
        assert scope.change_set.files[0].after_text is not None and "## Added" in scope.change_set.files[0].after_text

    def test_the_context_carries_lint_and_the_match_but_never_the_string(self, reviewed_engine: Path) -> None:
        (reviewed_engine / ".engine-review.local.yaml").write_text(yaml.safe_dump({"forbidden_strings": [SECRET_NAME]}))
        path = write_review_context(reviewed_engine, scope_change(reviewed_engine, None), reviewed_engine / "out" / "context.md")
        text = path.read_text()
        assert SECRET_NAME.lower() not in text.lower()
        assert "String 1 (local file): `README.md:" in text
        assert "| `README.md` | modified | +4/-0 | guidance | License; Added |" in text
        assert "## Lint" in text and "No findings." in text

    def test_the_local_file_is_shared_from_the_main_checkout(self, reviewed_engine: Path, tmp_path: Path) -> None:
        (reviewed_engine / ".engine-review.local.yaml").write_text(yaml.safe_dump({"forbidden_strings": [SECRET_NAME]}))
        linked = tmp_path / "linked"
        git(reviewed_engine, "worktree", "add", "-q", str(linked), "-b", "other")
        assert read_review_config(linked).forbidden_strings == (ForbiddenString(SECRET_NAME, (), True),)

    def test_a_version_bump_only_file_is_left_out_of_review_but_still_selects(self, reviewed_engine: Path) -> None:
        config = reviewed_engine / ".engine-review.yaml"
        raw = yaml.safe_load(config.read_text())
        raw["surfaces"]["tooling"] = ["pyproject.toml"]
        raw["guardrails"]["standards-conformance"] = ["records", "tooling"]
        config.write_text(yaml.safe_dump(raw))
        pyproject = reviewed_engine / "pyproject.toml"
        git(reviewed_engine, "add", "-A")
        git(reviewed_engine, "commit", "-q", "-m", "select tooling")
        text = pyproject.read_text()
        assert 'version = "0.1.0"' in text
        pyproject.write_text(text.replace('version = "0.1.0"', 'version = "0.2.0"', 1))
        scope = scope_change(reviewed_engine, "main")
        assert scope.change_set.version_bump_only == ("pyproject.toml",)
        assert "pyproject.toml" not in scope.change_set.paths
        assert "standards-conformance" in scope.selection.selected

    def test_a_repository_without_a_configuration_is_refused(self, engine_repository: Path) -> None:
        (engine_repository / ".engine-review.yaml").unlink()
        with pytest.raises(MalformedRecord, match=r"\.engine-review\.yaml not found"):
            read_review_config(engine_repository)

    def test_reviewer_files_are_written_checked_and_pruned(self, reviewed_engine: Path) -> None:
        agents = reviewed_engine / ".agent-definitions" / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        (agents / "guard-hand-written.md").write_text("mine\n")
        written = write_reviewer_files(reviewed_engine)
        assert sorted(written.differing) == [
            ".agent-definitions/agents/guard-own-check.md",
            ".agent-definitions/agents/guard-standards-conformance.md",
            ".agent-definitions/agents/guard-token-efficiency.md",
            ".agent-definitions/skills/review-battery.md",
        ]
        own = (agents / "guard-own-check.md").read_text()
        assert "### Checklist\n\n- Ours." in own and f"model: {OPUS}" in own and "#### Verdict Classes" in own
        assert reviewer_file_drift(reviewed_engine).differing == []

        (agents / "guard-own-check.md").write_text("edited by hand\n")
        stale = agents / "guard-retired.md"
        stale.write_text((agents / "guard-token-efficiency.md").read_text())
        drift = reviewer_file_drift(reviewed_engine)
        assert drift.differing == [".agent-definitions/agents/guard-own-check.md"] and drift.stale == [
            ".agent-definitions/agents/guard-retired.md"
        ]
        write_reviewer_files(reviewed_engine)
        assert not stale.exists() and (agents / "guard-hand-written.md").read_text() == "mine\n"


def write_backlog_item(engine: Path, slug: str) -> None:
    (engine / "backlog" / f"{slug}.md").write_text(f"# {slug}\n")
    git(engine, "add", "-A")  # a new file is in the diff once git tracks it


class TestBacklogOnlyScope:
    """Whether a request is backlog-only is read from every path the whole request changes."""

    def test_a_request_changing_only_backlog_items_is_backlog_only(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "checkout", "-q", "--", "README.md", "uv.lock")
        write_backlog_item(reviewed_engine, "an-item")
        scope = scope_change(reviewed_engine, None)
        assert scope.change_set.paths == ["backlog/an-item.md"] and scope.change_set.backlog_only
        assert scope.selection.selected == {}
        assert set(scope.selection.held_by_backlog_only) == {"own-check", "standards-conformance", "token-efficiency"}

    def test_a_committed_run_log_leaves_it_backlog_only(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "checkout", "-q", "--", "README.md", "uv.lock")
        write_backlog_item(reviewed_engine, "an-item")
        git(reviewed_engine, "commit", "-q", "-m", "the item")
        reviewed_head = git(reviewed_engine, "rev-parse", "HEAD").strip()
        (reviewed_engine / "guard-log").mkdir(exist_ok=True)
        (reviewed_engine / "guard-log" / "2026-12-16-1200-change-run.yaml").write_text("run_log_uuid: x\n")
        write_backlog_item(reviewed_engine, "another-item")
        rerun = scope_change(reviewed_engine, None, since_reviewed_head=reviewed_head)
        assert rerun.change_set.backlog_only and rerun.selection.selected == {}

    def test_a_request_also_changing_a_generated_file_is_not(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "checkout", "-q", "--", "README.md")
        write_backlog_item(reviewed_engine, "an-item")
        assert not scope_change(reviewed_engine, None).change_set.backlog_only

    def test_a_re_run_touching_only_backlog_items_keeps_the_whole_requests_answer(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        reviewed_head = git(reviewed_engine, "rev-parse", "HEAD").strip()
        write_backlog_item(reviewed_engine, "an-item")
        rerun = scope_change(reviewed_engine, None, since_reviewed_head=reviewed_head)
        assert rerun.change_set.paths == ["backlog/an-item.md"] and not rerun.change_set.backlog_only
        assert rerun.selection.held_by_backlog_only == ()

    def test_scope_names_why_a_guardrail_is_held(self, reviewed_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        git(reviewed_engine, "checkout", "-q", "--", "README.md", "uv.lock")
        write_backlog_item(reviewed_engine, "an-item")
        assert review_main(["--root", str(reviewed_engine), "scope"]) == 0
        assert "not applicable\tstandards-conformance\ta backlog-only change" in capsys.readouterr().out


def commit_review_then_fix(engine: Path) -> str:
    """Commit the change the battery reviewed and return its head; then a fix to a record, on disk."""
    git(engine, "commit", "-q", "-am", "the change")
    reviewed_head = git(engine, "rev-parse", "HEAD").strip()
    (engine / "registries" / "fixed.md").write_text("# Fixed\n")
    git(engine, "add", "-A")  # a new file is in the diff once git tracks it
    return reviewed_head


class TestReRun:
    """A re-run after fixes reviews only what the fix changed: the diff from the head last reviewed."""

    def test_a_re_run_reviews_only_the_fix_and_selects_by_it(self, reviewed_engine: Path) -> None:
        reviewed_head = commit_review_then_fix(reviewed_engine)
        whole = scope_change(reviewed_engine, None)
        rerun = scope_change(reviewed_engine, None, since_reviewed_head=reviewed_head)
        assert set(whole.change_set.paths) == {"README.md", "registries/fixed.md"}
        assert rerun.change_set.paths == ["registries/fixed.md"]
        assert rerun.change_set.since_reviewed_head == reviewed_head and rerun.change_set.start == whole.change_set.start
        assert "token-efficiency" in whole.selection.selected and "token-efficiency" not in rerun.selection.selected
        assert list(rerun.selection.selected) == ["own-check", "standards-conformance"]

    def test_a_committed_fix_is_reviewed_from_the_reviewed_head(self, reviewed_engine: Path) -> None:
        reviewed_head = commit_review_then_fix(reviewed_engine)
        git(reviewed_engine, "add", "-A")
        git(reviewed_engine, "commit", "-q", "-m", "the fix")
        scope = scope_change(reviewed_engine, None, "HEAD", since_reviewed_head=reviewed_head[:12])
        assert scope.change_set.paths == ["registries/fixed.md"] and scope.change_set.since_reviewed_head == reviewed_head

    def test_the_diff_the_reviewers_read_is_the_fixs_alone(self, reviewed_engine: Path) -> None:
        reviewed_head = commit_review_then_fix(reviewed_engine)
        git(reviewed_engine, "add", "-A")
        scope = scope_change(reviewed_engine, None, since_reviewed_head=reviewed_head)
        diff = reviewed_diff(reviewed_engine, scope.change_set)
        assert "registries/fixed.md" in diff and "README.md" not in diff
        assert diff_command(scope.change_set).startswith(f"git diff {reviewed_head[:12]} -- .")
        text = write_review_context(reviewed_engine, scope, reviewed_engine / "out" / "context.md").read_text()
        assert f"re-reviewed since `{reviewed_head[:12]}`" in text and "| `README.md`" not in text

    def test_a_commit_that_is_not_an_ancestor_of_the_head_is_refused(self, reviewed_engine: Path) -> None:
        commit_review_then_fix(reviewed_engine)
        git(reviewed_engine, "checkout", "-q", "-b", "elsewhere", "main")
        git(reviewed_engine, "commit", "-q", "--allow-empty", "-m", "beside the change")
        elsewhere = git(reviewed_engine, "rev-parse", "HEAD").strip()
        git(reviewed_engine, "checkout", "-q", "change")
        with pytest.raises(InvalidArgument, match=f"--since-reviewed-head {elsewhere} \\({elsewhere[:12]}\\) is not an ancestor of HEAD"):
            scope_change(reviewed_engine, None, since_reviewed_head=elsewhere)
        with pytest.raises(InvalidArgument, match="is not an ancestor of HEAD"):
            scope_change(reviewed_engine, None, "HEAD", since_reviewed_head="elsewhere")

    def test_a_name_that_is_no_commit_is_refused(self, reviewed_engine: Path) -> None:
        commit_review_then_fix(reviewed_engine)
        with pytest.raises(InvalidArgument, match="--since-reviewed-head no-such-commit names no commit"):
            scope_change(reviewed_engine, None, since_reviewed_head="no-such-commit")

    def test_a_commit_before_the_merge_base_is_refused(self, reviewed_engine: Path) -> None:
        commit_review_then_fix(reviewed_engine)
        before = git(reviewed_engine, "rev-parse", "main").strip()
        git(reviewed_engine, "stash", "-q", "-u")
        git(reviewed_engine, "checkout", "-q", "main")
        git(reviewed_engine, "commit", "-q", "--allow-empty", "-m", "main moves on")
        git(reviewed_engine, "checkout", "-q", "change")
        git(reviewed_engine, "rebase", "-q", "main")
        git(reviewed_engine, "stash", "pop", "-q")
        with pytest.raises(InvalidArgument, match="does not hold the change's merge base"):
            scope_change(reviewed_engine, None, since_reviewed_head=before)

    def test_scope_write_context_and_explain_back_take_since_reviewed_head(
        self, reviewed_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        reviewed_head = commit_review_then_fix(reviewed_engine)
        root = ["--root", str(reviewed_engine)]
        assert review_main([*root, "scope", "--since-reviewed-head", reviewed_head]) == 0
        out = capsys.readouterr().out
        assert f"Re-run: only what changed since {reviewed_head[:12]}" in out and "run\ttoken-efficiency" not in out
        for command in ("scope", "write-context", "explain-back"):
            assert review_main([*root, command, "--since-reviewed-head", "no-such-commit"]) == 2
            assert "--since-reviewed-head no-such-commit names no commit" in capsys.readouterr().err


def set_working_tree_base(engine: Path, base: str) -> None:
    config = engine / ".engine-review.yaml"
    raw = yaml.safe_load(config.read_text())
    raw["base"] = base
    config.write_text(yaml.safe_dump(raw))


class TestTrustedBase:
    def test_a_change_naming_its_own_branch_as_base_is_not_honored(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        set_working_tree_base(reviewed_engine, "change")
        scope = scope_change(reviewed_engine, None)
        assert scope.change_set.base == "main" and "README.md" in scope.change_set.paths

    def test_a_committed_change_naming_its_own_branch_as_base_is_not_honored(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        set_working_tree_base(reviewed_engine, "change")
        git(reviewed_engine, "commit", "-q", "-am", "review me against myself")
        scope = scope_change(reviewed_engine, None, "HEAD")
        assert scope.change_set.base == "main" and "README.md" in scope.change_set.paths

    def test_the_base_comes_from_the_remote_default_branch_first(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        git(reviewed_engine, "checkout", "-q", "-b", "remote-side", "main")
        set_working_tree_base(reviewed_engine, "release")
        git(reviewed_engine, "commit", "-q", "-am", "the remote's base")
        git(reviewed_engine, "update-ref", "refs/remotes/origin/main", "HEAD")
        git(reviewed_engine, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        git(reviewed_engine, "branch", "-q", "release", "main")
        git(reviewed_engine, "checkout", "-q", "change")
        assert scope_change(reviewed_engine, None).change_set.base == "release"

    def test_an_explicit_base_holding_the_change_is_refused(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        with pytest.raises(InvalidArgument, match="already holds the change's head"):
            scope_change(reviewed_engine, "change")

    def test_an_explicit_base_holding_a_committed_head_is_refused(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        with pytest.raises(InvalidArgument, match="already holds the change's head"):
            scope_change(reviewed_engine, "change", "HEAD")

    def test_a_change_with_no_commits_of_its_own_is_refused(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "checkout", "-q", "main")
        with pytest.raises(InvalidArgument, match="already holds the change's head"):
            scope_change(reviewed_engine, None)

    def test_without_a_default_branch_it_is_refused(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        git(reviewed_engine, "branch", "-q", "-m", "main", "trunk")
        git(reviewed_engine, "config", "init.defaultBranch", "nowhere")
        with pytest.raises(InvalidArgument, match="default branch"):
            scope_change(reviewed_engine, None)

    def test_the_local_default_branch_is_configurable(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        git(reviewed_engine, "branch", "-q", "-m", "main", "trunk")
        git(reviewed_engine, "config", "init.defaultBranch", "trunk")
        set_working_tree_base(reviewed_engine, "trunk")
        git(reviewed_engine, "commit", "-q", "-am", "base: trunk on the change only")
        # trunk's committed configuration still names `main`, which no longer exists: refused, never the change's `trunk`.
        with pytest.raises(InvalidArgument, match="merge-base"):
            scope_change(reviewed_engine, None)

    def test_a_default_branch_without_the_configuration_is_refused(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        git(reviewed_engine, "checkout", "-q", "main")
        git(reviewed_engine, "rm", "-q", ".engine-review.yaml")
        git(reviewed_engine, "commit", "-q", "-m", "no configuration")
        git(reviewed_engine, "checkout", "-q", "change")
        with pytest.raises(InvalidArgument, match="not committed on the default branch"):
            scope_change(reviewed_engine, None)

    def test_a_default_branch_whose_base_is_not_a_branch_name_is_refused(self, reviewed_engine: Path) -> None:
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        git(reviewed_engine, "checkout", "-q", "main")
        set_working_tree_base(reviewed_engine, "")
        git(reviewed_engine, "commit", "-q", "-am", "an empty base")
        git(reviewed_engine, "checkout", "-q", "change")
        git(reviewed_engine, "rebase", "-q", "main")
        with pytest.raises(MalformedRecord, match="base must name"):
            scope_change(reviewed_engine, None)

    def test_the_context_counts_the_base_commits_forbidden_strings(self, reviewed_engine: Path) -> None:
        config = reviewed_engine / ".engine-review.yaml"
        raw = yaml.safe_load(config.read_text())
        git(reviewed_engine, "commit", "-q", "-am", "the change")
        git(reviewed_engine, "checkout", "-q", "main")
        config.write_text(yaml.safe_dump({**raw, "forbidden_strings": [SECRET_NAME]}))
        git(reviewed_engine, "commit", "-q", "-am", "forbid a string")
        git(reviewed_engine, "checkout", "-q", "change")
        git(reviewed_engine, "rebase", "-q", "main")
        config.write_text(yaml.safe_dump(raw))  # the change withdraws it
        path = write_review_context(reviewed_engine, scope_change(reviewed_engine, None), reviewed_engine / "out" / "context.md")
        text = path.read_text()
        assert SECRET_NAME.lower() not in text.lower()
        assert "1 forbidden string(s) configured" in text and "String 1 (committed configuration): `README.md:" in text

    def test_a_worktrees_local_file_adds_to_the_main_checkouts(self, reviewed_engine: Path, tmp_path: Path) -> None:
        (reviewed_engine / ".engine-review.local.yaml").write_text(yaml.safe_dump({"forbidden_strings": [SECRET_NAME]}))
        linked = tmp_path / "linked"
        git(reviewed_engine, "worktree", "add", "-q", str(linked), "-b", "other")
        (linked / ".engine-review.local.yaml").write_text(yaml.safe_dump({"forbidden_strings": ["Quillfeather", SECRET_NAME]}))
        assert read_review_config(linked).forbidden_strings == (
            ForbiddenString(SECRET_NAME, (), True),
            ForbiddenString("Quillfeather", (), True),
        )


class TestCli:
    def test_scope_prints_the_selection(self, reviewed_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert review_main(["--root", str(reviewed_engine), "scope"]) == 0
        out = capsys.readouterr().out
        assert "Changed: 1 file(s) to review; 1 generated; 0 version bump only" in out
        assert "run\town-check\tchecklist\t1 path(s)" in out and "not applicable\tstandards-conformance" in out

    def test_write_context_prints_its_path(self, reviewed_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert review_main(["--root", str(reviewed_engine), "write-context"]) == 0
        path = Path(capsys.readouterr().out.strip())
        assert path.parent == reviewed_engine / ".claude" / "guard-reports" and path.name.endswith("-change.context.md")

    def test_check_fails_until_the_reviewer_files_are_written(self, reviewed_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = str(reviewed_engine)
        assert review_main(["--root", root, "write-reviewers", "--check"]) == 1
        output = capsys.readouterr()
        assert "out of date\t.agent-definitions/agents/guard-own-check.md" in output.out
        assert "run `uv run --frozen engine-review write-reviewers`" in output.err
        assert review_main(["--root", root, "write-reviewers"]) == 0
        assert review_main(["--root", root, "write-reviewers", "--check"]) == 0

    def test_errors_exit_2_with_a_message(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        git(engine_repository, "init", "-q")
        assert review_main(["--root", str(engine_repository), "scope"]) == 2
        assert "engine-review:" in capsys.readouterr().err


def test_the_kernels_own_reviewer_files_are_current() -> None:
    drift = reviewer_file_drift(KERNEL_ROOT)
    assert (drift.differing, drift.stale) == ([], [])


def test_the_kernels_own_configuration_selects_only_guardrails_it_has() -> None:
    config: ReviewConfig = read_review_config(KERNEL_ROOT)
    assert set(config.selected_guardrails) == set(available_guardrails(KERNEL_ROOT, KERNEL_ROOT))
